import pytest
from langchain_core.prompts import ChatPromptTemplate
from pydantic import ValidationError

from rag.graph import load_retrieval_planner_prompt
from rag.models import RetrievalPlan


def test_retrieval_plan_requires_one_to_six_queries() -> None:
    with pytest.raises(ValidationError):
        RetrievalPlan(search_queries=[])
    with pytest.raises(ValidationError):
        RetrievalPlan(search_queries=[f"query {number}" for number in range(7)])


def test_external_planner_prompt_preserves_question_and_property_reference() -> None:
    prompt = load_retrieval_planner_prompt()
    assert isinstance(prompt, ChatPromptTemplate)
    rendered = prompt.invoke(
        {
            "question": "How is the assessed value divided?",
            "property_reference": "56 Chesapeake Road",
        }
    ).to_string()
    assert "How is the assessed value divided?" in rendered
    assert "56 Chesapeake Road" in rendered
    assert "Do not answer the question" in rendered
