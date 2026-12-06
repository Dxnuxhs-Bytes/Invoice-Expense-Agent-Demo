
from collections import Counter
from statistics import median


def analyze_vendor_risk(
    vendor_name: str,
    is_approved: bool,
    invoices: list[dict]
):
    """
    Analyze vendor invoice history and calculate
    an explainable vendor risk score.

    This is a deterministic rule-based analyzer.
    It does not make fraud accusations.
    """

    risk_score = 0
    risk_indicators = []

    total_invoices = len(invoices)

    # --------------------------------------------------
    # STEP 1: Check vendor approval status.
    # --------------------------------------------------

    if not is_approved:
        risk_score += 10

        risk_indicators.append({
            "type": "vendor_approval",
            "severity": "low",
            "points": 10,
            "description": "Vendor has not been approved."
        })

    # --------------------------------------------------
    # STEP 2: Detect duplicate invoice numbers.
    # --------------------------------------------------

    invoice_numbers = []

    for invoice in invoices:
        number = invoice.get("invoice_number")

        if number and number.strip():
            invoice_numbers.append(number.strip().lower())

    invoice_counts = Counter(invoice_numbers)

    duplicate_groups = {
        number: count
        for number, count in invoice_counts.items()
        if count > 1
    }

    if duplicate_groups:
        duplicate_count = sum(
            count - 1
            for count in duplicate_groups.values()
        )

        points = min(40, 25 + (duplicate_count - 1) * 5)

        risk_score += points

        risk_indicators.append({
            "type": "duplicate_invoices",
            "severity": "high",
            "points": points,
            "duplicate_groups": duplicate_groups,
            "description": (
                "Repeated invoice numbers were detected "
                "for this vendor."
            )
        })

    # --------------------------------------------------
    # STEP 3: Check failed validation results.
    # --------------------------------------------------

    failed_invoices = []

    for invoice in invoices:

        validation = invoice.get("validation_results") or {}

        required = validation.get("required_fields") or {}
        arithmetic = validation.get("arithmetic") or {}
        policy = validation.get("policy") or {}

        statuses = [
            required.get("validation_status"),
            arithmetic.get("arithmetic_status"),
            policy.get("policy_status")
        ]

        if "failed" in statuses:
            failed_invoices.append(
                invoice.get("id")
            )

    if failed_invoices:
        points = min(25, len(failed_invoices) * 10)

        risk_score += points

        risk_indicators.append({
            "type": "failed_validation",
            "severity": "medium",
            "points": points,
            "invoice_ids": failed_invoices,
            "description": (
                "One or more invoices failed validation checks."
            )
        })

    # --------------------------------------------------
    # STEP 4: Check rejected invoice history.
    # --------------------------------------------------

    rejected_invoices = [
        invoice.get("id")
        for invoice in invoices
        if invoice.get("status") == "rejected"
    ]

    if rejected_invoices:
        points = min(20, len(rejected_invoices) * 10)

        risk_score += points

        risk_indicators.append({
            "type": "rejected_invoices",
            "severity": "medium",
            "points": points,
            "invoice_ids": rejected_invoices,
            "description": (
                "Vendor has invoices previously rejected "
                "during review."
            )
        })

    # --------------------------------------------------
    # STEP 5: Detect unusually high invoice amounts.
    # --------------------------------------------------

    amounts = []

    for invoice in invoices:
        amount = invoice.get("total_amount")

        if amount is not None:
            try:
                amount = float(amount)

                if amount > 0:
                    amounts.append(amount)

            except (TypeError, ValueError):
                continue

    amount_outliers = []

    # Require at least three valid amounts before
    # comparing an invoice against vendor history.
    if len(amounts) >= 3:

        historical_median = median(amounts)

        if historical_median > 0:

            for invoice in invoices:

                amount = invoice.get("total_amount")

                if amount is None:
                    continue

                try:
                    amount = float(amount)
                except (TypeError, ValueError):
                    continue

                if amount > historical_median * 3:

                    amount_outliers.append({
                        "invoice_id": invoice.get("id"),
                        "amount": amount,
                        "historical_median": historical_median
                    })

    if amount_outliers:
        points = min(30, len(amount_outliers) * 15)

        risk_score += points

        risk_indicators.append({
            "type": "unusual_invoice_amount",
            "severity": "high",
            "points": points,
            "invoices": amount_outliers,
            "description": (
                "Invoice amounts significantly exceed "
                "the vendor's historical median."
            )
        })

    # --------------------------------------------------
    # STEP 6: Calculate final risk level.
    # --------------------------------------------------

    risk_score = min(risk_score, 100)

    if risk_score >= 50:
        risk_level = "high"

    elif risk_score >= 25:
        risk_level = "medium"

    else:
        risk_level = "low"

    # --------------------------------------------------
    # STEP 7: Return analysis results.
    # --------------------------------------------------

    return {
        "vendor_name": vendor_name,
        "risk_score": risk_score,
        "risk_level": risk_level,
        "total_invoices": total_invoices,
        "approved_vendor": is_approved,
        "duplicate_invoice_groups": duplicate_groups,
        "failed_validation_count": len(failed_invoices),
        "rejected_invoice_count": len(rejected_invoices),
        "analyzed_amount_count": len(amounts),
        "amount_outlier_count": len(amount_outliers),
        "risk_indicators": risk_indicators,
        "analysis_type": "rule_based",
        "fraud_confirmed": False
    }
