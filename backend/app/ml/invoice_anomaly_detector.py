
from decimal import Decimal, InvalidOperation
from statistics import median


# --------------------------------------------------
# Configuration
# --------------------------------------------------

AMOUNT_OUTLIER_MULTIPLIER = Decimal("3")
TOLERANCE = Decimal("0.01")


# --------------------------------------------------
# Helper functions
# --------------------------------------------------

def _to_decimal(value):
    """Safely convert a value into a finite Decimal."""

    if value is None:
        return None

    try:
        result = Decimal(str(value))

        if not result.is_finite():
            return None

        return result

    except (InvalidOperation, ValueError, TypeError):
        return None


def _normalize_invoice_number(value):
    """Normalize invoice numbers for duplicate comparison."""

    if not isinstance(value, str):
        return None

    normalized = value.strip().casefold()

    return normalized or None


def _get_validation_section(validation_results, section):
    """Safely retrieve a validation section."""

    if not isinstance(validation_results, dict):
        return {}

    result = validation_results.get(section, {})

    return result if isinstance(result, dict) else {}


def _add_finding(findings, code, severity, message, details=None):
    """Add a structured, explainable anomaly finding."""

    findings.append({
        "code": code,
        "severity": severity,
        "message": message,
        "details": details or {}
    })


# --------------------------------------------------
# Main anomaly detector
# --------------------------------------------------

def detect_invoice_anomalies(
    invoice_data: dict,
    vendor_history: list[dict]
) -> dict:
    """
    Detect explainable invoice anomalies using deterministic rules.

    This function does not confirm fraud or automatically
    approve/reject invoices.
    """

    findings = []
    warnings = []

    # --------------------------------------------------
    # 1. Duplicate invoice detection
    # --------------------------------------------------

    invoice_number = _normalize_invoice_number(
        invoice_data.get("invoice_number")
    )

    vendor_id = invoice_data.get("vendor_id")
    invoice_id = invoice_data.get("id")

    duplicate_matches = []

    if invoice_number is None:
        warnings.append(
            "Duplicate detection unavailable because "
            "the invoice number is missing."
        )

    elif vendor_id is None:
        warnings.append(
            "Duplicate detection unavailable because "
            "the vendor is not assigned."
        )

    else:
        for historical_invoice in vendor_history:

            if historical_invoice.get("id") == invoice_id:
                continue

            historical_number = _normalize_invoice_number(
                historical_invoice.get("invoice_number")
            )

            if historical_number == invoice_number:
                duplicate_matches.append(
                    historical_invoice.get("id")
                )

        if duplicate_matches:
            _add_finding(
                findings,
                code="DUPLICATE_INVOICE",
                severity="high",
                message="Another invoice from the same vendor "
                        "uses the same invoice number.",
                details={
                    "invoice_number": invoice_number,
                    "matching_invoice_ids": duplicate_matches
                }
            )

    # --------------------------------------------------
    # 2. Unusually high invoice amount
    # --------------------------------------------------

    current_amount = _to_decimal(
        invoice_data.get("total_amount")
    )

    historical_amounts = []

    for historical_invoice in vendor_history:

        if historical_invoice.get("id") == invoice_id:
            continue

        amount = _to_decimal(
            historical_invoice.get("total_amount")
        )

        if amount is not None and amount > 0:
            historical_amounts.append(amount)

    if current_amount is None or current_amount <= 0:

        warnings.append(
            "Amount anomaly detection unavailable because "
            "the current invoice total is missing or invalid."
        )

    elif len(historical_amounts) < 3:

        warnings.append(
            "Insufficient vendor invoice history for "
            "reliable amount comparison. At least 3 "
            "historical amounts are required."
        )

    else:

        historical_median = median(historical_amounts)

        threshold = (
            historical_median * AMOUNT_OUTLIER_MULTIPLIER
        )

        if current_amount > threshold:

            _add_finding(
                findings,
                code="UNUSUALLY_HIGH_AMOUNT",
                severity="medium",
                message="Invoice amount is more than "
                        "three times the vendor's historical median.",
                details={
                    "current_amount": str(current_amount),
                    "historical_median": str(historical_median),
                    "comparison_threshold": str(threshold)
                }
            )

    # --------------------------------------------------
    # 3. Existing required-field validation
    # --------------------------------------------------

    validation_results = invoice_data.get(
        "validation_results"
    )

    required_fields = _get_validation_section(
        validation_results,
        "required_fields"
    )

    required_status = required_fields.get(
        "validation_status"
    )

    if required_status == "failed":

        _add_finding(
            findings,
            code="REQUIRED_FIELD_VALIDATION_FAILED",
            severity="medium",
            message="Existing invoice validation detected "
                    "missing or invalid required information.",
            details={
                "errors": required_fields.get("errors", []),
                "checks": required_fields.get("checks", {})
            }
        )

    elif required_status is None:

        warnings.append(
            "Required-field validation results are unavailable."
        )

    # --------------------------------------------------
    # 4. Existing arithmetic validation
    # --------------------------------------------------

    arithmetic = _get_validation_section(
        validation_results,
        "arithmetic"
    )

    arithmetic_status = arithmetic.get(
        "arithmetic_status"
    )

    if arithmetic_status == "failed":

        arithmetic_errors = arithmetic.get("errors", [])
        arithmetic_checks = arithmetic.get("checks", {})

        details_available = bool(
            arithmetic_errors or arithmetic_checks
        )

        message = (
            "Existing arithmetic validation detected "
            "inconsistent invoice calculations."
            if details_available
            else
            "Arithmetic validation failed, but detailed "
            "errors and check results were not saved."
        )

        _add_finding(
            findings,
            code="ARITHMETIC_VALIDATION_FAILED",
            severity="high",
            message=message,
            details={
                "validation_status": arithmetic_status,
                "details_available": details_available,
                "errors": arithmetic_errors,
                "checks": arithmetic_checks
            }
        )

    elif arithmetic_status == "warning":

        warnings.append(
            "Arithmetic validation was incomplete. "
            "This is not automatically classified as an anomaly."
        )

    elif arithmetic_status is None:

        warnings.append(
            "Arithmetic validation results are unavailable."
        )

    # --------------------------------------------------
    # 5. Extraction confidence availability
    # --------------------------------------------------

    confidence = invoice_data.get(
        "extraction_confidence"
    )

    if confidence is None:
        confidence_status = "unavailable"

    elif isinstance(confidence, dict) and confidence:
        confidence_status = "available"

    else:
        confidence_status = "unavailable"

    # Confidence is not scored until its structure
    # and a reliable threshold are established.

    # --------------------------------------------------
    # 6. Calculate explainable anomaly score
    # --------------------------------------------------

    severity_points = {
        "high": 30,
        "medium": 15,
        "low": 5
    }

    raw_score = sum(
        severity_points.get(
            finding["severity"], 0
        )
        for finding in findings
    )

    anomaly_score = min(raw_score, 100)

    if anomaly_score >= 50:
        risk_level = "high"

    elif anomaly_score >= 25:
        risk_level = "medium"

    else:
        risk_level = "low"

    # --------------------------------------------------
    # 7. Final result
    # --------------------------------------------------

    return {
        "invoice_id": invoice_id,
        "invoice_number": invoice_data.get("invoice_number"),
        "vendor_id": vendor_id,
        "anomaly_score": anomaly_score,
        "risk_level": risk_level,
        "anomaly_count": len(findings),
        "findings": findings,
        "warnings": warnings,
        "extraction_confidence_status": confidence_status,
        "analysis_type": "rule_based",
        "fraud_confirmed": False
    }
