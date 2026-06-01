#!/usr/bin/env python3
"""CLI script to ingest documents into the vector store.

Usage:
    python scripts/ingest.py --source data/sample_docs/
"""

import argparse
import sys
from pathlib import Path

# Allow running from project root
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.ingestion.chunker import chunk_document
from src.ingestion.embedder import upsert_chunks
from src.ingestion.loader import load_directory


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest documents into ChromaDB")
    parser.add_argument(
        "--source",
        type=str,
        default="data/sample_docs",
        help="Path to the directory of documents to ingest",
    )
    args = parser.parse_args()

    source_path = Path(args.source)
    if not source_path.exists():
        print(f"Error: Directory not found: {source_path}")
        sys.exit(1)

    print(f"Loading documents from {source_path}...")
    documents = load_directory(source_path)
    print(f"  Loaded {len(documents)} documents")

    all_chunks = []
    for doc in documents:
        chunks = chunk_document(doc)
        all_chunks.extend(chunks)
        print(f"  {doc['source']}: {len(chunks)} chunks")

    print(f"\nTotal chunks: {len(all_chunks)}")
    print("Embedding and upserting into ChromaDB...")

    upserted = upsert_chunks(all_chunks)
    print(f"Done! {upserted} chunks upserted.")


if __name__ == "__main__":
    main()
