import pytest
from unittest.mock import AsyncMock, MagicMock

from app.graph import build_graph


@pytest.fixture
def mock_deps(tmp_path):
    llm = MagicMock()
    llm.complete = AsyncMock(
        return_value='{"subquestions":["q1"],"search_queries":["q1"],"wiki_targets":[],"coverage_target":0.8}'
    )
    tavily = MagicMock()
    tavily.search = MagicMock(return_value=[])
    wiki_store = MagicMock()
    wiki_store.read = MagicMock(return_value=None)
    wiki_store.write = MagicMock()
    wiki_index = MagicMock()
    wiki_index.all_entries = MagicMock(return_value=[])
    wiki_index.search = MagicMock(return_value=[])
    wiki_index.add = MagicMock()
    wiki_log = MagicMock()
    wiki_log.append = MagicMock()
    registry = MagicMock()
    registry.all_ids = MagicMock(return_value=[])
    registry.canonical_name = MagicMock(return_value=None)
    curated_dir = tmp_path / "curated"
    curated_dir.mkdir()
    raw_tavily_dir = tmp_path / "tavily"
    raw_tavily_dir.mkdir()
    reports_dir = tmp_path / "reports"
    return {
        "llm": llm,
        "tavily": tavily,
        "wiki_store": wiki_store,
        "wiki_index": wiki_index,
        "wiki_log": wiki_log,
        "registry": registry,
        "curated_dir": curated_dir,
        "raw_tavily_dir": raw_tavily_dir,
        "reports_dir": reports_dir,
    }


@pytest.mark.asyncio
async def test_graph_runs_to_completion(mock_deps, tmp_path):
    llm = mock_deps["llm"]

    def side_effect(tier, system, user, max_tokens=2000):
        if "research plan" in system.lower() or "planner" in system.lower():
            return '{"subquestions":["q1"],"search_queries":["q1"],"wiki_targets":[],"coverage_target":0.8}'
        if "report writer" in system.lower():
            return "# Report\n## Executive Summary\nFindings here [1].\n## References\n[1] source"
        return '{"summary":"analysis","key_findings":[],"confidence_overall":0.7,"strategic_implications":[],"open_questions":[]}'

    llm.complete = AsyncMock(side_effect=side_effect)

    graph = build_graph(**mock_deps)
    initial_state = {
        "run_id": "run_test_001",
        "question": "What is Cursor doing in 2026?",
        "toggles": {"memory": False, "curated": False, "web": False},
        "plan": None,
        "iteration": 0,
        "coverage": 0.0,
        "memory_hits": [],
        "source_candidates": [],
        "verified_sources": [],
        "wiki_writes": [],
        "contradictions": [],
        "analysis": None,
        "report_path": None,
        "groundedness": 0.0,
        "coverage_final": 0.0,
        "memory_leverage": 0.0,
        "events": [],
        "done": False,
        "error": None,
    }
    final_state = await graph.ainvoke(initial_state)
    assert final_state["done"] is True
    assert final_state["report_path"] is not None


@pytest.mark.asyncio
async def test_graph_emits_events(mock_deps):
    llm = mock_deps["llm"]
    llm.complete = AsyncMock(
        side_effect=lambda tier, system, user, max_tokens=2000: (
            '{"subquestions":["q1"],"search_queries":["q"],"wiki_targets":[],"coverage_target":0.8}'
            if "planner" in system.lower() or "plan" in system.lower()
            else '{"summary":"s","key_findings":[],"confidence_overall":0.5,"strategic_implications":[],"open_questions":[]}'
        )
    )
    graph = build_graph(**mock_deps)
    initial_state = {
        "run_id": "run_test_002",
        "question": "Cursor?",
        "toggles": {"memory": False, "curated": False, "web": False},
        "plan": None,
        "iteration": 0,
        "coverage": 0.0,
        "memory_hits": [],
        "source_candidates": [],
        "verified_sources": [],
        "wiki_writes": [],
        "contradictions": [],
        "analysis": None,
        "report_path": None,
        "groundedness": 0.0,
        "coverage_final": 0.0,
        "memory_leverage": 0.0,
        "events": [],
        "done": False,
        "error": None,
    }
    final_state = await graph.ainvoke(initial_state)
    event_names = [e["event"] for e in final_state["events"]]
    assert "planner.completed" in event_names
    assert "report.completed" in event_names
