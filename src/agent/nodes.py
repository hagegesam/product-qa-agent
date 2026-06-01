"""Node functions for the LangGraph agent.

Each function takes the full AgentState and returns a partial state
update dict. Nodes are decorated with @trace for observability.
"""

import json
from typing import Any

import structlog

from src.config import settings
from src.llm.client import call_llm
from src.llm.prompts import (
    CLASSIFIER_PROMPT,
    GENERATOR_PROMPT,
    GENERATOR_STRICT_PROMPT,
    GRADER_PROMPT,
    GROUNDING_CHECK_PROMPT,
    REWRITE_PROMPT,
)
from src.observability.tracer import trace
from src.retrieval.context_builder import build_context, extract_sources
from src.retrieval.retriever import retrieve

logger = structlog.get_logger(__name__)


def _parse_json(text: str) -> dict[str, Any]:
    """Best-effort JSON parse from LLM output.

    Handles cases where the LLM wraps JSON in markdown fences.
    """
    cleaned = text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.split("\n")
        cleaned = "\n".join(lines[1:])
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
    return json.loads(cleaned)


@trace("classify_query")
def classify_query(state: dict[str, Any]) -> dict[str, Any]:
    """Classify the user query as product, greeting, or off_topic."""
    query = state["query"]

    response = call_llm(
        system_prompt=CLASSIFIER_PROMPT,
        user_message=query,
        max_tokens=128,
    )

    try:
        result = _parse_json(response)
        query_type = result.get("query_type", "product")
    except (json.JSONDecodeError, KeyError):
        logger.warning("classifier_parse_error", raw=response)
        query_type = "product"  # safe fallback

    logger.info("query_classified", query_type=query_type)
    return {"query_type": query_type}


@trace("retrieve")
def retrieve_docs(state: dict[str, Any]) -> dict[str, Any]:
    """Retrieve relevant documents from the vector store."""
    query = state["query"]
    docs = retrieve(query)
    return {"retrieved_docs": docs}


@trace("grade_documents")
def grade_documents(state: dict[str, Any]) -> dict[str, Any]:
    """Grade each retrieved document for relevance to the query.

    Filters out documents the LLM deems irrelevant. Updates
    retrieved_docs to only include relevant ones.
    """
    query = state["query"]
    docs = state.get("retrieved_docs", [])
    relevant_docs: list[dict[str, Any]] = []

    for doc in docs:
        user_msg = (
            f"Question: {query}\n\n"
            f"Document chunk:\n{doc['content']}"
        )

        response = call_llm(
            system_prompt=GRADER_PROMPT,
            user_message=user_msg,
            max_tokens=128,
        )

        try:
            result = _parse_json(response)
            if result.get("relevant", False):
                relevant_docs.append(doc)
        except json.JSONDecodeError:
            logger.warning("grader_parse_error", raw=response)
            # Keep the doc on parse failure — better safe than sorry
            relevant_docs.append(doc)

    logger.info(
        "documents_graded",
        total=len(docs),
        relevant=len(relevant_docs),
    )

    context = build_context(relevant_docs)
    sources = extract_sources(relevant_docs)

    return {
        "retrieved_docs": relevant_docs,
        "context": context,
        "sources": sources,
    }


@trace("generate")
def generate(state: dict[str, Any]) -> dict[str, Any]:
    """Generate an answer from the graded context."""
    query = state["query"]
    context = state.get("context", "No context available.")

    prompt = GENERATOR_PROMPT.format(context=context)

    response = call_llm(
        system_prompt=prompt,
        user_message=query,
    )

    return {"generation": response}


@trace("check_grounding")
def check_grounding(state: dict[str, Any]) -> dict[str, Any]:
    """Verify the generated answer is grounded in the context."""
    generation = state["generation"]
    context = state.get("context", "")

    user_msg = (
        f"Context documents:\n{context}\n\n"
        f"AI-generated answer:\n{generation}"
    )

    response = call_llm(
        system_prompt=GROUNDING_CHECK_PROMPT,
        user_message=user_msg,
        max_tokens=512,
    )

    try:
        result = _parse_json(response)
        is_grounded = result.get("grounded", True)
        unsupported = result.get("unsupported_claims", [])
    except json.JSONDecodeError:
        logger.warning("grounding_parse_error", raw=response)
        is_grounded = True
        unsupported = []

    logger.info(
        "grounding_checked",
        is_grounded=is_grounded,
        unsupported_count=len(unsupported),
    )

    return {
        "is_grounded": is_grounded,
        "unsupported_claims": unsupported,
    }


@trace("regenerate")
def regenerate(state: dict[str, Any]) -> dict[str, Any]:
    """Regenerate with a stricter prompt after grounding failure."""
    query = state["query"]
    context = state.get("context", "No context available.")

    prompt = GENERATOR_STRICT_PROMPT.format(context=context)

    response = call_llm(
        system_prompt=prompt,
        user_message=query,
    )

    return {"generation": response, "is_grounded": True}


@trace("rewrite_query")
def rewrite_query(state: dict[str, Any]) -> dict[str, Any]:
    """Rewrite the query to improve retrieval results."""
    query = state["query"]

    rewritten = call_llm(
        system_prompt=REWRITE_PROMPT,
        user_message=query,
        max_tokens=256,
    )

    retry_count = state.get("retry_count", 0) + 1

    logger.info(
        "query_rewritten",
        original=query,
        rewritten=rewritten,
        retry_count=retry_count,
    )

    return {"query": rewritten, "retry_count": retry_count}


@trace("greeting_response")
def greeting_response(state: dict[str, Any]) -> dict[str, Any]:
    """Return a friendly greeting."""
    return {
        "generation": (
            "Hello! I'm the Nexus API documentation assistant. "
            "I can help you with questions about Nexus API features, "
            "authentication, rate limits, webhooks, error codes, and pricing. "
            "What would you like to know?"
        ),
        "sources": [],
    }


@trace("off_topic_response")
def off_topic_response(state: dict[str, Any]) -> dict[str, Any]:
    """Return a polite off-topic redirect."""
    return {
        "generation": (
            "I'm specifically designed to answer questions about "
            "Nexus API. I can help with topics like getting started, "
            "authentication, rate limits, webhooks, error codes, and "
            "pricing. Could you rephrase your question to be about "
            "Nexus API?"
        ),
        "sources": [],
    }


@trace("format_output")
def format_output(state: dict[str, Any]) -> dict[str, Any]:
    """Final formatting — passthrough for now, but a hook for future enrichment."""
    return {
        "generation": state.get("generation", ""),
        "sources": state.get("sources", []),
    }
