from decimal import Decimal, InvalidOperation

from app.core.config import settings
from app.services.rag.policy_retrieval_service import (
    retrieve_policy_evidence,
)


def assess_invoice_policy_evidence(
    invoice_data,
    top_k: int = 4,
) -> dict:
    """
    Retrieve policy evidence relevant to an extracted invoice.

    This is an advisory-only RAG assessment.

    Retrieved demonstration policies must never be treated as
    official company rules or automated approval decisions.
    """

    if top_k < 1 or top_k > 20:
        raise ValueError("top_k must be between 1 and 20.")

    vendor_name = getattr(invoice_data, "vendor_name", None)
    invoice_number = getattr(invoice_data, "invoice_number", None)
    currency = getattr(invoice_data, "currency", None)
    total_amount = getattr(invoice_data, "total_amount", None)

    # Normalize the invoice amount for the retrieval query.
    amount_text = "unavailable"

    if total_amount is not None:
        try:
            amount = Decimal(str(total_amount))

            if amount.is_finite():
                amount_text = str(amount)
        except (InvalidOperation, ValueError, TypeError):
            pass

    # Build a query using extracted invoice information.
    query_parts = [
        "invoice verification requirements",
        "invoice amount and currency policy",
        "vendor approval verification",
        f"vendor: {vendor_name or 'unavailable'}",
        f"invoice number: {invoice_number or 'unavailable'}",
        f"currency: {currency or 'unavailable'}",
        f"invoice total amount: {amount_text}",
    ]

    query = ". ".join(query_parts)

    # Retrieve potentially relevant policy passages.
    retrieval_result = retrieve_policy_evidence(
        query=query,
        top_k=top_k,
    )

    # Apply the configured relevance threshold.
    max_distance = settings.RAG_MAX_DISTANCE

    relevant_evidence = [
        item
        for item in retrieval_result["evidence"]
        if item.get("distance") is not None
        and float(item["distance"]) <= max_distance
    ]

    # The current knowledge base contains demonstration policies.
    sources = sorted({
        item["source"]
        for item in relevant_evidence
        if item.get("source")
    })

    if not relevant_evidence:
        return {
            "assessment_type": "advisory_only",
            "status": "insufficient_evidence",
            "message": (
                "No sufficiently relevant policy evidence was found. "
                "No policy compliance conclusion was made."
            ),
            "is_automated_decision": False,
            "sources": [],
            "evidence": [],
        }

    return {
        "assessment_type": "advisory_only",
        "status": "demo_evidence_only",
        "message": (
            "Relevant demonstration policy passages were retrieved. "
            "These documents are fictional examples, not official "
            "company policies. Human review is required before "
            "drawing any policy compliance conclusion."
        ),
        "is_automated_decision": False,
        "relevance_threshold": max_distance,
        "sources": sources,
        "evidence": relevant_evidence,
    }
