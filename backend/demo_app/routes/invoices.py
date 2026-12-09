# Load demo configuration before importing existing application modules.
import demo_app.config

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, selectinload

from app.core.dependencies import require_roles
from app.database.connection import get_db
from app.models.invoice import Invoice
from app.models.user import User

from demo_app.references import get_demo_invoice_reference_map
from demo_app.schemas import (
    DemoInvoiceListResponse,
    DemoInvoiceResponse,
    DemoLineItemResponse,
)


router = APIRouter(
    prefix="/api/v1/demo",
    tags=["Public Demo - Invoices"],
)


def serialize_demo_invoice(
    invoice: Invoice,
    public_reference: str,
) -> DemoInvoiceResponse:
    """Build a response containing only approved public invoice fields."""

    return DemoInvoiceResponse(
        reference=public_reference,
        vendor_name=(
            invoice.vendor.vendor_name
            if invoice.vendor
            else None
        ),
        vendor_approved=(
            invoice.vendor.is_approved
            if invoice.vendor
            else None
        ),
        invoice_date=invoice.invoice_date,
        currency=invoice.currency,
        subtotal=invoice.subtotal,
        tax_amount=invoice.tax_amount,
        total_amount=invoice.total_amount,
        status=invoice.status,
        line_items=[
            DemoLineItemResponse(
                description=item.description,
                quantity=item.quantity,
                unit_price=item.unit_price,
                amount=item.amount,
            )
            for item in invoice.line_items
        ],
    )


@router.get(
    "/invoices",
    response_model=DemoInvoiceListResponse,
)
def get_demo_invoices(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("viewer")),
):
    """Return a paginated list of synthetic demo invoices."""

    query = db.query(Invoice)

    total = query.count()

    reference_map = get_demo_invoice_reference_map(db)

    invoices = (
        query
        .options(
            selectinload(Invoice.vendor),
            selectinload(Invoice.line_items),
        )
        .order_by(
            Invoice.created_at.desc(),
            Invoice.id.desc(),
        )
        .offset(skip)
        .limit(limit)
        .all()
    )

    results = []

    for invoice in invoices:
        public_reference = reference_map.get(invoice.id)

        if public_reference is None:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Unable to retrieve demo invoices.",
            )

        results.append(
            serialize_demo_invoice(
                invoice=invoice,
                public_reference=public_reference,
            )
        )

    return DemoInvoiceListResponse(
        total=total,
        invoices=results,
    )


@router.get(
    "/invoices/{reference}",
    response_model=DemoInvoiceResponse,
)
def get_demo_invoice(
    reference: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("viewer")),
):
    """Return safe details for one synthetic demo invoice."""

    reference_map = get_demo_invoice_reference_map(db)

    invoice_id = next(
        (
            internal_id
            for internal_id, public_reference in reference_map.items()
            if public_reference == reference
        ),
        None,
    )

    if invoice_id is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Demo invoice not found.",
        )

    invoice = (
        db.query(Invoice)
        .options(
            selectinload(Invoice.vendor),
            selectinload(Invoice.line_items),
        )
        .filter(Invoice.id == invoice_id)
        .first()
    )

    if invoice is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Demo invoice not found.",
        )

    return serialize_demo_invoice(
        invoice=invoice,
        public_reference=reference,
    )
