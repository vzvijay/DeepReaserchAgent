import json
from datetime import date
from enum import Enum
from typing import Optional

from app.agents.state import Contradiction, ResearchState, VerifiedSource, WikiWrite
from app.clients.openrouter import ModelTier, OpenRouterClient
from app.wiki.index import WikiIndex
from app.wiki.log import WikiLog
from app.wiki.registry import CompetitorRegistry
from app.wiki.store import WikiPage, WikiStore


class IngestOutcome(str, Enum):
    CONFIRM = "confirm"
    EXTEND = "extend"
    UPDATE = "update"
    CONTRADICT = "contradict"


CLASSIFY_SYSTEM = """You are a competitive intelligence analyst.
Given an EXISTING wiki claim and NEW evidence, classify the relationship.
Return exactly one word: confirm | extend | update | contradict

confirm = new evidence strongly supports existing claim
extend = new evidence adds detail without conflict
update = existing claim changes (new value, date, or detail replaces old)
contradict = new evidence directly conflicts with existing claim

Return ONLY one of: confirm, extend, update, contradict"""


async def _llm_classify(
    existing_body: str, new_content: str, llm: OpenRouterClient
) -> str:
    user = f"""EXISTING CLAIM:
---DATA---
{existing_body[:600]}
---END DATA---

NEW EVIDENCE:
---DATA---
{new_content[:600]}
---END DATA---"""
    result = await llm.complete(ModelTier.FAST, CLASSIFY_SYSTEM, user, max_tokens=10)
    word = result.strip().lower().split()[0] if result.strip() else "extend"
    return word if word in ("confirm", "extend", "update", "contradict") else "extend"


async def classify_ingest_outcome(
    existing: WikiPage, new_content: str, llm: Optional[OpenRouterClient]
) -> IngestOutcome:
    if llm is None:
        result = await _llm_classify(existing.body, new_content, llm)  # type: ignore
    else:
        result = await _llm_classify(existing.body, new_content, llm)
    return IngestOutcome(result)


SYNTHESIZE_SYSTEM = """You are a competitive intelligence wiki author.
Given evidence about a competitor or market, write a concise wiki page in markdown.
Focus on factual claims with attribution. Be specific about dates, numbers, product names.
Do NOT include YAML frontmatter — that is added separately.
Max 400 words."""


async def synthesizer_node(
    state: ResearchState,
    llm: OpenRouterClient,
    wiki_store: WikiStore,
    wiki_index: WikiIndex,
    wiki_log: WikiLog,
    registry: CompetitorRegistry,
) -> dict:
    verified_sources: list[VerifiedSource] = state.get("verified_sources", [])
    wiki_writes: list[WikiWrite] = list(state.get("wiki_writes", []))
    contradictions: list[Contradiction] = list(state.get("contradictions", []))
    events: list[dict] = []
    run_id = state["run_id"]

    for source in verified_sources[:8]:
        competitor_id = None
        for cid in registry.all_ids():
            canonical = registry.canonical_name(cid) or ""
            if (
                canonical.lower() in source["content"].lower()
                or canonical.lower() in source["title"].lower()
            ):
                competitor_id = cid
                break

        page_type = "move" if competitor_id else "market"
        canonical = registry.canonical_name(competitor_id) if competitor_id else None
        slug_base = (competitor_id or "market") + "-" + source["source_id"]

        user_prompt = f"""Write a competitive intelligence wiki page for this source:

Title: {source['title']}
URL: {source['url']}
Content:
---DATA---
{source['content'][:800]}
---END DATA---

Focus on: specific claims, dates, pricing, product moves, market signals."""

        body = await llm.complete(
            ModelTier.FAST, SYNTHESIZE_SYSTEM, user_prompt, max_tokens=500
        )

        existing = wiki_store.read(page_type, slug_base)
        action = "created"

        if existing:
            outcome = await classify_ingest_outcome(existing, body, llm)

            if outcome == IngestOutcome.CONTRADICT:
                cross_run = existing.last_run != run_id
                contradiction = Contradiction(
                    claim_a=f"{page_type}/{slug_base}",
                    claim_b=f"{page_type}/{slug_base}-new",
                    cross_run=cross_run,
                    resolved=False,
                    resolution=None,
                )
                contradictions.append(contradiction)
                events.append(
                    {
                        "event": "wiki.contradiction_found",
                        "data": {
                            "claim_a": contradiction["claim_a"],
                            "claim_b": contradiction["claim_b"],
                            "cross_run": cross_run,
                        },
                    }
                )
                existing.confidence = max(0.1, existing.confidence - 0.2)
                existing.contradicts = existing.contradicts + [
                    f"{page_type}/{slug_base}-new"
                ]
                wiki_store.write(existing)
                slug_base = slug_base + "-new"

            elif outcome == IngestOutcome.UPDATE:
                existing.superseded_by = slug_base + "-updated"
                wiki_store.write(existing)
                slug_base = slug_base + "-updated"
                action = "updated"

            elif outcome == IngestOutcome.CONFIRM:
                action = "confirmed"
            else:
                action = "extended"

        page = WikiPage(
            slug=slug_base,
            title=source["title"][:80],
            type=page_type,
            competitor=canonical,
            market="AI coding tools" if competitor_id else None,
            as_of_date=date.today(),
            confidence=round(source["trust_score"] * 0.9, 3),
            source_ids=[source["source_id"]],
            superseded_by=None,
            contradicts=[],
            last_run=run_id,
            body=body,
        )
        wiki_store.write(page)
        wiki_index.add(page)

        wiki_writes.append(WikiWrite(slug=slug_base, type=page_type, action=action))
        wiki_log.append(
            run_id=run_id, action="wiki_write", detail=f"{action}: {slug_base}"
        )
        events.append(
            {
                "event": "wiki.page_written",
                "data": {"path": f"{page_type}/{slug_base}", "action": action},
            }
        )

    return {
        "wiki_writes": wiki_writes,
        "contradictions": contradictions,
        "events": events,
    }
