from app.agents.state import ResearchState, SourceCandidate
from app.clients.tavily import TavilyClient


async def web_scout_node(state: ResearchState, tavily: TavilyClient) -> dict:
    if not state["toggles"].get("web") or not state.get("plan"):
        return {"events": [{"event": "web_scout.skipped", "data": {}}]}

    queries = (state["plan"].get("search_queries") or [])[:4]
    new_candidates: list[SourceCandidate] = []
    seen_urls: set[str] = set()
    found = 0

    for query in queries:
        results = tavily.search(query, max_results=5)
        for r in results:
            if r.url not in seen_urls:
                new_candidates.append(
                    SourceCandidate(
                        url=r.url,
                        title=r.title,
                        content=r.content,
                        source="tavily",
                    )
                )
                seen_urls.add(r.url)
                found += 1

    event = {"event": "web_scout.sources_found", "data": {"count": found}}
    return {
        "source_candidates": new_candidates,
        "events": [event],
    }
