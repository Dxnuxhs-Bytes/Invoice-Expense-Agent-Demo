from langchain_ollama import OllamaEmbeddings

from app.core.config import settings


def get_embedding_model() -> OllamaEmbeddings:
    """
    Create the local Ollama embedding model.

    Uses nomic-embed-text by default.
    No external API key is required.
    """

    return OllamaEmbeddings(
        model=settings.OLLAMA_EMBEDDING_MODEL,
        base_url=settings.OLLAMA_BASE_URL,
    )


def generate_embedding(text: str) -> list[float]:
    """
    Convert a text string into an embedding vector.
    """

    if not text or not text.strip():
        raise ValueError("Text cannot be empty when generating embeddings.")

    embedding_model = get_embedding_model()

    return embedding_model.embed_query(text)
