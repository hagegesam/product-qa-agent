"""Tests for the ChromaDB retriever."""

import pytest

from src.ingestion.embedder import get_collection, upsert_chunks
from src.retrieval.context_builder import build_context, extract_sources
from src.retrieval.retriever import retrieve


@pytest.fixture(autouse=True)
def clean_collection():
    """Reset the ChromaDB collection before each test."""
    collection = get_collection()
    # Delete all existing documents
    existing = collection.get()
    if existing["ids"]:
        collection.delete(ids=existing["ids"])
    yield
    # Clean up after
    existing = collection.get()
    if existing["ids"]:
        collection.delete(ids=existing["ids"])


@pytest.fixture
def sample_chunks() -> list[dict]:
    return [
        {
            "content": "Nexus API supports OAuth 2.0 with PKCE for authentication.",
            "source": "auth.md",
            "chunk_index": 0,
            "token_count": 12,
        },
        {
            "content": "Rate limits are enforced per API key. Pro plan allows 200 req/s.",
            "source": "rate-limits.md",
            "chunk_index": 0,
            "token_count": 15,
        },
        {
            "content": "Webhooks deliver real-time notifications when events occur.",
            "source": "webhooks.md",
            "chunk_index": 0,
            "token_count": 10,
        },
    ]


class TestRetriever:
    def test_retrieve_returns_results(self, sample_chunks: list[dict]) -> None:
        upsert_chunks(sample_chunks)
        results = retrieve("How does authentication work?", top_k=2)
        assert len(results) > 0
        assert len(results) <= 2

    def test_retrieve_result_structure(self, sample_chunks: list[dict]) -> None:
        upsert_chunks(sample_chunks)
        results = retrieve("rate limits")
        assert len(results) > 0
        result = results[0]
        assert "content" in result
        assert "source" in result
        assert "score" in result
        assert "metadata" in result
        assert 0 <= result["score"] <= 1

    def test_retrieve_relevance_ordering(self, sample_chunks: list[dict]) -> None:
        upsert_chunks(sample_chunks)
        results = retrieve("OAuth authentication")
        # The auth chunk should score highest
        assert results[0]["source"] == "auth.md"

    def test_retrieve_source_filter(self, sample_chunks: list[dict]) -> None:
        upsert_chunks(sample_chunks)
        results = retrieve("API features", source_filter="webhooks.md")
        for r in results:
            assert r["source"] == "webhooks.md"

    def test_retrieve_empty_collection(self) -> None:
        results = retrieve("anything")
        assert results == []


class TestContextBuilder:
    def test_build_context_formats_correctly(self) -> None:
        docs = [
            {"content": "Doc 1 content", "source": "a.md", "score": 0.95},
            {"content": "Doc 2 content", "source": "b.md", "score": 0.80},
        ]
        context = build_context(docs)
        assert "Document 1" in context
        assert "Document 2" in context
        assert "a.md" in context
        assert "Doc 1 content" in context

    def test_build_context_empty(self) -> None:
        context = build_context([])
        assert "No relevant documents" in context

    def test_extract_sources_dedup(self) -> None:
        docs = [
            {"source": "a.md"},
            {"source": "b.md"},
            {"source": "a.md"},
        ]
        sources = extract_sources(docs)
        assert sources == ["a.md", "b.md"]
