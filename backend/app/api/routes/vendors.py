from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.core.dependencies import require_roles
from app.models.user import User
from app.models import Vendor, AuditLog
from app.schemas.vendor import (
    VendorResponse,
    VendorListResponse,
    VendorApprovalRequest,
    VendorRejectionRequest
)
from app.services.workflow_transition_service import process_vendor_approval

router = APIRouter(
    prefix="/api/v1/vendors",
    tags=["Vendor Management"]
)


@router.get("/", response_model=VendorListResponse)
def get_vendors(
    approval_status: str | None = Query(
        default=None,
        pattern="^(pending|approved|rejected)$"
    ),
    current_user: User = Depends(require_roles("admin", "finance_reviewer", "viewer")),
    db: Session = Depends(get_db)
):

    query = db.query(Vendor)

    if approval_status == "approved":
        query = query.filter(Vendor.is_approved.is_(True))

    elif approval_status in ["pending", "rejected"]:
        query = query.filter(Vendor.is_approved.is_(False))

        latest_vendor_actions = (
            db.query(
                AuditLog.vendor_id,
                AuditLog.action
            )
            .filter(
                AuditLog.vendor_id.isnot(None),
                AuditLog.action.in_([
                    "VENDOR_APPROVED",
                    "VENDOR_REJECTED"
                ])
            )
            .order_by(AuditLog.id.desc())
            .all()
        )

        latest_actions = {}

        for vendor_id, action in latest_vendor_actions:
            if vendor_id not in latest_actions:
                latest_actions[vendor_id] = action

        if approval_status == "pending":
            rejected_ids = [
                vendor_id
                for vendor_id, action in latest_actions.items()
                if action == "VENDOR_REJECTED"
            ]

            if rejected_ids:
                query = query.filter(
                    ~Vendor.id.in_(rejected_ids)
                )

        else:
            rejected_ids = [
                vendor_id
                for vendor_id, action in latest_actions.items()
                if action == "VENDOR_REJECTED"
            ]

            if rejected_ids:
                query = query.filter(
                    Vendor.id.in_(rejected_ids)
                )
            else:
                query = query.filter(Vendor.id == -1)

    vendors = query.order_by(Vendor.id.desc()).all()

    return {
        "total": len(vendors),
        "vendors": vendors
    }


@router.post("/{vendor_id}/approve")
def approve_vendor(
    vendor_id: int,
    request: VendorApprovalRequest,
    current_user: User = Depends(require_roles("admin", "finance_reviewer")),
    db: Session = Depends(get_db)
):

    vendor = (
        db.query(Vendor)
        .filter(Vendor.id == vendor_id)
        .first()
    )

    if vendor is None:
        raise HTTPException(
            status_code=404,
            detail="Vendor not found."
        )

    if vendor.is_approved:
        raise HTTPException(
            status_code=400,
            detail="Vendor is already approved."
        )

    latest_action = (
        db.query(AuditLog.action)
        .filter(AuditLog.vendor_id == vendor.id)
        .filter(
            AuditLog.action.in_([
                "VENDOR_APPROVED",
                "VENDOR_REJECTED"
            ])
        )
        .order_by(AuditLog.id.desc())
        .first()
    )

    if latest_action and latest_action[0] == "VENDOR_APPROVED":
        raise HTTPException(
            status_code=400,
            detail="Vendor is already approved."
        )

    audit_log = AuditLog(
        vendor_id=vendor.id,
        action="VENDOR_APPROVED",
        details=f"Vendor '{vendor.vendor_name}' approved.",
        performed_by=current_user.email
    )

    vendor.is_approved = True
    db.add(audit_log)

    try:
        # STEP 1: Save vendor approval.
        db.flush()

        # STEP 2: Re-evaluate pending invoices.
        workflow_summary = process_vendor_approval(
            db=db,
            vendor_id=vendor.id,
            reviewed_by=current_user.email
        )

        # STEP 3: Commit vendor approval,
        # invoice transitions and audit records together.
        db.commit()
        db.refresh(vendor)

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to approve vendor and process invoice workflows."
        )

    return {
        "message": "Vendor approved successfully.",
        "vendor_id": vendor.id,
        "vendor_name": vendor.vendor_name,
        "is_approved": vendor.is_approved,
        "reviewed_by": current_user.email,
        "workflow_summary": workflow_summary
    }


@router.post("/{vendor_id}/reject")
def reject_vendor(
    vendor_id: int,
    request: VendorRejectionRequest,
    current_user: User = Depends(require_roles("admin", "finance_reviewer")),
    db: Session = Depends(get_db)
):

    reason = request.reason.strip()

    if not reason:
        raise HTTPException(
            status_code=422,
            detail="Rejection reason cannot be empty."
        )


    vendor = (
        db.query(Vendor)
        .filter(Vendor.id == vendor_id)
        .first()
    )

    if vendor is None:
        raise HTTPException(
            status_code=404,
            detail="Vendor not found."
        )

    if vendor.is_approved:
        raise HTTPException(
            status_code=400,
            detail="An approved vendor cannot be rejected through this endpoint."
        )

    audit_log = AuditLog(
        vendor_id=vendor.id,
        action="VENDOR_REJECTED",
        details=(
            f"Vendor '{vendor.vendor_name}' rejected. "
            f"Reason: {reason}"
        ),
        performed_by=current_user.email
    )

    db.add(audit_log)

    try:
        db.commit()

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to reject vendor."
        )

    return {
        "message": "Vendor rejected successfully.",
        "vendor_id": vendor.id,
        "vendor_name": vendor.vendor_name,
        "is_approved": vendor.is_approved,
        "reviewed_by": current_user.email,
        "reason": reason
    }
