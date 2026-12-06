from sqlalchemy.orm import Session

from app.models import AuditLog, Invoice
from app.ml.audit_intelligence_analyzer import analyze_audit_intelligence


def analyze_audit_history(db: Session):
    """
    Retrieve audit history and run audit intelligence analysis.

    Vendor IDs are resolved from either:
    - AuditLog.vendor_id
    - The related invoice's vendor_id
    """

    records = (
        db.query(AuditLog, Invoice.vendor_id)
        .outerjoin(
            Invoice,
            AuditLog.invoice_id == Invoice.id
        )
        .order_by(
            AuditLog.created_at.asc(),
            AuditLog.id.asc()
        )
        .all()
    )

    audit_logs = []

    for audit, invoice_vendor_id in records:
        resolved_vendor_id = (
            audit.vendor_id
            if audit.vendor_id is not None
            else invoice_vendor_id
        )

        audit_logs.append({
            "id": audit.id,
            "invoice_id": audit.invoice_id,
            "vendor_id": resolved_vendor_id,
            "action": audit.action,
            "details": audit.details,
            "performed_by": audit.performed_by,
            "created_at": (
                audit.created_at.isoformat()
                if audit.created_at is not None
                else None
            ),
        })

    return analyze_audit_intelligence(audit_logs)
