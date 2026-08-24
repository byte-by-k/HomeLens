"""Environment-backed configuration for the HomeLens RAG feature."""

from __future__ import annotations

import os
from collections.abc import Mapping

from pydantic import BaseModel, Field, model_validator


class RAGSettings(BaseModel):
    """Tunable RAG settings with safe, presentation-friendly defaults."""

    openai_api_key: str = ""
    llm_model: str = "gpt-4.1-mini"
    embedding_model: str = "text-embedding-3-small"
    openai_base_url: str | None = None
    pinecone_api_key: str = ""
    pinecone_index_name: str = "homelens-property-documents"
    pinecone_index_dimension: int = Field(default=1536, gt=0)
    namespace_prefix: str = "homelens"
    chunk_size: int = Field(default=850, ge=100)
    chunk_overlap: int = Field(default=125, ge=0)
    top_k: int = Field(default=5, ge=1, le=50)
    confidence_threshold: float = Field(default=0.55, ge=0.0, le=1.0)

    @model_validator(mode="after")
    def validate_chunk_settings(self) -> "RAGSettings":
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("RAG_CHUNK_OVERLAP must be smaller than RAG_CHUNK_SIZE")
        return self

    @classmethod
    def from_env(cls, environ: Mapping[str, str] | None = None) -> "RAGSettings":
        """Load settings without exposing credential values in logs or errors."""
        values = os.environ if environ is None else environ
        return cls(
            openai_api_key=values.get("OPENAI_API_KEY", "").strip(),
            llm_model=(
                values.get("LLM_MODEL")
                or values.get("OPENAI_MODEL")
                or "gpt-4.1-mini"
            ).strip(),
            embedding_model=values.get(
                "EMBEDDING_MODEL", "text-embedding-3-small"
            ).strip(),
            openai_base_url=values.get("OPENAI_BASE_URL") or None,
            pinecone_api_key=values.get("PINECONE_API_KEY", "").strip(),
            pinecone_index_name=values.get(
                "PINECONE_INDEX_NAME", "homelens-property-documents"
            ).strip(),
            pinecone_index_dimension=int(
                values.get("PINECONE_INDEX_DIMENSION", "1536")
            ),
            namespace_prefix=values.get(
                "PINECONE_NAMESPACE_PREFIX", "homelens"
            ).strip(),
            chunk_size=int(values.get("RAG_CHUNK_SIZE", "850")),
            chunk_overlap=int(values.get("RAG_CHUNK_OVERLAP", "125")),
            top_k=int(values.get("RAG_TOP_K", "5")),
            confidence_threshold=float(
                values.get("RAG_CONFIDENCE_THRESHOLD", "0.55")
            ),
        )

    def require_ingestion_credentials(self) -> None:
        missing = []
        if not self.openai_api_key:
            missing.append("OPENAI_API_KEY")
        if not self.pinecone_api_key:
            missing.append("PINECONE_API_KEY")
        if missing:
            raise ValueError(f"Missing required environment variable(s): {', '.join(missing)}")
