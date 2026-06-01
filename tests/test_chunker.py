"""Tests for the recursive character text chunker."""

import pytest

from src.ingestion.chunker import DEFAULT_CHUNK_OVERLAP, DEFAULT_CHUNK_SIZE, chunk_document


@pytest.fixture
def sample_document() -> dict:
    return {
        "content": "# Title\n\nFirst paragraph with some content.\n\n"
        "Second paragraph with more content.\n\n"
        "Third paragraph with even more content.",
        "source": "test.md",
        "file_type": "md",
    }


@pytest.fixture
def long_document() -> dict:
    # Create a document that will require multiple chunks
    paragraphs = [f"Paragraph {i}. " + "word " * 100 for i in range(20)]
    return {
        "content": "\n\n".join(paragraphs),
        "source": "long.md",
        "file_type": "md",
    }


class TestChunkDocument:
    def test_short_document_single_chunk(self, sample_document: dict) -> None:
        chunks = chunk_document(sample_document)
        assert len(chunks) == 1
        assert chunks[0]["source"] == "test.md"
        assert chunks[0]["chunk_index"] == 0
        assert chunks[0]["token_count"] > 0

    def test_long_document_multiple_chunks(self, long_document: dict) -> None:
        chunks = chunk_document(long_document)
        assert len(chunks) > 1

        for i, chunk in enumerate(chunks):
            assert chunk["source"] == "long.md"
            assert chunk["chunk_index"] == i
            assert chunk["token_count"] > 0
            assert chunk["token_count"] <= DEFAULT_CHUNK_SIZE + 50  # allow small overflow

    def test_chunk_metadata(self, sample_document: dict) -> None:
        chunks = chunk_document(sample_document)
        for chunk in chunks:
            assert "content" in chunk
            assert "source" in chunk
            assert "chunk_index" in chunk
            assert "token_count" in chunk

    def test_empty_document(self) -> None:
        doc = {"content": "", "source": "empty.md", "file_type": "md"}
        chunks = chunk_document(doc)
        assert len(chunks) == 0

    def test_custom_chunk_size(self, long_document: dict) -> None:
        small_chunks = chunk_document(long_document, chunk_size=128, chunk_overlap=20)
        large_chunks = chunk_document(long_document, chunk_size=1024, chunk_overlap=50)
        assert len(small_chunks) > len(large_chunks)

    def test_no_empty_chunks(self, long_document: dict) -> None:
        chunks = chunk_document(long_document)
        for chunk in chunks:
            assert chunk["content"].strip() != ""
