#!/usr/bin/env python3
"""Interactive REPL for asking questions to the Product Q&A Agent.

Usage:
    python scripts/demo.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv
load_dotenv()

from src.agent.graph import run_agent
from src.observability.tracer import get_trace


def main() -> None:
    print("=" * 50)
    print("  Nexus API — Product Q&A Agent")
    print("=" * 50)
    print("Ask questions about Nexus API. Type 'quit' to exit.\n")

    while True:
        try:
            query = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if not query:
            continue
        if query.lower() in ("quit", "exit", "q"):
            print("Goodbye!")
            break

        result = run_agent(query)

        print(f"\nAgent: {result.get('generation', 'No response.')}")

        sources = result.get("sources", [])
        if sources:
            print(f"Sources: {', '.join(sources)}")

        trace_id = result.get("trace_id", "")
        if trace_id:
            spans = get_trace(trace_id)
            total_ms = sum(s["latency_ms"] for s in spans)
            nodes = [s["node_name"] for s in spans]
            print(f"Trace: {trace_id} | {total_ms:.0f}ms | {' → '.join(nodes)}")

        print()


if __name__ == "__main__":
    main()
