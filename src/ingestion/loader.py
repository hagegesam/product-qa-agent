"""Document loaders for markdown and PDF files.

Loads raw text from supported file formats and returns a list of
Document dicts with content and metadata for downstream chunking.
"""

from pathlib import Path
from typing import Any

import structlog

logger = structlog.get_logger(__name__)

Document = dict[str, Any]

SUPPORTED_EXTENSIONS = {".md", ".markdown", ".txt", ".pdf"}


def load_markdown(file_path: Path) -> str:
    """Read a markdown/text file and return its content."""
    return file_path.read_text(encoding="utf-8")


def load_pdf(file_path: Path) -> str:
    """Extract text from a PDF using PyMuPDF."""
    import fitz  # PyMuPDF

    text_parts: list[str] = []
    with fitz.open(file_path) as doc:
        for page in doc:
            text_parts.append(page.get_text())
    return "\n".join(text_parts)


def load_file(file_path: Path) -> Document:
    """Load a single file and return a Document dict.

    Args:
        file_path: Path to the file to load.

    Returns:
        Dict with keys: content, source, file_type.

    Raises:
        ValueError: If file type is not supported.
    """
    suffix = file_path.suffix.lower()

    if suffix not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file type '{suffix}'. "
            f"Supported: {SUPPORTED_EXTENSIONS}"
        )

    if suffix == ".pdf":
        content = load_pdf(file_path)
    else:
        content = load_markdown(file_path)

    logger.info("file_loaded", source=file_path.name, chars=len(content))

    return {
        "content": content,
        "source": file_path.name,
        "file_type": suffix.lstrip("."),
    }


def load_directory(directory: Path) -> list[Document]:
    """Load all supported files from a directory.

    Args:
        directory: Path to scan for documents.

    Returns:
        List of Document dicts.

    Raises:
        FileNotFoundError: If directory does not exist.
    """
    if not directory.exists():
        raise FileNotFoundError(f"Directory not found: {directory}")

    documents: list[Document] = []

    for file_path in sorted(directory.iterdir()):
        if file_path.suffix.lower() in SUPPORTED_EXTENSIONS:
            try:
                doc = load_file(file_path)
                documents.append(doc)
            except Exception:
                logger.exception("file_load_error", source=file_path.name)

    logger.info("directory_loaded", count=len(documents), path=str(directory))
    return documents
