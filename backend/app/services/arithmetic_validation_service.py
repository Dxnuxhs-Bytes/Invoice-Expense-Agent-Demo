from decimal import Decimal, InvalidOperation


# Allow a one-paisa rounding difference.
TOLERANCE = Decimal("0.01")


def _to_decimal(value):
    """Convert a numeric value to Decimal safely."""

    if value is None:
        return None

    try:
        result = Decimal(str(value))

        if not result.is_finite():
            return None

        return result

    except (InvalidOperation, ValueError, TypeError):
        return None


def _matches(actual, expected):
    """Compare two monetary values with a rounding tolerance."""

    return abs(actual - expected) <= TOLERANCE


def validate_invoice_arithmetic(invoice_data) -> dict:
    """
    Validate line-item calculations, subtotal and grand total.

    Does not invent missing amounts or assume missing tax is zero.
    """

    errors = []
    warnings = []
    checks = {}

    line_items = getattr(invoice_data, "line_items", None) or []

    # --------------------------------------------------
    # 1. Validate individual line-item calculations
    # --------------------------------------------------

    calculated_line_items = []
    all_line_amounts_available = bool(line_items)

    for index, item in enumerate(line_items, start=1):

        quantity_raw = getattr(item, "quantity", None)
        unit_price_raw = getattr(item, "unit_price", None)
        amount_raw = getattr(item, "amount", None)

        quantity = _to_decimal(quantity_raw)
        unit_price = _to_decimal(unit_price_raw)
        amount = _to_decimal(amount_raw)

        # Detect invalid numeric values.
        for field_name, raw_value, parsed_value in [
            ("quantity", quantity_raw, quantity),
            ("unit_price", unit_price_raw, unit_price),
            ("amount", amount_raw, amount),
        ]:

            if raw_value is not None and parsed_value is None:

                errors.append(
                    f"Line item {index}: {field_name} "
                    "is not a valid finite number."
                )

        # Quantity and unit price are required for multiplication.
        if quantity is None or unit_price is None:

            warnings.append(
                f"Line item {index}: Cannot verify "
                "quantity multiplied by unit price "
                "because a value is missing."
            )

            checks[f"line_item_{index}_calculation"] = "warning"

        else:

            expected_amount = quantity * unit_price

            if amount is None:

                warnings.append(
                    f"Line item {index}: Amount is missing; "
                    "calculation could not be compared."
                )

                checks[f"line_item_{index}_calculation"] = "warning"

            elif _matches(amount, expected_amount):

                checks[f"line_item_{index}_calculation"] = "passed"

            else:

                checks[f"line_item_{index}_calculation"] = "failed"

                errors.append(
                    f"Line item {index}: Expected amount "
                    f"{expected_amount}, but extracted amount "
                    f"is {amount}."
                )

        if amount is None:
            all_line_amounts_available = False
        else:
            calculated_line_items.append(amount)

    # --------------------------------------------------
    # 2. Compare sum of line items with subtotal
    # --------------------------------------------------

    subtotal = _to_decimal(
        getattr(invoice_data, "subtotal", None)
    )

    if not line_items:

        checks["line_items_subtotal"] = "warning"

        warnings.append(
            "No line items were available for subtotal verification."
        )

    elif not all_line_amounts_available:

        checks["line_items_subtotal"] = "warning"

        warnings.append(
            "Some line-item amounts are missing. "
            "Subtotal comparison was skipped."
        )

    elif subtotal is None:

        checks["line_items_subtotal"] = "warning"

        warnings.append(
            "Subtotal is unavailable. "
            "Line-item total could not be compared."
        )

    else:

        line_items_total = sum(
            calculated_line_items,
            Decimal("0")
        )

        if _matches(line_items_total, subtotal):

            checks["line_items_subtotal"] = "passed"

        else:

            checks["line_items_subtotal"] = "failed"

            errors.append(
                f"Line-item total is {line_items_total}, "
                f"but invoice subtotal is {subtotal}."
            )

    # --------------------------------------------------
    # 3. Verify subtotal + tax = grand total
    # --------------------------------------------------

    tax_amount = _to_decimal(
        getattr(invoice_data, "tax_amount", None)
    )

    total_amount = _to_decimal(
        getattr(invoice_data, "total_amount", None)
    )

    if subtotal is None or tax_amount is None or total_amount is None:

        checks["grand_total_calculation"] = "warning"

        warnings.append(
            "Grand total calculation could not be verified "
            "because subtotal, tax or total is missing."
        )

    else:

        expected_total = subtotal + tax_amount

        if _matches(total_amount, expected_total):

            checks["grand_total_calculation"] = "passed"

        else:

            checks["grand_total_calculation"] = "failed"

            errors.append(
                f"Expected grand total {expected_total}, "
                f"but extracted total is {total_amount}."
            )

    # --------------------------------------------------
    # 4. Final validation result
    # --------------------------------------------------

    return {
        "arithmetic_status": (
            "failed" if errors else
            "passed" if not warnings else
            "warning"
        ),
        "checks": checks,
        "errors": errors,
        "warnings": warnings
    }
