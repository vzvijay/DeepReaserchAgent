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
        mock_settings.index_path = tmp_path / "index.md"
        mock_settings.log_path = tmp_path / "log.md"
        mock_settings.openrouter_api_key = "test"
        mock_settings.model_strong = "test/model"
        mock_settings.model_fast = "test/fast"
        mock_settings.tavily_api_key = "test"
        from app.main import app

        yield TestClient(app)


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_start_research_returns_run_id(client):
    with patch("app.api.research._run_research", new=AsyncMock()):
        response = client.post(
            "/api/research", json={"question": "What is Cursor doing?"}
        )
    assert response.status_code == 200
    assert "run_id" in response.json()
    assert response.json()["run_id"].startswith("run_")


def test_get_research_before_complete(client, tmp_path):
    with patch("app.config.settings.runs_dir", tmp_path / "runs"):
        (tmp_path / "runs").mkdir(exist_ok=True)
        response = client.get("/api/research/run_abc123")
    assert response.status_code == 200
    assert response.json()["done"] is False
