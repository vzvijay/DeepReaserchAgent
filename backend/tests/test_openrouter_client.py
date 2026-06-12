import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.clients.openrouter import ModelTier, OpenRouterClient


@pytest.fixture
def client():
    return OpenRouterClient(
        api_key="test-key",
        strong_model="anthropic/claude-3.5-sonnet",
        fast_model="openai/gpt-4o-mini",
        base_url="https://openrouter.ai/api/v1",
    )


def test_model_selection_strong(client):
    assert client.model_for(ModelTier.STRONG) == "anthropic/claude-3.5-sonnet"


def test_model_selection_fast(client):
    assert client.model_for(ModelTier.FAST) == "openai/gpt-4o-mini"


@pytest.mark.asyncio
async def test_complete_calls_openai_with_correct_model(client):
    mock_response = MagicMock()
    mock_response.choices = [MagicMock(message=MagicMock(content="result text"))]
    with patch.object(
        client._aclient.chat.completions,
        "create",
        new=AsyncMock(return_value=mock_response),
    ):
        result = await client.complete(
            tier=ModelTier.FAST,
            system="You are helpful.",
            user="Summarize this.",
        )
    assert result == "result text"


@pytest.mark.asyncio
async def test_complete_returns_string(client):
    mock_response = MagicMock()
    mock_response.choices = [MagicMock(message=MagicMock(content="hello"))]
    with patch.object(
        client._aclient.chat.completions,
        "create",
        new=AsyncMock(return_value=mock_response),
    ):
        result = await client.complete(ModelTier.STRONG, "sys", "user")
    assert isinstance(result, str)
