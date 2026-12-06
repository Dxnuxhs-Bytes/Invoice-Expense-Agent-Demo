from pydantic import BaseModel, Field


class PolicySearchRequest(BaseModel):
    query: str = Field(
        min_length=3,
        max_length=2000,
        description="Question or topic to search in policy documents."
    )

    top_k: int = Field(
        default=4,
        ge=1,
        le=20,
        description="Maximum number of policy evidence chunks to retrieve."
    )


class PolicyEvidenceResponse(BaseModel):
    content: str
    source: str
    file_name: str
    file_type: str
    page: int | None = None
    chunk_index: int | None = None
    distance: float


class PolicySearchResponse(BaseModel):
    query: str
    results_count: int
    evidence: list[PolicyEvidenceResponse]


class PolicyIngestionResponse(BaseModel):
    status: str
    message: str
    files_processed: int
    documents_loaded: int
    chunks_created: int
    sources: list[str]


class PolicyStatusResponse(BaseModel):
    collection_name: str
    total_chunks: int
    total_sources: int
    sources: list[str]


class PolicyAnswerResponse(BaseModel):
    status: str
    query: str
    answer: str
    sources: list[str]
    evidence: list[PolicyEvidenceResponse]

