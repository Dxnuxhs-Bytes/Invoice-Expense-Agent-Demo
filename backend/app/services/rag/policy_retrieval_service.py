from app.services.rag.vector_store import get_vector_store


def retrieve_policy_evidence(
    query: str,
    top_k: int = 4,
) -> dict:
    """
    Retrieve relevant policy passages from ChromaDB.

    Returns the matching text, source metadata and vector
    distance for each result.

    A lower distance generally indicates a closer match.
    """

    if not query or not query.strip():
        raise ValueError("Search query cannot be empty.")

    if top_k < 1 or top_k > 20:
        raise ValueError("top_k must be between 1 and 20.")

    vector_store = get_vector_store()

    results = vector_store.similarity_search_with_score(
        query=query.strip(),
        k=top_k,
    )

    evidence = []

    for document, distance in results:
        evidence.append(
            {
                "content": document.page_content,
                "source": document.metadata.get("source", "Unknown"),
                "file_name": document.metadata.get("file_name", "Unknown"),
                "file_type": document.metadata.get("file_type", "Unknown"),
                "page": document.metadata.get("page"),
                "chunk_index": document.metadata.get("chunk_index"),
                "distance": float(distance),
            }
        )

    return {
        "query": query.strip(),
        "results_count": len(evidence),
        "evidence": evidence,
    }
