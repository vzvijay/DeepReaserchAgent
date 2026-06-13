import json
import uuid

from fastapi import APIRouter, BackgroundTasks, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.config import settings
from app.streaming import append_event, read_events, sse_generator

router = APIRouter(prefix="/api/research")


class ResearchRequest(BaseModel):
    question: str
    toggles: dict = {"memory": True, "curated": True, "web": True}


def _aggregate_run_events(events: list[dict]) -> dict:
    memory_hits: list[str] = []
    wiki_writes: list[dict] = []
    contradictions: list[dict] = []

    for ev in events:
        name = ev.get("event", "")
        data = ev.get("data", {})
        if name == "retriever.memory_hits":
            memory_hits = data.get("slugs", memory_hits)
        elif name == "wiki.page_written":
            wiki_writes.append(
                {
                    "path": data.get("path", ""),
                    "action": data.get("action", ""),
                }
            )
        elif name == "wiki.contradiction_found":
            contradictions.append(
                {
                    "claim_a": data.get("claim_a"),
                    "claim_b": data.get("claim_b"),
                    "cross_run": data.get("cross_run", False),
                    "resolved": False,
                    "resolution": None,
                }
            )
        elif name == "analysis.contradiction_resolved":
            for c in contradictions:
                if c["claim_a"] == data.get("claim_a"):
                    c["resolved"] = True
                    c["resolution"] = data.get("position")
                    c["confidence"] = data.get("confidence")

    return {
        "memory_hits": memory_hits,
        "wiki_writes": wiki_writes,
        "contradictions": contradictions,
    }


def _strip_frontmatter(text: str) -> str:
    if text.startswith("---"):
        end = text.find("\n---\n", 4)
        if end != -1:
            return text[end + 5 :]
    return text


def _extract_section(markdown: str, heading: str) -> str | None:
    marker = f"## {heading}"
    if marker not in markdown:
        return None
    start = markdown.index(marker)
    rest = markdown[start + len(marker) :].lstrip("\n")
    next_h = rest.find("\n## ")
    return rest[:next_h].strip() if next_h != -1 else rest.strip()


def _get_graph():
    from app.clients.openrouter import OpenRouterClient
    from app.clients.tavily import TavilyClient
    from app.graph import build_graph
    from app.wiki.index import WikiIndex
    from app.wiki.log import WikiLog
    from app.wiki.registry import CompetitorRegistry
    from app.wiki.store import WikiStore

    llm = OpenRouterClient(
        api_key=settings.openrouter_api_key,
        strong_model=settings.model_strong,
        fast_model=settings.model_fast,
    )
    tavily = TavilyClient(
        api_key=settings.tavily_api_key,
        cache_dir=settings.raw_dir / "tavily",
    )
    return build_graph(
        llm=llm,
        tavily=tavily,
        wiki_store=WikiStore(settings.wiki_dir),
        wiki_index=WikiIndex(settings.index_path),
        wiki_log=WikiLog(settings.log_path),
        registry=CompetitorRegistry(
            settings.raw_dir / "curated" / "competitors_registry.json"
        ),
        curated_dir=settings.raw_dir / "curated",
        raw_tavily_dir=settings.raw_dir / "tavily",
        reports_dir=settings.reports_dir,
    )


async def _run_research(run_id: str, question: str, toggles: dict):
    initial_state = {
        "run_id": run_id,
        "question": question,
        "toggles": toggles,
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
    runs_dir = settings.runs_dir
    final_state: dict = {}
    try:
        graph = _get_graph()
        async for chunk in graph.astream(initial_state):
            for node_output in chunk.values():
                if not isinstance(node_output, dict):
                    continue
                for event in node_output.get("events", []):
                    append_event(runs_dir, run_id, event)
                for key in (
                    "report_path",
                    "groundedness",
                    "coverage_final",
                    "memory_leverage",
                ):
                    if key in node_output:
                        final_state[key] = node_output[key]

        events = read_events(runs_dir, run_id)
        aggregated = _aggregate_run_events(events)
        summary_path = runs_dir / run_id / "summary.json"
        summary_path.write_text(
            json.dumps(
                {
                    "run_id": run_id,
                    "question": question,
                    "done": True,
                    "report_path": final_state.get("report_path"),
                    "groundedness": final_state.get("groundedness"),
                    "coverage_final": final_state.get("coverage_final"),
                    "memory_leverage": final_state.get("memory_leverage"),
                    **aggregated,
                }
            )
        )
    except Exception as e:
        append_event(
            runs_dir, run_id, {"event": "run.error", "data": {"message": str(e)}}
        )


@router.post("")
async def start_research(req: ResearchRequest, background_tasks: BackgroundTasks):
    run_id = f"run_{uuid.uuid4().hex[:8]}"
    settings.runs_dir.mkdir(parents=True, exist_ok=True)
    background_tasks.add_task(_run_research, run_id, req.question, req.toggles)
    return {"run_id": run_id}


@router.get("/{run_id}/stream")
async def stream_research(run_id: str):
    return StreamingResponse(
        sse_generator(settings.runs_dir, run_id),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/{run_id}/report")
def get_research_report(run_id: str):
    summary_path = settings.runs_dir / run_id / "summary.json"
    if not summary_path.exists():
        raise HTTPException(status_code=404, detail="Run not complete")

    report_file = settings.reports_dir / f"{run_id}.md"
    if not report_file.exists():
        raise HTTPException(status_code=404, detail="Report not found")

    raw = report_file.read_text()
    body = _strip_frontmatter(raw)
    return {
        "run_id": run_id,
        "markdown": body,
        "what_changed_section": _extract_section(body, "What Changed Since Last Run"),
    }


@router.get("/{run_id}")
async def get_research(run_id: str):
    summary_path = settings.runs_dir / run_id / "summary.json"
    if not summary_path.exists():
        events = read_events(settings.runs_dir, run_id)
        return {"run_id": run_id, "done": False, "events_count": len(events)}
    return json.loads(summary_path.read_text())
