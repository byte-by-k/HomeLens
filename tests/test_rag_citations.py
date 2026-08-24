from rag.citations import citations_from_evidence
from rag.models import RetrievedChunk


def test_citations_are_created_from_retrieved_metadata_and_deduplicated() -> None:
    chunks = [
        RetrievedChunk(
            evidence_id="E1", text="a", source="inspection.pdf", page=18,
            chunk_id="one", score=0.8
        ),
        RetrievedChunk(
            evidence_id="E2", text="b", source="inspection.pdf", page=18,
            chunk_id="two", score=0.7
        ),
    ]
    citations = citations_from_evidence(["E1", "invented", "E2"], chunks)
    assert [(item.source, item.page) for item in citations] == [("inspection.pdf", 18)]
