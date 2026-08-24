from langchain_core.documents import Document

from rag.retriever import (
    has_sufficient_evidence,
    property_reference_from_namespace,
    retrieve_chunks,
)


class FakeStore:
    def similarity_search_with_score(self, question, namespace, top_k):
        return [
            (
                Document(
                    page_content="The roof is approximately 17 years old.",
                    metadata={"source": "inspection.pdf", "page": 18, "chunk_id": "abc"},
                ),
                0.82,
            )
        ]


def test_retrieval_retains_score_and_metadata() -> None:
    chunks = retrieve_chunks(FakeStore(), "How old is the roof?", "property", 5)
    assert chunks[0].evidence_id == "E1"
    assert chunks[0].source == "inspection.pdf"
    assert chunks[0].page == 18
    assert chunks[0].score == 0.82
    assert has_sufficient_evidence(chunks, 0.55)
    assert not has_sufficient_evidence(chunks, 0.9)


def test_property_reference_can_be_recovered_for_llm_planning() -> None:
    namespace = "homelens-6fe6e07eb56e-56-chesapeake-rd-monmouth-junction-nj-08852"
    assert property_reference_from_namespace(namespace) == (
        "56 chesapeake rd monmouth junction nj 08852"
    )


class TopicStore:
    def similarity_search_with_score(self, question, namespace, top_k):
        lowered = question.lower()
        topic = next(
            (name for name in ("tax", "zoning", "school", "flood") if name in lowered),
            "general",
        )
        return [
            (
                Document(
                    page_content=f"Evidence about {topic}",
                    metadata={
                        "source": f"{topic}.pdf",
                        "page": 1,
                        "chunk_id": topic,
                    },
                ),
                0.7,
            )
        ]


def test_multi_topic_retrieval_preserves_each_topic() -> None:
    chunks = retrieve_chunks(
        TopicStore(),
        "Summarize this property.",
        "property",
        5,
        [
            "property tax assessment",
            "property zoning context",
            "school district information",
            "township flood considerations",
        ],
    )
    assert {chunk.source for chunk in chunks} >= {
        "tax.pdf",
        "zoning.pdf",
        "school.pdf",
        "flood.pdf",
    }


class DuplicateChunkStore:
    def similarity_search_with_score(self, question, namespace, top_k):
        focused = "property tax assessment" in question.lower()
        return [
            (
                Document(
                    page_content="The total assessed value is $266,500.",
                    metadata={
                        "source": "tax.pdf",
                        "page": 1,
                        "chunk_id": "same-tax-chunk",
                    },
                ),
                0.58 if focused else 0.48,
            )
        ]


def test_duplicate_evidence_keeps_highest_query_score() -> None:
    chunks = retrieve_chunks(
        DuplicateChunkStore(),
        "What is the assessed value of 56 Chesapeake Road?",
        "property",
        5,
        ["What is the property tax assessment for 56 Chesapeake Road?"],
    )
    assert len(chunks) == 1
    assert chunks[0].score == 0.58
    assert has_sufficient_evidence(chunks, 0.55)
