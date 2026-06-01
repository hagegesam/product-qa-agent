"""Recursive character text splitter with token-aware sizing.

Splits documents into chunks of approximately 512 tokens with 50 token
overlap. Uses tiktoken for accurate token counting rather than relying
on character heuristics.
"""

from typing import Any

import structlog
import tiktoken

logger = structlog.get_logger(__name__)

# cl100k_base is the tokenizer used by modern models — close enough
# for measuring chunk sizes regardless of the actual embedding model.
_encoder = tiktoken.get_encoding("cl100k_base")

# Separators ordered by preference: split on the most structural
# boundary first, falling back to smaller units.
SEPARATORS = ["\n\n", "\n", ". ", " ", ""]

DEFAULT_CHUNK_SIZE = 512  # tokens
DEFAULT_CHUNK_OVERLAP = 50  # tokens


def _token_length(text: str) -> int:
    """Return the number of tokens in a text string."""
    return len(_encoder.encode(text))


def _split_text(
    text: str,
    separators: list[str],
    chunk_size: int,
    chunk_overlap: int,
) -> list[str]:
    """Recursively split text using the separator hierarchy."""
    if _token_length(text) <= chunk_size:
        return [text.strip()] if text.strip() else []

    # Find the best separator to use
    separator = separators[-1]  # fallback to character-level
    for sep in separators:
        if sep in text:
            separator = sep
            break

    parts = text.split(separator) if separator else list(text)

    chunks: list[str] = []
    current: list[str] = []
    current_len = 0

    for part in parts:
        part_len = _token_length(part)

        if current_len + part_len > chunk_size and current:
            chunk_text = separator.join(current).strip()
            if chunk_text:
                chunks.append(chunk_text)

            # Keep overlap by retaining trailing parts
            overlap_len = 0
            overlap_parts: list[str] = []
            for prev in reversed(current):
                prev_len = _token_length(prev)
                if overlap_len + prev_len > chunk_overlap:
                    break
                overlap_parts.insert(0, prev)
                overlap_len += prev_len

            current = overlap_parts
            current_len = overlap_len

        current.append(part)
        current_len += part_len

    # Flush remaining
    if current:
        chunk_text = separator.join(current).strip()
        if chunk_text:
            # If this last chunk is still too big, recurse with next separator
            if _token_length(chunk_text) > chunk_size:
                remaining_seps = separators[separators.index(separator) + 1 :]
                if remaining_seps:
                    chunks.extend(
                        _split_text(chunk_text, remaining_seps, chunk_size, chunk_overlap)
                    )
                else:
                    chunks.append(chunk_text)
            else:
                chunks.append(chunk_text)

    return chunks


def chunk_document(
    document: dict[str, Any],
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> list[dict[str, Any]]:
    """Split a document into overlapping chunks with metadata.

    Args:
        document: Dict with keys ``content``, ``source``, ``file_type``.
        chunk_size: Target chunk size in tokens.
        chunk_overlap: Number of overlapping tokens between chunks.

    Returns:
        List of chunk dicts with keys: content, source, chunk_index,
        token_count.
    """
    text = document["content"]
    source = document["source"]

    raw_chunks = _split_text(text, SEPARATORS, chunk_size, chunk_overlap)

    chunks = []
    for i, chunk_text in enumerate(raw_chunks):
        chunks.append(
            {
                "content": chunk_text,
                "source": source,
                "chunk_index": i,
                "token_count": _token_length(chunk_text),
            }
        )

    logger.info(
        "document_chunked",
        source=source,
        num_chunks=len(chunks),
        avg_tokens=round(sum(c["token_count"] for c in chunks) / max(len(chunks), 1)),
    )

    return chunks
