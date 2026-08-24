"""Typed data contracts shared by the RAG pipeline and UI."""

from pydantic import BaseModel, Field


class IngestionFileResult(BaseModel):
    filename: str
    pages_extracted: int = 0
    chunks_created: int = 0
    status: str = "success"
    error: str | None = None


class IngestionResult(BaseModel):
    namespace: str
    files: list[IngestionFileResult]
    total_pages: int
    total_chunks: int


class RetrievedChunk(BaseModel):
    evidence_id: str
    text: str
    source: str
    page: int
    chunk_id: str
    score: float


class Citation(BaseModel):
    source: str
    page: int


class GroundedAnswerDraft(BaseModel):
    answer: str = Field(description="Answer supported only by the supplied evidence")
    evidence_ids: list[str] = Field(
        description="Evidence labels, such as E1 and E2, that support the answer"
    )


class RetrievalPlan(BaseModel):
    """Structured semantic-search plan created from the user's intent."""

    search_queries: list[str] = Field(
        min_length=1,
        max_length=6,
        description=(
            "One to six standalone vector-search queries that preserve property "
            "identifiers and separately cover each information need"
        ),
    )


class KnowledgeAnswer(BaseModel):
    answer: str
    citations: list[Citation] = Field(default_factory=list)
    retrieved_chunks: list[RetrievedChunk] = Field(default_factory=list)
    is_refusal: bool = False
    latency_ms: float = 0.0
