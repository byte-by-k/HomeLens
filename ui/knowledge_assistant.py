"""Streamlit page for the Week 2 Property Knowledge Assistant."""

from __future__ import annotations

import logging
import uuid

import streamlit as st
from openai import APIConnectionError, APITimeoutError, AuthenticationError, RateLimitError

from rag.config import RAGSettings
from rag.models import KnowledgeAnswer
from rag.service import PropertyKnowledgeService, UploadedDocument
from rag.vector_store import build_namespace

logger = logging.getLogger(__name__)


@st.cache_resource(show_spinner=False)
def get_knowledge_service() -> PropertyKnowledgeService:
    settings = RAGSettings.from_env()
    return PropertyKnowledgeService(settings)


def _real_property_namespaces(namespace_counts: dict[str, int]) -> dict[str, int]:
    """Hide troubleshooting namespaces from the buyer-facing selector."""
    return {
        name: count
        for name, count in namespace_counts.items()
        if "diagnostic" not in name.lower()
    }


def _discover_property_knowledge_bases() -> dict[str, int]:
    available = _real_property_namespaces(
        get_knowledge_service().list_namespaces()
    )
    st.session_state["rag_available_namespaces"] = available
    if len(available) == 1 and "rag_namespace" not in st.session_state:
        st.session_state["rag_namespace"] = next(iter(available))
        st.session_state.setdefault("rag_chat_history", [])
        st.session_state["rag_auto_connected"] = True
    return available


def _display_answer(result: KnowledgeAnswer) -> None:
    if result.is_refusal:
        st.warning(result.answer)
    else:
        st.markdown(result.answer)
    if result.citations:
        st.markdown("**Sources:**")
        for citation in result.citations:
            st.markdown(f"- {citation.source} — Page {citation.page}")
    with st.expander("Retrieved evidence", expanded=False):
        for chunk in result.retrieved_chunks:
            st.caption(
                f"{chunk.evidence_id} · {chunk.source} · Page {chunk.page} · "
                f"Similarity {chunk.score:.3f}"
            )
            st.write(chunk.text)
            st.divider()


def render_property_knowledge_assistant() -> None:
    st.title("HomeLens Property Knowledge Assistant")
    st.write(
        "Upload property PDFs and ask questions grounded only in those documents. "
        "Answers include document and page citations."
    )
    st.info(
        "Week 2 RAG feature: PDFs are embedded with OpenAI and stored in your "
        "configured Pinecone index. Do not upload documents you are not authorized to process."
    )

    if (
        "rag_namespace" not in st.session_state
        and not st.session_state.get("rag_namespace_discovery_attempted")
    ):
        try:
            _discover_property_knowledge_bases()
        except Exception:
            logger.info("Automatic Pinecone namespace discovery was unavailable")
        finally:
            st.session_state["rag_namespace_discovery_attempted"] = True

    if st.session_state.pop("rag_auto_connected", False):
        st.success("Automatically connected to your existing property knowledge base.")

    with st.expander("Select Existing Property Knowledge Base", expanded=False):
        st.caption(
            "A property knowledge base is the complete group of PDFs previously "
            "indexed for one property. Selecting it does not upload or embed files again."
        )
        if st.button("Refresh Property List", key="rag_find_namespaces"):
            try:
                _discover_property_knowledge_bases()
            except Exception:
                logger.exception("Could not list Pinecone namespaces")
                st.error("Could not read existing property knowledge bases from Pinecone.")

        available = st.session_state.get("rag_available_namespaces", {})
        if len(available) > 1:
            selected_namespace = st.selectbox(
                "Property knowledge base",
                options=sorted(available),
                format_func=lambda name: f"{name} ({available[name]} chunks)",
                key="rag_existing_namespace",
            )
            if st.button("Connect", key="rag_connect_namespace", type="primary"):
                st.session_state["rag_namespace"] = selected_namespace
                st.session_state["rag_chat_history"] = []
                st.session_state.pop("rag_ingestion_result", None)
                st.success("Connected. You can ask questions below without re-uploading.")
        elif len(available) == 1:
            name = next(iter(available))
            st.success(f"Available: {name} ({available[name]} chunks)")
        elif "rag_available_namespaces" in st.session_state:
            st.info("No existing property knowledge bases were found.")

    if st.session_state.get("rag_namespace"):
        st.caption(f"Connected property knowledge base: `{st.session_state['rag_namespace']}`")

    session_token = st.session_state.setdefault("rag_session_token", uuid.uuid4().hex[:12])
    property_reference = st.text_input(
        "Property reference",
        key="rag_property_reference",
        placeholder="Example: 123 Main Street",
        help="Used to isolate this property's documents in a Pinecone namespace.",
    )
    uploads = st.file_uploader(
        "Property documents (PDF only)",
        type=["pdf"],
        accept_multiple_files=True,
        key="rag_uploads",
    )
    if uploads:
        for upload in uploads:
            st.caption(f"Ready: {upload.name}")

    if st.button("Ingest Documents", type="primary", disabled=not uploads):
        if not property_reference.strip():
            st.error("Enter a property reference before ingestion.")
        else:
            try:
                service = get_knowledge_service()
                namespace = build_namespace(
                    service.settings.namespace_prefix,
                    f"{session_token}-{property_reference}",
                )
                with st.spinner("Extracting, chunking, embedding, and indexing PDFs..."):
                    service.validate_connections()
                    result = service.ingest(
                        [UploadedDocument(item.name, item.getvalue()) for item in uploads],
                        namespace,
                        replace_existing=True,
                    )
                st.session_state["rag_namespace"] = namespace
                st.session_state["rag_ingestion_result"] = result
                st.session_state["rag_chat_history"] = []
            except ValueError as exc:
                st.error(str(exc))
            except AuthenticationError:
                st.error("OpenAI authentication failed. Check OPENAI_API_KEY.")
            except RateLimitError:
                st.error("The OpenAI rate limit was reached. Wait briefly and try again.")
            except (APITimeoutError, APIConnectionError):
                st.error("The embedding service could not be reached. Please try again.")
            except Exception:
                logger.exception("Property-document ingestion failed")
                st.error(
                    "Document ingestion failed. Check the PDF, Pinecone index settings, "
                    "and provider credentials."
                )

    ingestion = st.session_state.get("rag_ingestion_result")
    if ingestion:
        st.success(
            f"Indexed {ingestion.total_chunks} chunks from "
            f"{ingestion.total_pages} searchable pages."
        )
        st.caption(f"Evaluation namespace: `{ingestion.namespace}`")
        for item in ingestion.files:
            st.caption(
                f"{item.filename}: {item.pages_extracted} pages, "
                f"{item.chunks_created} chunks"
            )

    st.divider()
    st.header("Ask HomeLens")
    history = st.session_state.setdefault("rag_chat_history", [])
    for entry in history:
        with st.chat_message("user"):
            st.write(entry["question"])
        with st.chat_message("assistant"):
            _display_answer(entry["result"])

    question = st.chat_input(
        "Ask about the roof, repairs, HOA rules, taxes, or other document facts",
        disabled="rag_namespace" not in st.session_state,
    )
    if question:
        with st.chat_message("user"):
            st.write(question)
        try:
            with st.chat_message("assistant"):
                with st.spinner("Searching the uploaded documents..."):
                    result = get_knowledge_service().ask(
                        question, st.session_state["rag_namespace"]
                    )
                _display_answer(result)
            history.append({"question": question, "result": result})
        except AuthenticationError:
            st.error("OpenAI authentication failed. Check OPENAI_API_KEY.")
        except RateLimitError:
            st.error("The OpenAI rate limit was reached. Wait briefly and try again.")
        except (APITimeoutError, APIConnectionError):
            st.error("The AI service could not be reached. Please try again.")
        except Exception:
            logger.exception("Property knowledge question failed")
            st.error("The question could not be completed. Check provider configuration.")
