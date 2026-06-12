import pytest
from pathlib import Path
from datetime import date
from app.wiki.store import WikiPage, WikiStore


@pytest.fixture
def store(tmp_path):
    return WikiStore(wiki_dir=tmp_path / "wiki")


def test_write_and_read_page(store):
    page = WikiPage(
        slug="cursor-pricing",
        title="Cursor — pricing & packaging",
        type="move",
        competitor="Cursor",
        market="AI coding tools",
        as_of_date=date(2026, 6, 13),
        confidence=0.8,
        source_ids=["src_001"],
        superseded_by=None,
        contradicts=[],
        last_run="run_001",
        body="Cursor charges $20/month per seat.",
    )
    store.write(page)
    loaded = store.read("move", "cursor-pricing")
    assert loaded.title == "Cursor — pricing & packaging"
    assert loaded.confidence == 0.8
    assert loaded.body == "Cursor charges $20/month per seat."


def test_write_creates_subdirectory(store):
    page = WikiPage(
        slug="openai-market",
        title="OpenAI market share",
        type="market",
        competitor=None,
        market="LLM APIs",
        as_of_date=date(2026, 6, 13),
        confidence=0.7,
        source_ids=[],
        superseded_by=None,
        contradicts=[],
        last_run="run_001",
        body="OpenAI leads the API market.",
    )
    store.write(page)
    assert (store.wiki_dir / "market" / "openai-market.md").exists()


def test_list_pages_by_type(store):
    for slug in ["cursor-pricing", "copilot-pricing"]:
        page = WikiPage(
            slug=slug, title=slug, type="move", competitor="X", market="Y",
            as_of_date=date(2026, 6, 13), confidence=0.5, source_ids=[],
            superseded_by=None, contradicts=[], last_run="run_001", body="body",
        )
        store.write(page)
    pages = store.list_by_type("move")
    assert len(pages) == 2
    slugs = {p.slug for p in pages}
    assert "cursor-pricing" in slugs


def test_read_nonexistent_returns_none(store):
    result = store.read("move", "does-not-exist")
    assert result is None
