
from sqlalchemy.orm import Session

from app.models import Vendor, Invoice
from app.ml.vendor_risk_analyzer import analyze_vendor_risk


def analyze_vendor(
    db: Session,
    vendor_id: int
):
    """
    Retrieve vendor invoice history from PostgreSQL
    and run the vendor risk analyzer.
    """

    # STEP 1: Retrieve vendor.
    vendor = (
        db.query(Vendor)
        .filter(Vendor.id == vendor_id)
        .first()
    )

    if not vendor:
        return None

    # STEP 2: Retrieve vendor invoices.
    invoices = (
        db.query(Invoice)
        .filter(Invoice.vendor_id == vendor_id)
        .order_by(Invoice.created_at.asc())
        .all()
    )

    # STEP 3: Convert database records into
    # analyzer-compatible dictionaries.
    invoice_data = []

    for invoice in invoices:

        invoice_data.append({
            "id": invoice.id,
            "invoice_number": invoice.invoice_number,
            "total_amount": invoice.total_amount,
            "status": invoice.status,
            "validation_results": invoice.validation_results,
            "invoice_date": invoice.invoice_date,
            "created_at": invoice.created_at
        })

    # STEP 4: Run vendor risk analysis.
    risk_result = analyze_vendor_risk(
        vendor_name=vendor.vendor_name,
        is_approved=vendor.is_approved,
        invoices=invoice_data
    )

    # STEP 5: Return the analysis.
    return {
        "vendor_id": vendor.id,
        **risk_result
    }
