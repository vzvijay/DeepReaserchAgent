import json

import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, patch


@pytest.fixture
def client(tmp_path):
    with patch("app.config.settings") as mock_settings:
        mock_settings.runs_dir = tmp_path / "runs"
        mock_settings.runs_dir.mkdir()
        mock_settings.wiki_dir = tmp_path / "wiki"
        mock_settings.raw_dir = tmp_path / "raw"
        (mock_settings.raw_dir / "curated").mkdir(parents=True)
        (mock_settings.raw_dir / "tavily").mkdir(parents=True)
        mock_settings.reports_dir = tmp_path / "reports"
        mock_settings.reports_dir.mkdir(exist_ok=True)
        mock_settings.index_path = tmp_path / "index.md"
        mock_settings.log_path = tmp_path / "log.md"
        mock_settings.openrouter_api_key = "test"
        mock_settings.model_strong = "test/model"
        mock_settings.model_fast = "test/fast"
        mock_settings.tavily_api_key = "test"
        from app.main import app

        yield TestClient(app)


def test_report_404_when_incomplete(client, tmp_path):
    with patch("app.api.research.settings.runs_dir", tmp_path / "runs"):
        (tmp_path / "runs").mkdir(exist_ok=True)
        response = client.get("/api/research/run_missing/report")
    assert response.status_code == 404


def test_report_returns_markdown(client, tmp_path):
    runs = tmp_path / "runs" / "run_test"
    runs.mkdir(parents=True)
    reports = tmp_path / "reports"
    reports.mkdir(exist_ok=True)
    (runs / "summary.json").write_text(json.dumps({"run_id": "run_test", "done": True}))
    (reports / "run_test.md").write_text(
        "---\ntitle: t\n---\n\n## Executive Summary\nHello [1]."
    )

    with patch("app.api.research.settings.runs_dir", tmp_path / "runs"), patch(
        "app.api.research.settings.reports_dir", reports
    ):
        response = client.get("/api/research/run_test/report")
    assert response.status_code == 200
    assert "Executive Summary" in response.json()["markdown"]
    assert not response.json()["markdown"].startswith("---")


def test_aggregate_events_from_summary_fields(client, tmp_path):
    from app.api.research import _aggregate_run_events

    events = [
        {"event": "retriever.memory_hits", "data": {"slugs": ["cursor-pricing"], "count": 1}},
        {"event": "wiki.page_written", "data": {"path": "move/cursor-new", "action": "created"}},
        {
            "event": "wiki.contradiction_found",
            "data": {"claim_a": "a", "claim_b": "b", "cross_run": True},
        },
        {
            "event": "analysis.contradiction_resolved",
            "data": {"claim_a": "a", "position": "Resolved pos", "confidence": 0.8},
        },
    ]
    agg = _aggregate_run_events(events)
    assert agg["memory_hits"] == ["cursor-pricing"]
    assert len(agg["wiki_writes"]) == 1
    assert agg["contradictions"][0]["resolution"] == "Resolved pos"
