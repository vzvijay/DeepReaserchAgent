#!/usr/bin/env python3
"""Run once off-stage to pre-warm the hero competitor wiki before the demo."""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from app.config import settings
from app.wiki.index import WikiIndex
from app.wiki.log import WikiLog
from app.wiki.store import WikiPage, WikiStore


def seed():
    store = WikiStore(settings.wiki_dir)
    index = WikiIndex(settings.index_path)
    log = WikiLog(settings.log_path)

    pages = [
        WikiPage(
            slug="cursor-profile",
            title="Cursor — Competitor Profile",
            type="competitor",
            competitor="Cursor",
            market="AI coding tools",
            as_of_date=date(2026, 1, 1),
            confidence=0.85,
            source_ids=["seed_001"],
            superseded_by=None,
            contradicts=[],
            last_run="seed",
            body="""Cursor is an AI-first code editor by Anysphere.
Pricing: $20/month Pro, $40/month Business as of early 2026.
ARR: Reported $100M ARR in Q1 2026.
Differentiators: deep IDE integration, multi-file context, agent mode.
Target market: software engineering teams at startups and mid-sized tech companies.""",
        ),
        WikiPage(
            slug="cursor-pricing-jan-2026",
            title="Cursor — Pricing Jan 2026",
            type="move",
            competitor="Cursor",
            market="AI coding tools",
            as_of_date=date(2026, 1, 15),
            confidence=0.9,
            source_ids=["seed_002"],
            superseded_by=None,
            contradicts=[],
            last_run="seed",
            body="Cursor Pro at $20/seat/month. Business plan at $40/seat/month. Premium per-seat positioning.",
        ),
        WikiPage(
            slug="ai-coding-tools-market-2026",
            title="AI Coding Tools Market Landscape 2026",
            type="market",
            competitor=None,
            market="AI coding tools",
            as_of_date=date(2026, 1, 1),
            confidence=0.75,
            source_ids=["seed_003"],
            superseded_by=None,
            contradicts=[],
            last_run="seed",
            body="""Key players: Cursor (Anysphere), GitHub Copilot (Microsoft), Windsurf (Codeium), Replit.
Total addressable market estimated at $10B+ by 2027.
Main battlegrounds: context window size, agent autonomy, IDE integration, pricing model.""",
        ),
    ]

    for page in pages:
        store.write(page)
        index.add(page)
        log.append("seed", "ingest", f"Seeded: {page.slug}")

    print(f"Seeded {len(pages)} pages into Intelligence Memory.")
    print(f"Wiki dir: {settings.wiki_dir}")


if __name__ == "__main__":
    seed()
