"""Tests for the agent graph and node functions."""

from unittest.mock import patch

import pytest

from src.agent.nodes import (
    _parse_json,
    classify_query,
    greeting_response,
    off_topic_response,
)
from src.observability.tracer import generate_trace_id


@pytest.fixture
def base_state() -> dict:
    return {
        "query": "test query",
        "query_type": "",
        "retrieved_docs": [],
        "context": "",
        "generation": "",
        "is_grounded": False,
        "unsupported_claims": [],
        "retry_count": 0,
        "trace_id": generate_trace_id(),
        "sources": [],
        "messages": [],
        "error": "",
    }


class TestParseJson:
    def test_plain_json(self) -> None:
        result = _parse_json('{"key": "value"}')
        assert result == {"key": "value"}

    def test_markdown_fenced_json(self) -> None:
        result = _parse_json('```json\n{"key": "value"}\n```')
        assert result == {"key": "value"}

    def test_invalid_json_raises(self) -> None:
        with pytest.raises(Exception):
            _parse_json("not json at all")


class TestClassifyQuery:
    @patch("src.agent.nodes.call_llm")
    def test_classify_product_query(self, mock_llm, base_state: dict) -> None:
        mock_llm.return_value = '{"query_type": "product", "reason": "asks about API"}'
        base_state["query"] = "How do I authenticate with the API?"
        result = classify_query(base_state)
        assert result["query_type"] == "product"

    @patch("src.agent.nodes.call_llm")
    def test_classify_greeting(self, mock_llm, base_state: dict) -> None:
        mock_llm.return_value = '{"query_type": "greeting", "reason": "says hello"}'
        base_state["query"] = "Hello!"
        result = classify_query(base_state)
        assert result["query_type"] == "greeting"

    @patch("src.agent.nodes.call_llm")
    def test_classify_off_topic(self, mock_llm, base_state: dict) -> None:
        mock_llm.return_value = '{"query_type": "off_topic", "reason": "weather question"}'
        base_state["query"] = "What's the weather?"
        result = classify_query(base_state)
        assert result["query_type"] == "off_topic"

    @patch("src.agent.nodes.call_llm")
    def test_classify_fallback_on_parse_error(self, mock_llm, base_state: dict) -> None:
        mock_llm.return_value = "unparseable response"
        result = classify_query(base_state)
        assert result["query_type"] == "product"  # safe fallback


class TestStaticResponses:
    def test_greeting_response(self, base_state: dict) -> None:
        result = greeting_response(base_state)
        assert "Nexus API" in result["generation"]
        assert result["sources"] == []

    def test_off_topic_response(self, base_state: dict) -> None:
        result = off_topic_response(base_state)
        assert "Nexus API" in result["generation"]
        assert result["sources"] == []
