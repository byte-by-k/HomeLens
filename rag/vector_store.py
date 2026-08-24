"""Pinecone storage adapter isolated from ingestion and retrieval logic."""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_pinecone import PineconeVectorStore
from pinecone import Pinecone
from pinecone.exceptions import NotFoundException

from rag.config import RAGSettings


def build_namespace(prefix: str, property_reference: str) -> str:
    """Create a predictable Pinecone namespace without placing document text in it."""
    slug = re.sub(r"[^a-z0-9]+", "-", property_reference.lower()).strip("-")
    return f"{prefix}-{slug[:60] or 'property'}"


class PineconeStore:
    """Small dependency-injectable wrapper around LangChain's Pinecone store."""

    def __init__(
        self,
        settings: RAGSettings,
        embeddings: Embeddings,
        client: Any | None = None,
        store_factory: Callable[..., Any] = PineconeVectorStore,
    ) -> None:
        self.settings = settings
        self.embeddings = embeddings
        self.client = client or Pinecone(api_key=settings.pinecone_api_key)
        self.store_factory = store_factory

    def validate_index(self) -> None:
        """Fail early when the configured Pinecone index is absent or incompatible."""
        try:
            description = self.client.describe_index(self.settings.pinecone_index_name)
        except Exception as exc:
            raise ValueError(
                "Could not access the configured Pinecone index. Check its name and API key."
            ) from exc
        dimension = getattr(description, "dimension", None)
        if dimension is None and isinstance(description, dict):
            dimension = description.get("dimension")
        if dimension and int(dimension) != self.settings.pinecone_index_dimension:
            raise ValueError(
                "Pinecone index dimension does not match PINECONE_INDEX_DIMENSION "
                f"({dimension} != {self.settings.pinecone_index_dimension})."
            )

    def for_namespace(self, namespace: str) -> Any:
        return self.store_factory(
            index_name=self.settings.pinecone_index_name,
            embedding=self.embeddings,
            namespace=namespace,
            pinecone_api_key=self.settings.pinecone_api_key,
        )

    def add_documents(self, documents: list[Document], namespace: str) -> int:
        if not documents:
            return 0
        ids = [str(document.metadata["chunk_id"]) for document in documents]
        self.for_namespace(namespace).add_documents(documents=documents, ids=ids)
        return len(ids)

    def similarity_search_with_score(
        self, question: str, namespace: str, top_k: int
    ) -> list[tuple[Document, float]]:
        return self.for_namespace(namespace).similarity_search_with_score(
            question, k=top_k
        )

    def list_namespaces(self) -> dict[str, int]:
        """Return existing namespace names and vector counts for reconnection."""
        stats = self.client.Index(
            self.settings.pinecone_index_name
        ).describe_index_stats()
        namespaces = getattr(stats, "namespaces", {}) or {}
        results: dict[str, int] = {}
        for name, details in namespaces.items():
            count = getattr(details, "vector_count", None)
            if count is None and isinstance(details, dict):
                count = details.get("vector_count", 0)
            results[str(name)] = int(count or 0)
        return results

    def delete_namespace(self, namespace: str) -> None:
        index = self.client.Index(self.settings.pinecone_index_name)
        try:
            index.delete(delete_all=True, namespace=namespace)
        except NotFoundException:
            # Pinecone creates namespaces on first upsert. A first-time ingestion
            # therefore has nothing to clear and should continue normally.
            return
