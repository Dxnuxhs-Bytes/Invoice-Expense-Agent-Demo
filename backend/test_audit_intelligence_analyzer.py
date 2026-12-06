from app.ml.audit_intelligence_analyzer import analyze_audit_intelligence


# TEST 1: Repeated invoice rejections for the same vendor.
test_logs_1 = [
    {
        "id": 1,
        "invoice_id": 10,
        "vendor_id": 1,
        "action": "INVOICE_REJECTED",
        "details": "Invalid invoice",
        "performed_by": "reviewer",
        "created_at": "2026-11-28T10:00:00",
    },
    {
        "id": 2,
        "invoice_id": 11,
        "vendor_id": 1,
        "action": "INVOICE_REJECTED",
        "details": "Validation failed",
        "performed_by": "reviewer",
        "created_at": "2026-11-28T11:00:00",
    },
]

result = analyze_audit_intelligence(test_logs_1)
assert result["finding_count"] == 1
assert result["findings"][0]["code"] == "REPEATED_VENDOR_REJECTIONS"
print("TEST 1 PASSED:", result["findings"])


# TEST 2: Three distinct invoices sent for manual review.
test_logs_2 = [
    {
        "id": invoice_id,
        "invoice_id": invoice_id,
        "vendor_id": 2,
        "action": "INVOICE_WORKFLOW_REVIEW_REQUIRED",
        "details": '{"next_action": "manual_review"}',
        "performed_by": "system",
        "created_at": f"2026-11-28T{invoice_id}:00:00",
    }
    for invoice_id in [20, 21, 22]
]

result = analyze_audit_intelligence(test_logs_2)
assert result["finding_count"] == 1
assert result["findings"][0]["code"] == "REPEATED_MANUAL_REVIEWS"
print("TEST 2 PASSED:", result["findings"])


# TEST 3: Duplicate reviews across two distinct invoices.
test_logs_3 = [
    {
        "id": 1,
        "invoice_id": 30,
        "vendor_id": 3,
        "action": "INVOICE_WORKFLOW_REVIEW_REQUIRED",
        "details": '{"next_action": "duplicate_review"}',
        "performed_by": "system",
        "created_at": "2026-11-28T10:00:00",
    },
    {
        "id": 2,
        "invoice_id": 31,
        "vendor_id": 3,
        "action": "INVOICE_WORKFLOW_REVIEW_REQUIRED",
        "details": '{"next_action": "duplicate_review"}',
        "performed_by": "system",
        "created_at": "2026-11-28T11:00:00",
    },
]

result = analyze_audit_intelligence(test_logs_3)
assert result["finding_count"] == 1
assert result["findings"][0]["code"] == "REPEATED_DUPLICATE_REVIEWS"
print("TEST 3 PASSED:", result["findings"])


# TEST 4: An invoice rejected and subsequently approved.
test_logs_4 = [
    {
        "id": 1,
        "invoice_id": 40,
        "vendor_id": 4,
        "action": "INVOICE_REJECTED",
        "details": "Rejected for correction",
        "performed_by": "reviewer",
        "created_at": "2026-11-28T10:00:00",
    },
    {
        "id": 2,
        "invoice_id": 40,
        "vendor_id": 4,
        "action": "INVOICE_APPROVED",
        "details": "Approved after review",
        "performed_by": "reviewer",
        "created_at": "2026-11-28T11:00:00",
    },
]

result = analyze_audit_intelligence(test_logs_4)
assert result["finding_count"] == 1
assert result["findings"][0]["code"] == "APPROVAL_AFTER_REJECTION"
assert result["findings"][0]["severity"] == "high"
print("TEST 4 PASSED:", result["findings"])


# TEST 5: An approval event with missing details.
test_logs_5 = [
    {
        "id": 1,
        "invoice_id": 50,
        "vendor_id": 5,
        "action": "INVOICE_APPROVED",
        "details": None,
        "performed_by": "reviewer",
        "created_at": "2026-11-28T12:00:00",
    }
]

result = analyze_audit_intelligence(test_logs_5)
assert result["finding_count"] == 1
assert result["findings"][0]["code"] == "MISSING_DECISION_DETAILS"
print("TEST 5 PASSED:", result["findings"])


# TEST 6: Empty audit history.
result = analyze_audit_intelligence([])
assert result["total_events"] == 0
assert result["audit_intelligence_score"] == 0
assert result["risk_level"] == "low"
print("TEST 6 PASSED: Empty audit history handled correctly.")


print("\nALL AUDIT INTELLIGENCE TESTS PASSED.")

