import json
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import require_roles
from app.database.connection import get_db
from app.models import (
    AuditLog,
    EscalationComment,
    Invoice,
    InvoiceEscalation,
)
from app.models.user import User
from app.schemas.escalation import (
    EscalationAssign,
    EscalationCommentCreate,
    EscalationCommentResponse,
    EscalationCreate,
    EscalationResponse,
    EscalationStatusUpdate,
)


router = APIRouter(
    prefix="/api/v1/escalations",
    tags=["Human Escalations"],
)

READ_ROLES = ("admin", "finance_reviewer", "viewer")
WRITE_ROLES = ("admin", "finance_reviewer")
ASSIGNABLE_ROLES = ("admin", "finance_reviewer")
@router.get("/assignees")
def list_eligible_assignees(
    current_user: User = Depends(require_roles(*WRITE_ROLES)),
    db: Session = Depends(get_db),
):
    users = (
        db.query(User)
        .filter(
            User.is_active.is_(True),
            User.role.in_(ASSIGNABLE_ROLES),
        )
        .order_by(User.email.asc())
        .all()
    )

    return [
        {
            "id": user.id,
            "email": user.email,
            "role": user.role,
            "is_active": user.is_active,
        }
        for user in users
    ]


def get_escalation_or_404(
    db: Session,
    escalation_id: int,
) -> InvoiceEscalation:
    escalation = db.query(InvoiceEscalation).filter(
        InvoiceEscalation.id == escalation_id
    ).first()

    if escalation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Escalation not found.",
        )

    return escalation


def validate_assignee(
    db: Session,
    user_id: int,
) -> User:
    assignee = db.query(User).filter(
        User.id == user_id
    ).first()

    if assignee is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Assigned user not found.",
        )

    if not assignee.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot assign an escalation to an inactive user.",
        )

    if assignee.role not in ASSIGNABLE_ROLES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Escalations can only be assigned to admins or finance reviewers.",
        )

    return assignee


def add_escalation_audit(
    db: Session,
    escalation: InvoiceEscalation,
    current_user: User,
    action: str,
    details: dict,
) -> None:
    db.add(
        AuditLog(
            invoice_id=escalation.invoice_id,
            vendor_id=None,
            action=action,
            details=json.dumps(details, default=str),
            performed_by=current_user.email,
        )
    )


@router.post(
    "/",
    response_model=EscalationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_escalation(
    request: EscalationCreate,
    current_user: User = Depends(require_roles(*WRITE_ROLES)),
    db: Session = Depends(get_db),
):
    invoice = db.query(Invoice).filter(
        Invoice.id == request.invoice_id
    ).first()

    if invoice is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invoice not found.",
        )

    if request.assigned_to_user_id is not None:
        validate_assignee(db, request.assigned_to_user_id)

    escalation = InvoiceEscalation(
        invoice_id=request.invoice_id,
        created_by_user_id=current_user.id,
        assigned_to_user_id=request.assigned_to_user_id,
        reason=request.reason.strip(),
        priority=request.priority,
        status="open",
    )

    try:
        db.add(escalation)
        db.flush()

        add_escalation_audit(
            db,
            escalation,
            current_user,
            "INVOICE_ESCALATION_CREATED",
            {
                "escalation_id": escalation.id,
                "priority": escalation.priority,
                "assigned_to_user_id": escalation.assigned_to_user_id,
            },
        )

        db.commit()
        db.refresh(escalation)

    except Exception:
        db.rollback()
        raise

    return escalation


@router.get(
    "/",
    response_model=list[EscalationResponse],
)
def list_escalations(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    status_filter: str | None = Query(default=None, alias="status"),
    invoice_id: int | None = Query(default=None, gt=0),
    current_user: User = Depends(require_roles(*READ_ROLES)),
    db: Session = Depends(get_db),
):
    query = db.query(InvoiceEscalation)

    if status_filter is not None:
        if status_filter not in ("open", "in_progress", "resolved"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid escalation status filter.",
            )

        query = query.filter(
            InvoiceEscalation.status == status_filter
        )

    if invoice_id is not None:
        query = query.filter(
            InvoiceEscalation.invoice_id == invoice_id
        )

    return (
        query
        .order_by(InvoiceEscalation.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


@router.get(
    "/{escalation_id}/comments",
    response_model=list[EscalationCommentResponse],
)
def list_escalation_comments(
    escalation_id: int,
    current_user: User = Depends(require_roles(*READ_ROLES)),
    db: Session = Depends(get_db),
):
    get_escalation_or_404(db, escalation_id)

    return (
        db.query(EscalationComment)
        .filter(EscalationComment.escalation_id == escalation_id)
        .order_by(
            EscalationComment.created_at.asc(),
            EscalationComment.id.asc(),
        )
        .all()
    )


@router.post(
    "/{escalation_id}/comments",
    response_model=EscalationCommentResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_escalation_comment(
    escalation_id: int,
    request: EscalationCommentCreate,
    current_user: User = Depends(require_roles(*WRITE_ROLES)),
    db: Session = Depends(get_db),
):
    escalation = get_escalation_or_404(db, escalation_id)

    comment = EscalationComment(
        escalation_id=escalation.id,
        author_user_id=current_user.id,
        comment=request.comment.strip(),
    )

    try:
        db.add(comment)
        db.flush()

        add_escalation_audit(
            db,
            escalation,
            current_user,
            "INVOICE_ESCALATION_COMMENT_ADDED",
            {
                "escalation_id": escalation.id,
                "comment_id": comment.id,
            },
        )

        db.commit()
        db.refresh(comment)

    except Exception:
        db.rollback()
        raise

    return comment


@router.patch(
    "/{escalation_id}/assign",
    response_model=EscalationResponse,
)
def assign_escalation(
    escalation_id: int,
    request: EscalationAssign,
    current_user: User = Depends(require_roles(*WRITE_ROLES)),
    db: Session = Depends(get_db),
):
    escalation = get_escalation_or_404(db, escalation_id)
    assignee = validate_assignee(db, request.assigned_to_user_id)

    previous_assignee_id = escalation.assigned_to_user_id

    escalation.assigned_to_user_id = assignee.id
    escalation.updated_at = datetime.now(timezone.utc)

    try:
        add_escalation_audit(
            db,
            escalation,
            current_user,
            "INVOICE_ESCALATION_ASSIGNED",
            {
                "escalation_id": escalation.id,
                "previous_assigned_to_user_id": previous_assignee_id,
                "assigned_to_user_id": assignee.id,
            },
        )

        db.commit()
        db.refresh(escalation)

    except Exception:
        db.rollback()
        raise

    return escalation


@router.patch(
    "/{escalation_id}/status",
    response_model=EscalationResponse,
)
def update_escalation_status(
    escalation_id: int,
    request: EscalationStatusUpdate,
    current_user: User = Depends(require_roles(*WRITE_ROLES)),
    db: Session = Depends(get_db),
):
    escalation = get_escalation_or_404(db, escalation_id)

    previous_status = escalation.status
    new_status = request.status

    if previous_status == new_status:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Escalation is already in this status.",
        )

    allowed_transitions = {
        "open": ("in_progress", "resolved"),
        "in_progress": ("resolved",),
        "resolved": ("open",),
    }

    if new_status not in allowed_transitions.get(previous_status, ()):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Status transition from '{previous_status}' to '{new_status}' is not allowed.",
        )

    escalation.status = new_status
    escalation.updated_at = datetime.now(timezone.utc)

    if new_status == "resolved":
        escalation.resolution_notes = request.resolution_notes.strip()
        escalation.resolved_at = datetime.now(timezone.utc)
        audit_action = "INVOICE_ESCALATION_RESOLVED"

    elif previous_status == "resolved" and new_status == "open":
        # Preserve the previous resolution notes for traceability.
        escalation.resolved_at = None
        audit_action = "INVOICE_ESCALATION_REOPENED"

    else:
        audit_action = "INVOICE_ESCALATION_STATUS_CHANGED"

    try:
        add_escalation_audit(
            db,
            escalation,
            current_user,
            audit_action,
            {
                "escalation_id": escalation.id,
                "previous_status": previous_status,
                "new_status": new_status,
                "resolution_notes": (
                    request.resolution_notes
                    if new_status == "resolved"
                    else None
                ),
            },
        )

        db.commit()
        db.refresh(escalation)

    except Exception:
        db.rollback()
        raise

    return escalation


@router.get(
    "/{escalation_id}",
    response_model=EscalationResponse,
)
def get_escalation(
    escalation_id: int,
    current_user: User = Depends(require_roles(*READ_ROLES)),
    db: Session = Depends(get_db),
):
    return get_escalation_or_404(db, escalation_id)
