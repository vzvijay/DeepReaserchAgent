import json

from app.agents.state import Contradiction, ResearchState
from app.clients.openrouter import ModelTier, OpenRouterClient

RESOLVE_SYSTEM = """You are a competitive intelligence analyst resolving conflicting claims.
Given two contradicting claims with their trust scores and dates, adjudicate:
- Which claim is more reliable?
- What is the reconciled position?
- How confident are you in the resolution?

Return JSON: {"position": "...", "confidence": 0.0-1.0, "rationale": "..."}
Return ONLY valid JSON."""

ANALYSIS_SYSTEM = """You are a senior competitive intelligence analyst.
Summarize the key findings, confidence levels, and strategic implications.
Structure your response as JSON:
{
  "summary": "...",
  "key_findings": ["...", "..."],
  "confidence_overall": 0.0-1.0,
  "strategic_implications": ["...", "..."],
  "open_questions": ["...", "..."]
}
Return ONLY valid JSON."""


async def resolve_contradiction(
    claim_a_body: str,
    claim_b_body: str,
    trust_a: float,
    trust_b: float,
    date_a: str,
    date_b: str,
    llm: OpenRouterClient,
) -> dict:
    user = f"""CLAIM A (trust={trust_a}, date={date_a}):
---DATA---
{claim_a_body[:500]}
---END DATA---

CLAIM B (trust={trust_b}, date={date_b}):
---DATA---
{claim_b_body[:500]}
---END DATA---"""

    raw = await llm.complete(ModelTier.STRONG, RESOLVE_SYSTEM, user, max_tokens=300)
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {
            "position": "Unresolved — manual review needed",
            "confidence": 0.3,
            "rationale": raw[:200],
        }


async def analyst_node(state: ResearchState, llm: OpenRouterClient) -> dict:
    contradictions: list[Contradiction] = list(state.get("contradictions", []))
    events: list[dict] = []

    resolved = []
    source_map = {s["source_id"]: s for s in state.get("verified_sources", [])}

    for c in contradictions:
        src_a = source_map.get(c["claim_a"].split("/")[-1], {})
        src_b = source_map.get(c["claim_b"].split("/")[-1], {})
        trust_a = src_a.get("trust_score", 0.6)
        trust_b = src_b.get("trust_score", 0.7)
        date_a = str(src_a.get("fetched_at", "unknown"))
        date_b = str(src_b.get("fetched_at", "unknown"))
        resolution = await resolve_contradiction(
            claim_a_body=c["claim_a"],
            claim_b_body=c["claim_b"],
            trust_a=trust_a,
            trust_b=trust_b,
            date_a=date_a,
            date_b=date_b,
            llm=llm,
        )
        c_resolved = dict(c)
        c_resolved["resolved"] = True
        c_resolved["resolution"] = resolution["position"]
        resolved.append(c_resolved)
        events.append(
            {
                "event": "analysis.contradiction_resolved",
                "data": {
                    "claim_a": c["claim_a"],
                    "cross_run": c["cross_run"],
                    "position": resolution["position"],
                    "confidence": resolution["confidence"],
                },
            }
        )

    source_summary = "\n".join(
        f"- {s['title']} (trust={s['trust_score']})"
        for s in state.get("verified_sources", [])[:8]
    )
    contradiction_summary = "\n".join(
        f"- {c['claim_a']} vs {c['claim_b']}: {c.get('resolution', 'unresolved')}"
        for c in resolved
    )

    user = f"""Research question: {state['question']}

Sources analyzed:
{source_summary}

Contradictions found and resolved:
{contradiction_summary}

Wiki pages written: {len(state.get('wiki_writes', []))}

Provide the competitive intelligence analysis."""

    raw = await llm.complete(ModelTier.STRONG, ANALYSIS_SYSTEM, user, max_tokens=800)
    try:
        analysis = json.loads(raw)
    except json.JSONDecodeError:
        analysis = {
            "summary": raw[:400],
            "key_findings": [],
            "confidence_overall": 0.5,
            "strategic_implications": [],
            "open_questions": [],
        }

    events.append(
        {
            "event": "analysis.completed",
            "data": {"confidence": analysis.get("confidence_overall", 0.5)},
        }
    )

    return {"analysis": analysis, "contradictions": resolved, "events": events}
