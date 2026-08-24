from langchain_core.documents import Document

from rag.chunking import chunk_documents
from rag.config import RAGSettings


def test_chunking_preserves_metadata_and_creates_stable_ids() -> None:
    settings = RAGSettings(chunk_size=100, chunk_overlap=10)
    pages = [
        Document(
            page_content="Roof inspection details. " * 80,
            metadata={"source": "inspection.pdf", "page": 18},
        )
    ]
    first = chunk_documents(pages, settings, "test-property")
    second = chunk_documents(pages, settings, "test-property")
    assert len(first) > 1
    assert first[0].metadata["source"] == "inspection.pdf"
    assert first[0].metadata["page"] == 18
    assert first[0].metadata["chunk_id"] == second[0].metadata["chunk_id"]
