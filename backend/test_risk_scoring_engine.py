from app.ml.risk_scoring_engine import calculate_combined_risk


# Test 1: Both scores are zero.
test_cases = [
    (0, 0),
    (100, 100),
    (50, 0),
    (0, 50)
]

print("RISK SCORING BOUNDARY TESTS")
print("-" * 50)

for vendor_score, invoice_score in test_cases:

    result = calculate_combined_risk(
        vendor_risk={"risk_score": vendor_score},
        invoice_anomaly={"anomaly_score": invoice_score}
    )

    print(
        f"Vendor={vendor_score}, "
        f"Invoice={invoice_score}, "
        f"Combined={result['combined_risk_score']}, "
        f"Level={result['risk_level']}"
    )


# Test 2: Invalid score.
print("\nINVALID SCORE TEST")
print("-" * 50)

try:

    calculate_combined_risk(
        vendor_risk={"risk_score": 101},
        invoice_anomaly={"anomaly_score": 50}
    )

except ValueError as error:

    print("Invalid score correctly rejected:", error)
