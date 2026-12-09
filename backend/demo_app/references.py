from sqlalchemy.orm import Session

from app.models import Invoice


DEMO_INVOICE_REFERENCE_PREFIX = "DEMO-INV-"


def get_demo_invoice_reference_map(
    db: Session,
) -> dict[int, str]:
    """
    Map internal invoice IDs to public synthetic references.

    References are assigned using deterministic ordering.
    The dedicated demo dataset must remain fixed after seeding.
    """

    invoices = (
        db.query(Invoice.id)
        .order_by(
            Invoice.created_at.asc(),
            Invoice.id.asc(),
        )
        .all()
    )

    return {
        invoice.id: (
            f"{DEMO_INVOICE_REFERENCE_PREFIX}{index:03d}"
        )
        for index, invoice in enumerate(invoices, start=1)
    }


def get_demo_invoice_id_map(
    db: Session,
) -> dict[str, int]:
    """
    Build the reverse lookup for server-side API routing.

    Internal database IDs must never be returned to the client.
    """

    reference_map = get_demo_invoice_reference_map(db)

    return {
        reference: invoice_id
        for invoice_id, reference in reference_map.items()
    }
