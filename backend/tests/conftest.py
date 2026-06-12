import os

import pytest

os.environ.setdefault("OPENROUTER_API_KEY", "test-key")
os.environ.setdefault("TAVILY_API_KEY", "test-key")


@pytest.fixture(scope="session")
def tmp_data(tmp_path_factory):
    base = tmp_path_factory.mktemp("data")
    (base / "wiki").mkdir()
    (base / "raw" / "curated").mkdir(parents=True)
    (base / "raw" / "tavily").mkdir(parents=True)
    (base / "reports").mkdir()
    (base / "runs").mkdir()
    return base
