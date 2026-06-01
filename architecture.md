# Product Q&A Agent — Architecture

## Overview

An AI-powered agent that answers questions about a product by retrieving relevant documentation, reasoning over it, and providing grounded responses with source citations. Built as an interview portfolio piece demonstrating production-level agent design.

## Stack

| Component | Choice | Why |
|-----------|--------|-----|
| Orchestration | **LangGraph** | Graph-based state machine, conditional routing, human-readable agent logic |
| LLM | **Anthropic Claude** (via `anthropic` SDK) | Direct SDK = no abstraction hiding; shows you understand the API |
| Vector Store | **ChromaDB** | Persistent, metadata filtering, collection management — real-world ready |
| Embedding | **sentence-transformers** (`all-MiniLM-L6-v2`) | Free, local, fast — no API key needed for embeddings |
| API Layer | **FastAPI** | Async, auto-docs, middleware support — you know this cold |
| Observability | **LangSmith** (optional) + custom tracing | The differentiator most candidates skip |
| Evaluation | **Custom eval pipeline** | Shows you think about reliability, not just "it works" |

## Project Structure

```
product-qa-agent/
├── README.md
├── pyproject.toml
├── .env.example
├── Dockerfile
├── docker-compose.yml
│
├── src/
│   ├── __init__.py
│   ├── config.py                 # Pydantic Settings, env vars
│   │
│   ├── ingestion/
│   │   ├── __init__.py
│   │   ├── loader.py             # Document loaders (markdown, PDF, web)
│   │   ├── chunker.py            # Chunking strategies (recursive, semantic)
│   │   └── embedder.py           # Embedding + ChromaDB upsert
│   │
│   ├── retrieval/
│   │   ├── __init__.py
│   │   ├── retriever.py          # ChromaDB query + metadata filtering
│   │   ├── reranker.py           # Cross-encoder reranking (optional)
│   │   └── context_builder.py    # Format retrieved chunks for LLM
│   │
│   ├── agent/
│   │   ├── __init__.py
│   │   ├── state.py              # TypedDict for LangGraph state
│   │   ├── graph.py              # LangGraph workflow definition
│   │   ├── nodes.py              # Node functions (retrieve, grade, generate, etc.)
│   │   └── tools.py              # Tool definitions for the agent
│   │
│   ├── llm/
│   │   ├── __init__.py
│   │   ├── client.py             # Anthropic SDK wrapper (thin, not hiding anything)
│   │   └── prompts.py            # System prompts, templates
│   │
│   ├── api/
│   │   ├── __init__.py
│   │   ├── main.py               # FastAPI app, middleware, lifespan
│   │   ├── routes.py             # /ask, /ingest, /health endpoints
│   │   ├── schemas.py            # Pydantic request/response models
│   │   └── middleware.py         # Request tracing, timing, error handling
│   │
│   ├── observability/
│   │   ├── __init__.py
│   │   ├── tracer.py             # Custom trace decorator + LangSmith integration
│   │   └── metrics.py            # Latency, token usage, retrieval quality tracking
│   │
│   └── evaluation/
│       ├── __init__.py
│       ├── dataset.py            # Q&A test pairs with expected answers
│       ├── evaluator.py          # Faithfulness, relevance, completeness scoring
│       └── runner.py             # Run evals, generate report
│
├── data/
│   └── sample_docs/              # Sample product docs for demo
│
├── tests/
│   ├── test_chunker.py
│   ├── test_retriever.py
│   ├── test_agent.py
│   └── test_api.py
│
└── scripts/
    ├── ingest.py                 # CLI: ingest documents
    ├── evaluate.py               # CLI: run evaluation suite
    └── demo.py                   # CLI: interactive demo
```

## Agent Graph (LangGraph)

```
                    ┌─────────────┐
                    │   START     │
                    └──────┬──────┘
                           │
                    ┌──────▼──────┐
                    │  CLASSIFY   │  ← Determine query type
                    │   QUERY     │    (product Q, greeting, off-topic)
                    └──────┬──────┘
                           │
                 ┌─────────┼─────────┐
                 │         │         │
          ┌──────▼──┐  ┌──▼────┐  ┌─▼────────┐
          │ GREETING │  │  RAG  │  │ OFF_TOPIC │
          │ RESPONSE │  │ PATH  │  │ RESPONSE  │
          └──────┬───┘  └──┬────┘  └─┬─────────┘
                 │         │         │
                 │  ┌──────▼──────┐  │
                 │  │  RETRIEVE   │  │
                 │  │  DOCUMENTS  │  │
                 │  └──────┬──────┘  │
                 │         │         │
                 │  ┌──────▼──────┐  │
                 │  │   GRADE     │  │  ← Are retrieved docs relevant?
                 │  │  DOCUMENTS  │  │
                 │  └──────┬──────┘  │
                 │         │         │
                 │    ┌────┴────┐    │
                 │    │relevant?│    │
                 │    └────┬────┘    │
                 │   yes   │   no   │
                 │  ┌──────▼──┐  ┌──▼────────┐
                 │  │GENERATE │  │ REWRITE   │ ← Rephrase query
                 │  │ ANSWER  │  │ QUERY     │   and retry (max 1x)
                 │  └──────┬──┘  └───────────┘
                 │         │
                 │  ┌──────▼──────┐
                 │  │  CHECK      │  ← Hallucination guard
                 │  │  GROUNDING  │
                 │  └──────┬──────┘
                 │         │
                 │    grounded?
                 │   yes   │   no
                 │  ┌──────▼──┐  ┌──────────┐
                 │  │ FORMAT  │  │REGENERATE│
                 │  │ OUTPUT  │  └──────────┘
                 │  └──────┬──┘
                 │         │
                 └────┬────┘
                      │
               ┌──────▼──────┐
               │     END     │
               └─────────────┘
```

## State Schema

```python
from typing import TypedDict, Annotated, Literal
from langgraph.graph.message import add_messages

class AgentState(TypedDict):
    query: str                                    # Original user question
    query_type: Literal["product", "greeting", "off_topic"]
    rewritten_query: str | None                   # After query rewrite
    retrieved_docs: list[dict]                    # Chunks from ChromaDB
    doc_relevance_scores: list[float]             # Grading scores
    generation: str | None                        # LLM response
    is_grounded: bool                             # Hallucination check
    sources: list[str]                            # Source references
    retry_count: int                              # Prevent infinite loops
    trace_id: str                                 # For observability
    messages: Annotated[list, add_messages]        # Conversation history
```

## Key Design Decisions (Interview Talking Points)

### 1. Chunking Strategy
- **Recursive character splitting** with 512-token chunks, 50-token overlap
- Why 512? Balance between context density and retrieval precision
- Metadata preserved: source file, section header, chunk index

### 2. Retrieval + Grading
- Top-k=5 retrieval from ChromaDB
- LLM-as-judge grading: each doc scored for relevance
- If <2 docs pass threshold → query rewrite and retry (max 1 attempt)
- This prevents hallucination from irrelevant context

### 3. Hallucination Guard
- After generation, a separate LLM call checks if the answer is grounded in retrieved docs
- If not → regenerate with stricter prompt
- This is cheap insurance and very interviewable

### 4. Observability
- Every node emits: latency, token count, decision made
- Custom trace decorator wraps each node function
- Optional LangSmith integration for visualization
- This is what separates "toy project" from "production mindset"

### 5. Evaluation Pipeline
- 20-30 curated Q&A pairs with expected answers
- Metrics: faithfulness (grounded in docs?), relevance (answers the question?), completeness
- Run as CLI script, outputs JSON report
- Can discuss tradeoffs of LLM-as-judge vs human eval

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/ask` | Submit a question, get an answer with sources |
| POST | `/ingest` | Upload documents for indexing |
| GET | `/health` | Health check + ChromaDB status |
| GET | `/metrics` | Observability metrics (latency, token usage) |

## Environment Variables

```
ANTHROPIC_API_KEY=
LANGSMITH_API_KEY=        # optional
CHROMA_PERSIST_DIR=./chroma_data
COLLECTION_NAME=product_docs
EMBEDDING_MODEL=all-MiniLM-L6-v2
LOG_LEVEL=INFO
```
