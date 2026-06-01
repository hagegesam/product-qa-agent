"""ChromaDB-backed retriever with metadata filtering.

Queries the vector store for the top-k most relevant chunks given a
query string. Supports optional filtering by source document.
"""

from typing import Any

import structlog

from src.config import settings
from src.ingestion.embedder import get_collection, get_embedding_model

logger = structlog.get_logger(__name__)


def retrieve(
    query: str,
    *,
    top_k: int | None = None,
    source_filter: str | None = None,
) -> list[dict[str, Any]]:
    """Query ChromaDB for relevant document chunks.

    Args:
        query: The search query text.
        top_k: Number of results to return (default from settings).
        source_filter: If set, only return chunks from this source file.

    Returns:
        List of result dicts with keys: content, source, score, metadata.
        Results are sorted by relevance (highest score first).
    """
    top_k = top_k or settings.retrieval_top_k
    collection = get_collection()
    model = get_embedding_model()

    query_embedding = model.encode([query], show_progress_bar=False).tolist()[0]

    where_filter = None
    if source_filter:
        where_filter = {"source": source_filter}

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        where=where_filter,
        include=["documents", "metadatas", "distances"],
    )

    documents = results["documents"][0] if results["documents"] else []
    metadatas = results["metadatas"][0] if results["metadatas"] else []
    distances = results["distances"][0] if results["distances"] else []

    retrieved: list[dict[str, Any]] = []
    for doc, meta, dist in zip(documents, metadatas, distances):
        # ChromaDB cosine distance: 0 = identical, 2 = opposite
        # Convert to similarity score: 1 - (distance / 2)
        score = 1 - (dist / 2)
        retrieved.append(
            {
                "content": doc,
                "source": meta.get("source", "unknown"),
                "score": round(score, 4),
                "metadata": meta,
            }
        )

    logger.info(
        "retrieval_complete",
        query_len=len(query),
        results=len(retrieved),
        top_score=retrieved[0]["score"] if retrieved else 0,
    )

    return retrieved
