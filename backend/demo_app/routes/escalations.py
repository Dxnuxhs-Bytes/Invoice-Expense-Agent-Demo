
# Load demo configuration before importing existing application modules.
import demo_app.config

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import require_roles
from app.database.connection import get_db
from app.models import InvoiceEscalation, User

from demo_app.references import get_demo_invoice_reference_map
from demo_app.schemas import (
    DemoEscalationListResponse,
    DemoEscalationResponse,
)


router = APIRouter(
    prefix="/api/v1/demo",
    tags=["Public Demo - Escalations"],
)


PUBLIC_ESCALATION_DESCRIPTION = (
    "This synthetic invoice has been flagged for manual finance review."
)

ALLOWED_ESCALATION_PRIORITIES = {
    "low",
    "medium",
    "high",
    "critical",
}

ALLOWED_ESCALATION_STATUSES = {
    "open",
    "in_progress",
    "resolved",
}


def serialize_demo_escalation(
    escalation: InvoiceEscalation,
    invoice_reference: str,
) -> DemoEscalationResponse:
    """Build a sanitized public escalation response."""

    if (
        escalation.priority not in ALLOWED_ESCALATION_PRIORITIES
        or escalation.status not in ALLOWED_ESCALATION_STATUSES
    ):
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to retrieve demo escalations.",
        )

    return DemoEscalationResponse(
        invoice_reference=invoice_reference,
        description=PUBLIC_ESCALATION_DESCRIPTION,
        priority=escalation.priority,
        status=escalation.status,
        created_at=escalation.created_at,
        updated_at=escalation.updated_at,
        resolved_at=escalation.resolved_at,
    )


@router.get(
    "/escalations",
    response_model=DemoEscalationListResponse,
)
def get_demo_escalations(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("viewer")),
):
    """Return a paginated list of sanitized synthetic escalations."""

    query = db.query(InvoiceEscalation)

    total = query.count()

    reference_map = get_demo_invoice_reference_map(db)

    escalations = (
        query
        .order_by(InvoiceEscalation.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    results = []

    for escalation in escalations:
        invoice_reference = reference_map.get(escalation.invoice_id)

        if invoice_reference is None:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Unable to retrieve demo escalations.",
            )

        results.append(
            serialize_demo_escalation(
                escalation=escalation,
                invoice_reference=invoice_reference,
            )
        )

    return DemoEscalationListResponse(
        total=total,
        escalations=results,
    )
