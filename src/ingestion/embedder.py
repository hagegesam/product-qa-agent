"""Embed document chunks and upsert into ChromaDB.

Uses sentence-transformers for local embedding (no API key needed)
and ChromaDB with persistence for vector storage.
"""

from __future__ import annotations

from typing import Any

import chromadb
import structlog
from sentence_transformers import SentenceTransformer

from src.config import settings

logger = structlog.get_logger(__name__)

_model: SentenceTransformer | None = None
_chroma_client: chromadb.PersistentClient | None = None


def get_embedding_model() -> SentenceTransformer:
    """Return the singleton sentence-transformers model."""
    global _model
    if _model is None:
        logger.info("loading_embedding_model", model=settings.embedding_model)
        _model = SentenceTransformer(settings.embedding_model)
    return _model


def get_chroma_client() -> chromadb.PersistentClient:
    """Return the singleton ChromaDB persistent client."""
    global _chroma_client
    if _chroma_client is None:
        _chroma_client = chromadb.PersistentClient(path=settings.chroma_persist_dir)
    return _chroma_client


def get_collection() -> chromadb.Collection:
    """Get or create the ChromaDB collection."""
    client = get_chroma_client()
    return client.get_or_create_collection(
        name=settings.chroma_collection_name,
        metadata={"hnsw:space": "cosine"},
    )


def embed_chunks(chunks: list[dict[str, Any]]) -> list[list[float]]:
    """Generate embeddings for a list of text chunks.

    Args:
        chunks: List of chunk dicts with a ``content`` key.

    Returns:
        List of embedding vectors.
    """
    model = get_embedding_model()
    texts = [chunk["content"] for chunk in chunks]
    embeddings = model.encode(texts, show_progress_bar=False).tolist()
    logger.info("chunks_embedded", count=len(embeddings))
    return embeddings


def upsert_chunks(chunks: list[dict[str, Any]]) -> int:
    """Embed chunks and upsert into ChromaDB.

    Each chunk is stored with its embedding, content, and metadata
    (source file, chunk index, token count).

    Args:
        chunks: List of chunk dicts from the chunker.

    Returns:
        Number of chunks upserted.
    """
    if not chunks:
        return 0

    collection = get_collection()
    embeddings = embed_chunks(chunks)

    ids = [f"{c['source']}::chunk_{c['chunk_index']}" for c in chunks]
    documents = [c["content"] for c in chunks]
    metadatas = [
        {
            "source": c["source"],
            "chunk_index": c["chunk_index"],
            "token_count": c["token_count"],
        }
        for c in chunks
    ]

    collection.upsert(
        ids=ids,
        embeddings=embeddings,
        documents=documents,
        metadatas=metadatas,
    )

    logger.info(
        "chunks_upserted",
        count=len(chunks),
        collection=settings.chroma_collection_name,
    )

    return len(chunks)
