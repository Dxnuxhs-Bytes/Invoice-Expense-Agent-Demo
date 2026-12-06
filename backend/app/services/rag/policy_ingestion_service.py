import hashlib
from collections import defaultdict

from langchain_core.documents import Document

from app.services.rag.document_loader import load_policy_documents
from app.services.rag.document_chunker import split_policy_documents
from app.services.rag.vector_store import get_vector_store


def _create_chunk_id(source: str, index: int, content: str) -> str:
    """
    Generate a deterministic ID for each policy chunk.
    """

    raw_value = f"{source}:{index}:{content}"

    return hashlib.sha256(
        raw_value.encode("utf-8")
    ).hexdigest()


def ingest_policy_documents() -> dict:
    """
    Load policy files, split them into chunks, and store them
    in ChromaDB.

    Existing chunks belonging to each source file are replaced
    when that source is ingested again.
    """

    documents = load_policy_documents()

    if not documents:
        return {
            "status": "success",
            "message": "No policy documents found.",
            "files_processed": 0,
            "documents_loaded": 0,
            "chunks_created": 0,
            "sources": [],
        }

    chunks = split_policy_documents(documents)

    if not chunks:
        return {
            "status": "success",
            "message": "No text chunks were generated.",
            "files_processed": 0,
            "documents_loaded": len(documents),
            "chunks_created": 0,
            "sources": [],
        }

    # Group chunks by their original policy file.
    chunks_by_source: dict[str, list[Document]] = defaultdict(list)

    for chunk in chunks:
        source = chunk.metadata.get("source")

        if not source:
            raise ValueError(
                "A policy chunk is missing its source metadata."
            )

        chunks_by_source[source].append(chunk)

    vector_store = get_vector_store()

    processed_sources = []
    total_chunks = 0

    for source, source_chunks in chunks_by_source.items():

        # Assign indexes independently for each source file.
        chunk_ids = []

        for index, chunk in enumerate(source_chunks):
            chunk.metadata["chunk_index"] = index

            chunk_ids.append(
                _create_chunk_id(
                    source,
                    index,
                    chunk.page_content,
                )
            )

        # Remove the previous version of this source.
        vector_store.delete(
            where={"source": source}
        )

        # Store the newly generated chunks.
        vector_store.add_documents(
            documents=source_chunks,
            ids=chunk_ids,
        )

        processed_sources.append(source)
        total_chunks += len(source_chunks)

    return {
        "status": "success",
        "message": "Policy documents ingested successfully.",
        "files_processed": len(processed_sources),
        "documents_loaded": len(documents),
        "chunks_created": total_chunks,
        "sources": processed_sources,
    }
