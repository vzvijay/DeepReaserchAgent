import re
from datetime import date
from pathlib import Path

from app.agents.state import ResearchState
from app.clients.openrouter import ModelTier, OpenRouterClient

REPORT_SYSTEM = """You are a competitive intelligence report writer.
Write a professional, well-structured markdown intelligence report.
All claims must be backed by the provided evidence.
Use citation markers like [1], [2] etc. and include a References section.
Structure:
# [Question as title]
## Executive Summary
## What Changed Since Last Run
## Competitor Landscape
## Key Findings
## Evidence Table (| Claim | Source | Confidence |)
## Contradictions Resolved
## Strategic Implications
## Scenarios
## Open Intelligence Gaps
## References"""


async def report_builder_node(
    state: ResearchState,
    llm: OpenRouterClient,
    reports_dir: Path,
) -> dict:
    analysis = state.get("analysis") or {}
    contradictions = state.get("contradictions", [])
    verified = state.get("verified_sources", [])
    wiki_writes = state.get("wiki_writes", [])
    events: list[dict] = []

    sources_text = "\n".join(
        f"[{i+1}] {s['url']} — {s['title']} (trust={s['trust_score']})"
        for i, s in enumerate(verified[:10])
    )
    contradictions_text = "\n".join(
        f"- {c['claim_a']} vs {c['claim_b']}: {c.get('resolution','unresolved')} (cross_run={c['cross_run']})"
        for c in contradictions
    )
    wiki_text = "\n".join(
        f"- {w['action']}: {w['type']}/{w['slug']}" for w in wiki_writes
    )

    user = f"""Research question: {state['question']}
Date: {date.today()}

Analysis summary: {analysis.get('summary', '')}

Key findings:
{chr(10).join(f'- {f}' for f in analysis.get('key_findings', []))}

Strategic implications:
{chr(10).join(f'- {i}' for i in analysis.get('strategic_implications', []))}

Contradictions resolved:
{contradictions_text}

Sources available:
{sources_text}

Intelligence memory pages updated:
{wiki_text}

Memory hits (reused from prior runs): {len(state.get('memory_hits', []))}

Write the full competitive intelligence report."""

    report_body = await llm.complete(
        ModelTier.STRONG, REPORT_SYSTEM, user, max_tokens=2000
    )

    total_pages = max(len(wiki_writes) + len(state.get("memory_hits", [])), 1)
    memory_leverage = round(len(state.get("memory_hits", [])) / total_pages, 2)

    subquestions = state.get("plan", {}).get("subquestions", [])
    coverage_final = min(1.0, len(verified) / max(len(subquestions), 1))

    cited = len(re.findall(r"\[\d+\]", report_body))
    total_claims = max(report_body.count("\n- ") + report_body.count("\n## "), 1)
    groundedness = round(min(1.0, cited / max(total_claims, 1)), 2)

    reports_dir.mkdir(parents=True, exist_ok=True)
    report_path = reports_dir / f"{state['run_id']}.md"
    header = f"""---
run_id: {state['run_id']}
question: "{state['question']}"
date: {date.today()}
groundedness: {groundedness}
coverage: {coverage_final}
memory_leverage: {memory_leverage}
sources: {len(verified)}
wiki_pages_written: {len(wiki_writes)}
memory_hits: {len(state.get('memory_hits', []))}
---

"""
    report_path.write_text(header + report_body)

    events.append(
        {
            "event": "report.completed",
            "data": {
                "path": str(report_path),
                "groundedness": groundedness,
                "coverage": coverage_final,
                "memory_leverage": memory_leverage,
            },
        }
    )

    return {
        "report_path": str(report_path),
        "groundedness": groundedness,
        "coverage_final": coverage_final,
        "memory_leverage": memory_leverage,
        "done": True,
        "events": events,
    }
