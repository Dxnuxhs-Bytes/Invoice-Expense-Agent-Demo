
# Load demo configuration before importing existing application modules.
import demo_app.config

from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, selectinload

from app.core.dependencies import require_roles
from app.database.connection import get_db
from app.models import Vendor, User

from app.ml.vendor_risk_analyzer import analyze_vendor_risk

from demo_app.schemas import DemoVendorListResponse, DemoVendorResponse


router = APIRouter(
    prefix="/api/v1/demo",
    tags=["Public Demo - Vendors"],
)


def build_vendor_invoice_data(invoices) -> list[dict]:
    """Build internal risk-analyzer input from vendor invoice history."""

    return [
        {
            "id": invoice.id,
            "invoice_number": invoice.invoice_number,
            "total_amount": invoice.total_amount,
            "status": invoice.status,
            "validation_results": invoice.validation_results,
            "invoice_date": invoice.invoice_date,
            "created_at": invoice.created_at,
        }
        for invoice in invoices
    ]


def serialize_demo_vendor(vendor: Vendor) -> DemoVendorResponse:
    """Build a sanitized public vendor response."""

    invoices = vendor.invoices

    currencies = {
        invoice.currency
        for invoice in invoices
        if invoice.currency
    }

    # Never combine monetary amounts from different currencies.
    if len(currencies) > 1:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to retrieve demo vendors.",
        )

    currency = next(iter(currencies), "INR")

    total_invoice_value = sum(
        (
            Decimal(str(invoice.total_amount))
            for invoice in invoices
            if invoice.total_amount is not None
        ),
        Decimal("0.00"),
    )

    risk_result = analyze_vendor_risk(
        vendor_name=vendor.vendor_name,
        is_approved=vendor.is_approved,
        invoices=build_vendor_invoice_data(invoices),
    )

    return DemoVendorResponse(
        vendor_name=vendor.vendor_name,
        is_approved=vendor.is_approved,
        invoice_count=len(invoices),
        total_invoice_value=total_invoice_value,
        currency=currency,
        risk_score=risk_result["risk_score"],
        risk_level=risk_result["risk_level"],
    )


@router.get(
    "/vendors",
    response_model=DemoVendorListResponse,
)
def get_demo_vendors(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("viewer")),
):
    """Return a paginated list of sanitized synthetic demo vendors."""

    query = db.query(Vendor)

    total = query.count()

    vendors = (
        query
        .options(selectinload(Vendor.invoices))
        .order_by(
            Vendor.vendor_name.asc(),
            Vendor.id.asc(),
        )
        .offset(skip)
        .limit(limit)
        .all()
    )

    return DemoVendorListResponse(
        total=total,
        vendors=[
            serialize_demo_vendor(vendor)
            for vendor in vendors
        ],
    )
