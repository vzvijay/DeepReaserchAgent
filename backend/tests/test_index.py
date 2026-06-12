import pytest
from datetime import date

from app.wiki.index import WikiIndex
from app.wiki.store import WikiPage


@pytest.fixture
def index(tmp_path):
    return WikiIndex(tmp_path / "index.md")


def make_page(slug, page_type, title):
    return WikiPage(
        slug=slug,
        title=title,
        type=page_type,
        competitor="Cursor",
        market="AI coding tools",
        as_of_date=date(2026, 6, 13),
        confidence=0.8,
        source_ids=["src_001"],
        superseded_by=None,
        contradicts=[],
        last_run="run_001",
        body="body",
    )


def test_add_and_search(index):
    index.add(make_page("cursor-pricing", "move", "Cursor pricing"))
    results = index.search("cursor pricing")
    assert any("cursor-pricing" in r["slug"] for r in results)


def test_add_updates_existing(index):
    index.add(make_page("cursor-pricing", "move", "Cursor pricing"))
    updated = make_page("cursor-pricing", "move", "Cursor pricing v2")
    index.add(updated)
    results = index.search("cursor pricing")
    assert len([r for r in results if r["slug"] == "cursor-pricing"]) == 1


def test_search_returns_empty_for_no_match(index):
    index.add(make_page("cursor-pricing", "move", "Cursor pricing"))
    results = index.search("zebra")
    assert results == []


def test_all_entries(index):
    index.add(make_page("cursor-pricing", "move", "Cursor pricing"))
    index.add(make_page("ai-market", "market", "AI market"))
    all_ = index.all_entries()
    assert len(all_) == 2
