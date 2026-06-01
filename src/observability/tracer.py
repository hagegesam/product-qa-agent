"""Custom tracing decorator for agent node observability.

Each trace captures timing, state diffs, and errors. Traces are stored
in-memory keyed by trace_id so the /metrics endpoint can retrieve them.
"""

import functools
import time
import uuid
from collections import defaultdict
from typing import Any

import structlog

logger = structlog.get_logger(__name__)

# Global trace store: trace_id → list of span dicts
_traces: dict[str, list[dict[str, Any]]] = defaultdict(list)


def generate_trace_id() -> str:
    """Generate a unique trace ID."""
    return f"trace_{uuid.uuid4().hex[:12]}"


def get_trace(trace_id: str) -> list[dict[str, Any]]:
    """Retrieve all spans for a given trace."""
    return _traces.get(trace_id, [])


def get_all_traces() -> dict[str, list[dict[str, Any]]]:
    """Return the full trace store (for metrics aggregation)."""
    return dict(_traces)


def clear_traces() -> None:
    """Clear all stored traces."""
    _traces.clear()


def record_span(
    trace_id: str,
    node_name: str,
    *,
    latency_ms: float,
    input_keys: list[str] | None = None,
    output_changes: dict[str, Any] | None = None,
    error: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> None:
    """Manually record a span in the trace store."""
    span = {
        "node_name": node_name,
        "latency_ms": round(latency_ms, 2),
        "input_keys": input_keys or [],
        "output_changes": list((output_changes or {}).keys()),
        "error": error,
        "metadata": metadata or {},
        "timestamp": time.time(),
    }
    _traces[trace_id].append(span)


def trace(node_name: str):
    """Decorator that traces a LangGraph node function.

    The wrapped function must accept and return a state dict that
    contains a ``trace_id`` key.

    Captures:
        - start / end timestamps and latency
        - input state keys
        - keys changed in the output
        - any exceptions raised

    Args:
        node_name: Human-readable name for this node (used in metrics).
    """

    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(state: dict[str, Any]) -> dict[str, Any]:
            trace_id = state.get("trace_id", "unknown")
            input_keys = list(state.keys())

            logger.info(
                "node_start",
                node=node_name,
                trace_id=trace_id,
            )

            start = time.perf_counter()
            error_msg: str | None = None

            try:
                result = fn(state)
                return result
            except Exception as exc:
                error_msg = f"{type(exc).__name__}: {exc}"
                logger.error(
                    "node_error",
                    node=node_name,
                    trace_id=trace_id,
                    error=error_msg,
                )
                raise
            finally:
                elapsed_ms = (time.perf_counter() - start) * 1000

                output_changes: dict[str, Any] = {}
                if error_msg is None and result is not None:
                    output_changes = {
                        k: type(v).__name__ for k, v in result.items()
                    }

                record_span(
                    trace_id,
                    node_name,
                    latency_ms=elapsed_ms,
                    input_keys=input_keys,
                    output_changes=output_changes,
                    error=error_msg,
                )

                logger.info(
                    "node_end",
                    node=node_name,
                    trace_id=trace_id,
                    latency_ms=round(elapsed_ms, 2),
                )

        return wrapper

    return decorator
