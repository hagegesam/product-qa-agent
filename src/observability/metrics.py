"""Aggregate metrics computed from the in-memory trace store.

Provides summary statistics for the /metrics API endpoint: average
latency per node, total invocations, error rates, etc.
"""

from collections import defaultdict
from typing import Any

from src.observability.tracer import get_all_traces


def compute_metrics() -> dict[str, Any]:
    """Compute aggregate metrics across all traces.

    Returns:
        Dictionary with per-node stats and global counters.
    """
    traces = get_all_traces()

    total_traces = len(traces)
    total_spans = 0
    node_latencies: dict[str, list[float]] = defaultdict(list)
    node_errors: dict[str, int] = defaultdict(int)
    node_invocations: dict[str, int] = defaultdict(int)

    for spans in traces.values():
        for span in spans:
            total_spans += 1
            name = span["node_name"]
            node_latencies[name].append(span["latency_ms"])
            node_invocations[name] += 1
            if span.get("error"):
                node_errors[name] += 1

    per_node: dict[str, dict[str, Any]] = {}
    for name, latencies in node_latencies.items():
        sorted_lat = sorted(latencies)
        count = len(sorted_lat)
        per_node[name] = {
            "invocations": node_invocations[name],
            "errors": node_errors[name],
            "avg_latency_ms": round(sum(sorted_lat) / count, 2) if count else 0,
            "p50_latency_ms": round(sorted_lat[count // 2], 2) if count else 0,
            "p95_latency_ms": round(
                sorted_lat[int(count * 0.95)] if count else 0, 2
            ),
            "max_latency_ms": round(max(sorted_lat), 2) if sorted_lat else 0,
        }

    return {
        "total_traces": total_traces,
        "total_spans": total_spans,
        "nodes": per_node,
    }
