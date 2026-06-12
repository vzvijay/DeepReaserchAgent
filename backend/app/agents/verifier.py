import json
from datetime import date

from app.agents.state import ResearchState, VerifiedSource
from app.clients.openrouter import ModelTier, OpenRouterClient

SYSTEM = """You are a competitive intelligence source verifier.
Score the source on 5 factors, each 0.0 to 1.0:
- source_type: 1.0=primary (official blog/release), 0.7=reputable press, 0.4=analyst opinion, 0.1=anonymous blog
- recency: 1.0=this month, 0.8=this year, 0.5=last year, 0.2=older
- corroboration: 1.0=confirmed by 3+ sources, 0.5=1-2 sources, 0.1=single unverified
- publisher: 1.0=known reputable publisher, 0.5=unknown but plausible, 0.1=anonymous
- directness: 1.0=direct statement, 0.5=inferred, 0.2=speculative

Return JSON: {"source_type":0.8,"recency":0.9,"corroboration":0.5,"publisher":0.8,"directness":0.7,"explanation":"..."}
Return ONLY valid JSON."""


def _compute_trust(factors: dict) -> float:
    weights = {
        "source_type": 0.25,
        "recency": 0.20,
        "corroboration": 0.25,
        "publisher": 0.15,
        "directness": 0.15,
    }
    return sum(factors.get(k, 0.5) * w for k, w in weights.items())


async def verifier_node(state: ResearchState, llm: OpenRouterClient) -> dict:
    candidates = state.get("source_candidates", [])
    verified: list[VerifiedSource] = []
    events: list[dict] = []

    for i, candidate in enumerate(candidates[:12]):
        if candidate["source"] in ("wiki", "curated"):
            factors = {
                "source_type": 0.9,
                "recency": 0.7,
                "corroboration": 0.7,
                "publisher": 0.9,
                "directness": 0.9,
            }
            trust = _compute_trust(factors)
        else:
            prompt = f"""URL: {candidate['url']}
Title: {candidate['title']}
Content snippet (first 400 chars):
---DATA---
{candidate['content'][:400]}
---END DATA---
Today's date: {date.today()}"""
            raw = await llm.complete(ModelTier.FAST, SYSTEM, prompt, max_tokens=300)
            try:
                factors = json.loads(raw)
            except json.JSONDecodeError:
                factors = {
                    "source_type": 0.5,
                    "recency": 0.5,
                    "corroboration": 0.5,
                    "publisher": 0.5,
                    "directness": 0.5,
                }
            trust = _compute_trust(factors)

        source_id = f"src_{i+1:03d}"
        verified.append(
            VerifiedSource(
                url=candidate["url"],
                title=candidate["title"],
                content=candidate["content"],
                trust_score=round(trust, 3),
                trust_factors=factors,
                source_id=source_id,
            )
        )
        events.append(
            {
                "event": "verifier.scored",
                "data": {"source_id": source_id, "trust": round(trust, 3)},
            }
        )

    verified = [s for s in verified if s["trust_score"] >= 0.3]

    return {"verified_sources": verified, "events": events}
