"""LangGraph StateGraph definition with conditional routing.

This is the orchestration layer — it wires together the node functions
from nodes.py with conditional edges that implement the branching logic
described in the architecture diagram.
"""

from typing import Any

import structlog
from langgraph.graph import END, StateGraph

from src.agent.nodes import (
    check_grounding,
    classify_query,
    format_output,
    generate,
    grade_documents,
    greeting_response,
    off_topic_response,
    regenerate,
    retrieve_docs,
    rewrite_query,
)
from src.agent.state import AgentState
from src.config import settings
from src.observability.tracer import generate_trace_id

logger = structlog.get_logger(__name__)


# ── Routing functions ────────────────────────────────────────────────


def route_after_classify(state: dict[str, Any]) -> str:
    """Route based on query classification."""
    query_type = state.get("query_type", "product")
    if query_type == "greeting":
        return "greeting_response"
    elif query_type == "off_topic":
        return "off_topic_response"
    return "retrieve"


def route_after_grading(state: dict[str, Any]) -> str:
    """Route based on document relevance grading.

    If fewer than min_relevant_docs pass, attempt a query rewrite
    (up to max_query_rewrites times).
    """
    relevant_docs = state.get("retrieved_docs", [])
    retry_count = state.get("retry_count", 0)

    if len(relevant_docs) >= settings.min_relevant_docs:
        return "generate"

    if retry_count < settings.max_query_rewrites:
        return "rewrite_query"

    # Exhausted retries — generate with whatever we have
    return "generate"


def route_after_grounding(state: dict[str, Any]) -> str:
    """Route based on grounding check result."""
    if state.get("is_grounded", True):
        return "format_output"
    return "regenerate"


# ── Graph construction ───────────────────────────────────────────────


def build_graph() -> StateGraph:
    """Construct and compile the agent graph.

    Returns:
        A compiled LangGraph runnable.
    """
    graph = StateGraph(AgentState)

    # Add all nodes
    graph.add_node("classify_query", classify_query)
    graph.add_node("retrieve", retrieve_docs)
    graph.add_node("grade_documents", grade_documents)
    graph.add_node("generate", generate)
    graph.add_node("check_grounding", check_grounding)
    graph.add_node("regenerate", regenerate)
    graph.add_node("rewrite_query", rewrite_query)
    graph.add_node("greeting_response", greeting_response)
    graph.add_node("off_topic_response", off_topic_response)
    graph.add_node("format_output", format_output)

    # Entry point
    graph.set_entry_point("classify_query")

    # Conditional edge after classification
    graph.add_conditional_edges(
        "classify_query",
        route_after_classify,
        {
            "greeting_response": "greeting_response",
            "off_topic_response": "off_topic_response",
            "retrieve": "retrieve",
        },
    )

    # Greeting / off-topic → END
    graph.add_edge("greeting_response", END)
    graph.add_edge("off_topic_response", END)

    # Retrieval pipeline
    graph.add_edge("retrieve", "grade_documents")

    # Conditional edge after grading
    graph.add_conditional_edges(
        "grade_documents",
        route_after_grading,
        {
            "generate": "generate",
            "rewrite_query": "rewrite_query",
        },
    )

    # Rewrite loops back to retrieve
    graph.add_edge("rewrite_query", "retrieve")

    # Generation → grounding check
    graph.add_edge("generate", "check_grounding")

    # Conditional edge after grounding
    graph.add_conditional_edges(
        "check_grounding",
        route_after_grounding,
        {
            "format_output": "format_output",
            "regenerate": "regenerate",
        },
    )

    # Regenerate → format output (no second grounding check)
    graph.add_edge("regenerate", "format_output")

    # Format output → END
    graph.add_edge("format_output", END)

    return graph.compile()


# Module-level compiled graph
agent_graph = build_graph()


def run_agent(query: str, trace_id: str | None = None) -> dict[str, Any]:
    """Execute the agent graph for a single query.

    Args:
        query: The user's question.
        trace_id: Optional trace ID. Generated if not provided.

    Returns:
        The final agent state containing generation, sources, etc.
    """
    trace_id = trace_id or generate_trace_id()

    initial_state: dict[str, Any] = {
        "query": query,
        "query_type": "",
        "retrieved_docs": [],
        "context": "",
        "generation": "",
        "is_grounded": False,
        "unsupported_claims": [],
        "retry_count": 0,
        "trace_id": trace_id,
        "sources": [],
        "messages": [],
        "error": "",
    }

    logger.info("agent_run_start", trace_id=trace_id, query=query)

    result = agent_graph.invoke(initial_state)

    logger.info(
        "agent_run_end",
        trace_id=trace_id,
        query_type=result.get("query_type"),
        sources=result.get("sources"),
    )

    return result
