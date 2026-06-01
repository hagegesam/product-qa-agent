#!/usr/bin/env python3
"""CLI script to run the evaluation pipeline.

Usage:
    python scripts/evaluate.py --output results.json
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.evaluation.runner import run_evaluation


def main() -> None:
    parser = argparse.ArgumentParser(description="Run evaluation pipeline")
    parser.add_argument(
        "--output",
        type=str,
        default="results.json",
        help="Path to write the evaluation report JSON",
    )
    args = parser.parse_args()

    output_path = Path(args.output)
    print("Running evaluation pipeline...")
    print(f"Output will be written to: {output_path}\n")

    report = run_evaluation(output_path=output_path)

    # Print summary
    agg = report["aggregate_scores"]
    print("\n" + "=" * 50)
    print("EVALUATION RESULTS")
    print("=" * 50)
    print(f"Total cases:       {report['total_cases']}")
    print(f"Avg Faithfulness:  {agg['avg_faithfulness']:.2f} / 5.00")
    print(f"Avg Relevance:     {agg['avg_relevance']:.2f} / 5.00")
    print(f"Avg Completeness:  {agg['avg_completeness']:.2f} / 5.00")
    print(f"Avg Source Overlap: {agg['avg_source_overlap']:.2f}")
    print()

    print("Per-category scores:")
    for cat, scores in report["category_scores"].items():
        print(
            f"  {cat:15s}  "
            f"faith={scores['avg_faithfulness']:.1f}  "
            f"rel={scores['avg_relevance']:.1f}  "
            f"comp={scores['avg_completeness']:.1f}  "
            f"src={scores['avg_source_overlap']:.1f}"
        )

    print(f"\nFull report: {output_path}")


if __name__ == "__main__":
    main()
