import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation


def _is_valid_date(value) -> bool:
    """Check whether the extracted invoice date is valid."""
    if value is None:
        return False

    if isinstance(value, (date, datetime)):
        return True

    if isinstance(value, str):
        try:
            date.fromisoformat(value.strip())
            return True
        except ValueError:
            return False

    return False


def _is_valid_amount(value) -> bool:
    """Check whether an extracted amount is numeric and non-negative."""
    if value is None:
        return False

    try:
        amount = Decimal(str(value))
        return amount.is_finite() and amount >= 0
    except (InvalidOperation, ValueError, TypeError):
        return False


def validate_invoice_data(invoice_data) -> dict:
    """
    Validate essential invoice fields before database persistence.

    Missing subtotal is a warning because some invoices may not
    explicitly display it. Tax is optional.
    """

    errors = []
    warnings = []

    checks = {}

    # 1. Vendor name
    vendor_name = getattr(invoice_data, "vendor_name", None)

    if vendor_name and vendor_name.strip():
        checks["vendor_name"] = "passed"
    else:
        checks["vendor_name"] = "failed"
        errors.append("Vendor name is missing.")

    # 2. Invoice number
    invoice_number = getattr(invoice_data, "invoice_number", None)

    if invoice_number and invoice_number.strip():
        checks["invoice_number"] = "passed"
    else:
        checks["invoice_number"] = "failed"
        errors.append("Invoice number is missing.")

    # 3. Invoice date
    invoice_date = getattr(invoice_data, "invoice_date", None)

    if _is_valid_date(invoice_date):
        checks["invoice_date"] = "passed"
    else:
        checks["invoice_date"] = "failed"
        errors.append("Invoice date is missing or invalid.")

    # 4. Currency
    currency = getattr(invoice_data, "currency", None)

    if currency and re.fullmatch(r"[A-Za-z]{3}", currency.strip()):
        checks["currency"] = "passed"
    else:
        checks["currency"] = "failed"
        errors.append("Currency is missing or invalid. Expected a 3-letter currency code.")

    # 5. Subtotal - warning only when missing
    subtotal = getattr(invoice_data, "subtotal", None)

    if subtotal is None:
        checks["subtotal"] = "warning"
        warnings.append("Subtotal was not extracted.")
    elif _is_valid_amount(subtotal):
        checks["subtotal"] = "passed"
    else:
        checks["subtotal"] = "failed"
        errors.append("Subtotal must be a valid non-negative amount.")

    # 6. Tax amount - optional
    tax_amount = getattr(invoice_data, "tax_amount", None)

    if tax_amount is None:
        checks["tax_amount"] = "warning"
        warnings.append("Tax amount was not extracted; it may be absent on the invoice.")
    elif _is_valid_amount(tax_amount):
        checks["tax_amount"] = "passed"
    else:
        checks["tax_amount"] = "failed"
        errors.append("Tax amount must be a valid non-negative amount.")

    # 7. Total amount
    total_amount = getattr(invoice_data, "total_amount", None)

    if _is_valid_amount(total_amount):
        checks["total_amount"] = "passed"
    else:
        checks["total_amount"] = "failed"
        errors.append("Total amount is missing or invalid.")

    return {
        "validation_status": "failed" if errors else "passed",
        "checks": checks,
        "errors": errors,
        "warnings": warnings,
    }
