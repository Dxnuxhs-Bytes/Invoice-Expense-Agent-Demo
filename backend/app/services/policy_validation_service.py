from app.core.config import settings
import re
from decimal import Decimal, InvalidOperation


def validate_invoice_policy(invoice_data) -> dict:
    """
    Validate invoice data against configurable business policies.

    Default policies:
    - Maximum invoice amount: INR 100000
    - Allowed currencies: INR
    - Invoice amount must be greater than zero.
    """

    errors = []
    warnings = []
    checks = {}

    # Read policy settings from environment variables.
    max_amount = Decimal(
        str(settings.MAX_INVOICE_AMOUNT)
    )

    allowed_currencies = {
        currency.strip().upper()
        for currency in settings.ALLOWED_CURRENCIES.split(",")
        if currency.strip()
    }
    # 1. Invoice amount policy.
    total_amount = getattr(
        invoice_data,
        "total_amount",
        None
    )

    if total_amount is None:
        checks["invoice_amount"] = "warning"
        warnings.append(
            "Invoice amount is unavailable for policy validation."
        )

    else:
        try:
            amount = Decimal(str(total_amount))

            if not amount.is_finite():
                raise InvalidOperation

            if amount <= 0:
                checks["invoice_amount"] = "failed"
                errors.append(
                    "Invoice amount must be greater than zero."
                )

            elif amount > max_amount:
                checks["invoice_amount"] = "failed"
                errors.append(
                    f"Invoice amount {amount} exceeds the "
                    f"maximum permitted amount of {max_amount}."
                )

            else:
                checks["invoice_amount"] = "passed"

        except (InvalidOperation, ValueError, TypeError):
            checks["invoice_amount"] = "failed"
            errors.append(
                "Invoice amount is invalid for policy validation."
            )

    # 2. Currency format policy.
    currency = getattr(
        invoice_data,
        "currency",
        None
    )

    if not currency or not isinstance(currency, str):
        checks["currency_format"] = "failed"
        errors.append(
            "Invoice currency is missing or invalid."
        )

    elif not re.fullmatch(r"[A-Za-z]{3}", currency.strip()):
        checks["currency_format"] = "failed"
        errors.append(
            "Invoice currency must be a valid 3-letter code."
        )

    else:
        checks["currency_format"] = "passed"

        # 3. Allowed currency policy.
        normalized_currency = currency.strip().upper()

        if normalized_currency in allowed_currencies:
            checks["allowed_currency"] = "passed"
        else:
            checks["allowed_currency"] = "failed"
            errors.append(
                f"Currency {normalized_currency} is not "
                "included in the allowed currencies policy."
            )

    return {
        "policy_status": (
            "failed" if errors
            else "warning" if warnings
            else "passed"
        ),
        "checks": checks,
        "errors": errors,
        "warnings": warnings
    }
