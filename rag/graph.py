"""LangGraph workflow for retrieval, evidence gating, and grounded generation."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Literal, TypedDict

from langchain_core.prompts import ChatPromptTemplate
from langgraph.graph import END, START, StateGraph

from rag.citations import citations_from_evidence
from rag.config import RAGSettings
from rag.models import Citation, GroundedAnswerDraft, RetrievalPlan, RetrievedChunk
from rag.retriever import (
    format_context,
    has_sufficient_evidence,
    property_reference_from_namespace,
    retrieve_chunks,
)

logger = logging.getLogger(__name__)
PROMPT_DIRECTORY = Path(__file__).parent / "prompts"
REFUSAL_MESSAGE = (
    "I couldn't find enough information in the uploaded property documents "
    "to answer that reliably."
)


class RAGState(TypedDict, total=False):
    question: str
    namespace: str
    retrieval_queries: list[str]
    retrieved_chunks: list[RetrievedChunk]
    sufficient_evidence: bool
    answer: str
    citations: list[Citation]
    is_refusal: bool


def load_generation_prompt() -> ChatPromptTemplate:
    system = (PROMPT_DIRECTORY / "grounded_system.txt").read_text(encoding="utf-8")
    human = (PROMPT_DIRECTORY / "grounded_human.txt").read_text(encoding="utf-8")
    return ChatPromptTemplate.from_messages([("system", system), ("human", human)])


def load_retrieval_planner_prompt() -> ChatPromptTemplate:
    system = (PROMPT_DIRECTORY / "retrieval_planner_system.txt").read_text(
        encoding="utf-8"
    )
    human = (PROMPT_DIRECTORY / "retrieval_planner_human.txt").read_text(
        encoding="utf-8"
    )
    return ChatPromptTemplate.from_messages([("system", system), ("human", human)])


def build_rag_graph(settings: RAGSettings, store: Any, llm: Any) -> Any:
    """Compile the intentionally small Week 2 LangGraph state flow."""
    structured_llm = llm.with_structured_output(GroundedAnswerDraft)
    generation_chain = load_generation_prompt() | structured_llm
    planner_llm = llm.with_structured_output(RetrievalPlan)
    planner_chain = load_retrieval_planner_prompt() | planner_llm

    def plan_retrieval(state: RAGState) -> RAGState:
        logger.info("LangGraph transition: plan_retrieval")
        plan = planner_chain.invoke(
            {
                "question": state["question"],
                "property_reference": property_reference_from_namespace(
                    state["namespace"]
                )
                or "Not available",
            }
        )
        return {"retrieval_queries": plan.search_queries}

    def retrieve_documents(state: RAGState) -> RAGState:
        logger.info("LangGraph transition: retrieve_documents")
        return {
            "retrieved_chunks": retrieve_chunks(
                store,
                state["question"],
                state["namespace"],
                settings.top_k,
                state.get("retrieval_queries", []),
            )
        }

    def evaluate_retrieval(state: RAGState) -> RAGState:
        logger.info("LangGraph transition: evaluate_retrieval")
        return {
            "sufficient_evidence": has_sufficient_evidence(
                state.get("retrieved_chunks", []), settings.confidence_threshold
            )
        }

    def route_after_evaluation(
        state: RAGState,
    ) -> Literal["generate_answer", "generate_refusal"]:
        return "generate_answer" if state["sufficient_evidence"] else "generate_refusal"

    def generate_answer(state: RAGState) -> RAGState:
        logger.info("LangGraph transition: generate_answer")
        chunks = state["retrieved_chunks"]
        draft = generation_chain.invoke(
            {"question": state["question"], "context": format_context(chunks)}
        )
        citations = citations_from_evidence(draft.evidence_ids, chunks)
        if not citations:
            logger.info("Generation returned no valid supporting evidence; refusing")
            return {"answer": REFUSAL_MESSAGE, "citations": [], "is_refusal": True}
        return {"answer": draft.answer, "citations": citations, "is_refusal": False}

    def generate_refusal(_: RAGState) -> RAGState:
        logger.info("LangGraph transition: generate_refusal")
        return {"answer": REFUSAL_MESSAGE, "citations": [], "is_refusal": True}

    workflow = StateGraph(RAGState)
    workflow.add_node("plan_retrieval", plan_retrieval)
    workflow.add_node("retrieve_documents", retrieve_documents)
    workflow.add_node("evaluate_retrieval", evaluate_retrieval)
    workflow.add_node("generate_answer", generate_answer)
    workflow.add_node("generate_refusal", generate_refusal)
    workflow.add_edge(START, "plan_retrieval")
    workflow.add_edge("plan_retrieval", "retrieve_documents")
    workflow.add_edge("retrieve_documents", "evaluate_retrieval")
    workflow.add_conditional_edges("evaluate_retrieval", route_after_evaluation)
    workflow.add_edge("generate_answer", END)
    workflow.add_edge("generate_refusal", END)
    return workflow.compile()
