"""FastAPI application entry point.

Uses the lifespan context manager to initialize ChromaDB and the
embedding model at startup, avoiding cold-start latency on the
first request.
"""

from dotenv import load_dotenv
load_dotenv()

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI

from src.api.middleware import configure_middleware
from src.api.routes import router
from src.ingestion.embedder import get_collection, get_embedding_model

logger = structlog.get_logger(__name__)

# Configure structlog for JSON output
structlog.configure(
    processors=[
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.dev.ConsoleRenderer(),
    ],
    wrapper_class=structlog.make_filtering_bound_logger(0),
)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    """Initialize resources on startup, clean up on shutdown."""
    logger.info("startup", msg="Initializing embedding model and ChromaDB...")

    # Eagerly load the embedding model so first request is fast
    get_embedding_model()

    # Touch the collection to ensure it exists
    collection = get_collection()
    logger.info(
        "startup_complete",
        collection=collection.name,
        document_count=collection.count(),
    )

    yield

    logger.info("shutdown", msg="Application shutting down.")


app = FastAPI(
    title="Product Q&A Agent",
    description="RAG-powered Q&A agent for Nexus API documentation",
    version="0.1.0",
    lifespan=lifespan,
)

configure_middleware(app)
app.include_router(router)
