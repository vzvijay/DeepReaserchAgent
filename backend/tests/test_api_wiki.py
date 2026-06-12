import pytest
from datetime import date
from fastapi.testclient import TestClient
from unittest.mock import patch

from app.wiki.index import WikiIndex
from app.wiki.store import WikiPage, WikiStore


@pytest.fixture
def client_with_wiki(tmp_path):
    wiki_dir = tmp_path / "wiki"
    index_path = tmp_path / "index.md"
    store = WikiStore(wiki_dir)
    index = WikiIndex(index_path)
    page = WikiPage(
        slug="cursor-pricing",
        title="Cursor Pricing",
        type="move",
        competitor="Cursor",
        market="AI coding tools",
        as_of_date=date(2026, 6, 13),
        confidence=0.8,
        source_ids=["src_001"],
        superseded_by=None,
        contradicts=[],
        last_run="run_001",
        body="Cursor charges $20/seat.",
    )
    store.write(page)
    index.add(page)

    with patch("app.api.wiki_routes.settings") as mock_settings:
        mock_settings.index_path = index_path
        mock_settings.wiki_dir = wiki_dir
        from app.main import app

        yield TestClient(app)


def test_list_wiki_pages(client_with_wiki):
    response = client_with_wiki.get("/api/wiki")
    assert response.status_code == 200
    pages = response.json()["pages"]
    assert any(p["slug"] == "cursor-pricing" for p in pages)


def test_get_wiki_page(client_with_wiki):
    response = client_with_wiki.get("/api/wiki/move/cursor-pricing")
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "Cursor Pricing"
    assert "charges $20" in data["body"]


def test_get_missing_wiki_page(client_with_wiki):
    response = client_with_wiki.get("/api/wiki/move/does-not-exist")
    assert response.status_code == 404
