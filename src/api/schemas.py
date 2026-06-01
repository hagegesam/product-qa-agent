"""Pydantic request/response models for the API layer."""

from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    """Request body for the /ask endpoint."""

    question: str = Field(..., min_length=1, max_length=2000, description="The user's question.")
    source_filter: str | None = Field(
        None,
        description="Optional: restrict retrieval to a specific source file.",
    )


class AskResponse(BaseModel):
    """Response body for the /ask endpoint."""

    answer: str = Field(..., description="The generated answer.")
    sources: list[str] = Field(default_factory=list, description="Source documents cited.")
    trace_id: str = Field(..., description="Trace ID for debugging and observability.")
    latency_ms: float = Field(..., description="End-to-end latency in milliseconds.")
    query_type: str = Field("product", description="Classified query type.")


class IngestRequest(BaseModel):
    """Request body for the /ingest endpoint."""

    source_dir: str = Field(
        "data/sample_docs",
        description="Path to the directory of documents to ingest.",
    )


class IngestResponse(BaseModel):
    """Response body for the /ingest endpoint."""

    documents_loaded: int
    chunks_created: int
    chunks_upserted: int


class HealthResponse(BaseModel):
    """Response body for the /health endpoint."""

    status: str = "ok"
    chroma_collection: str = ""
    document_count: int = 0
