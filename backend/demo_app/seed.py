"""Seed a dedicated public demo database with synthetic invoice data.

Default behavior is a dry run. Database changes require:
    python -m demo_app.seed --execute
and:
    DEMO_SEED_CONFIRM=SEED_DEMO_DATABASE
"""

import argparse
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
import secrets

# Load and validate the dedicated demo configuration before app imports.
from demo_app import config as demo_config  # noqa: F401

from sqlalchemy import inspect, func, select

from app.core.security import hash_password
from app.database.connection import Base, SessionLocal, engine
from app.models import (
    User,
    Vendor,
    Invoice,
    InvoiceLineItemRecord,
    InvoiceEscalation,
    EscalationComment,
)


CONFIRMATION_VALUE = "SEED_DEMO_DATABASE"


def validation_passed():
    return {
        "required_fields": {
            "validation_status": "passed",
            "errors": [],
            "checks": {},
        },
        "arithmetic": {
            "arithmetic_status": "passed",
            "errors": [],
            "checks": {},
        },
        "policy": {
            "policy_status": "passed",
            "errors": [],
            "checks": {},
        },
    }


def required_field_failure():
    result = validation_passed()
    result["required_fields"] = {
        "validation_status": "failed",
        "errors": ["Synthetic demo invoice is missing a required reference field."],
        "checks": {},
    }
    return result


def arithmetic_failure():
    result = validation_passed()
    result["arithmetic"] = {
        "arithmetic_status": "failed",
        "errors": [
            "Line item 2: Expected amount 6000.00000, "
            "but extracted amount is 5999.00.",
            "Line-item total is 11999.00, "
            "but invoice subtotal is 12000.00.",
        ],
        "checks": {
            "line_item_1_calculation": "passed",
            "line_item_2_calculation": "failed",
            "line_items_subtotal": "failed",
            "grand_total_calculation": "passed",
        },
        "warnings": [],
    }
    return result


# Each vendor has four invoices. The fourth invoice for vendor 3 is
# deliberately much larger than its three preceding invoices.
INVOICE_SPECS = [
    # Vendor 1: ordinary processing history
    (0, "NS-1001", "approved", "11800.00", None),
    (0, "NS-1002", "approved", "14160.00", None),
    (0, "NS-1003", "ready_for_approval", "12980.00", None),
    (0, "NS-1004", "extracted", "12390.00", None),

    # Vendor 2: duplicate invoice reference
    (1, "BP-2001", "approved", "11800.00", None),
    (1, "BP-2001", "manual_review", "12980.00", None),
    (1, "BP-2003", "approved", "14160.00", None),
    (1, "BP-2004", "ready_for_approval", "13570.00", None),

    # Vendor 3: unusually high fourth invoice
    (2, "CI-3001", "approved", "9440.00", None),
    (2, "CI-3002", "approved", "10620.00", None),
    (2, "CI-3003", "approved", "11800.00", None),
    (2, "CI-3004", "manual_review", "59000.00", None),

    # Vendor 4: required-field and arithmetic validation failures
    (3, "MF-4001", "approved", "11800.00", None),
    (3, "MF-4002", "manual_review", "12980.00", "required"),
    (3, "MF-4003", "ready_for_approval", "14160.00", "arithmetic"),
    (3, "MF-4004", "approved", "15340.00", None),

    # Vendor 5: unapproved vendor and rejected invoice history
    (4, "AW-5001", "extracted", "11800.00", None),
    (4, "AW-5002", "approved", "12980.00", None),
    (4, "AW-5003", "rejected", "14160.00", None),
    (4, "AW-5004", "ready_for_approval", "15340.00", None),
]


VENDOR_NAMES = [
    "Northstar Office Supplies",
    "BluePeak Industrial Components",
    "Cedarline IT Services",
    "Meridian Facility Solutions",
    "Amberleaf Packaging Works",
]


def check_database_is_empty():
    """Refuse to seed if any table exists in the target default schema."""

    with engine.connect() as connection:
        inspector = inspect(connection)
        existing_tables = sorted(inspector.get_table_names())

    if existing_tables:
        details = ", ".join(existing_tables)
        raise RuntimeError(
            "Refusing to seed a database whose default schema "
            "already contains tables: " + details
        )


def create_schema_only():
    """Create and verify application tables without inserting any records."""

    check_database_is_empty()

    expected_tables = set(Base.metadata.tables.keys())

    if len(expected_tables) != 7:
        raise RuntimeError(
            f"Expected exactly 7 application tables, found {len(expected_tables)}."
        )

    Base.metadata.create_all(bind=engine)

    with engine.connect() as connection:
        actual_tables = set(inspect(connection).get_table_names())

    if actual_tables != expected_tables:
        raise RuntimeError(
            "Schema verification failed. "
            f"Expected: {sorted(expected_tables)}; "
            f"found: {sorted(actual_tables)}."
        )

    print("Schema-only operation completed successfully.")
    print("Tables created and verified:")
    for table_name in sorted(actual_tables):
        print(f"  - {table_name}")
    print("Data inserted: 0")

def build_invoice_amounts(total):
    total = Decimal(total)
    subtotal = (total / Decimal("1.18")).quantize(Decimal("0.01"))
    tax_amount = total - subtotal

    first_item = (subtotal / Decimal("2")).quantize(Decimal("0.01"))
    second_item = subtotal - first_item

    return subtotal, tax_amount, [
        ("Synthetic consulting or supply service", first_item),
        ("Synthetic support or delivery service", second_item),
    ]


def check_database_ready_for_seed():
    """Accept only a pristine database or the exact empty application schema."""

    expected_tables = set(Base.metadata.tables.keys())

    if len(expected_tables) != 7:
        raise RuntimeError(
            f"Expected exactly 7 application tables, found {len(expected_tables)}."
        )

    with engine.connect() as connection:
        inspector = inspect(connection)
        existing_tables = set(inspector.get_table_names())

        if not existing_tables:
            return

        if existing_tables != expected_tables:
            raise RuntimeError(
                "Refusing to seed an unexpected database schema. "
                f"Expected: {sorted(expected_tables)}; "
                f"found: {sorted(existing_tables)}."
            )

        for table_name in sorted(expected_tables):
            table = Base.metadata.tables[table_name]
            row_count = connection.execute(
                select(func.count()).select_from(table)
            ).scalar_one()

            if row_count != 0:
                raise RuntimeError(
                    f"Refusing to seed: table '{table_name}' "
                    f"already contains {row_count} record(s)."
                )


def seed_database():
    check_database_ready_for_seed()

    # Create missing application tables in the dedicated demo database.
    Base.metadata.create_all(bind=engine)

    db = None

    try:
        db = SessionLocal()

        viewer = User(
            email=demo_config.DEMO_USER_EMAIL,
            password_hash=hash_password(secrets.token_urlsafe(48)),
            role="viewer",
            is_active=True,
            token_version=0,
        )
        db.add(viewer)
        db.flush()

        vendors = []

        for index, name in enumerate(VENDOR_NAMES):
            vendor = Vendor(
                vendor_name=name,
                email=None,
                phone=None,
                is_approved=(index != 4),
                created_at=datetime(2026, 1, 1, tzinfo=timezone.utc)
                + timedelta(days=index),
            )
            db.add(vendor)
            vendors.append(vendor)

        db.flush()

        created_invoices = []
        base_time = datetime(2026, 2, 1, 9, 0, 0)

        for index, spec in enumerate(INVOICE_SPECS):
            vendor_index, number, status, total_text, failure = spec
            total = Decimal(total_text)

            subtotal, tax_amount, items = build_invoice_amounts(total)

            if failure == "required":
                validation = required_field_failure()
            elif failure == "arithmetic":
                validation = arithmetic_failure()
            else:
                validation = validation_passed()

            invoice = Invoice(
                vendor_id=vendors[vendor_index].id,
                invoice_number=number,
                invoice_date=date(2026, 1, 1) + timedelta(days=index),
                currency="INR",
                subtotal=subtotal,
                tax_amount=tax_amount,
                total_amount=total,
                storage_key=None,
                original_filename=None,
                content_type=None,
                file_path=None,
                status=status,
                extracted_text=None,
                extraction_confidence=None,
                validation_results=validation,
                created_at=base_time + timedelta(days=index),
            )

            db.add(invoice)
            db.flush()
            created_invoices.append(invoice)

            for item_index, (description, amount) in enumerate(items):
                line_amount = amount

                # Deliberate synthetic discrepancy for arithmetic validation.
                if failure == "arithmetic" and item_index == 1:
                    line_amount = amount - Decimal("1.00")

                db.add(
                    InvoiceLineItemRecord(
                        invoice_id=invoice.id,
                        description=description,
                        quantity=Decimal("1.000"),
                        unit_price=amount,
                        amount=line_amount,
                    )
                )

        db.flush()

        # Five synthetic escalations, each attached to an existing invoice.
        escalation_specs = [
            (1, "high", "open"),
            (5, "medium", "in_progress"),
            (11, "critical", "open"),
            (14, "high", "resolved"),
            (18, "medium", "in_progress"),
        ]

        escalations = []

        for index, (invoice_index, priority, status) in enumerate(
            escalation_specs
        ):
            resolved = status == "resolved"

            escalation = InvoiceEscalation(
                invoice_id=created_invoices[invoice_index].id,
                created_by_user_id=viewer.id,
                assigned_to_user_id=viewer.id,
                reason="Synthetic demonstration case requiring finance review.",
                priority=priority,
                status=status,
                resolution_notes=(
                    "Synthetic demonstration resolution."
                    if resolved else None
                ),
                created_at=datetime(2026, 3, 1, tzinfo=timezone.utc)
                + timedelta(days=index),
                resolved_at=(
                    datetime(2026, 3, 6, tzinfo=timezone.utc)
                    if resolved else None
                ),
            )
            db.add(escalation)
            escalations.append(escalation)

        db.flush()

        comment_texts = [
            "Synthetic comment: invoice details reviewed.",
            "Synthetic comment: supporting information requested.",
            "Synthetic comment: finance review is in progress.",
            "Synthetic comment: validation concern acknowledged.",
            "Synthetic comment: duplicate reference requires checking.",
            "Synthetic comment: reviewer assessment recorded.",
            "Synthetic comment: resolution details confirmed.",
            "Synthetic comment: follow-up review remains pending.",
            "Synthetic comment: demonstration discussion updated.",
            "Synthetic comment: review outcome recorded.",
        ]

        for index, comment_text in enumerate(comment_texts):
            escalation = escalations[index % len(escalations)]

            db.add(
                EscalationComment(
                    escalation_id=escalation.id,
                    author_user_id=viewer.id,
                    comment=comment_text,
                    created_at=escalation.created_at
                    + timedelta(hours=index + 1),
                )
            )

        # audit_logs intentionally remains empty.
        db.commit()

        print("Synthetic public demo dataset created successfully.")
        print(f"Viewer: {demo_config.DEMO_USER_EMAIL}")
        print(f"Vendors: {len(vendors)}")
        print(f"Invoices: {len(created_invoices)}")
        print(f"Line items: {len(INVOICE_SPECS) * 2}")
        print(f"Escalations: {len(escalations)}")
        print(f"Comments: {len(comment_texts)}")
        print("Audit logs: 0")

    except Exception:
        if db is not None:
            db.rollback()
        raise
    finally:
        if db is not None:
            db.close()


def main():
    parser = argparse.ArgumentParser(
        description="Seed the dedicated synthetic public demo database."
    )
    operation = parser.add_mutually_exclusive_group()
    operation.add_argument(
        "--execute",
        action="store_true",
        help="Create tables and insert synthetic demo records.",
    )
    operation.add_argument(
        "--schema-only",
        action="store_true",
        help="Create and verify tables without inserting records.",
    )
    args = parser.parse_args()

    if args.schema_only:
        if __import__("os").environ.get("DEMO_SCHEMA_CONFIRM") != "CREATE_DEMO_SCHEMA":
            raise RuntimeError(
                "Schema creation blocked. Set DEMO_SCHEMA_CONFIRM="
                "CREATE_DEMO_SCHEMA only after reviewing and approving the target database."
            )
        create_schema_only()
        return

    if not args.execute:
        print("DRY RUN: no database connection or changes were made.")
        print("To execute later, use --execute and the confirmation variable.")
        return

    if __import__("os").environ.get("DEMO_SEED_CONFIRM") != CONFIRMATION_VALUE:
        raise RuntimeError(
            "Execution blocked. Set DEMO_SEED_CONFIRM="
            + CONFIRMATION_VALUE
            + " only after reviewing and approving the target database."
        )

    seed_database()


if __name__ == "__main__":
    main()
