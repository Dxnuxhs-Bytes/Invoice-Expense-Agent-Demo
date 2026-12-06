
import json
import logging

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.core.dependencies import require_roles
from app.models.user import User
from app.models import Invoice, AuditLog

from app.workflows.invoice_analysis_graph import (
    build_invoice_analysis_graph,
)


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1/workflows",
    tags=["LangGraph Invoice Workflow"],
)


def record_workflow_audit(
    db: Session,
    invoice_id: int,
    vendor_id: int | None,
    action: str,
    status: str,
    errors: list[str] | None = None,
    error_type: str | None = None,
    execution_metadata: dict | None = None,
):
    """
    Save a LangGraph audit event in its own transaction.
    """

    try:
        audit_event = AuditLog(
            invoice_id=invoice_id,
            vendor_id=vendor_id,
            action=action,
            performed_by="system",
            details=json.dumps({
                "workflow": "invoice_analysis",
                "status": status,
                "analysis_type": "advisory_only",
                "automatic_decision": False,
                "errors": errors or [],
                "error_type": error_type,
                "execution_metadata": execution_metadata or {},
            }),
        )

        db.add(audit_event)
        db.commit()

    except Exception:
        db.rollback()
        logger.exception(
            "Failed to record LangGraph audit event for invoice %s",
            invoice_id,
        )


@router.post("/invoices/{invoice_id}/analyze")
def analyze_invoice_workflow(
    invoice_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "finance_reviewer")),
):

    invoice = (
        db.query(Invoice)
        .filter(Invoice.id == invoice_id)
        .first()
    )

    if invoice is None:
        raise HTTPException(
            status_code=404,
            detail="Invoice not found.",
        )

    vendor_id = invoice.vendor_id

    try:
        graph = build_invoice_analysis_graph(db)

        result = graph.invoke({
            "invoice_id": invoice_id,
            "analysis_status": "started",
            "errors": [],
        })

        report = result.get("final_report", {})

        successful = (
            result.get("analysis_status") == "completed"
        )

        if successful:
            record_workflow_audit(
                db=db,
                invoice_id=invoice_id,
                vendor_id=vendor_id,
                action="LANGGRAPH_ANALYSIS_COMPLETED",
                status="completed",
                execution_metadata=report.get("execution_metadata"),
            )

            return {
                "message": (
                    "LangGraph invoice analysis completed successfully."
                ),
                "invoice_id": invoice_id,
                "analysis": report,
            }

        errors = result.get("errors", [])

        record_workflow_audit(
            db=db,
            invoice_id=invoice_id,
            vendor_id=vendor_id,
            action="LANGGRAPH_ANALYSIS_FAILED",
            status="failed",
            errors=errors,
            execution_metadata=report.get("execution_metadata"),
        )

        raise HTTPException(
            status_code=422,
            detail={
                "message": "LangGraph analysis failed.",
                "errors": errors,
            },
        )

    except HTTPException:
        raise

    except Exception as error:
        db.rollback()

        error_type = type(error).__name__

        logger.exception(
            "LangGraph workflow failed for invoice %s",
            invoice_id,
        )

        record_workflow_audit(
            db=db,
            invoice_id=invoice_id,
            vendor_id=vendor_id,
            action="LANGGRAPH_ANALYSIS_FAILED",
            status="failed",
            errors=["Unexpected workflow execution error."],
            error_type=error_type,
        )

        raise HTTPException(
            status_code=500,
            detail="LangGraph workflow execution failed.",
        )

@router.get("/analysis-history")
def get_invoice_analysis_history(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "finance_reviewer", "viewer")),
):
    """Return read-only LangGraph run statistics and paginated audit history."""

    analysis_actions = [
        "LANGGRAPH_ANALYSIS_COMPLETED",
        "LANGGRAPH_ANALYSIS_FAILED",
    ]

    all_events = (
        db.query(AuditLog)
        .filter(AuditLog.action.in_(analysis_actions))
        .all()
    )

    successful_runs = sum(
        1 for event in all_events
        if event.action == "LANGGRAPH_ANALYSIS_COMPLETED"
    )
    failed_runs = sum(
        1 for event in all_events
        if event.action == "LANGGRAPH_ANALYSIS_FAILED"
    )
    total_runs = len(all_events)

    node_status_counts = {}

    for event in all_events:
        try:
            details = json.loads(event.details) if event.details else {}
        except (json.JSONDecodeError, TypeError):
            details = {}

        if not isinstance(details, dict):
            continue

        metadata = details.get("execution_metadata") or {}
        if not isinstance(metadata, dict):
            continue

        node_statuses = metadata.get("node_statuses") or {}
        if not isinstance(node_statuses, dict):
            continue

        for status in node_statuses.values():
            if status:
                node_status_counts[status] = (
                    node_status_counts.get(status, 0) + 1
                )

    recent_events = (
        db.query(AuditLog)
        .filter(AuditLog.action.in_(analysis_actions))
        .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    history = []

    for event in recent_events:
        try:
            details = json.loads(event.details) if event.details else {}
        except (json.JSONDecodeError, TypeError):
            details = {}

        if not isinstance(details, dict):
            details = {}

        history.append({
            "audit_id": event.id,
            "invoice_id": event.invoice_id,
            "status": (
                "completed"
                if event.action == "LANGGRAPH_ANALYSIS_COMPLETED"
                else "failed"
            ),
            "action": event.action,
            "analysis_type": details.get("analysis_type", "advisory_only"),
            "performed_by": event.performed_by,
            "created_at": (
                event.created_at.isoformat()
                if event.created_at is not None
                else None
            ),
            "errors": details.get("errors") or [],
            "error_type": details.get("error_type"),
            "execution_metadata": (
                details.get("execution_metadata") or {}
            ),
        })

    return {
        "message": "LangGraph analysis history retrieved successfully.",
        "summary": {
            "total_runs": total_runs,
            "successful_runs": successful_runs,
            "failed_runs": failed_runs,
            "success_rate": round(
                (successful_runs / total_runs) * 100,
                2,
            ) if total_runs else 0.0,
            "node_status_counts": dict(sorted(node_status_counts.items())),
        },
        "total": total_runs,
        "skip": skip,
        "limit": limit,
        "history": history,
    }


