"""Format retrieved chunks into an LLM-ready context string.

Takes the raw retriever output and builds a structured context block
that the generator prompt can consume.
"""

from typing import Any


def build_context(retrieved_docs: list[dict[str, Any]]) -> str:
    """Format retrieved document chunks into a context string for the LLM.

    Each chunk is wrapped with its source and relevance score so the
    LLM can weigh and cite information appropriately.

    Args:
        retrieved_docs: List of retriever result dicts with keys
            content, source, score.

    Returns:
        Formatted context string ready for prompt injection.
    """
    if not retrieved_docs:
        return "No relevant documents found."

    sections: list[str] = []

    for i, doc in enumerate(retrieved_docs, 1):
        source = doc.get("source", "unknown")
        score = doc.get("score", 0)
        content = doc["content"]

        section = (
            f"--- Document {i} [source: {source}, relevance: {score:.2f}] ---\n"
            f"{content}\n"
        )
        sections.append(section)

    return "\n".join(sections)


def extract_sources(retrieved_docs: list[dict[str, Any]]) -> list[str]:
    """Extract unique source filenames from retrieved documents.

    Args:
        retrieved_docs: List of retriever result dicts.

    Returns:
        Deduplicated list of source filenames.
    """
    seen: set[str] = set()
    sources: list[str] = []
    for doc in retrieved_docs:
        src = doc.get("source", "unknown")
        if src not in seen:
            seen.add(src)
            sources.append(src)
    return sources
