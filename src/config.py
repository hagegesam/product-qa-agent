"""Centralized configuration via Pydantic BaseSettings.

Reads from environment variables and .env files. Every tunable knob lives here
so nothing is scattered across modules.
"""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- Anthropic ---
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-4-20250514"

    # --- ChromaDB ---
    chroma_persist_dir: str = "./chroma_data"
    chroma_collection_name: str = "product_docs"

    # --- Embeddings ---
    embedding_model: str = "all-MiniLM-L6-v2"

    # --- Retrieval ---
    retrieval_top_k: int = 5
    min_relevant_docs: int = 2
    max_query_rewrites: int = 1

    # --- Observability ---
    log_level: str = "INFO"
    langsmith_api_key: str = ""
    langsmith_project: str = "product-qa-agent"

    # --- Paths ---
    data_dir: Path = Path("data/sample_docs")


settings = Settings()
