from sqlalchemy.orm import Session
from langgraph.graph import StateGraph, START, END

from app.models import Invoice
from app.agents.risk_scoring_agent import analyze_combined_invoice_risk
from app.workflows.invoice_analysis_state import InvoiceAnalysisState


def append_error(state: InvoiceAnalysisState, message: str) -> list[str]:
    existing_errors = state.get("errors", [])
    return [*existing_errors, message]


def record_node_execution(
    state: InvoiceAnalysisState,
    node_name: str,
    status: str,
    error: str | None = None,
) -> dict:
    """
    Record an individual node's execution status.

    This metadata is observational only and does not affect
    invoice decisions or workflow routing.
    """
    node_execution = dict(state.get("node_execution", {}))

    node_details = {"status": status}

    if error:
        node_details["error"] = error

    node_execution[node_name] = node_details

    execution_order = [
        *state.get("execution_order", []),
        node_name,
    ]

    failed_nodes = list(state.get("failed_nodes", []))

    if status == "failed" and node_name not in failed_nodes:
        failed_nodes.append(node_name)

    return {
        "node_execution": node_execution,
        "execution_order": execution_order,
        "failed_nodes": failed_nodes,
    }


def load_invoice_context(
    state: InvoiceAnalysisState,
    db: Session,
) -> dict:
    node_name = "load_invoice_context"

    try:
        invoice_id = state["invoice_id"]

        invoice = (
            db.query(Invoice)
            .filter(Invoice.id == invoice_id)
            .first()
        )

        if invoice is None:
            message = "Invoice not found."

            return {
                "analysis_status": "failed",
                "errors": append_error(state, message),
                **record_node_execution(
                    state,
                    node_name,
                    "failed",
                    message,
                ),
            }

        validation_results = invoice.validation_results or {}

        return {
            "invoice_context": {
                "invoice_id": invoice.id,
                "invoice_number": invoice.invoice_number,
                "vendor_id": invoice.vendor_id,
                "vendor_name": (
                    invoice.vendor.vendor_name
                    if invoice.vendor else None
                ),
                "vendor_approved": (
                    invoice.vendor.is_approved
                    if invoice.vendor else False
                ),
                "invoice_date": (
                    invoice.invoice_date.isoformat()
                    if invoice.invoice_date else None
                ),
                "currency": invoice.currency,
                "total_amount": (
                    float(invoice.total_amount)
                    if invoice.total_amount is not None else None
                ),
                "current_status": invoice.status,
                "line_item_count": len(invoice.line_items),
            },
            "validation_context": validation_results,
            "rag_assessment": validation_results.get(
                "rag_policy_assessment",
                {"status": "unavailable"},
            ),
            "analysis_status": "loaded",
            "errors": state.get("errors", []),
            **record_node_execution(
                state,
                node_name,
                "completed",
            ),
        }

    except Exception as error:
        try:
            db.rollback()
        except Exception:
            pass

        message = (
            f"Invoice context loading failed: "
            f"{type(error).__name__}"
        )

        return {
            "analysis_status": "failed",
            "errors": append_error(state, message),
            **record_node_execution(
                state,
                node_name,
                "failed",
                message,
            ),
        }


def analyze_combined_risk(
    state: InvoiceAnalysisState,
    db: Session,
) -> dict:
    node_name = "analyze_combined_risk"

    if state.get("analysis_status") == "failed":
        return record_node_execution(
            state,
            node_name,
            "skipped",
        )

    try:
        result = analyze_combined_invoice_risk(
            db=db,
            invoice_id=state["invoice_id"],
        )

        if result is None:
            message = (
                "Combined risk analysis could not be completed."
            )

            return {
                "analysis_status": "failed",
                "errors": append_error(state, message),
                **record_node_execution(
                    state,
                    node_name,
                    "failed",
                    message,
                ),
            }

        return {
            "combined_risk": result,
            "analysis_status": "risk_analysis_completed",
            **record_node_execution(
                state,
                node_name,
                "completed",
            ),
        }

    except Exception as error:
        try:
            db.rollback()
        except Exception:
            pass

        message = (
            f"Risk analysis failed: {type(error).__name__}"
        )

        return {
            "analysis_status": "failed",
            "errors": append_error(state, message),
            **record_node_execution(
                state,
                node_name,
                "failed",
                message,
            ),
        }


def build_advisory_report(
    state: InvoiceAnalysisState,
) -> dict:
    node_name = "build_advisory_report"

    failed = state.get("analysis_status") == "failed"
    final_status = "failed" if failed else "completed"

    execution_result = record_node_execution(
        state,
        node_name,
        "completed",
    )

    node_execution = execution_result["node_execution"]
    execution_order = execution_result["execution_order"]
    failed_nodes = execution_result["failed_nodes"]

    # Include nodes that were not reached because of earlier failure.
    node_statuses = {
        "load_invoice_context": "not_run",
        "analyze_combined_risk": "not_run",
        "build_advisory_report": "not_run",
    }

    for name, details in node_execution.items():
        node_statuses[name] = details.get("status", "unknown")

    execution_metadata = {
        "workflow_status": final_status,
        "nodes_executed": len(execution_order),
        "execution_order": execution_order,
        "node_statuses": node_statuses,
        "failed_nodes": failed_nodes,
    }

    report = {
        "invoice_id": state.get("invoice_id"),
        "analysis_status": final_status,
        "invoice": state.get("invoice_context", {}),
        "validation": state.get("validation_context", {}),
        "rag_policy_assessment": state.get(
            "rag_assessment",
            {"status": "unavailable"},
        ),
        "combined_risk": state.get("combined_risk", {}),
        "analysis_type": "advisory_only",
        "automatic_decision": False,
        "approval_decision": None,
        "errors": state.get("errors", []),
        "execution_metadata": execution_metadata,
    }

    return {
        "analysis_status": final_status,
        "final_report": report,
        **execution_result,
    }


def build_invoice_analysis_graph(db: Session):
    graph = StateGraph(InvoiceAnalysisState)

    graph.add_node(
        "load_invoice_context",
        lambda state: load_invoice_context(state, db),
    )

    graph.add_node(
        "analyze_combined_risk",
        lambda state: analyze_combined_risk(state, db),
    )

    graph.add_node(
        "build_advisory_report",
        build_advisory_report,
    )

    graph.add_edge(
        START,
        "load_invoice_context",
    )

    graph.add_conditional_edges(
        "load_invoice_context",
        lambda state: (
            "build_advisory_report"
            if state.get("analysis_status") == "failed"
            else "analyze_combined_risk"
        ),
    )

    graph.add_edge(
        "analyze_combined_risk",
        "build_advisory_report",
    )

    graph.add_edge(
        "build_advisory_report",
        END,
    )

    return graph.compile()
