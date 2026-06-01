# Claude Code Prompt — Product Q&A Agent

Paste this into Claude Code to scaffold the project:

---

Build a Product Q&A Agent from scratch. This is an interview portfolio piece — code quality, architecture, and observability matter as much as functionality.

## Stack
- **Orchestration**: LangGraph (graph-based state machine with conditional routing)
- **LLM**: Anthropic Claude via raw `anthropic` Python SDK (NO LangChain LLM wrappers)
- **Vector Store**: ChromaDB with persistence
- **Embeddings**: sentence-transformers `all-MiniLM-L6-v2` (local, no API key)
- **API**: FastAPI with async endpoints
- **Observability**: Custom tracing decorator + optional LangSmith
- **Eval**: Custom evaluation pipeline

## Project Structure
Create this exact structure:

```
product-qa-agent/
├── README.md                     # Project overview, setup, architecture diagram
├── pyproject.toml                # Dependencies (use poetry or pip)
├── .env.example
├── Dockerfile
├── docker-compose.yml
├── src/
│   ├── __init__.py
│   ├── config.py                 # Pydantic BaseSettings for all env vars
│   ├── ingestion/
│   │   ├── __init__.py
│   │   ├── loader.py             # Load markdown + PDF files
│   │   ├── chunker.py            # Recursive character splitter, 512 tokens, 50 overlap
│   │   └── embedder.py           # sentence-transformers embed + ChromaDB upsert
│   ├── retrieval/
│   │   ├── __init__.py
│   │   ├── retriever.py          # ChromaDB query, top-k=5, metadata filtering
│   │   └── context_builder.py    # Format chunks into LLM-ready context string
│   ├── agent/
│   │   ├── __init__.py
│   │   ├── state.py              # TypedDict: query, query_type, retrieved_docs, generation, is_grounded, retry_count, trace_id, sources, messages
│   │   ├── graph.py              # LangGraph StateGraph with conditional edges
│   │   └── nodes.py              # Node functions: classify_query, retrieve, grade_documents, generate, check_grounding, rewrite_query, format_output
│   ├── llm/
│   │   ├── __init__.py
│   │   ├── client.py             # Thin Anthropic SDK wrapper: call_llm(system, messages, max_tokens) using anthropic.Anthropic()
│   │   └── prompts.py            # All system prompts as constants: CLASSIFIER_PROMPT, GRADER_PROMPT, GENERATOR_PROMPT, GROUNDING_CHECK_PROMPT, REWRITE_PROMPT
│   ├── api/
│   │   ├── __init__.py
│   │   ├── main.py               # FastAPI app with lifespan (init ChromaDB + embedder on startup)
│   │   ├── routes.py             # POST /ask, POST /ingest, GET /health, GET /metrics
│   │   ├── schemas.py            # Pydantic: AskRequest, AskResponse (answer, sources, trace_id, latency_ms), IngestRequest
│   │   └── middleware.py         # Request ID injection, timing middleware, error handler
│   ├── observability/
│   │   ├── __init__.py
│   │   ├── tracer.py             # @trace decorator that logs: node_name, latency, token_count, decision. Stores traces in memory dict keyed by trace_id
│   │   └── metrics.py            # Aggregate metrics: avg latency per node, total tokens, retrieval hit rate
│   └── evaluation/
│       ├── __init__.py
│       ├── dataset.py            # List of EvalCase(question, expected_answer, expected_sources)
│       ├── evaluator.py          # Score: faithfulness (is answer grounded?), relevance (does it answer the Q?), completeness. Use LLM-as-judge.
│       └── runner.py             # Run all eval cases, output JSON report with per-case + aggregate scores
├── data/
│   └── sample_docs/              # Create 5-6 fake product docs (markdown) about a fictional API platform called "Nexus API"
├── tests/
│   ├── test_chunker.py
│   ├── test_retriever.py
│   ├── test_agent.py
│   └── test_api.py
└── scripts/
    ├── ingest.py                 # CLI: python scripts/ingest.py --source data/sample_docs/
    ├── evaluate.py               # CLI: python scripts/evaluate.py --output results.json
    └── demo.py                   # CLI: interactive REPL for asking questions
```

## Agent Graph Flow (implement in LangGraph)

START → classify_query → (branch)
  - "greeting" → greeting_response → END
  - "off_topic" → off_topic_response → END  
  - "product" → retrieve → grade_documents → (branch)
    - relevant (≥2 docs pass) → generate → check_grounding → (branch)
      - grounded → format_output → END
      - not grounded → regenerate (stricter prompt) → format_output → END
    - not relevant → rewrite_query → retrieve (retry, max 1) → ...

Use conditional_edges in LangGraph for all branching logic.

## Key Implementation Details

1. **LLM client** (`src/llm/client.py`): Use `anthropic.Anthropic()` directly. Create a function `call_llm(system_prompt: str, user_message: str, max_tokens: int = 1024) -> str` that handles the API call and extracts the text response. Include retry logic with exponential backoff (tenacity).

2. **Prompts** (`src/llm/prompts.py`): Write production-quality prompts. The GRADER_PROMPT should return JSON `{"relevant": true/false, "reason": "..."}`. The GROUNDING_CHECK_PROMPT should return JSON `{"grounded": true/false, "unsupported_claims": [...]}`.

3. **ChromaDB** (`src/retrieval/retriever.py`): Use persistent client. Support metadata filtering by source file. Return results as `list[dict]` with keys: content, source, score, metadata.

4. **Observability** (`src/observability/tracer.py`): Create a `@trace` decorator that wraps each node function. It should capture: start_time, end_time, node_name, input_state_keys, output_changes, any errors. Store in a dict keyed by trace_id so the /metrics endpoint can retrieve them.

5. **Evaluation** (`src/evaluation/`): Create 15-20 eval cases about the fictional "Nexus API" product. Include edge cases: ambiguous questions, questions requiring multiple doc chunks, questions with no relevant docs, greetings.

6. **Sample docs** (`data/sample_docs/`): Create 5-6 markdown files about "Nexus API" — a fictional API management platform. Include: getting-started.md, authentication.md, rate-limits.md, webhooks.md, error-codes.md, pricing.md. Make them realistic with code examples.

7. **Docker**: Dockerfile using python:3.12-slim. docker-compose.yml with the app service and volume mount for ChromaDB persistence.

8. **README.md**: Include architecture diagram (mermaid), setup instructions, example usage, design decisions section explaining WHY each component was chosen.

## Quality Bar
- Type hints everywhere
- Docstrings on all public functions
- Pydantic models for all data shapes
- Proper error handling (no bare excepts)
- Logging with structlog
- Tests use pytest with fixtures

Start by creating the full project structure with all files. Implement each module with real, working code — no placeholders or TODOs. The sample docs should be realistic enough to demo the agent convincingly.
