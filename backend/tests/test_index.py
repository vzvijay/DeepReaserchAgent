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


def test_search_handles_null_competitor(index):
    market_page = WikiPage(
        slug="ai-coding-tools-market-2026",
        title="AI Coding Tools Market Landscape 2026",
        type="market",
        competitor=None,
        market="AI coding tools",
        as_of_date=date(2026, 1, 1),
        confidence=0.75,
        source_ids=["seed_003"],
        superseded_by=None,
        contradicts=[],
        last_run="seed",
        body="market overview",
    )
    index.add(market_page)
    results = index.search("AI coding tools market")
    assert any(r["slug"] == "ai-coding-tools-market-2026" for r in results)


def test_search_what_is_ai_matches_artificial_intelligence_title(index):
    index.add(
        WikiPage(
            slug="market-src_007",
            title="What is Artificial Intelligence in 2023? Types, Trends, and Future of it?",
            type="market",
            competitor=None,
            market="AI",
            as_of_date=date(2026, 6, 13),
            confidence=0.5,
            source_ids=["src_007"],
            superseded_by=None,
            contradicts=[],
            last_run="run_test",
            body="AI overview",
        )
    )
    results = index.search_for_question("what is ai")
    assert any(r["slug"] == "market-src_007" for r in results)


def test_search_reinforcement_learning(index):
    index.add(
        WikiPage(
            slug="market-src_009",
            title="What is Reinforcement Learning? - AWS",
            type="market",
            competitor=None,
            market="ML",
            as_of_date=date(2026, 6, 13),
            confidence=0.6,
            source_ids=["src_009"],
            superseded_by=None,
            contradicts=[],
            last_run="run_test",
            body="RL basics",
        )
    )
    results = index.search("reinforcement learning")
    assert any(r["slug"] == "market-src_009" for r in results)


def test_validate_wiki_targets_resolves_unknown_slug(index):
    from app.agents.planner import validate_wiki_targets

    index.add(make_page("cursor-profile", "competitor", "Cursor — Competitor Profile"))
    validated = validate_wiki_targets(["cursor-profile", "nonexistent-slug"], index)
    assert "cursor-profile" in validated
    assert "nonexistent-slug" not in validated
