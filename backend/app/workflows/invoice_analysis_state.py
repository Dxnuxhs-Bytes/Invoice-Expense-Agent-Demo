from typing import TypedDict, Any


class InvoiceAnalysisState(TypedDict, total=False):
    """
    Shared state passed between LangGraph nodes.

    This workflow is advisory only.
    It must never approve, reject, or change invoice status.
    """

    invoice_id: int

    # Existing analysis context
    invoice_context: dict[str, Any]
    validation_context: dict[str, Any]
    rag_assessment: dict[str, Any]
    combined_risk: dict[str, Any]

    # Workflow execution status
    analysis_status: str
    errors: list[str]
    final_report: dict[str, Any]

    # Phase 7: execution observability
    node_execution: dict[str, dict[str, Any]]
    execution_order: list[str]
    failed_nodes: list[str]
