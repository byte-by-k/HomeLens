"""Configurable OpenAI-compatible model providers."""

from langchain_openai import ChatOpenAI, OpenAIEmbeddings

from rag.config import RAGSettings


def create_chat_model(settings: RAGSettings) -> ChatOpenAI:
    options: dict[str, object] = {
        "api_key": settings.openai_api_key,
        "model": settings.llm_model,
        "temperature": 0,
        "timeout": 45,
        "max_retries": 2,
    }
    if settings.openai_base_url:
        options["base_url"] = settings.openai_base_url
    return ChatOpenAI(**options)  # type: ignore[arg-type]


def create_embeddings(settings: RAGSettings) -> OpenAIEmbeddings:
    options: dict[str, object] = {
        "api_key": settings.openai_api_key,
        "model": settings.embedding_model,
        "request_timeout": 45,
        "max_retries": 2,
    }
    if settings.openai_base_url:
        options["base_url"] = settings.openai_base_url
    return OpenAIEmbeddings(**options)  # type: ignore[arg-type]
