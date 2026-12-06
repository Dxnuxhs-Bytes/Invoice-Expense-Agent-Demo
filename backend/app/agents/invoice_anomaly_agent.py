from sqlalchemy.orm import Session

from app.models import Invoice
from app.ml.invoice_anomaly_detector import detect_invoice_anomalies


def analyze_invoice_anomalies(
    db: Session,
    invoice_id: int
):
    """
    Retrieve an invoice and its vendor history from PostgreSQL,
    then run deterministic invoice anomaly detection.
    """

    # STEP 1: Retrieve the requested invoice.
    invoice = (
        db.query(Invoice)
        .filter(Invoice.id == invoice_id)
        .first()
    )

    if not invoice:
        return None

    # STEP 2: Retrieve the vendor's invoice history.
    if invoice.vendor_id is not None:

        vendor_invoices = (
            db.query(Invoice)
            .filter(
                Invoice.vendor_id == invoice.vendor_id
            )
            .order_by(Invoice.created_at.asc())
            .all()
        )

    else:
        vendor_invoices = []

    # STEP 3: Convert the requested invoice into
    # analyzer-compatible data.
    invoice_data = {
        "id": invoice.id,
        "vendor_id": invoice.vendor_id,
        "invoice_number": invoice.invoice_number,
        "invoice_date": invoice.invoice_date,
        "currency": invoice.currency,
        "subtotal": invoice.subtotal,
        "tax_amount": invoice.tax_amount,
        "total_amount": invoice.total_amount,
        "status": invoice.status,
        "validation_results": invoice.validation_results,
        "extraction_confidence": invoice.extraction_confidence,
        "line_items": [
            {
                "id": item.id,
                "description": item.description,
                "quantity": item.quantity,
                "unit_price": item.unit_price,
                "amount": item.amount
            }
            for item in invoice.line_items
        ]
    }

    # STEP 4: Convert vendor history into dictionaries.
    vendor_history = []

    for historical_invoice in vendor_invoices:

        vendor_history.append({
            "id": historical_invoice.id,
            "invoice_number": historical_invoice.invoice_number,
            "total_amount": historical_invoice.total_amount,
            "status": historical_invoice.status,
            "invoice_date": historical_invoice.invoice_date,
            "created_at": historical_invoice.created_at
        })

    # STEP 5: Run anomaly detection.
    anomaly_result = detect_invoice_anomalies(
        invoice_data=invoice_data,
        vendor_history=vendor_history
    )

    # STEP 6: Return the analysis.
    return anomaly_result
