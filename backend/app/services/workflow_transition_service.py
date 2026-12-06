
import json

from sqlalchemy.orm import Session

from app.models import Invoice, AuditLog
from app.services.workflow_service import evaluate_invoice_workflow


def process_vendor_approval(
    db: Session,
    vendor_id: int,
    reviewed_by: str
):
    """
    Re-evaluate pending invoices after vendor approval.

    Records detailed workflow decisions in the audit trail.
    Eligible invoices move to ready_for_approval.
    This service never approves invoices automatically.
    """

    pending_invoices = (
        db.query(Invoice)
        .filter(
            Invoice.vendor_id == vendor_id,
            Invoice.status == "pending_vendor_approval"
        )
        .all()
    )

    transitioned = []
    review_required = []

    for invoice in pending_invoices:

        validation_results = invoice.validation_results or {}

        required = validation_results.get("required_fields", {})
        arithmetic = validation_results.get("arithmetic", {})
        policy = validation_results.get("policy", {})

        is_duplicate = False

        if invoice.invoice_number:
            duplicate = (
                db.query(Invoice.id)
                .filter(
                    Invoice.vendor_id == vendor_id,
                    Invoice.invoice_number == invoice.invoice_number,
                    Invoice.id != invoice.id
                )
                .first()
            )

            is_duplicate = duplicate is not None

        workflow_result = evaluate_invoice_workflow(
            validation_results=invoice.validation_results,
            vendor_approved=True,
            is_duplicate=is_duplicate
        )

        decision_snapshot = {
            "invoice_id": invoice.id,
            "invoice_number": invoice.invoice_number,
            "decision_source": "automated_workflow_engine",
            "validation_checks": {
                "required_fields": required.get(
                    "validation_status", "missing"
                ),
                "arithmetic": arithmetic.get(
                    "arithmetic_status", "missing"
                ),
                "policy": policy.get(
                    "policy_status", "missing"
                )
            },
            "vendor_approved": True,
            "duplicate_detected": is_duplicate,
            "workflow_status": workflow_result["workflow_status"],
            "next_action": workflow_result["next_action"],
            "decision_reason": workflow_result["reason"]
        }

        audit_details = json.dumps(
            decision_snapshot,
            indent=2
        )

        if workflow_result["workflow_status"] == "ready_for_approval":

            invoice.status = "ready_for_approval"

            db.add(
                AuditLog(
                    invoice_id=invoice.id,
                    action="INVOICE_READY_FOR_APPROVAL",
                    details=audit_details,
                    performed_by=reviewed_by
                )
            )

            transitioned.append(invoice.id)

        else:

            db.add(
                AuditLog(
                    invoice_id=invoice.id,
                    action="INVOICE_WORKFLOW_REVIEW_REQUIRED",
                    details=audit_details,
                    performed_by="system"
                )
            )

            review_required.append({
                "invoice_id": invoice.id,
                "next_action": workflow_result["next_action"],
                "reason": workflow_result["reason"]
            })

    return {
        "processed_count": len(pending_invoices),
        "transitioned_count": len(transitioned),
        "transitioned_invoice_ids": transitioned,
        "review_required": review_required
    }
