"""
Combined risk scoring agent.

Connects vendor risk analysis and invoice anomaly
detection to produce one combined risk assessment.
"""

from sqlalchemy.orm import Session

from app.models import Invoice

from app.agents.vendor_risk_agent import analyze_vendor
from app.agents.invoice_anomaly_agent import analyze_invoice_anomalies

from app.ml.risk_scoring_engine import calculate_combined_risk


def analyze_combined_invoice_risk(
    db: Session,
    invoice_id: int
):
    """
    Analyze vendor risk and invoice anomalies,
    then calculate the combined risk score.
    """

    # STEP 1: Retrieve the invoice.

    invoice = (
        db.query(Invoice)
        .filter(Invoice.id == invoice_id)
        .first()
    )

    if invoice is None:
        return None

    # STEP 2: Check vendor association.

    if invoice.vendor_id is None:
        raise ValueError(
            "Combined risk analysis requires an invoice "
            "associated with a vendor."
        )

    # STEP 3: Analyze vendor-level risk.

    vendor_risk = analyze_vendor(
        db=db,
        vendor_id=invoice.vendor_id
    )

    if vendor_risk is None:
        raise ValueError(
            "Vendor risk analysis could not be completed."
        )

    # STEP 4: Analyze invoice-level anomalies.

    invoice_anomaly = analyze_invoice_anomalies(
        db=db,
        invoice_id=invoice_id
    )

    if invoice_anomaly is None:
        return None

    # STEP 5: Calculate combined risk.

    combined_result = calculate_combined_risk(
        vendor_risk=vendor_risk,
        invoice_anomaly=invoice_anomaly
    )

    return combined_result