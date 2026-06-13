import json

from app.agents.state import ResearchState
from app.clients.openrouter import ModelTier, OpenRouterClient
from app.wiki.index import WikiIndex

SYSTEM = """You are a competitive intelligence research planner.
Given a CI question, produce a JSON research plan with:
- subquestions: list of 3-5 specific sub-questions
- search_queries: list of 4-6 Tavily search queries (include competitor names + year)
- wiki_targets: list of wiki page slugs likely to be relevant (from index if provided)
- coverage_target: float 0-1 representing how many subquestions must be answered

For wiki_targets: ONLY use slug values copied exactly from the memory index list.
Do not invent slugs.

Return ONLY valid JSON. No markdown fences."""

USER_TEMPLATE = """Question: {question}

Existing memory index (use to identify reusable pages):
{index_summary}

Source modes active: {toggles}

Return the research plan as JSON."""


def validate_wiki_targets(targets: list[str], wiki_index: WikiIndex) -> list[str]:
    known = wiki_index.known_slugs()
    validated: list[str] = []
    for target in targets:
        if target in known:
            validated.append(target)
            continue
        matches = wiki_index.search(target, limit=1)
        if matches:
            validated.append(matches[0]["slug"])
    return list(dict.fromkeys(validated))


async def planner_node(
    state: ResearchState, llm: OpenRouterClient, wiki_index: WikiIndex
) -> dict:
    index_entries = wiki_index.all_entries()
    index_summary = (
        "\n".join(
            f"- [{e['type']}] {e['slug']}: {e['title']}" for e in index_entries[:40]
        )
        if index_entries and state["toggles"].get("memory")
        else "Memory disabled."
    )

    user_msg = USER_TEMPLATE.format(
        question=state["question"],
        index_summary=index_summary,
        toggles=state["toggles"],
    )

    raw = await llm.complete(ModelTier.STRONG, SYSTEM, user_msg)

    try:
        plan = json.loads(raw)
    except json.JSONDecodeError:
        plan = {
            "subquestions": [state["question"]],
            "search_queries": [state["question"]],
            "wiki_targets": [],
            "coverage_target": 0.8,
        }

    if state["toggles"].get("memory"):
        plan["wiki_targets"] = validate_wiki_targets(
            plan.get("wiki_targets") or [], wiki_index
        )

    event = {
        "event": "planner.completed",
        "data": {"subquestions": plan.get("subquestions", [])},
    }
    return {
        "plan": plan,
        "events": [event],
    }
