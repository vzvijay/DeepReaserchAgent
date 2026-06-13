from pathlib import Path

from app.agents.state import ResearchState, SourceCandidate
from app.wiki.index import WikiIndex
from app.wiki.store import WikiStore

MAX_MEMORY_HITS = 8
PAGE_TYPES = ["competitor", "market", "move", "trend", "source"]


def _add_wiki_hit(
    slug: str,
    page_type: str | None,
    hits: list[str],
    seen: set[str],
    candidates: list[SourceCandidate],
    wiki_store: WikiStore,
) -> None:
    if slug in seen:
        return

    page = None
    resolved_type = page_type
    if page_type:
        page = wiki_store.read(page_type, slug)
    else:
        for pt in PAGE_TYPES:
            page = wiki_store.read(pt, slug)
            if page:
                resolved_type = pt
                break

    if not page:
        return

    seen.add(slug)
    hits.append(slug)
    candidates.append(
        SourceCandidate(
            url=f"wiki://{resolved_type}/{slug}",
            title=page.title,
            content=page.body[:1000],
            source="wiki",
        )
    )


async def retriever_node(
    state: ResearchState,
    wiki_store: WikiStore,
    wiki_index: WikiIndex,
    curated_dir: Path,
) -> dict:
    hits: list[str] = []
    seen: set[str] = set()
    candidates: list[SourceCandidate] = []

    if state["toggles"].get("memory") and state.get("plan"):
        plan = state["plan"]

        for entry in wiki_index.search_for_question(state["question"], limit=5):
            _add_wiki_hit(
                entry["slug"], entry["type"], hits, seen, candidates, wiki_store
            )

        for target_slug in plan.get("wiki_targets", []):
            _add_wiki_hit(
                target_slug, None, hits, seen, candidates, wiki_store
            )

        for query in (plan.get("search_queries") or [])[:5]:
            for entry in wiki_index.search(query, limit=3):
                _add_wiki_hit(
                    entry["slug"], entry["type"], hits, seen, candidates, wiki_store
                )

        if len(hits) > MAX_MEMORY_HITS:
            keep = hits[:MAX_MEMORY_HITS]
            keep_set = set(keep)
            hits = keep
            candidates = [
                c for c in candidates if c.url.rsplit("/", 1)[-1] in keep_set
            ]

    if state["toggles"].get("curated") and curated_dir.exists():
        for md_file in list(curated_dir.glob("*.md"))[:6]:
            candidates.append(
                SourceCandidate(
                    url=f"file://{md_file.name}",
                    title=md_file.stem,
                    content=md_file.read_text()[:2000],
                    source="curated",
                )
            )

    event = {
        "event": "retriever.memory_hits",
        "data": {"count": len(hits), "slugs": hits},
    }
    return {
        "memory_hits": hits,
        "source_candidates": candidates,
        "events": [event],
    }
