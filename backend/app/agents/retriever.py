from pathlib import Path

from app.agents.state import ResearchState, SourceCandidate
from app.wiki.index import WikiIndex
from app.wiki.store import WikiStore


async def retriever_node(
    state: ResearchState,
    wiki_store: WikiStore,
    wiki_index: WikiIndex,
    curated_dir: Path,
) -> dict:
    hits: list[str] = []
    candidates: list[SourceCandidate] = []

    if state["toggles"].get("memory") and state.get("plan"):
        for target_slug in state["plan"].get("wiki_targets", []):
            for page_type in ["competitor", "market", "move", "trend", "source"]:
                page = wiki_store.read(page_type, target_slug)
                if page:
                    hits.append(target_slug)
                    candidates.append(
                        SourceCandidate(
                            url=f"wiki://{page_type}/{target_slug}",
                            title=page.title,
                            content=page.body[:1000],
                            source="wiki",
                        )
                    )
                    break

        for query in (state["plan"].get("search_queries") or [])[:3]:
            for entry in wiki_index.search(query)[:2]:
                slug = entry["slug"]
                if slug not in hits:
                    hits.append(slug)
                    page = wiki_store.read(entry["type"], slug)
                    if page:
                        candidates.append(
                            SourceCandidate(
                                url=f"wiki://{entry['type']}/{slug}",
                                title=page.title,
                                content=page.body[:1000],
                                source="wiki",
                            )
                        )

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
