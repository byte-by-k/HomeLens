from evaluation.evaluator import evaluate
from rag.models import Citation, KnowledgeAnswer, RetrievedChunk


class FakeService:
    def ask(self, question: str, namespace: str) -> KnowledgeAnswer:
        refusal = "unknown" in question.lower()
        chunks = [] if refusal else [
            RetrievedChunk(
                evidence_id="E1", text="roof", source="inspection.pdf", page=18,
                chunk_id="one", score=0.8
            )
        ]
        return KnowledgeAnswer(
            answer="Not found" if refusal else "The roof is 17 years old.",
            citations=[] if refusal else [Citation(source="inspection.pdf", page=18)],
            retrieved_chunks=chunks,
            is_refusal=refusal,
            latency_ms=10,
        )


def test_evaluator_calculates_simple_metrics() -> None:
    questions = [
        {"id": 1, "category": "direct", "question": "Roof?", "expected_source": "inspection"},
        {"id": 2, "category": "unanswerable", "question": "Unknown?", "expected_behavior": "refusal"},
    ]
    report = evaluate(FakeService(), "test", questions)
    assert report["summary"]["refusal_accuracy"] == 1
    assert report["summary"]["citation_rate"] == 0.5
    assert report["summary"]["average_latency_ms"] == 10
