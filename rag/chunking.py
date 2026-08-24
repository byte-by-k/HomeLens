"""Configurable recursive chunking with deterministic chunk identifiers."""

from __future__ import annotations

import hashlib

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from rag.config import RAGSettings


def create_splitter(settings: RAGSettings) -> RecursiveCharacterTextSplitter:
    return RecursiveCharacterTextSplitter.from_tiktoken_encoder(
        encoding_name="cl100k_base",
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )


def chunk_documents(
    documents: list[Document], settings: RAGSettings, namespace: str
) -> list[Document]:
    """Split each page independently so every citation retains a precise page."""
    splitter = create_splitter(settings)
    chunks = splitter.split_documents(documents)
    for chunk_index, chunk in enumerate(chunks):
        identity = "|".join(
            [
                namespace,
                str(chunk.metadata.get("source", "unknown")),
                str(chunk.metadata.get("page", 0)),
                str(chunk_index),
                chunk.page_content,
            ]
        )
        chunk.metadata["chunk_id"] = hashlib.sha256(identity.encode()).hexdigest()[:24]
        chunk.metadata["chunk_index"] = chunk_index
    return chunks
