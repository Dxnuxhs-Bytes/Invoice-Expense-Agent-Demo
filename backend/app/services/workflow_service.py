def evaluate_invoice_workflow(
    validation_results: dict | None,
    vendor_approved: bool,
    is_duplicate: bool = False
):
    """
    Evaluate an invoice and determine its next workflow action.

    This service only makes a decision.
    It does not approve or modify invoices.
    """

    # STEP 1: Check whether validation results exist.
    if not validation_results:
        return {
            "workflow_status": "blocked",
            "next_action": "manual_review",
            "reason": "Validation results are missing."
        }

    # STEP 2: Check required-field validation.
    required = validation_results.get("required_fields", {})

    if required.get("validation_status") != "passed":
        return {
            "workflow_status": "blocked",
            "next_action": "manual_review",
            "reason": "Required-field validation failed or is incomplete."
        }

    # STEP 3: Check arithmetic validation.
    arithmetic = validation_results.get("arithmetic", {})

    if arithmetic.get("arithmetic_status") != "passed":
        return {
            "workflow_status": "blocked",
            "next_action": "manual_review",
            "reason": "Invoice arithmetic validation failed or is incomplete."
        }

    # STEP 4: Check policy validation.
    policy = validation_results.get("policy", {})

    if policy.get("policy_status") != "passed":
        return {
            "workflow_status": "blocked",
            "next_action": "manual_review",
            "reason": "Invoice policy validation failed or is incomplete."
        }

    # STEP 5: Check duplicate detection.
    if is_duplicate:
        return {
            "workflow_status": "blocked",
            "next_action": "duplicate_review",
            "reason": "A duplicate invoice was detected."
        }

    # STEP 6: Check vendor approval.
    if not vendor_approved:
        return {
            "workflow_status": "pending_vendor_approval",
            "next_action": "vendor_review",
            "reason": "The vendor has not been approved."
        }

    # STEP 7: All checks passed.
    return {
        "workflow_status": "ready_for_approval",
        "next_action": "invoice_approval",
        "reason": "All validations passed and the vendor is approved."
    }
