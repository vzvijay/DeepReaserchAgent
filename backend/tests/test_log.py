import pytest

from app.wiki.log import WikiLog


@pytest.fixture
def log(tmp_path):
    return WikiLog(tmp_path / "log.md")


def test_append_creates_entry(log):
    log.append(run_id="run_001", action="ingest", detail="Processed 3 sources for Cursor")
    entries = log.recent(5)
    assert len(entries) == 1
    assert entries[0]["run_id"] == "run_001"
    assert "Cursor" in entries[0]["detail"]


def test_recent_returns_last_n(log):
    for i in range(7):
        log.append(run_id=f"run_{i:03d}", action="ingest", detail=f"entry {i}")
    entries = log.recent(5)
    assert len(entries) == 5
    assert entries[-1]["detail"] == "entry 6"
