import pytest
from unittest.mock import AsyncMock

from app.agents.analyst import resolve_contradiction


@pytest.mark.asyncio
async def test_resolve_produces_position_and_confidence():
    mock_llm = AsyncMock()
    mock_llm.complete = AsyncMock(
        return_value='{"position": "Cursor moved to usage-based pricing", "confidence": 0.75, "rationale": "Newer source (2026) supersedes older per-seat claim (2025)."}'
    )
    result = await resolve_contradiction(
        claim_a_body="Cursor charges $20/month per seat — premium positioning.",
        claim_b_body="Cursor announced free tier for all users in June 2026.",
        trust_a=0.7,
        trust_b=0.9,
        date_a="2025-01-01",
        date_b="2026-06-01",
        llm=mock_llm,
    )
    assert "position" in result
    assert 0.0 <= result["confidence"] <= 1.0
    assert "rationale" in result


@pytest.mark.asyncio
async def test_resolve_falls_back_on_bad_json():
    mock_llm = AsyncMock()
    mock_llm.complete = AsyncMock(return_value="not json")
    result = await resolve_contradiction(
        "a", "b", 0.5, 0.6, "2025-01-01", "2026-01-01", mock_llm
    )
    assert result["position"] == "Unresolved — manual review needed"
    assert result["confidence"] == 0.3
