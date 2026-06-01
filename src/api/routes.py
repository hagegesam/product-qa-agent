"""API route handlers.

Thin layer between HTTP and the agent/ingestion logic. Each handler
validates input via Pydantic, delegates to the appropriate module,
and returns a typed response.
"""

import time
from pathlib import Path

import structlog
from fastapi import APIRouter, HTTPException

from src.agent.graph import run_agent
from src.api.schemas import (
    AskRequest,
    AskResponse,
    HealthResponse,
    IngestRequest,
    IngestResponse,
)
from src.ingestion.chunker import chunk_document
from src.ingestion.embedder import get_collection, upsert_chunks
from src.ingestion.loader import load_directory
from src.observability.metrics import compute_metrics
from src.observability.tracer import generate_trace_id, get_trace

logger = structlog.get_logger(__name__)

router = APIRouter()


@router.post("/ask", response_model=AskResponse)
async def ask(request: AskRequest) -> AskResponse:
    """Answer a product question using the RAG agent pipeline."""
    trace_id = generate_trace_id()
    start = time.perf_counter()

    try:
        result = run_agent(query=request.question, trace_id=trace_id)
    except Exception as exc:
        logger.exception("agent_error", trace_id=trace_id)
        raise HTTPException(status_code=500, detail=f"Agent error: {exc}") from exc

    latency_ms = (time.perf_counter() - start) * 1000

    return AskResponse(
        answer=result.get("generation", "Unable to generate an answer."),
        sources=result.get("sources", []),
        trace_id=trace_id,
        latency_ms=round(latency_ms, 2),
        query_type=result.get("query_type", "unknown"),
    )


@router.post("/ingest", response_model=IngestResponse)
async def ingest(request: IngestRequest) -> IngestResponse:
    """Ingest documents from a directory into the vector store."""
    source_path = Path(request.source_dir)

    if not source_path.exists():
        raise HTTPException(
            status_code=400,
            detail=f"Directory not found: {request.source_dir}",
        )

    documents = load_directory(source_path)

    all_chunks = []
    for doc in documents:
        chunks = chunk_document(doc)
        all_chunks.extend(chunks)

    upserted = upsert_chunks(all_chunks)

    return IngestResponse(
        documents_loaded=len(documents),
        chunks_created=len(all_chunks),
        chunks_upserted=upserted,
    )


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """Health check with ChromaDB status."""
    try:
        collection = get_collection()
        return HealthResponse(
            status="ok",
            chroma_collection=collection.name,
            document_count=collection.count(),
        )
    except Exception as exc:
        logger.exception("health_check_error")
        return HealthResponse(status=f"degraded: {exc}")


@router.get("/metrics")
async def metrics() -> dict:
    """Return aggregate observability metrics."""
    return compute_metrics()


@router.get("/traces/{trace_id}")
async def get_trace_detail(trace_id: str) -> dict:
    """Return all spans for a given trace ID."""
    spans = get_trace(trace_id)
    if not spans:
        raise HTTPException(status_code=404, detail="Trace not found")
    return {"trace_id": trace_id, "spans": spans}
