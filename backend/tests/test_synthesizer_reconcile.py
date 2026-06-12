import pytest
from datetime import date
from unittest.mock import AsyncMock, patch

from app.agents.synthesizer import IngestOutcome, classify_ingest_outcome
from app.wiki.store import WikiPage


def make_existing(body: str) -> WikiPage:
    return WikiPage(
        slug="cursor-pricing",
        title="Cursor pricing",
        type="move",
        competitor="Cursor",
        market="AI coding tools",
        as_of_date=date(2026, 1, 1),
        confidence=0.8,
        source_ids=["src_001"],
        superseded_by=None,
        contradicts=[],
        last_run="run_000",
        body=body,
    )


@pytest.mark.asyncio
async def test_classify_contradict():
    existing = make_existing(
        "Cursor charges $20/month per seat — premium positioning."
    )
    new_content = (
        "Cursor announced free tier for all users, abandoning per-seat pricing."
    )
    with patch(
        "app.agents.synthesizer._llm_classify",
        new=AsyncMock(return_value="contradict"),
    ):
        outcome = await classify_ingest_outcome(existing, new_content, llm=None)
    assert outcome == IngestOutcome.CONTRADICT


@pytest.mark.asyncio
async def test_classify_confirm():
    existing = make_existing("Cursor charges $20/month per seat.")
    new_content = "Cursor Pro plan remains at $20/seat/month."
    with patch(
        "app.agents.synthesizer._llm_classify",
        new=AsyncMock(return_value="confirm"),
    ):
        outcome = await classify_ingest_outcome(existing, new_content, llm=None)
    assert outcome == IngestOutcome.CONFIRM


@pytest.mark.asyncio
async def test_classify_update():
    existing = make_existing("Cursor charges $20/month per seat.")
    new_content = "Cursor raised price to $25/month per seat starting June 2026."
    with patch(
        "app.agents.synthesizer._llm_classify",
        new=AsyncMock(return_value="update"),
    ):
        outcome = await classify_ingest_outcome(existing, new_content, llm=None)
    assert outcome == IngestOutcome.UPDATE


@pytest.mark.asyncio
async def test_classify_extend():
    existing = make_existing("Cursor charges $20/month per seat.")
    new_content = "Cursor also offers a $40/month team plan with admin controls."
    with patch(
        "app.agents.synthesizer._llm_classify",
        new=AsyncMock(return_value="extend"),
    ):
        outcome = await classify_ingest_outcome(existing, new_content, llm=None)
    assert outcome == IngestOutcome.EXTEND
