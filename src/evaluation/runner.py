"""Evaluation runner — executes all eval cases and produces a JSON report.

Runs each case through the full agent pipeline, scores it with the
LLM judge, and aggregates results by category.
"""

import json
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

import structlog

from src.agent.graph import run_agent
from src.evaluation.dataset import EVAL_DATASET, EvalCase
from src.evaluation.evaluator import evaluate_response
from src.observability.tracer import generate_trace_id

logger = structlog.get_logger(__name__)


def run_single_eval(case: EvalCase) -> dict[str, Any]:
    """Run a single evaluation case.

    Args:
        case: The eval case to run.

    Returns:
        Dict with question, expected/actual answer, scores, and timing.
    """
    trace_id = generate_trace_id()
    start = time.perf_counter()

    try:
        result = run_agent(query=case.question, trace_id=trace_id)
        actual_answer = result.get("generation", "")
        actual_sources = result.get("sources", [])
        error = None
    except Exception as exc:
        logger.exception("eval_case_error", question=case.question)
        actual_answer = ""
        actual_sources = []
        error = str(exc)

    latency_ms = (time.perf_counter() - start) * 1000

    # Score the response
    if error:
        scores = {
            "faithfulness": 1,
            "relevance": 1,
            "completeness": 1,
            "source_overlap": 0.0,
            "reasoning": f"Agent error: {error}",
        }
    else:
        scores = evaluate_response(
            question=case.question,
            expected_answer=case.expected_answer,
            actual_answer=actual_answer,
            expected_sources=case.expected_sources,
            actual_sources=actual_sources,
        )

    return {
        "question": case.question,
        "category": case.category,
        "expected_answer": case.expected_answer,
        "actual_answer": actual_answer,
        "expected_sources": case.expected_sources,
        "actual_sources": actual_sources,
        "scores": scores,
        "latency_ms": round(latency_ms, 2),
        "trace_id": trace_id,
        "error": error,
    }


def run_evaluation(output_path: Path | None = None) -> dict[str, Any]:
    """Run all eval cases and produce a report.

    Args:
        output_path: Optional path to write the JSON report.

    Returns:
        Full evaluation report dict.
    """
    logger.info("evaluation_start", total_cases=len(EVAL_DATASET))

    results: list[dict[str, Any]] = []
    for i, case in enumerate(EVAL_DATASET, 1):
        logger.info(
            "eval_case",
            num=f"{i}/{len(EVAL_DATASET)}",
            question=case.question[:60],
            category=case.category,
        )
        result = run_single_eval(case)
        results.append(result)

    # Aggregate scores
    all_scores = [r["scores"] for r in results]
    aggregate = _compute_aggregates(all_scores)

    # Per-category aggregates
    by_category: dict[str, list[dict]] = defaultdict(list)
    for r in results:
        by_category[r["category"]].append(r["scores"])

    category_aggregates = {
        cat: _compute_aggregates(scores) for cat, scores in by_category.items()
    }

    report = {
        "total_cases": len(results),
        "aggregate_scores": aggregate,
        "category_scores": category_aggregates,
        "results": results,
    }

    if output_path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(report, indent=2))
        logger.info("report_written", path=str(output_path))

    logger.info(
        "evaluation_complete",
        avg_faithfulness=aggregate["avg_faithfulness"],
        avg_relevance=aggregate["avg_relevance"],
        avg_completeness=aggregate["avg_completeness"],
    )

    return report


def _compute_aggregates(scores: list[dict[str, Any]]) -> dict[str, float]:
    """Compute average scores across a list of score dicts."""
    n = len(scores)
    if n == 0:
        return {
            "avg_faithfulness": 0,
            "avg_relevance": 0,
            "avg_completeness": 0,
            "avg_source_overlap": 0,
        }

    return {
        "avg_faithfulness": round(sum(s.get("faithfulness", 0) for s in scores) / n, 2),
        "avg_relevance": round(sum(s.get("relevance", 0) for s in scores) / n, 2),
        "avg_completeness": round(sum(s.get("completeness", 0) for s in scores) / n, 2),
        "avg_source_overlap": round(
            sum(s.get("source_overlap", 0) for s in scores) / n, 2
        ),
    }
