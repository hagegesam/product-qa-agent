"""Tests for the FastAPI endpoints."""

from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from src.api.main import app

client = TestClient(app)


class TestHealthEndpoint:
    def test_health_returns_ok(self) -> None:
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert "chroma_collection" in data
        assert "document_count" in data


class TestMetricsEndpoint:
    def test_metrics_returns_structure(self) -> None:
        response = client.get("/metrics")
        assert response.status_code == 200
        data = response.json()
        assert "total_traces" in data
        assert "total_spans" in data
        assert "nodes" in data


class TestAskEndpoint:
    @patch("src.api.routes.run_agent")
    def test_ask_returns_response(self, mock_agent) -> None:
        mock_agent.return_value = {
            "generation": "The answer is 42.",
            "sources": ["docs.md"],
            "query_type": "product",
        }
        response = client.post("/ask", json={"question": "What is the answer?"})
        assert response.status_code == 200
        data = response.json()
        assert data["answer"] == "The answer is 42."
        assert data["sources"] == ["docs.md"]
        assert "trace_id" in data
        assert "latency_ms" in data

    def test_ask_empty_question_rejected(self) -> None:
        response = client.post("/ask", json={"question": ""})
        assert response.status_code == 422

    def test_ask_missing_question_rejected(self) -> None:
        response = client.post("/ask", json={})
        assert response.status_code == 422


class TestTraceEndpoint:
    def test_trace_not_found(self) -> None:
        response = client.get("/traces/nonexistent")
        assert response.status_code == 404
