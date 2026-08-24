"""Simple, non-LLM-as-judge evaluation runner for the Week 2 RAG feature."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Protocol

from dotenv import load_dotenv

from rag.config import RAGSettings
from rag.models import KnowledgeAnswer
from rag.service import PropertyKnowledgeService


class AnswerService(Protocol):
    def ask(self, question: str, namespace: str) -> KnowledgeAnswer: ...


def load_questions(path: Path) -> list[dict[str, Any]]:
    return json.loads(path.read_text(encoding="utf-8"))


def evaluate(
    service: AnswerService, namespace: str, questions: list[dict[str, Any]]
) -> dict[str, Any]:
    records: list[dict[str, Any]] = []
    for item in questions:
        result = service.ask(item["question"], namespace)
        expected_refusal = item.get("expected_behavior") == "refusal"
        expected_source = str(item.get("expected_source", "")).lower()
        citation_sources = [citation.source for citation in result.citations]
        records.append(
            {
                "id": item["id"],
                "category": item["category"],
                "question": item["question"],
                "generated_answer": result.answer,
                "retrieved_documents": sorted(
                    {chunk.source for chunk in result.retrieved_chunks}
                ),
                "citations": citation_sources,
                "citation_present": bool(result.citations),
                "refusal_correct": result.is_refusal == expected_refusal,
                "retrieval_success": (
                    bool(result.retrieved_chunks)
                    and (
                        not expected_source
                        or any(expected_source in source.lower() for source in citation_sources)
                    )
                ),
                "latency_ms": result.latency_ms,
            }
        )
    count = len(records) or 1
    return {
        "summary": {
            "questions": len(records),
            "citation_rate": sum(record["citation_present"] for record in records) / count,
            "refusal_accuracy": sum(record["refusal_correct"] for record in records) / count,
            "retrieval_success_rate": sum(record["retrieval_success"] for record in records) / count,
            "average_latency_ms": sum(record["latency_ms"] for record in records) / count,
        },
        "results": records,
    }


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Evaluate an ingested Pinecone namespace")
    parser.add_argument("--namespace", required=True)
    parser.add_argument("--output", default="evaluation/results.json")
    arguments = parser.parse_args()
    questions_path = Path(__file__).with_name("questions.json")
    report = evaluate(
        PropertyKnowledgeService(RAGSettings.from_env()),
        arguments.namespace,
        load_questions(questions_path),
    )
    output = Path(arguments.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report["summary"], indent=2))


if __name__ == "__main__":
    main()
