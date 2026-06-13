import pytest
from datetime import date
from pathlib import Path

from app.agents.retriever import retriever_node
from app.wiki.index import WikiIndex
from app.wiki.store import WikiPage, WikiStore


@pytest.fixture
def wiki_setup(tmp_path):
    wiki_dir = tmp_path / "wiki"
    index_path = tmp_path / "index.md"
    store = WikiStore(wiki_dir)
    index = WikiIndex(index_path)

    pages = [
        WikiPage(
            slug="market-src_007",
            title="What is Artificial Intelligence in 2023? Types, Trends, and Future",
            type="market",
            competitor=None,
            market="AI",
            as_of_date=date(2026, 6, 13),
            confidence=0.5,
            source_ids=["src_007"],
            superseded_by=None,
            contradicts=[],
            last_run="run_test",
            body="Artificial intelligence enables machines to learn.",
        ),
        WikiPage(
            slug="cursor-profile",
            title="Cursor — Competitor Profile",
            type="competitor",
            competitor="Cursor",
            market="AI coding tools",
            as_of_date=date(2026, 1, 1),
            confidence=0.85,
            source_ids=["seed_001"],
            superseded_by=None,
            contradicts=[],
            last_run="seed",
            body="Cursor is an AI code editor.",
        ),
    ]
    for page in pages:
        store.write(page)
        index.add(page)

    return store, index, tmp_path / "curated"


@pytest.mark.asyncio
async def test_retriever_hits_on_what_is_ai(wiki_setup):
    store, index, curated_dir = wiki_setup
    curated_dir.mkdir()

    state = {
        "question": "what is ai",
        "toggles": {"memory": True, "curated": False, "web": True},
        "plan": {
            "wiki_targets": ["nonexistent-slug"],
            "search_queries": ["ethical AI considerations 2026"],
        },
    }

    result = await retriever_node(state, store, index, curated_dir)
    assert result["memory_hits"]
    assert "market-src_007" in result["memory_hits"]
    assert result["events"][0]["data"]["count"] >= 1


@pytest.mark.asyncio
async def test_retriever_memory_off_returns_no_hits(wiki_setup):
    store, index, curated_dir = wiki_setup
    curated_dir.mkdir()

    state = {
        "question": "what is ai",
        "toggles": {"memory": False, "curated": False, "web": True},
        "plan": {"wiki_targets": [], "search_queries": ["what is ai"]},
    }

    result = await retriever_node(state, store, index, curated_dir)
    assert result["memory_hits"] == []


@pytest.mark.asyncio
async def test_retriever_hits_cursor_profile_for_ci_question(wiki_setup):
    store, index, curated_dir = wiki_setup
    curated_dir.mkdir()

    state = {
        "question": "Cursor competitive landscape AI coding tools",
        "toggles": {"memory": True, "curated": False, "web": True},
        "plan": {
            "wiki_targets": ["cursor-profile"],
            "search_queries": ["Cursor pricing 2026"],
        },
    }

    result = await retriever_node(state, store, index, curated_dir)
    assert "cursor-profile" in result["memory_hits"]
