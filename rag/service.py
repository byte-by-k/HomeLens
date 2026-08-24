"""Application-facing orchestration for ingestion and property Q&A."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass

from rag.chunking import chunk_documents
from rag.config import RAGSettings
from rag.graph import build_rag_graph
from rag.ingestion import extract_pdf_pages
from rag.models import IngestionFileResult, IngestionResult, KnowledgeAnswer
from rag.providers import create_chat_model, create_embeddings
from rag.vector_store import PineconeStore

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class UploadedDocument:
    filename: str
    data: bytes


class PropertyKnowledgeService:
    """Coordinates the RAG components while keeping Streamlit code presentation-ready."""

    def __init__(
        self,
        settings: RAGSettings,
        store: PineconeStore | None = None,
        llm: object | None = None,
    ) -> None:
        settings.require_ingestion_credentials()
        self.settings = settings
        self.store = store or PineconeStore(settings, create_embeddings(settings))
        self.llm = llm or create_chat_model(settings)

    def validate_connections(self) -> None:
        self.store.validate_index()

    def list_namespaces(self) -> dict[str, int]:
        """List previously ingested Pinecone namespaces."""
        return self.store.list_namespaces()

    def ingest(
        self,
        uploads: list[UploadedDocument],
        namespace: str,
        replace_existing: bool = False,
    ) -> IngestionResult:
        if not uploads:
            raise ValueError("Upload at least one PDF before ingestion.")
        if replace_existing:
            self.store.delete_namespace(namespace)

        file_results: list[IngestionFileResult] = []
        total_pages = 0
        total_chunks = 0
        for upload in uploads:
            logger.info("Ingesting property document %s", upload.filename)
            pages = extract_pdf_pages(upload.filename, upload.data)
            chunks = chunk_documents(pages, self.settings, namespace)
            stored = self.store.add_documents(chunks, namespace)
            file_results.append(
                IngestionFileResult(
                    filename=upload.filename,
                    pages_extracted=len(pages),
                    chunks_created=stored,
                )
            )
            total_pages += len(pages)
            total_chunks += stored
            logger.info(
                "Ingested %s: %d pages and %d chunks",
                upload.filename,
                len(pages),
                stored,
            )
        return IngestionResult(
            namespace=namespace,
            files=file_results,
            total_pages=total_pages,
            total_chunks=total_chunks,
        )

    def ask(self, question: str, namespace: str) -> KnowledgeAnswer:
        if not question.strip():
            raise ValueError("Enter a question about the uploaded property documents.")
        started = time.perf_counter()
        graph = build_rag_graph(self.settings, self.store, self.llm)
        state = graph.invoke({"question": question.strip(), "namespace": namespace})
        latency_ms = (time.perf_counter() - started) * 1000
        logger.info("Property knowledge question completed in %.1f ms", latency_ms)
        return KnowledgeAnswer(
            answer=state["answer"],
            citations=state.get("citations", []),
            retrieved_chunks=state.get("retrieved_chunks", []),
            is_refusal=state.get("is_refusal", False),
            latency_ms=latency_ms,
        )
