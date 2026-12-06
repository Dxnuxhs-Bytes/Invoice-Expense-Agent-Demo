from app.schemas.policy import (
    PolicySearchRequest,
    PolicySearchResponse,
    PolicyIngestionResponse,
    PolicyStatusResponse,
    PolicyAnswerResponse,
)
from fastapi import APIRouter, HTTPException, Depends

from app.core.config import settings
from app.core.dependencies import require_roles
from app.models.user import User
from app.schemas.policy import (
    PolicySearchRequest,
    PolicySearchResponse,
    PolicyIngestionResponse,
    PolicyStatusResponse,
)
from app.services.rag.policy_ingestion_service import (
    ingest_policy_documents,
)
from app.services.rag.policy_retrieval_service import (
    retrieve_policy_evidence,
)
from app.services.rag.vector_store import get_vector_store
from app.services.rag.policy_answer_service import (
    generate_policy_answer,
)


router = APIRouter(
    prefix="/api/v1/policies",
    tags=["Policy Knowledge - RAG"],
)


@router.post(
    "/ingest",
    response_model=PolicyIngestionResponse,
)
def ingest_policies(current_user: User = Depends(require_roles("admin"))):
    """
    Load policy documents from the configured policy directory,
    split them into chunks, generate embeddings and store them
    in ChromaDB.
    """

    try:
        result = ingest_policy_documents()
        return result

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Policy ingestion failed: {str(exc)}",
        ) from exc


@router.post(
    "/search",
    response_model=PolicySearchResponse,
)
def search_policies(request: PolicySearchRequest, current_user: User = Depends(require_roles("admin", "finance_reviewer", "viewer"))):
    """
    Retrieve relevant policy passages from the RAG knowledge base.
    """

    try:
        result = retrieve_policy_evidence(
            query=request.query,
            top_k=request.top_k,
        )

        return result

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Policy search failed: {str(exc)}",
        ) from exc


@router.get(
    "/status",
    response_model=PolicyStatusResponse,
)
def get_policy_status(current_user: User = Depends(require_roles("admin", "finance_reviewer", "viewer"))):
    """
    Return the number of indexed chunks and unique policy sources.
    """

    try:
        vector_store = get_vector_store()

        collection_data = vector_store.get(
            include=["metadatas"]
        )

        metadatas = collection_data.get("metadatas") or []

        sources = sorted({
            metadata.get("source")
            for metadata in metadatas
            if metadata and metadata.get("source")
        })

        return {
            "collection_name": settings.RAG_COLLECTION_NAME,
            "total_chunks": len(collection_data.get("ids") or []),
            "total_sources": len(sources),
            "sources": sources,
        }

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Unable to retrieve policy knowledge status: {str(exc)}",
        ) from exc


@router.post(
    "/ask",
    response_model=PolicyAnswerResponse,
)
def ask_policy_question(request: PolicySearchRequest, current_user: User = Depends(require_roles("admin", "finance_reviewer", "viewer"))):
    """
    Generate an AI answer using retrieved policy evidence.
    """

    try:
        result = generate_policy_answer(
            query=request.query,
            top_k=request.top_k,
        )

        return result

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Policy answer generation failed: {str(exc)}",
        ) from exc


