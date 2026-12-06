from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.core.config import settings


def split_policy_documents(
    documents: list[Document],
) -> list[Document]:
    """
    Split loaded policy documents into smaller chunks.

    Each chunk retains the original document metadata and
    receives a chunk index and source start position.
    """

    if not documents:
        return []

    chunk_size = settings.RAG_CHUNK_SIZE
    chunk_overlap = settings.RAG_CHUNK_OVERLAP

    if chunk_size <= 0:
        raise ValueError("RAG_CHUNK_SIZE must be greater than zero.")

    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError(
            "RAG_CHUNK_OVERLAP must be non-negative "
            "and smaller than RAG_CHUNK_SIZE."
        )

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        add_start_index=True,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    chunks = splitter.split_documents(documents)

    for index, chunk in enumerate(chunks):
        chunk.metadata["chunk_index"] = index

    return chunks
