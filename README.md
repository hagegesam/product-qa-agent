# Product Q&A Agent

A RAG-powered question-answering agent for product documentation, built with LangGraph, Anthropic Claude, and ChromaDB.

## Architecture

```mermaid
graph TD
    A[User Query] --> B[classify_query]
    B -->|greeting| C[greeting_response] --> END1[END]
    B -->|off_topic| D[off_topic_response] --> END2[END]
    B -->|product| E[retrieve]
    E --> F[grade_documents]
    F -->|≥2 relevant| G[generate]
    F -->|<2 relevant| H[rewrite_query]
    H --> E
    G --> I[check_grounding]
    I -->|grounded| J[format_output] --> END3[END]
    I -->|not grounded| K[regenerate] --> J
```

### Component Breakdown

| Component | Technology | Why |
|-----------|-----------|-----|
| **Orchestration** | LangGraph | Graph-based state machine with conditional routing — cleaner than chain-of-ifs for complex branching |
| **LLM** | Anthropic Claude (raw SDK) | Direct SDK usage gives full control over message formatting, retries, and token counting |
| **Vector Store** | ChromaDB | Lightweight, embedded, persistent — no external infra needed for a portfolio project |
| **Embeddings** | sentence-transformers `all-MiniLM-L6-v2` | Local, fast, no API key — reduces external dependencies |
| **API** | FastAPI | Async, auto-generated OpenAPI docs, Pydantic-native |
| **Observability** | Custom `@trace` decorator | Per-node latency, state diffs, and error tracking without external tooling |

## Setup

### Prerequisites

- Python 3.12+
- An Anthropic API key

### Installation

```bash
# Clone and install
git clone <repo-url> && cd product-qa-agent
pip install -e ".[dev]"

# Configure
cp .env.example .env
# Edit .env and set ANTHROPIC_API_KEY
```

### Ingest Documents

```bash
python scripts/ingest.py --source data/sample_docs/
```

### Run the API

```bash
uvicorn src.api.main:app --reload
```

### Interactive Demo

```bash
python scripts/demo.py
```

### Docker

```bash
docker compose up --build
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/ask` | Ask a product question |
| POST | `/ingest` | Ingest documents into the vector store |
| GET | `/health` | Health check with ChromaDB status |
| GET | `/metrics` | Aggregate observability metrics |
| GET | `/traces/{trace_id}` | Retrieve spans for a specific trace |

### Example Request

```bash
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "How do I authenticate with Nexus API?"}'
```

### Example Response

```json
{
  "answer": "Nexus API supports three authentication methods...",
  "sources": ["authentication.md"],
  "trace_id": "trace_abc123def456",
  "latency_ms": 2340.5,
  "query_type": "product"
}
```

## Evaluation

Run the evaluation pipeline against 20 test cases:

```bash
python scripts/evaluate.py --output results.json
```

Scores each response on:
- **Faithfulness**: Is the answer grounded in source documents?
- **Relevance**: Does it address the question?
- **Completeness**: Does it cover key expected facts?
- **Source Overlap**: Were the correct documents cited?

## Testing

```bash
pytest tests/ -v
```

## Design Decisions

**Why raw Anthropic SDK instead of LangChain's ChatAnthropic?**
Direct SDK usage demonstrates understanding of the underlying API — message formatting, token counting, retry logic. LangChain wrappers abstract these away, which is exactly what you don't want in a portfolio piece.

**Why LangGraph for orchestration?**
The agent has non-trivial control flow: classification branching, grading loops, grounding checks with fallback. A graph-based state machine makes this explicit and testable. Each node is a pure function on state, making the system easy to reason about and debug.

**Why ChromaDB over Pinecone/Weaviate?**
ChromaDB is embedded and persistent — zero infrastructure. For a portfolio project, this means reviewers can `git clone && pip install && run` without provisioning external services.

**Why sentence-transformers for embeddings?**
Local inference means no API key and no network latency for embeddings. `all-MiniLM-L6-v2` is fast and produces good-enough vectors for document retrieval.

**Why custom tracing instead of OpenTelemetry?**
The `@trace` decorator is ~60 lines of code that captures exactly what matters for this system: per-node latency, state diffs, and errors. Adding OTEL would be straightforward but adds complexity without proportional benefit at this scale.

## Project Structure

```
src/
├── config.py              # Pydantic BaseSettings
├── ingestion/             # Document loading, chunking, embedding
├── retrieval/             # ChromaDB queries, context formatting
├── agent/                 # LangGraph state, nodes, graph
├── llm/                   # Anthropic SDK client, prompt templates
├── api/                   # FastAPI app, routes, middleware
├── observability/         # Tracing decorator, metrics aggregation
└── evaluation/            # Eval dataset, LLM-as-judge scorer
```
