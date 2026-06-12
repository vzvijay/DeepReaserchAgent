import json

import pytest

from app.wiki.registry import CompetitorRegistry


@pytest.fixture
def registry(tmp_path):
    data = {
        "competitors": [
            {
                "id": "cursor",
                "canonical": "Cursor",
                "aliases": ["cursor.com", "Anysphere", "cursor ai"],
                "market": "AI coding tools",
            },
            {
                "id": "github-copilot",
                "canonical": "GitHub Copilot",
                "aliases": ["copilot", "gh copilot"],
                "market": "AI coding tools",
            },
        ]
    }
    reg_file = tmp_path / "registry.json"
    reg_file.write_text(json.dumps(data))
    return CompetitorRegistry(reg_file)


def test_resolve_canonical_name(registry):
    assert registry.resolve("cursor.com") == "cursor"
    assert registry.resolve("Anysphere") == "cursor"
    assert registry.resolve("Cursor") == "cursor"


def test_resolve_unknown_returns_none(registry):
    assert registry.resolve("UnknownCorp") is None


def test_get_canonical(registry):
    assert registry.canonical_name("cursor") == "Cursor"
    assert registry.canonical_name("github-copilot") == "GitHub Copilot"


def test_list_all_ids(registry):
    ids = registry.all_ids()
    assert "cursor" in ids
    assert "github-copilot" in ids
