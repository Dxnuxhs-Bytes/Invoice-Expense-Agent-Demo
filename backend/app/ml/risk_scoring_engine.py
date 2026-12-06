
"""
Centralized risk scoring engine.

Combines vendor-level risk and invoice-level anomaly
scores into one explainable risk assessment.
"""

# --------------------------------------------------
# Configuration
# --------------------------------------------------

VENDOR_RISK_WEIGHT = 0.40
INVOICE_ANOMALY_WEIGHT = 0.60

RISK_THRESHOLDS = {
    "medium": 25,
    "high": 50
}


# --------------------------------------------------
# Risk level classification
# --------------------------------------------------

def classify_risk_level(score: float) -> str:
    """Convert a numerical score into a risk category."""

    if score >= RISK_THRESHOLDS["high"]:
        return "high"

    if score >= RISK_THRESHOLDS["medium"]:
        return "medium"

    return "low"


# --------------------------------------------------
# Main risk scoring engine
# --------------------------------------------------

def calculate_combined_risk(
    vendor_risk: dict,
    invoice_anomaly: dict
) -> dict:
    """
    Calculate combined risk using weighted vendor
    and invoice-level analysis scores.

    Formula:
        Combined Risk =
            (Vendor Risk * 0.40) +
            (Invoice Anomaly * 0.60)

    This is a rule-based assessment, not a fraud
    determination or automatic approval decision.
    """

    if not isinstance(vendor_risk, dict):
        raise ValueError("Vendor risk result must be a dictionary.")

    if not isinstance(invoice_anomaly, dict):
        raise ValueError("Invoice anomaly result must be a dictionary.")

    vendor_score = vendor_risk.get("risk_score")
    invoice_score = invoice_anomaly.get("anomaly_score")

    if vendor_score is None or invoice_score is None:
        raise ValueError("Both component scores are required.")

    try:
        vendor_score = float(vendor_score)
        invoice_score = float(invoice_score)
    except (TypeError, ValueError):
        raise ValueError("Risk scores must be numeric.")

    if not 0 <= vendor_score <= 100:
        raise ValueError("Vendor risk score must be between 0 and 100.")

    if not 0 <= invoice_score <= 100:
        raise ValueError("Invoice anomaly score must be between 0 and 100.")

    # --------------------------------------------------
    # STEP 1: Calculate weighted contributions.
    # --------------------------------------------------

    vendor_contribution = (
        vendor_score * VENDOR_RISK_WEIGHT
    )

    invoice_contribution = (
        invoice_score * INVOICE_ANOMALY_WEIGHT
    )

    # --------------------------------------------------
    # STEP 2: Calculate combined score.
    # --------------------------------------------------

    raw_combined_score = (
        vendor_contribution + invoice_contribution
    )

    combined_score = round(
        min(max(raw_combined_score, 0), 100),
        2
    )

    # --------------------------------------------------
    # STEP 3: Classify final risk.
    # --------------------------------------------------

    risk_level = classify_risk_level(combined_score)

    # --------------------------------------------------
    # STEP 4: Build explainable scoring breakdown.
    # --------------------------------------------------

    scoring_breakdown = {
        "vendor_risk": {
            "original_score": vendor_score,
            "weight": VENDOR_RISK_WEIGHT,
            "weighted_contribution": round(
                vendor_contribution, 2
            )
        },
        "invoice_anomaly": {
            "original_score": invoice_score,
            "weight": INVOICE_ANOMALY_WEIGHT,
            "weighted_contribution": round(
                invoice_contribution, 2
            )
        },
        "formula": (
            "(Vendor Risk × 0.40) + "
            "(Invoice Anomaly × 0.60)"
        )
    }

    # --------------------------------------------------
    # STEP 5: Return combined assessment.
    # --------------------------------------------------

    return {
        "vendor_id": vendor_risk.get("vendor_id"),
        "vendor_name": vendor_risk.get("vendor_name"),
        "invoice_id": invoice_anomaly.get("invoice_id"),
        "invoice_number": invoice_anomaly.get("invoice_number"),
        "vendor_risk_score": vendor_score,
        "invoice_anomaly_score": invoice_score,
        "combined_risk_score": combined_score,
        "risk_level": risk_level,
        "scoring_breakdown": scoring_breakdown,
        "vendor_risk_indicators": vendor_risk.get(
            "risk_indicators", []
        ),
        "invoice_anomaly_findings": invoice_anomaly.get(
            "findings", []
        ),
        "warnings": {
            "vendor": [],
            "invoice": invoice_anomaly.get("warnings", [])
        },
        "analysis_type": "weighted_rule_based",
        "fraud_confirmed": False,
        "automatic_decision": False
    }
