from app.services.workflow_service import evaluate_invoice_workflow


valid_results = {
    "required_fields": {
        "validation_status": "passed"
    },
    "arithmetic": {
        "arithmetic_status": "passed"
    },
    "policy": {
        "policy_status": "passed"
    }
}


# TEST 1: Valid invoice and approved vendor
result = evaluate_invoice_workflow(
    validation_results=valid_results,
    vendor_approved=True
)

print("TEST 1 - Approved vendor:")
print(result)


# TEST 2: Valid invoice but unapproved vendor
result = evaluate_invoice_workflow(
    validation_results=valid_results,
    vendor_approved=False
)

print("\nTEST 2 - Unapproved vendor:")
print(result)


# TEST 3: Arithmetic failure
arithmetic_failed = {
    **valid_results,
    "arithmetic": {
        "arithmetic_status": "failed"
    }
}

result = evaluate_invoice_workflow(
    validation_results=arithmetic_failed,
    vendor_approved=True
)

print("\nTEST 3 - Arithmetic failure:")
print(result)


# TEST 4: Policy failure
policy_failed = {
    **valid_results,
    "policy": {
        "policy_status": "failed"
    }
}

result = evaluate_invoice_workflow(
    validation_results=policy_failed,
    vendor_approved=True
)

print("\nTEST 4 - Policy failure:")
print(result)


# TEST 5: Duplicate invoice
result = evaluate_invoice_workflow(
    validation_results=valid_results,
    vendor_approved=True,
    is_duplicate=True
)

print("\nTEST 5 - Duplicate invoice:")
print(result)
