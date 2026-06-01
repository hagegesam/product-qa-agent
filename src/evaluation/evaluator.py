"""LLM-as-judge evaluator for scoring agent responses.

Scores each response on three dimensions:
  - Faithfulness: Is the answer grounded in the source documents?
  - Relevance: Does the answer address the user's question?
  - Completeness: Does the answer cover the key expected facts?
"""

import json
from typing import Any

import structlog

from src.llm.client import call_llm

logger = structlog.get_logger(__name__)

JUDGE_PROMPT = """\
You are an evaluation judge for a Q&A system. Score the AI assistant's \
response on three dimensions.

## Input
- **Question**: The user's question.
- **Expected Answer**: Key facts and information the response should contain.
- **Actual Answer**: The AI assistant's response to evaluate.
- **Expected Sources**: Documents that should have been cited.
- **Actual Sources**: Documents that were actually cited.

## Scoring (1-5 scale for each)

### Faithfulness
Does the answer only contain claims supported by product documentation? \
Penalize hallucinated facts.
- 5: All claims are grounded, no hallucinations
- 3: Mostly grounded but contains minor unsupported details
- 1: Contains significant hallucinated information

### Relevance
Does the answer directly address the user's question?
- 5: Directly and completely answers the question
- 3: Partially addresses the question, missing key aspects
- 1: Does not address the question at all

### Completeness
Does the answer cover the key facts from the expected answer?
- 5: Covers all key facts
- 3: Covers some key facts but misses important ones
- 1: Misses most or all key facts

Respond with ONLY a JSON object:
{
  "faithfulness": <1-5>,
  "relevance": <1-5>,
  "completeness": <1-5>,
  "reasoning": "<brief explanation of scores>"
}
"""


def evaluate_response(
    question: str,
    expected_answer: str,
    actual_answer: str,
    expected_sources: list[str],
    actual_sources: list[str],
) -> dict[str, Any]:
    """Score a single agent response using LLM-as-judge.

    Args:
        question: The original question.
        expected_answer: Key facts the answer should contain.
        actual_answer: The agent's actual response.
        expected_sources: Expected source documents.
        actual_sources: Actually cited source documents.

    Returns:
        Dict with faithfulness, relevance, completeness scores (1-5)
        and source_overlap ratio.
    """
    user_msg = (
        f"Question: {question}\n\n"
        f"Expected Answer: {expected_answer}\n\n"
        f"Actual Answer: {actual_answer}\n\n"
        f"Expected Sources: {expected_sources}\n\n"
        f"Actual Sources: {actual_sources}"
    )

    response = call_llm(
        system_prompt=JUDGE_PROMPT,
        user_message=user_msg,
        max_tokens=512,
    )

    try:
        # Strip markdown fences if present
        cleaned = response.strip()
        if cleaned.startswith("```"):
            lines = cleaned.split("\n")
            cleaned = "\n".join(lines[1:])
            if cleaned.endswith("```"):
                cleaned = cleaned[:-3]

        scores = json.loads(cleaned)
    except json.JSONDecodeError:
        logger.warning("judge_parse_error", raw=response)
        scores = {
            "faithfulness": 3,
            "relevance": 3,
            "completeness": 3,
            "reasoning": "Failed to parse judge response",
        }

    # Source overlap: what fraction of expected sources were cited?
    if expected_sources:
        overlap = len(set(expected_sources) & set(actual_sources))
        source_overlap = overlap / len(expected_sources)
    else:
        # If no sources expected, full score if no sources cited
        source_overlap = 1.0 if not actual_sources else 0.5

    scores["source_overlap"] = round(source_overlap, 2)
    return scores
