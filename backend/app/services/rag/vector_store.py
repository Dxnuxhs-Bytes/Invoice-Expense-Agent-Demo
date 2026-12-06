from pathlib import Path

from langchain_chroma import Chroma
from langchain_core.documents import Document

from app.core.config import settings
from app.services.rag.embedding_service import get_embedding_model


def get_vector_store() -> Chroma:
    """
    Initialize or connect to the persistent ChromaDB collection.

    The collection is stored locally and survives application restarts.
    """

    persist_directory = Path(
        settings.CHROMA_PERSIST_DIRECTORY
    )

    persist_directory.mkdir(
        parents=True,
        exist_ok=True,
    )

    return Chroma(
        collection_name=settings.RAG_COLLECTION_NAME,
        embedding_function=get_embedding_model(),
        persist_directory=str(persist_directory),
    )


def add_documents_to_vector_store(
    documents: list[Document],
) -> list[str]:
    """
    Add document chunks to the ChromaDB collection.
    Returns the IDs assigned to the stored chunks.
    """

    if not documents:
        return []

    vector_store = get_vector_store()

    return vector_store.add_documents(documents=documents)


def search_policy_chunks(
    query: str,
    top_k: int = 4,
) -> list[Document]:
    """
    Retrieve the most relevant policy chunks for a query.
    """

    if not query or not query.strip():
        raise ValueError("Search query cannot be empty.")

    if top_k < 1:
        raise ValueError("top_k must be at least 1.")

    vector_store = get_vector_store()

    return vector_store.similarity_search(
        query=query,
        k=top_k,
    )
