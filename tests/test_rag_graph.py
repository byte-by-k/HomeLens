from langchain_core.documents import Document
from langchain_core.runnables import RunnableLambda

from rag.config import RAGSettings
from rag.graph import REFUSAL_MESSAGE, build_rag_graph
from rag.models import GroundedAnswerDraft, RetrievalPlan


class FakeStore:
    def __init__(self, score: float) -> None:
        self.score = score

    def similarity_search_with_score(self, question, namespace, top_k):
        return [
            (
                Document(
                    page_content="The report says the roof is 17 years old.",
                    metadata={"source": "inspection.pdf", "page": 18, "chunk_id": "roof"},
                ),
                self.score,
            )
        ]


class FakeLLM:
    def with_structured_output(self, schema):
        if schema is RetrievalPlan:
            return RunnableLambda(
                lambda _: RetrievalPlan(search_queries=["roof age inspection report"])
            )
        return RunnableLambda(
            lambda _: GroundedAnswerDraft(
                answer="The roof is approximately 17 years old.", evidence_ids=["E1"]
            )
        )


def test_graph_routes_low_confidence_to_refusal_without_llm_guessing() -> None:
    graph = build_rag_graph(RAGSettings(confidence_threshold=0.55), FakeStore(0.2), FakeLLM())
    result = graph.invoke({"question": "Roof age?", "namespace": "test"})
    assert result["answer"] == REFUSAL_MESSAGE
    assert result["is_refusal"] is True
    assert result["citations"] == []


def test_graph_generates_grounded_answer_with_citation() -> None:
    graph = build_rag_graph(RAGSettings(confidence_threshold=0.55), FakeStore(0.8), FakeLLM())
    result = graph.invoke({"question": "Roof age?", "namespace": "test"})
    assert result["is_refusal"] is False
    assert result["citations"][0].source == "inspection.pdf"
    assert result["citations"][0].page == 18
    assert result["retrieval_queries"] == ["roof age inspection report"]
