"""Dense retrieval and deterministic evidence sufficiency checks."""

from __future__ import annotations

import logging
import re
from typing import Protocol

from langchain_core.documents import Document

from rag.models import RetrievedChunk

logger = logging.getLogger(__name__)


class SearchableStore(Protocol):
    def similarity_search_with_score(
        self, question: str, namespace: str, top_k: int
    ) -> list[tuple[Document, float]]: ...


def property_reference_from_namespace(namespace: str) -> str:
    """Recover the user-facing property label stored after the session token."""
    match = re.search(r"(?:^|-)[0-9a-f]{12}-(.+)$", namespace.lower())
    return match.group(1).replace("-", " ") if match else ""


def retrieve_chunks(
    store: SearchableStore,
    question: str,
    namespace: str,
    top_k: int,
    retrieval_queries: list[str] | None = None,
) -> list[RetrievedChunk]:
    # Always retain the user's original wording as a fallback alongside the
    # model-planned semantic queries. Case-insensitive deduplication limits cost.
    queries: list[str] = []
    seen_queries: set[str] = set()
    for candidate in [question, *(retrieval_queries or [])]:
        cleaned = candidate.strip()
        key = cleaned.casefold()
        if cleaned and key not in seen_queries:
            queries.append(cleaned)
            seen_queries.add(key)
        if len(queries) == 6:
            break
    per_query_k = min(3, top_k)
    ranked_groups: list[list[tuple[Document, float]]] = []
    for query in queries:
        ranked_groups.append(
            store.similarity_search_with_score(query, namespace, per_query_k)
        )

    # Preserve the best distinct result for every detected topic, then fill the
    # remaining context by score. This prevents one large document from occupying
    # every retrieval slot in a multi-topic question.
    selected: list[tuple[Document, float]] = []
    remaining: list[tuple[Document, float]] = []
    seen: set[str] = set()

    def identity(document: Document) -> str:
        chunk_id = str(document.metadata.get("chunk_id", ""))
        if chunk_id:
            return chunk_id
        return "|".join(
            [
                str(document.metadata.get("source", "")),
                str(document.metadata.get("page", 0)),
                document.page_content,
            ]
        )

    selected_positions: dict[str, int] = {}
    for group in ranked_groups:
        for item in group:
            document, score = item
            key = identity(document)
            if not document.page_content.strip():
                continue
            if key in selected_positions:
                position = selected_positions[key]
                existing_document, existing_score = selected[position]
                if score > existing_score:
                    selected[position] = (existing_document, score)
            else:
                selected_positions[key] = len(selected)
                selected.append(item)
                seen.add(key)
            break
        remaining.extend(group)

    max_results = max(top_k, min(top_k * 2, len(queries) * per_query_k))
    for document, score in sorted(remaining, key=lambda item: item[1], reverse=True):
        key = identity(document)
        if not document.page_content.strip() or key in seen:
            continue
        selected.append((document, score))
        seen.add(key)
        if len(selected) >= max_results:
            break

    chunks = []
    for position, (document, score) in enumerate(selected, start=1):
        chunks.append(
            RetrievedChunk(
                evidence_id=f"E{position}",
                text=document.page_content,
                source=str(document.metadata.get("source", "Unknown document")),
                page=int(document.metadata.get("page", 0)),
                chunk_id=str(document.metadata.get("chunk_id", "")),
                score=float(score),
            )
        )
    logger.info(
        "Retrieved %d distinct chunks using %d query variation(s) for namespace %s",
        len(chunks),
        len(queries),
        namespace,
    )
    return chunks


def has_sufficient_evidence(
    chunks: list[RetrievedChunk], confidence_threshold: float
) -> bool:
    sufficient = bool(chunks) and max(chunk.score for chunk in chunks) >= confidence_threshold
    if not sufficient:
        logger.info("Evidence below configured confidence threshold")
    return sufficient


def format_context(chunks: list[RetrievedChunk]) -> str:
    return "\n\n".join(
        f"[{chunk.evidence_id}] Source: {chunk.source}; Page: {chunk.page}\n{chunk.text}"
        for chunk in chunks
    )
