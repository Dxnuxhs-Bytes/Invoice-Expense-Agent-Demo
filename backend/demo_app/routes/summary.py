# Load demo configuration before importing existing application modules.
import demo_app.config

from decimal import Decimal

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.dependencies import require_roles
from app.database.connection import get_db
from app.models.invoice import Invoice
from app.models.user import User
from app.models.vendor import Vendor

from demo_app.schemas import DemoSummaryResponse


router = APIRouter(
    prefix="/api/v1/demo",
    tags=["Public Demo - Summary"],
)


PENDING_STATUSES = (
    "pending_vendor_approval",
    "ready_for_approval",
    "manual_review",
    "extracted",
)


@router.get(
    "/summary",
    response_model=DemoSummaryResponse,
)
def get_demo_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("viewer")),
):
    """Return aggregate dashboard statistics for the public demo."""

    total_invoices = db.query(func.count(Invoice.id)).scalar() or 0
    total_vendors = db.query(func.count(Vendor.id)).scalar() or 0

    pending_invoices = (
        db.query(func.count(Invoice.id))
        .filter(Invoice.status.in_(PENDING_STATUSES))
        .scalar()
        or 0
    )

    approved_invoices = (
        db.query(func.count(Invoice.id))
        .filter(Invoice.status == "approved")
        .scalar()
        or 0
    )

    rejected_invoices = (
        db.query(func.count(Invoice.id))
        .filter(Invoice.status == "rejected")
        .scalar()
        or 0
    )

    total_invoice_value = (
        db.query(func.coalesce(func.sum(Invoice.total_amount), 0))
        .scalar()
    )

    return DemoSummaryResponse(
        total_invoices=total_invoices,
        total_vendors=total_vendors,
        pending_invoices=pending_invoices,
        approved_invoices=approved_invoices,
        rejected_invoices=rejected_invoices,
        total_invoice_value=Decimal(str(total_invoice_value)),
        currency="INR",
    )
