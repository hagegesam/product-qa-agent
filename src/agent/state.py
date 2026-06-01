"""LangGraph agent state definition.

Uses TypedDict so LangGraph can track and merge state updates across
nodes. Every field that a node might read or write must be declared here.
"""

from typing import Any, TypedDict


class AgentState(TypedDict, total=False):
    """Typed state flowing through the agent graph.

    Fields:
        query: The user's original question.
        query_type: Classification result: "product", "greeting", or "off_topic".
        retrieved_docs: List of retrieved document chunks from the vector store.
        context: Formatted context string passed to the LLM.
        generation: The LLM-generated answer.
        is_grounded: Whether the answer passed the grounding check.
        unsupported_claims: Claims flagged by the grounding checker.
        retry_count: Number of query rewrite attempts so far.
        trace_id: Unique identifier for end-to-end tracing.
        sources: List of source document filenames cited.
        messages: Conversation messages for potential multi-turn use.
        error: Error message if a node fails gracefully.
    """

    query: str
    query_type: str
    retrieved_docs: list[dict[str, Any]]
    context: str
    generation: str
    is_grounded: bool
    unsupported_claims: list[str]
    retry_count: int
    trace_id: str
    sources: list[str]
    messages: list[dict[str, str]]
    error: str
