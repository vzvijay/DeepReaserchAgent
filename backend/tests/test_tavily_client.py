import pytest
from unittest.mock import MagicMock, patch

from app.clients.tavily import TavilyClient


@pytest.fixture
def client(tmp_path):
    return TavilyClient(api_key="test-key", cache_dir=tmp_path / "tavily")


def make_mock_result():
    return {
        "results": [
            {
                "url": "https://example.com/cursor",
                "title": "Cursor pricing",
                "content": "Cursor charges $20/seat.",
            }
        ]
    }


def test_search_returns_results(client):
    with patch.object(client._client, "search", return_value=make_mock_result()):
        results = client.search("Cursor pricing 2026")
    assert len(results) == 1
    assert results[0].url == "https://example.com/cursor"
    assert results[0].title == "Cursor pricing"


def test_search_caches_result(client):
    with patch.object(
        client._client, "search", return_value=make_mock_result()
    ) as mock_search:
        client.search("Cursor pricing 2026")
        client.search("Cursor pricing 2026")
    mock_search.assert_called_once()


def test_search_uses_cache_on_second_call(client):
    with patch.object(client._client, "search", return_value=make_mock_result()):
        first = client.search("Cursor pricing 2026")
    with patch.object(
        client._client, "search", side_effect=Exception("should not call")
    ):
        second = client.search("Cursor pricing 2026")
    assert first[0].url == second[0].url
