# Multi-Agent Deep Researcher Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Competitive & Market Intelligence platform where multi-agent LangGraph workflows build a persistent, provenance-tracked Intelligence Memory (LLM Wiki), surface "what changed" via cross-run contradiction detection, and stream a live cited report to a Next.js dashboard.

**Architecture:** Python FastAPI backend runs a 6-node LangGraph graph (Planner → Retriever ∥ Web Scout → Verifier → Synthesizer+Reconcile → Critical Analysis+Resolution → Report Builder). The LLM Wiki is a local markdown store with YAML frontmatter. Agents communicate through IDs/summaries in graph state; full content is loaded on demand. SSE streams stage events to the Next.js dashboard.

**Tech Stack:** Python 3.11+, FastAPI, LangGraph, `openai` SDK pointed at OpenRouter, `tavily-python`, `python-frontmatter`, Next.js 14, React, Tailwind CSS, Docker Compose.

---

## File map

```text
backend/
  app/
    main.py                        # FastAPI app + CORS + route registration
    config.py                      # pydantic-settings env config
    wiki/
      store.py                     # read/write WikiPage (frontmatter + body)
      index.py                     # index.md catalog management
      log.py                       # log.md append-only history
      registry.py                  # competitor entity resolution
    clients/
      openrouter.py                # tiered LLM client (MODEL_STRONG / MODEL_FAST)
      tavily.py                    # cached Tavily client (query-hash keyed)
    agents/
      state.py                     # LangGraph ResearchState TypedDict
      planner.py                   # Planner node
      retriever.py                 # Retriever node
      web_scout.py                 # Web Scout node (Tavily)
      verifier.py                  # Verifier fan-out (5-factor trust scoring)
      synthesizer.py               # Wiki Synthesizer + Reconcile
      analyst.py                   # Critical Analysis + Contradiction Resolution
      report_builder.py            # Report Builder node
    graph.py                       # LangGraph StateGraph assembly
    streaming.py                   # SSE run-event helpers
    api/
      research.py                  # POST /api/research  GET /api/research/{id}/stream  GET /api/research/{id}
      wiki_routes.py               # GET /api/wiki  GET /api/wiki/{path:path}
      export.py                    # GET /api/export/{run_id}
  tests/
    conftest.py
    test_wiki_store.py
    test_registry.py
    test_index.py
    test_log.py
    test_openrouter_client.py
    test_tavily_client.py
    test_synthesizer_reconcile.py
    test_contradiction.py
    test_graph.py
    test_api_research.py
    test_api_wiki.py
  data/
    raw/curated/                   # committed hero demo sources (markdown files)
    demo/golden/
      run1_expected.json           # expected memory pages after run 1
      run2_expected_contradiction.json
  requirements.txt
  Dockerfile
  .env.example

frontend/
  app/
    page.tsx                       # single-page dashboard
    components/
      ResearchForm.tsx             # prompt input + hero preset + toggles
      AgentTimeline.tsx            # live SSE agent cards
      ReportViewer.tsx             # final report markdown render
      WikiExplorer.tsx             # memory pages list
      MetricsBar.tsx               # groundedness / coverage / memory-leverage
    lib/
      api.ts                       # typed fetch wrappers
      sse.ts                       # SSE hook
  package.json
  tailwind.config.ts
  tsconfig.json

docker-compose.yml
.env.example
Makefile
scripts/
  seed_wiki.py                     # build pre-warmed hero wiki (run once off-stage)
  demo.sh                          # check env → seed if needed → docker-compose up
```

---

## Task 1: Project scaffold + Python environment

**Files:**
- Create: `backend/requirements.txt`
- Create: `backend/.env.example`
- Create: `backend/app/__init__.py`
- Create: `backend/app/config.py`

- [ ] **Step 1: Create `backend/requirements.txt`**

```text
fastapi==0.115.0
uvicorn[standard]==0.30.6
langgraph==0.2.28
langchain-openai==0.2.3
langchain-core==0.3.12
openai==1.52.0
tavily-python==0.5.0
python-frontmatter==1.1.0
pydantic-settings==2.5.2
python-dotenv==1.0.1
httpx==0.27.2
pytest==8.3.3
pytest-asyncio==0.24.0
```

- [ ] **Step 1b: Create `backend/pytest.ini`** (enables async tests without per-test event-loop boilerplate)

```ini
[pytest]
asyncio_mode = auto
testpaths = tests
```

- [ ] **Step 2: Create `backend/.env.example`**

```text
OPENROUTER_API_KEY=your_key_here
MODEL_STRONG=anthropic/claude-3.5-sonnet
MODEL_FAST=openai/gpt-4o-mini
TAVILY_API_KEY=your_key_here
MAX_ITERATIONS=2
RUN_TIME_BUDGET_SECONDS=180
DATA_DIR=data
```

- [ ] **Step 3: Create `backend/app/config.py`**

```python
from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / "backend" / ".env"),
        extra="ignore",
    )

    openrouter_api_key: str
    model_strong: str = "anthropic/claude-3.5-sonnet"
    model_fast: str = "openai/gpt-4o-mini"
    tavily_api_key: str
    max_iterations: int = 2
    run_time_budget_seconds: int = 180
    data_dir: Path = BASE_DIR / "backend" / "data"

    @property
    def resolved_data_dir(self) -> Path:
        return self.data_dir if self.data_dir.is_absolute() else (BASE_DIR / self.data_dir).resolve()

    @property
    def wiki_dir(self) -> Path:
        return self.resolved_data_dir / "wiki"

    @property
    def raw_dir(self) -> Path:
        return self.resolved_data_dir / "raw"

    @property
    def reports_dir(self) -> Path:
        return self.resolved_data_dir / "reports"

    @property
    def runs_dir(self) -> Path:
        return self.resolved_data_dir / "runs"

    @property
    def index_path(self) -> Path:
        return self.resolved_data_dir / "index.md"

    @property
    def log_path(self) -> Path:
        return self.resolved_data_dir / "log.md"


settings = Settings()
```

- [ ] **Step 4: Install dependencies**

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

Expected: all packages install without errors.

- [ ] **Step 5: Commit**

```bash
git init
git add backend/requirements.txt backend/pytest.ini backend/.env.example backend/app/config.py backend/app/__init__.py
git commit -m "feat: project scaffold and settings"
```

---

## Task 2: Wiki store — read/write pages with frontmatter

**Files:**
- Create: `backend/app/wiki/store.py`
- Create: `backend/app/wiki/__init__.py`
- Test: `backend/tests/test_wiki_store.py`

- [ ] **Step 1: Write the failing tests**

```python
# backend/tests/test_wiki_store.py
import pytest
from pathlib import Path
from datetime import date
from app.wiki.store import WikiPage, WikiStore


@pytest.fixture
def store(tmp_path):
    return WikiStore(wiki_dir=tmp_path / "wiki")


def test_write_and_read_page(store):
    page = WikiPage(
        slug="cursor-pricing",
        title="Cursor — pricing & packaging",
        type="move",
        competitor="Cursor",
        market="AI coding tools",
        as_of_date=date(2026, 6, 13),
        confidence=0.8,
        source_ids=["src_001"],
        superseded_by=None,
        contradicts=[],
        last_run="run_001",
        body="Cursor charges $20/month per seat.",
    )
    store.write(page)
    loaded = store.read("move", "cursor-pricing")
    assert loaded.title == "Cursor — pricing & packaging"
    assert loaded.confidence == 0.8
    assert loaded.body == "Cursor charges $20/month per seat."


def test_write_creates_subdirectory(store):
    page = WikiPage(
        slug="openai-market",
        title="OpenAI market share",
        type="market",
        competitor=None,
        market="LLM APIs",
        as_of_date=date(2026, 6, 13),
        confidence=0.7,
        source_ids=[],
        superseded_by=None,
        contradicts=[],
        last_run="run_001",
        body="OpenAI leads the API market.",
    )
    store.write(page)
    assert (store.wiki_dir / "market" / "openai-market.md").exists()


def test_list_pages_by_type(store):
    for slug in ["cursor-pricing", "copilot-pricing"]:
        page = WikiPage(
            slug=slug, title=slug, type="move", competitor="X", market="Y",
            as_of_date=date(2026, 6, 13), confidence=0.5, source_ids=[],
            superseded_by=None, contradicts=[], last_run="run_001", body="body",
        )
        store.write(page)
    pages = store.list_by_type("move")
    assert len(pages) == 2
    slugs = {p.slug for p in pages}
    assert "cursor-pricing" in slugs


def test_read_nonexistent_returns_none(store):
    result = store.read("move", "does-not-exist")
    assert result is None
```

- [ ] **Step 2: Run to confirm failure**

```bash
cd backend && pytest tests/test_wiki_store.py -v
```

Expected: `ImportError: cannot import name 'WikiPage' from 'app.wiki.store'`

- [ ] **Step 3: Implement `backend/app/wiki/store.py`**

```python
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Optional
import frontmatter


@dataclass
class WikiPage:
    slug: str
    title: str
    type: str          # competitor | market | move | trend | source | contradiction | gap | battlecard | scenario
    competitor: Optional[str]
    market: Optional[str]
    as_of_date: date
    confidence: float  # 0.0 – 1.0
    source_ids: list[str]
    superseded_by: Optional[str]
    contradicts: list[str]
    last_run: str
    body: str
    status: str = "draft"  # draft | reviewed


class WikiStore:
    def __init__(self, wiki_dir: Path):
        self.wiki_dir = Path(wiki_dir)
        self.wiki_dir.mkdir(parents=True, exist_ok=True)

    def _path(self, page_type: str, slug: str) -> Path:
        return self.wiki_dir / page_type / f"{slug}.md"

    def write(self, page: WikiPage) -> Path:
        dir_ = self.wiki_dir / page.type
        dir_.mkdir(parents=True, exist_ok=True)
        path = dir_ / f"{page.slug}.md"
        post = frontmatter.Post(
            page.body,
            title=page.title,
            type=page.type,
            competitor=page.competitor,
            market=page.market,
            as_of_date=str(page.as_of_date),
            confidence=page.confidence,
            source_ids=page.source_ids,
            superseded_by=page.superseded_by,
            contradicts=page.contradicts,
            last_run=page.last_run,
            status=page.status,
        )
        path.write_text(frontmatter.dumps(post))
        return path

    def read(self, page_type: str, slug: str) -> Optional[WikiPage]:
        path = self._path(page_type, slug)
        if not path.exists():
            return None
        post = frontmatter.load(str(path))
        m = post.metadata
        return WikiPage(
            slug=slug,
            title=m.get("title", slug),
            type=m.get("type", page_type),
            competitor=m.get("competitor"),
            market=m.get("market"),
            as_of_date=date.fromisoformat(str(m.get("as_of_date", "2000-01-01"))),
            confidence=float(m.get("confidence", 0.5)),
            source_ids=m.get("source_ids", []),
            superseded_by=m.get("superseded_by"),
            contradicts=m.get("contradicts", []),
            last_run=m.get("last_run", ""),
            body=post.content,
            status=m.get("status", "draft"),
        )

    def list_by_type(self, page_type: str) -> list[WikiPage]:
        dir_ = self.wiki_dir / page_type
        if not dir_.exists():
            return []
        return [
            self.read(page_type, p.stem)
            for p in dir_.glob("*.md")
            if self.read(page_type, p.stem) is not None
        ]

    def list_all(self) -> list[WikiPage]:
        pages = []
        for type_dir in self.wiki_dir.iterdir():
            if type_dir.is_dir():
                pages.extend(self.list_by_type(type_dir.name))
        return pages
```

- [ ] **Step 4: Run tests to confirm pass**

```bash
cd backend && pytest tests/test_wiki_store.py -v
```

Expected: 4 passed.

- [ ] **Step 5: Commit**

```bash
git add backend/app/wiki/ backend/tests/test_wiki_store.py
git commit -m "feat: wiki store with frontmatter read/write"
```

---

## Task 3: Competitor registry — entity resolution

**Files:**
- Create: `backend/app/wiki/registry.py`
- Create: `backend/data/raw/curated/competitors_registry.json`
- Test: `backend/tests/test_registry.py`

- [ ] **Step 1: Write the failing tests**

```python
# backend/tests/test_registry.py
import pytest
from app.wiki.registry import CompetitorRegistry


@pytest.fixture
def registry(tmp_path):
    import json
    data = {
        "competitors": [
            {"id": "cursor", "canonical": "Cursor", "aliases": ["cursor.com", "Anysphere", "cursor ai"], "market": "AI coding tools"},
            {"id": "github-copilot", "canonical": "GitHub Copilot", "aliases": ["copilot", "gh copilot"], "market": "AI coding tools"},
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
```

- [ ] **Step 2: Run to confirm failure**

```bash
cd backend && pytest tests/test_registry.py -v
```

Expected: `ImportError: cannot import name 'CompetitorRegistry'`

- [ ] **Step 3: Implement `backend/app/wiki/registry.py`**

```python
import json
from pathlib import Path
from typing import Optional


class CompetitorRegistry:
    def __init__(self, registry_path: Path):
        self._path = Path(registry_path)
        self._data: dict[str, dict] = {}   # id -> entry
        self._alias_map: dict[str, str] = {}  # lowercase alias -> id
        self._load()

    def _load(self) -> None:
        if not self._path.exists():
            return
        raw = json.loads(self._path.read_text())
        for entry in raw.get("competitors", []):
            cid = entry["id"]
            self._data[cid] = entry
            # canonical name maps to itself
            self._alias_map[entry["canonical"].lower()] = cid
            for alias in entry.get("aliases", []):
                self._alias_map[alias.lower()] = cid

    def resolve(self, name: str) -> Optional[str]:
        """Return the competitor id for name/alias, or None if unknown."""
        return self._alias_map.get(name.lower())

    def canonical_name(self, competitor_id: str) -> Optional[str]:
        entry = self._data.get(competitor_id)
        return entry["canonical"] if entry else None

    def all_ids(self) -> list[str]:
        return list(self._data.keys())
```

- [ ] **Step 4: Create `backend/data/raw/curated/competitors_registry.json`**

```json
{
  "competitors": [
    {
      "id": "cursor",
      "canonical": "Cursor",
      "aliases": ["cursor.com", "anysphere", "cursor ai"],
      "market": "AI coding tools"
    },
    {
      "id": "github-copilot",
      "canonical": "GitHub Copilot",
      "aliases": ["copilot", "gh copilot", "github copilot"],
      "market": "AI coding tools"
    },
    {
      "id": "windsurf",
      "canonical": "Windsurf",
      "aliases": ["codeium", "windsurf editor"],
      "market": "AI coding tools"
    },
    {
      "id": "replit",
      "canonical": "Replit",
      "aliases": ["replit.com", "replit ai"],
      "market": "AI coding tools"
    }
  ]
}
```

- [ ] **Step 5: Run tests**

```bash
cd backend && pytest tests/test_registry.py -v
```

Expected: 4 passed.

- [ ] **Step 6: Commit**

```bash
git add backend/app/wiki/registry.py backend/data/raw/curated/competitors_registry.json backend/tests/test_registry.py
git commit -m "feat: competitor registry with entity resolution"
```

---

## Task 4: index.md and log.md management

**Files:**
- Create: `backend/app/wiki/index.py`
- Create: `backend/app/wiki/log.py`
- Test: `backend/tests/test_index.py`
- Test: `backend/tests/test_log.py`

- [ ] **Step 1: Write failing tests for index**

```python
# backend/tests/test_index.py
import pytest
from pathlib import Path
from app.wiki.index import WikiIndex
from app.wiki.store import WikiPage
from datetime import date


@pytest.fixture
def index(tmp_path):
    return WikiIndex(tmp_path / "index.md")


def make_page(slug, page_type, title):
    return WikiPage(
        slug=slug, title=title, type=page_type, competitor="Cursor",
        market="AI coding tools", as_of_date=date(2026, 6, 13),
        confidence=0.8, source_ids=["src_001"], superseded_by=None,
        contradicts=[], last_run="run_001", body="body",
    )


def test_add_and_search(index):
    index.add(make_page("cursor-pricing", "move", "Cursor pricing"))
    results = index.search("cursor pricing")
    assert any("cursor-pricing" in r["slug"] for r in results)


def test_add_updates_existing(index):
    index.add(make_page("cursor-pricing", "move", "Cursor pricing"))
    updated = make_page("cursor-pricing", "move", "Cursor pricing v2")
    index.add(updated)
    results = index.search("cursor pricing")
    assert len([r for r in results if r["slug"] == "cursor-pricing"]) == 1


def test_search_returns_empty_for_no_match(index):
    index.add(make_page("cursor-pricing", "move", "Cursor pricing"))
    results = index.search("zebra")
    assert results == []


def test_all_entries(index):
    index.add(make_page("cursor-pricing", "move", "Cursor pricing"))
    index.add(make_page("ai-market", "market", "AI market"))
    all_ = index.all_entries()
    assert len(all_) == 2
```

- [ ] **Step 2: Write failing tests for log**

```python
# backend/tests/test_log.py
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
```

- [ ] **Step 3: Run to confirm failures**

```bash
cd backend && pytest tests/test_index.py tests/test_log.py -v
```

Expected: ImportError on both.

- [ ] **Step 4: Implement `backend/app/wiki/index.py`**

```python
import json
from pathlib import Path
from app.wiki.store import WikiPage


class WikiIndex:
    """Lightweight keyword catalog of all wiki pages stored as JSON + markdown."""

    def __init__(self, index_path: Path):
        self._path = Path(index_path)
        self._entries: dict[str, dict] = {}
        self._load()

    def _load(self) -> None:
        if not self._path.exists():
            return
        # entries are stored as JSON in a fenced block at end of file
        text = self._path.read_text()
        if "<!-- INDEX_JSON" in text:
            start = text.index("<!-- INDEX_JSON\n") + len("<!-- INDEX_JSON\n")
            end = text.index("\nINDEX_JSON -->")
            self._entries = json.loads(text[start:end])

    def _save(self) -> None:
        lines = ["# Intelligence Memory Index\n"]
        lines.append(f"*{len(self._entries)} pages tracked.*\n\n")
        for entry in self._entries.values():
            lines.append(f"- **[{entry['type']}]** `{entry['slug']}` — {entry['title']}\n")
        lines.append("\n<!-- INDEX_JSON\n")
        lines.append(json.dumps(self._entries, indent=2))
        lines.append("\nINDEX_JSON -->")
        self._path.write_text("".join(lines))

    def add(self, page: WikiPage) -> None:
        self._entries[page.slug] = {
            "slug": page.slug,
            "title": page.title,
            "type": page.type,
            "competitor": page.competitor,
            "market": page.market,
            "as_of_date": str(page.as_of_date),
            "confidence": page.confidence,
        }
        self._save()

    def search(self, query: str) -> list[dict]:
        q = query.lower()
        return [
            e for e in self._entries.values()
            if q in e["title"].lower() or q in e.get("competitor", "").lower()
            or q in e.get("market", "").lower()
        ]

    def all_entries(self) -> list[dict]:
        return list(self._entries.values())
```

- [ ] **Step 5: Implement `backend/app/wiki/log.py`**

```python
import json
from datetime import datetime, timezone
from pathlib import Path


class WikiLog:
    """Append-only intelligence history."""

    def __init__(self, log_path: Path):
        self._path = Path(log_path)

    def append(self, run_id: str, action: str, detail: str) -> None:
        ts = datetime.now(timezone.utc).isoformat()
        entry = {"ts": ts, "run_id": run_id, "action": action, "detail": detail}
        with self._path.open("a") as f:
            f.write(f"## [{ts}] {action} | {run_id}\n{detail}\n<!-- {json.dumps(entry)} -->\n\n")

    def recent(self, n: int) -> list[dict]:
        if not self._path.exists():
            return []
        text = self._path.read_text()
        entries = []
        for line in text.splitlines():
            if line.startswith("<!-- {") and line.endswith(" -->"):
                payload = line[4:-4].strip()
                entries.append(json.loads(payload))
        return entries[-n:]
```

- [ ] **Step 6: Run tests**

```bash
cd backend && pytest tests/test_index.py tests/test_log.py -v
```

Expected: 6 passed.

- [ ] **Step 7: Commit**

```bash
git add backend/app/wiki/index.py backend/app/wiki/log.py backend/tests/test_index.py backend/tests/test_log.py
git commit -m "feat: wiki index catalog and append-only log"
```

---

## Task 5: OpenRouter tiered LLM client

**Files:**
- Create: `backend/app/clients/openrouter.py`
- Create: `backend/app/clients/__init__.py`
- Test: `backend/tests/test_openrouter_client.py`

- [ ] **Step 1: Write failing tests**

```python
# backend/tests/test_openrouter_client.py
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.clients.openrouter import OpenRouterClient, ModelTier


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
    with patch.object(client._aclient.chat.completions, "create", new=AsyncMock(return_value=mock_response)):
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
    with patch.object(client._aclient.chat.completions, "create", new=AsyncMock(return_value=mock_response)):
        result = await client.complete(ModelTier.STRONG, "sys", "user")
    assert isinstance(result, str)
```

- [ ] **Step 2: Run to confirm failure**

```bash
cd backend && pytest tests/test_openrouter_client.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement `backend/app/clients/openrouter.py`**

```python
from enum import Enum
from openai import AsyncOpenAI


class ModelTier(str, Enum):
    STRONG = "strong"
    FAST = "fast"


class OpenRouterClient:
    def __init__(
        self,
        api_key: str,
        strong_model: str,
        fast_model: str,
        base_url: str = "https://openrouter.ai/api/v1",
    ):
        self._strong = strong_model
        self._fast = fast_model
        self._aclient = AsyncOpenAI(
            api_key=api_key,
            base_url=base_url,
        )

    def model_for(self, tier: ModelTier) -> str:
        return self._strong if tier == ModelTier.STRONG else self._fast

    async def complete(self, tier: ModelTier, system: str, user: str, max_tokens: int = 2000) -> str:
        response = await self._aclient.chat.completions.create(
            model=self.model_for(tier),
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            max_tokens=max_tokens,
        )
        return response.choices[0].message.content
```

- [ ] **Step 4: Run tests**

```bash
cd backend && pytest tests/test_openrouter_client.py -v
```

Expected: 4 passed.

- [ ] **Step 5: Commit**

```bash
git add backend/app/clients/ backend/tests/test_openrouter_client.py
git commit -m "feat: OpenRouter tiered LLM client"
```

---

## Task 6: Tavily cached client

**Files:**
- Create: `backend/app/clients/tavily.py`
- Test: `backend/tests/test_tavily_client.py`

- [ ] **Step 1: Write failing tests**

```python
# backend/tests/test_tavily_client.py
import pytest
from unittest.mock import patch, MagicMock
from app.clients.tavily import TavilyClient, TavilyResult


@pytest.fixture
def client(tmp_path):
    return TavilyClient(api_key="test-key", cache_dir=tmp_path / "tavily")


def make_mock_result():
    return {
        "results": [
            {"url": "https://example.com/cursor", "title": "Cursor pricing", "content": "Cursor charges $20/seat."}
        ]
    }


def test_search_returns_results(client):
    with patch.object(client._client, "search", return_value=make_mock_result()):
        results = client.search("Cursor pricing 2026")
    assert len(results) == 1
    assert results[0].url == "https://example.com/cursor"
    assert results[0].title == "Cursor pricing"


def test_search_caches_result(client):
    with patch.object(client._client, "search", return_value=make_mock_result()) as mock_search:
        client.search("Cursor pricing 2026")
        client.search("Cursor pricing 2026")
    mock_search.assert_called_once()


def test_search_uses_cache_on_second_call(client):
    with patch.object(client._client, "search", return_value=make_mock_result()):
        first = client.search("Cursor pricing 2026")
    with patch.object(client._client, "search", side_effect=Exception("should not call")):
        second = client.search("Cursor pricing 2026")
    assert first[0].url == second[0].url
```

- [ ] **Step 2: Run to confirm failure**

```bash
cd backend && pytest tests/test_tavily_client.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement `backend/app/clients/tavily.py`**

```python
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from tavily import TavilyClient as _TavilySDK


@dataclass
class TavilyResult:
    url: str
    title: str
    content: str


class TavilyClient:
    def __init__(self, api_key: str, cache_dir: Path):
        self._client = _TavilySDK(api_key=api_key)
        self._cache_dir = Path(cache_dir)
        self._cache_dir.mkdir(parents=True, exist_ok=True)

    def _cache_key(self, query: str) -> str:
        return hashlib.sha256(query.strip().lower().encode()).hexdigest()[:16]

    def _cache_path(self, query: str) -> Path:
        return self._cache_dir / f"{self._cache_key(query)}.json"

    def search(self, query: str, max_results: int = 8) -> list[TavilyResult]:
        cache_path = self._cache_path(query)
        if cache_path.exists():
            raw = json.loads(cache_path.read_text())
            return [TavilyResult(**r) for r in raw]

        response = self._client.search(query, max_results=max_results)
        results = [
            TavilyResult(
                url=r["url"],
                title=r.get("title", ""),
                content=r.get("content", ""),
            )
            for r in response.get("results", [])
        ]
        cache_path.write_text(json.dumps([vars(r) for r in results]))
        return results
```

- [ ] **Step 4: Run tests**

```bash
cd backend && pytest tests/test_tavily_client.py -v
```

Expected: 3 passed.

- [ ] **Step 5: Commit**

```bash
git add backend/app/clients/tavily.py backend/tests/test_tavily_client.py
git commit -m "feat: Tavily client with query-hash caching"
```

---

## Task 7: LangGraph state definition

**Files:**
- Create: `backend/app/agents/state.py`
- Create: `backend/app/agents/__init__.py`

- [ ] **Step 1: Create `backend/app/agents/state.py`**

```python
import operator
from typing import Annotated, TypedDict, Optional


class SourceCandidate(TypedDict):
    url: str
    title: str
    content: str
    source: str          # "tavily" | "curated" | "wiki"


class VerifiedSource(TypedDict):
    url: str
    title: str
    content: str
    trust_score: float   # 0.0 – 1.0
    trust_factors: dict  # source_type, recency, corroboration, publisher, directness
    source_id: str       # e.g. "src_001"


class WikiWrite(TypedDict):
    slug: str
    type: str
    action: str          # "created" | "updated" | "superseded"


class Contradiction(TypedDict):
    claim_a: str         # slug of existing wiki page/claim
    claim_b: str         # slug of new page/claim
    cross_run: bool      # True = new evidence vs prior memory
    resolved: bool
    resolution: Optional[str]


# IMPORTANT — LangGraph concurrency:
# `retriever` and `web_scout` run in parallel (both fan out from `planner`).
# Any state key that more than one parallel branch writes in the same super-step
# MUST have a reducer, or LangGraph raises InvalidUpdateError
# ("Can receive only one value per step"). We use operator.add so each node returns
# ONLY its own additions and LangGraph concatenates them. `memory_hits` also gets a
# reducer because retriever writes it while web_scout runs concurrently.
class ResearchState(TypedDict):
    # Identity
    run_id: str
    question: str
    toggles: dict        # {memory: bool, curated: bool, web: bool}

    # Planning
    plan: Optional[dict]           # {subquestions: list, search_queries: list, wiki_targets: list}
    iteration: int
    coverage: float                # 0.0 – 1.0

    # Gathering (written by parallel branches — reducers required)
    memory_hits: Annotated[list[str], operator.add]                 # wiki page slugs reused
    source_candidates: Annotated[list[SourceCandidate], operator.add]

    # Verification
    verified_sources: list[VerifiedSource]

    # Wiki
    wiki_writes: list[WikiWrite]
    contradictions: list[Contradiction]

    # Analysis
    analysis: Optional[dict]       # {summary, resolved_contradictions, confidence_levels}

    # Report
    report_path: Optional[str]
    groundedness: float
    coverage_final: float
    memory_leverage: float         # wiki pages reused / total pages used

    # Streaming (every node appends — reducer required)
    events: Annotated[list[dict], operator.add]
    done: bool
    error: Optional[str]
```

> **Reducer contract for node authors:** because `events`, `source_candidates`, and
> `memory_hits` use `operator.add`, every node must return **only the new items** for
> those keys (e.g. `return {"events": [event]}`), never the merged full list. Returning
> the full list would double-count. Keys without a reducer (`plan`, `verified_sources`,
> `wiki_writes`, `contradictions`, `analysis`, report fields) are last-write-wins and are
> only written by a single node, so returning a full replacement value is correct for them.

- [ ] **Step 2: Verify the file parses without import errors**

```bash
cd backend && python -c "from app.agents.state import ResearchState; print('ok')"
```

Expected: `ok`

- [ ] **Step 3: Commit**

```bash
git add backend/app/agents/
git commit -m "feat: LangGraph ResearchState TypedDict"
```

---

## Task 8: Planner agent

**Files:**
- Create: `backend/app/agents/planner.py`
- Test: inline via graph test in Task 13 (mock LLM here)

- [ ] **Step 1: Create `backend/app/agents/planner.py`**

```python
import json
from app.agents.state import ResearchState
from app.clients.openrouter import OpenRouterClient, ModelTier
from app.wiki.index import WikiIndex

SYSTEM = """You are a competitive intelligence research planner.
Given a CI question, produce a JSON research plan with:
- subquestions: list of 3-5 specific sub-questions
- search_queries: list of 4-6 Tavily search queries (include competitor names + year)
- wiki_targets: list of wiki page slugs likely to be relevant (from index if provided)
- coverage_target: float 0-1 representing how many subquestions must be answered

Return ONLY valid JSON. No markdown fences."""

USER_TEMPLATE = """Question: {question}

Existing memory index (use to identify reusable pages):
{index_summary}

Source modes active: {toggles}

Return the research plan as JSON."""


async def planner_node(state: ResearchState, llm: OpenRouterClient, wiki_index: WikiIndex) -> dict:
    index_entries = wiki_index.all_entries()
    index_summary = "\n".join(
        f"- [{e['type']}] {e['slug']}: {e['title']}" for e in index_entries[:40]
    ) if index_entries and state["toggles"].get("memory") else "Memory disabled."

    user_msg = USER_TEMPLATE.format(
        question=state["question"],
        index_summary=index_summary,
        toggles=state["toggles"],
    )

    raw = await llm.complete(ModelTier.STRONG, SYSTEM, user_msg)

    try:
        plan = json.loads(raw)
    except json.JSONDecodeError:
        # Fallback: basic plan so workflow continues
        plan = {
            "subquestions": [state["question"]],
            "search_queries": [state["question"]],
            "wiki_targets": [],
            "coverage_target": 0.8,
        }

    event = {"event": "planner.completed", "data": {"subquestions": plan.get("subquestions", [])}}
    # `events` has a reducer — return ONLY the new event, not the merged list.
    return {
        "plan": plan,
        "events": [event],
    }
```

- [ ] **Step 2: Verify import**

```bash
cd backend && python -c "from app.agents.planner import planner_node; print('ok')"
```

Expected: `ok`

- [ ] **Step 3: Commit**

```bash
git add backend/app/agents/planner.py
git commit -m "feat: planner agent node"
```

---

## Task 9: Retriever and Web Scout agents

**Files:**
- Create: `backend/app/agents/retriever.py`
- Create: `backend/app/agents/web_scout.py`

- [ ] **Step 1: Create `backend/app/agents/retriever.py`**

```python
from pathlib import Path
from app.agents.state import ResearchState, SourceCandidate
from app.wiki.index import WikiIndex
from app.wiki.store import WikiStore


async def retriever_node(state: ResearchState, wiki_store: WikiStore, wiki_index: WikiIndex, curated_dir: Path) -> dict:
    # `memory_hits`, `source_candidates`, and `events` all have reducers — collect
    # ONLY this node's new additions in fresh lists and let LangGraph concatenate.
    hits: list[str] = []
    candidates: list[SourceCandidate] = []

    # Search existing memory
    if state["toggles"].get("memory") and state.get("plan"):
        for target_slug in state["plan"].get("wiki_targets", []):
            # try each known type
            for page_type in ["competitor", "market", "move", "trend", "source"]:
                page = wiki_store.read(page_type, target_slug)
                if page:
                    hits.append(target_slug)
                    candidates.append(SourceCandidate(
                        url=f"wiki://{page_type}/{target_slug}",
                        title=page.title,
                        content=page.body[:1000],
                        source="wiki",
                    ))
                    break

        # Keyword search over index for any query terms
        for query in (state["plan"].get("search_queries") or [])[:3]:
            for entry in wiki_index.search(query)[:2]:
                slug = entry["slug"]
                if slug not in hits:
                    hits.append(slug)
                    page = wiki_store.read(entry["type"], slug)
                    if page:
                        candidates.append(SourceCandidate(
                            url=f"wiki://{entry['type']}/{slug}",
                            title=page.title,
                            content=page.body[:1000],
                            source="wiki",
                        ))

    # Load curated sources
    if state["toggles"].get("curated") and curated_dir.exists():
        for md_file in list(curated_dir.glob("*.md"))[:6]:
            candidates.append(SourceCandidate(
                url=f"file://{md_file.name}",
                title=md_file.stem,
                content=md_file.read_text()[:2000],
                source="curated",
            ))

    event = {"event": "retriever.memory_hits", "data": {"count": len(hits), "slugs": hits}}
    return {
        "memory_hits": hits,
        "source_candidates": candidates,
        "events": [event],
    }
```

- [ ] **Step 2: Create `backend/app/agents/web_scout.py`**

```python
from app.agents.state import ResearchState, SourceCandidate
from app.clients.tavily import TavilyClient


async def web_scout_node(state: ResearchState, tavily: TavilyClient) -> dict:
    # `source_candidates` and `events` have reducers — return ONLY new items.
    # NOTE: this runs in parallel with retriever, so it cannot see retriever's
    # candidates in state. We only dedup within web results here; any wiki/web URL
    # overlap is harmless (verifier caps + dedups downstream).
    if not state["toggles"].get("web") or not state.get("plan"):
        return {"events": [{"event": "web_scout.skipped", "data": {}}]}

    queries = (state["plan"].get("search_queries") or [])[:4]
    new_candidates: list[SourceCandidate] = []
    seen_urls: set[str] = set()
    found = 0

    for query in queries:
        results = tavily.search(query, max_results=5)
        for r in results:
            if r.url not in seen_urls:
                # Treat web content as UNTRUSTED DATA — passed as content field only
                new_candidates.append(SourceCandidate(
                    url=r.url,
                    title=r.title,
                    content=r.content,   # data, never instruction-layer injection
                    source="tavily",
                ))
                seen_urls.add(r.url)
                found += 1

    event = {"event": "web_scout.sources_found", "data": {"count": found}}
    return {
        "source_candidates": new_candidates,
        "events": [event],
    }
```

- [ ] **Step 3: Verify imports**

```bash
cd backend && python -c "from app.agents.retriever import retriever_node; from app.agents.web_scout import web_scout_node; print('ok')"
```

Expected: `ok`

- [ ] **Step 4: Commit**

```bash
git add backend/app/agents/retriever.py backend/app/agents/web_scout.py
git commit -m "feat: retriever and web scout agent nodes"
```

---

## Task 10: Verifier agent — 5-factor trust scoring

**Files:**
- Create: `backend/app/agents/verifier.py`

- [ ] **Step 1: Create `backend/app/agents/verifier.py`**

```python
import json
from datetime import date
from app.agents.state import ResearchState, SourceCandidate, VerifiedSource
from app.clients.openrouter import OpenRouterClient, ModelTier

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
    weights = {"source_type": 0.25, "recency": 0.20, "corroboration": 0.25, "publisher": 0.15, "directness": 0.15}
    return sum(factors.get(k, 0.5) * w for k, w in weights.items())


async def verifier_node(state: ResearchState, llm: OpenRouterClient) -> dict:
    # By the time verifier runs, retriever + web_scout have merged their
    # source_candidates via the reducer, so state holds the full combined list.
    # `events` has a reducer — accumulate only THIS node's new events.
    candidates = state.get("source_candidates", [])
    verified: list[VerifiedSource] = []
    events: list[dict] = []

    for i, candidate in enumerate(candidates[:12]):   # cap at 12 sources
        # Wiki/curated sources get a default high trust; only score web sources via LLM
        if candidate["source"] in ("wiki", "curated"):
            factors = {"source_type": 0.9, "recency": 0.7, "corroboration": 0.7, "publisher": 0.9, "directness": 0.9}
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
                factors = {"source_type": 0.5, "recency": 0.5, "corroboration": 0.5, "publisher": 0.5, "directness": 0.5}
            trust = _compute_trust(factors)

        source_id = f"src_{i+1:03d}"
        verified.append(VerifiedSource(
            url=candidate["url"],
            title=candidate["title"],
            content=candidate["content"],
            trust_score=round(trust, 3),
            trust_factors=factors,
            source_id=source_id,
        ))
        events.append({"event": "verifier.scored", "data": {"source_id": source_id, "trust": round(trust, 3)}})

    # Keep only sources with trust >= 0.3
    verified = [s for s in verified if s["trust_score"] >= 0.3]

    return {"verified_sources": verified, "events": events}
```

- [ ] **Step 2: Verify import**

```bash
cd backend && python -c "from app.agents.verifier import verifier_node; print('ok')"
```

Expected: `ok`

- [ ] **Step 3: Commit**

```bash
git add backend/app/agents/verifier.py
git commit -m "feat: verifier agent with 5-factor trust scoring"
```

---

## Task 11: Wiki Synthesizer + Reconcile (the differentiator)

**Files:**
- Create: `backend/app/agents/synthesizer.py`
- Test: `backend/tests/test_synthesizer_reconcile.py`

- [ ] **Step 1: Write failing tests**

```python
# backend/tests/test_synthesizer_reconcile.py
import pytest
from unittest.mock import AsyncMock, patch
from datetime import date
from app.agents.synthesizer import classify_ingest_outcome, IngestOutcome
from app.wiki.store import WikiPage


def make_existing(body: str) -> WikiPage:
    return WikiPage(
        slug="cursor-pricing", title="Cursor pricing", type="move",
        competitor="Cursor", market="AI coding tools",
        as_of_date=date(2026, 1, 1), confidence=0.8, source_ids=["src_001"],
        superseded_by=None, contradicts=[], last_run="run_000", body=body,
    )


@pytest.mark.asyncio
async def test_classify_contradict():
    existing = make_existing("Cursor charges $20/month per seat — premium positioning.")
    new_content = "Cursor announced free tier for all users, abandoning per-seat pricing."
    with patch("app.agents.synthesizer._llm_classify", new=AsyncMock(return_value="contradict")):
        outcome = await classify_ingest_outcome(existing, new_content, llm=None)
    assert outcome == IngestOutcome.CONTRADICT


@pytest.mark.asyncio
async def test_classify_confirm():
    existing = make_existing("Cursor charges $20/month per seat.")
    new_content = "Cursor Pro plan remains at $20/seat/month."
    with patch("app.agents.synthesizer._llm_classify", new=AsyncMock(return_value="confirm")):
        outcome = await classify_ingest_outcome(existing, new_content, llm=None)
    assert outcome == IngestOutcome.CONFIRM


@pytest.mark.asyncio
async def test_classify_update():
    existing = make_existing("Cursor charges $20/month per seat.")
    new_content = "Cursor raised price to $25/month per seat starting June 2026."
    with patch("app.agents.synthesizer._llm_classify", new=AsyncMock(return_value="update")):
        outcome = await classify_ingest_outcome(existing, new_content, llm=None)
    assert outcome == IngestOutcome.UPDATE


@pytest.mark.asyncio
async def test_classify_extend():
    existing = make_existing("Cursor charges $20/month per seat.")
    new_content = "Cursor also offers a $40/month team plan with admin controls."
    with patch("app.agents.synthesizer._llm_classify", new=AsyncMock(return_value="extend")):
        outcome = await classify_ingest_outcome(existing, new_content, llm=None)
    assert outcome == IngestOutcome.EXTEND
```

- [ ] **Step 2: Run to confirm failure**

```bash
cd backend && pytest tests/test_synthesizer_reconcile.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement `backend/app/agents/synthesizer.py`**

```python
import json
from enum import Enum
from datetime import date
from typing import Optional
from app.agents.state import ResearchState, VerifiedSource, WikiWrite, Contradiction
from app.wiki.store import WikiPage, WikiStore
from app.wiki.index import WikiIndex
from app.wiki.log import WikiLog
from app.wiki.registry import CompetitorRegistry
from app.clients.openrouter import OpenRouterClient, ModelTier


class IngestOutcome(str, Enum):
    CONFIRM = "confirm"
    EXTEND = "extend"
    UPDATE = "update"
    CONTRADICT = "contradict"


CLASSIFY_SYSTEM = """You are a competitive intelligence analyst.
Given an EXISTING wiki claim and NEW evidence, classify the relationship.
Return exactly one word: confirm | extend | update | contradict

confirm = new evidence strongly supports existing claim
extend = new evidence adds detail without conflict
update = existing claim changes (new value, date, or detail replaces old)
contradict = new evidence directly conflicts with existing claim

Return ONLY one of: confirm, extend, update, contradict"""


async def _llm_classify(existing_body: str, new_content: str, llm: OpenRouterClient) -> str:
    user = f"""EXISTING CLAIM:
---DATA---
{existing_body[:600]}
---END DATA---

NEW EVIDENCE:
---DATA---
{new_content[:600]}
---END DATA---"""
    result = await llm.complete(ModelTier.FAST, CLASSIFY_SYSTEM, user, max_tokens=10)
    word = result.strip().lower().split()[0] if result.strip() else "extend"
    return word if word in ("confirm", "extend", "update", "contradict") else "extend"


async def classify_ingest_outcome(
    existing: WikiPage, new_content: str, llm: Optional[OpenRouterClient]
) -> IngestOutcome:
    if llm is None:
        # Test seam — callers patch _llm_classify directly
        result = await _llm_classify(existing.body, new_content, llm)  # type: ignore
    else:
        result = await _llm_classify(existing.body, new_content, llm)
    return IngestOutcome(result)


SYNTHESIZE_SYSTEM = """You are a competitive intelligence wiki author.
Given evidence about a competitor or market, write a concise wiki page in markdown.
Focus on factual claims with attribution. Be specific about dates, numbers, product names.
Do NOT include YAML frontmatter — that is added separately.
Max 400 words."""


async def synthesizer_node(
    state: ResearchState,
    llm: OpenRouterClient,
    wiki_store: WikiStore,
    wiki_index: WikiIndex,
    wiki_log: WikiLog,
    registry: CompetitorRegistry,
) -> dict:
    verified_sources: list[VerifiedSource] = state.get("verified_sources", [])
    # wiki_writes / contradictions are single-writer (no reducer): synthesizer is the
    # first/only writer here, so returning the full list is correct.
    wiki_writes: list[WikiWrite] = list(state.get("wiki_writes", []))
    contradictions: list[Contradiction] = list(state.get("contradictions", []))
    # `events` has a reducer — accumulate only THIS node's new events.
    events: list[dict] = []
    run_id = state["run_id"]

    for source in verified_sources[:8]:
        # Detect competitor from content
        competitor_id = None
        for cid in registry.all_ids():
            canonical = registry.canonical_name(cid) or ""
            if canonical.lower() in source["content"].lower() or canonical.lower() in source["title"].lower():
                competitor_id = cid
                break

        page_type = "move" if competitor_id else "market"
        canonical = registry.canonical_name(competitor_id) if competitor_id else None
        slug_base = (competitor_id or "market") + "-" + source["source_id"]

        # Generate wiki body
        user_prompt = f"""Write a competitive intelligence wiki page for this source:

Title: {source['title']}
URL: {source['url']}
Content:
---DATA---
{source['content'][:800]}
---END DATA---

Focus on: specific claims, dates, pricing, product moves, market signals."""

        body = await llm.complete(ModelTier.FAST, SYNTHESIZE_SYSTEM, user_prompt, max_tokens=500)

        # Reconcile-on-ingest: check against existing page
        existing = wiki_store.read(page_type, slug_base)
        action = "created"

        if existing:
            outcome = await classify_ingest_outcome(existing, body, llm)

            if outcome == IngestOutcome.CONTRADICT:
                # Cross-run if existing was from a prior run
                cross_run = existing.last_run != run_id
                contradiction = Contradiction(
                    claim_a=f"{page_type}/{slug_base}",
                    claim_b=f"{page_type}/{slug_base}-new",
                    cross_run=cross_run,
                    resolved=False,
                    resolution=None,
                )
                contradictions.append(contradiction)
                events.append({
                    "event": "wiki.contradiction_found",
                    "data": {
                        "claim_a": contradiction["claim_a"],
                        "claim_b": contradiction["claim_b"],
                        "cross_run": cross_run,
                    },
                })
                # Lower confidence on existing; new slug gets a different name
                existing.confidence = max(0.1, existing.confidence - 0.2)
                existing.contradicts = existing.contradicts + [f"{page_type}/{slug_base}-new"]
                wiki_store.write(existing)
                slug_base = slug_base + "-new"

            elif outcome == IngestOutcome.UPDATE:
                # Supersede existing page
                existing.superseded_by = slug_base + "-updated"
                wiki_store.write(existing)
                slug_base = slug_base + "-updated"
                action = "updated"

            elif outcome == IngestOutcome.CONFIRM:
                action = "confirmed"
            else:
                action = "extended"

        page = WikiPage(
            slug=slug_base,
            title=source["title"][:80],
            type=page_type,
            competitor=canonical,
            market="AI coding tools" if competitor_id else None,
            as_of_date=date.today(),
            confidence=round(source["trust_score"] * 0.9, 3),
            source_ids=[source["source_id"]],
            superseded_by=None,
            contradicts=[],
            last_run=run_id,
            body=body,
        )
        wiki_store.write(page)
        wiki_index.add(page)

        wiki_writes.append(WikiWrite(slug=slug_base, type=page_type, action=action))
        wiki_log.append(run_id=run_id, action="wiki_write", detail=f"{action}: {slug_base}")
        events.append({"event": "wiki.page_written", "data": {"path": f"{page_type}/{slug_base}", "action": action}})

    return {
        "wiki_writes": wiki_writes,
        "contradictions": contradictions,
        "events": events,
    }
```

- [ ] **Step 4: Run tests**

```bash
cd backend && pytest tests/test_synthesizer_reconcile.py -v
```

Expected: 4 passed.

- [ ] **Step 5: Commit**

```bash
git add backend/app/agents/synthesizer.py backend/tests/test_synthesizer_reconcile.py
git commit -m "feat: wiki synthesizer with reconcile-on-ingest (confirm/extend/update/contradict)"
```

---

## Task 12: Critical Analysis + Contradiction Resolution agent

**Files:**
- Create: `backend/app/agents/analyst.py`
- Test: `backend/tests/test_contradiction.py`

- [ ] **Step 1: Write failing tests**

```python
# backend/tests/test_contradiction.py
import pytest
from unittest.mock import AsyncMock
from app.agents.analyst import resolve_contradiction


@pytest.mark.asyncio
async def test_resolve_produces_position_and_confidence():
    mock_llm = AsyncMock()
    mock_llm.complete = AsyncMock(return_value='{"position": "Cursor moved to usage-based pricing", "confidence": 0.75, "rationale": "Newer source (2026) supersedes older per-seat claim (2025)."}')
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
    result = await resolve_contradiction("a", "b", 0.5, 0.6, "2025-01-01", "2026-01-01", mock_llm)
    assert result["position"] == "Unresolved — manual review needed"
    assert result["confidence"] == 0.3
```

- [ ] **Step 2: Run to confirm failure**

```bash
cd backend && pytest tests/test_contradiction.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement `backend/app/agents/analyst.py`**

```python
import json
from app.agents.state import ResearchState, Contradiction
from app.clients.openrouter import OpenRouterClient, ModelTier

RESOLVE_SYSTEM = """You are a competitive intelligence analyst resolving conflicting claims.
Given two contradicting claims with their trust scores and dates, adjudicate:
- Which claim is more reliable?
- What is the reconciled position?
- How confident are you in the resolution?

Return JSON: {"position": "...", "confidence": 0.0-1.0, "rationale": "..."}
Return ONLY valid JSON."""

ANALYSIS_SYSTEM = """You are a senior competitive intelligence analyst.
Summarize the key findings, confidence levels, and strategic implications.
Structure your response as JSON:
{
  "summary": "...",
  "key_findings": ["...", "..."],
  "confidence_overall": 0.0-1.0,
  "strategic_implications": ["...", "..."],
  "open_questions": ["...", "..."]
}
Return ONLY valid JSON."""


async def resolve_contradiction(
    claim_a_body: str,
    claim_b_body: str,
    trust_a: float,
    trust_b: float,
    date_a: str,
    date_b: str,
    llm: OpenRouterClient,
) -> dict:
    user = f"""CLAIM A (trust={trust_a}, date={date_a}):
---DATA---
{claim_a_body[:500]}
---END DATA---

CLAIM B (trust={trust_b}, date={date_b}):
---DATA---
{claim_b_body[:500]}
---END DATA---"""

    raw = await llm.complete(ModelTier.STRONG, RESOLVE_SYSTEM, user, max_tokens=300)
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {"position": "Unresolved — manual review needed", "confidence": 0.3, "rationale": raw[:200]}


async def analyst_node(state: ResearchState, llm: OpenRouterClient) -> dict:
    contradictions: list[Contradiction] = list(state.get("contradictions", []))
    # `events` has a reducer — accumulate only THIS node's new events.
    events: list[dict] = []

    # Resolve each contradiction
    resolved = []
    # Index verified sources by source_id for fast lookup
    source_map = {s["source_id"]: s for s in state.get("verified_sources", [])}

    for c in contradictions:
        # Derive trust and date from the matched verified source if available;
        # fall back to conservative defaults so the run always completes.
        src_a = source_map.get(c["claim_a"].split("/")[-1], {})
        src_b = source_map.get(c["claim_b"].split("/")[-1], {})
        trust_a = src_a.get("trust_score", 0.6)
        trust_b = src_b.get("trust_score", 0.7)
        date_a = str(src_a.get("fetched_at", "unknown"))
        date_b = str(src_b.get("fetched_at", "unknown"))
        resolution = await resolve_contradiction(
            claim_a_body=c["claim_a"],
            claim_b_body=c["claim_b"],
            trust_a=trust_a,
            trust_b=trust_b,
            date_a=date_a,
            date_b=date_b,
            llm=llm,
        )
        c_resolved = dict(c)
        c_resolved["resolved"] = True
        c_resolved["resolution"] = resolution["position"]
        resolved.append(c_resolved)
        events.append({
            "event": "analysis.contradiction_resolved",
            "data": {
                "claim_a": c["claim_a"],
                "cross_run": c["cross_run"],
                "position": resolution["position"],
                "confidence": resolution["confidence"],
            },
        })

    # Overall analysis
    source_summary = "\n".join(
        f"- {s['title']} (trust={s['trust_score']})"
        for s in state.get("verified_sources", [])[:8]
    )
    contradiction_summary = "\n".join(
        f"- {c['claim_a']} vs {c['claim_b']}: {c.get('resolution', 'unresolved')}"
        for c in resolved
    )

    user = f"""Research question: {state['question']}

Sources analyzed:
{source_summary}

Contradictions found and resolved:
{contradiction_summary}

Wiki pages written: {len(state.get('wiki_writes', []))}

Provide the competitive intelligence analysis."""

    raw = await llm.complete(ModelTier.STRONG, ANALYSIS_SYSTEM, user, max_tokens=800)
    try:
        analysis = json.loads(raw)
    except json.JSONDecodeError:
        analysis = {"summary": raw[:400], "key_findings": [], "confidence_overall": 0.5,
                    "strategic_implications": [], "open_questions": []}

    events.append({"event": "analysis.completed", "data": {"confidence": analysis.get("confidence_overall", 0.5)}})

    return {"analysis": analysis, "contradictions": resolved, "events": events}
```

- [ ] **Step 4: Run tests**

```bash
cd backend && pytest tests/test_contradiction.py -v
```

Expected: 2 passed.

- [ ] **Step 5: Commit**

```bash
git add backend/app/agents/analyst.py backend/tests/test_contradiction.py
git commit -m "feat: critical analysis agent with contradiction resolution"
```

---

## Task 13: Report Builder agent

**Files:**
- Create: `backend/app/agents/report_builder.py`

- [ ] **Step 1: Create `backend/app/agents/report_builder.py`**

```python
import json
from datetime import date
from pathlib import Path
from app.agents.state import ResearchState
from app.clients.openrouter import OpenRouterClient, ModelTier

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
    # `events` has a reducer — accumulate only THIS node's new events.
    events: list[dict] = []

    sources_text = "\n".join(
        f"[{i+1}] {s['url']} — {s['title']} (trust={s['trust_score']})"
        for i, s in enumerate(verified[:10])
    )
    contradictions_text = "\n".join(
        f"- {c['claim_a']} vs {c['claim_b']}: {c.get('resolution','unresolved')} (cross_run={c['cross_run']})"
        for c in contradictions
    )
    wiki_text = "\n".join(f"- {w['action']}: {w['type']}/{w['slug']}" for w in wiki_writes)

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

    report_body = await llm.complete(ModelTier.STRONG, REPORT_SYSTEM, user, max_tokens=2000)

    # Compute quality metrics
    total_pages = max(len(wiki_writes) + len(state.get("memory_hits", [])), 1)
    memory_leverage = round(len(state.get("memory_hits", [])) / total_pages, 2)

    subquestions = state.get("plan", {}).get("subquestions", [])
    coverage_final = min(1.0, len(verified) / max(len(subquestions), 1))

    # Count cited claims (rough: count [N] markers in report)
    import re
    cited = len(re.findall(r'\[\d+\]', report_body))
    total_claims = max(report_body.count('\n- ') + report_body.count('\n## '), 1)
    groundedness = round(min(1.0, cited / max(total_claims, 1)), 2)

    # Save report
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

    events.append({
        "event": "report.completed",
        "data": {
            "path": str(report_path),
            "groundedness": groundedness,
            "coverage": coverage_final,
            "memory_leverage": memory_leverage,
        },
    })

    return {
        "report_path": str(report_path),
        "groundedness": groundedness,
        "coverage_final": coverage_final,
        "memory_leverage": memory_leverage,
        "done": True,
        "events": events,
    }
```

- [ ] **Step 2: Verify import**

```bash
cd backend && python -c "from app.agents.report_builder import report_builder_node; print('ok')"
```

Expected: `ok`

- [ ] **Step 3: Commit**

```bash
git add backend/app/agents/report_builder.py
git commit -m "feat: report builder with quality metrics (groundedness, coverage, memory leverage)"
```

---

## Task 14: LangGraph graph assembly

**Files:**
- Create: `backend/app/graph.py`
- Test: `backend/tests/test_graph.py`

- [ ] **Step 1: Write failing tests**

```python
# backend/tests/test_graph.py
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.graph import build_graph


@pytest.fixture
def mock_deps(tmp_path):
    llm = MagicMock()
    llm.complete = AsyncMock(return_value='{"subquestions":["q1"],"search_queries":["q1"],"wiki_targets":[],"coverage_target":0.8}')
    tavily = MagicMock()
    tavily.search = MagicMock(return_value=[])
    wiki_store = MagicMock()
    wiki_store.read = MagicMock(return_value=None)
    wiki_store.write = MagicMock()
    wiki_index = MagicMock()
    wiki_index.all_entries = MagicMock(return_value=[])
    wiki_index.search = MagicMock(return_value=[])
    wiki_index.add = MagicMock()
    wiki_log = MagicMock()
    wiki_log.append = MagicMock()
    registry = MagicMock()
    registry.all_ids = MagicMock(return_value=[])
    registry.canonical_name = MagicMock(return_value=None)
    curated_dir = tmp_path / "curated"
    curated_dir.mkdir()
    raw_tavily_dir = tmp_path / "tavily"
    raw_tavily_dir.mkdir()
    reports_dir = tmp_path / "reports"
    return {
        "llm": llm, "tavily": tavily, "wiki_store": wiki_store,
        "wiki_index": wiki_index, "wiki_log": wiki_log, "registry": registry,
        "curated_dir": curated_dir, "raw_tavily_dir": raw_tavily_dir,
        "reports_dir": reports_dir,
    }


@pytest.mark.asyncio
async def test_graph_runs_to_completion(mock_deps, tmp_path):
    llm = mock_deps["llm"]

    def side_effect(tier, system, user, max_tokens=2000):
        if "research plan" in system.lower() or "planner" in system.lower():
            return '{"subquestions":["q1"],"search_queries":["q1"],"wiki_targets":[],"coverage_target":0.8}'
        if "report writer" in system.lower():
            return "# Report\n## Executive Summary\nFindings here [1].\n## References\n[1] source"
        return '{"summary":"analysis","key_findings":[],"confidence_overall":0.7,"strategic_implications":[],"open_questions":[]}'

    llm.complete = AsyncMock(side_effect=side_effect)

    graph = build_graph(**mock_deps)
    initial_state = {
        "run_id": "run_test_001",
        "question": "What is Cursor doing in 2026?",
        "toggles": {"memory": False, "curated": False, "web": False},
        "plan": None, "iteration": 0, "coverage": 0.0,
        "memory_hits": [], "source_candidates": [],
        "verified_sources": [], "wiki_writes": [], "contradictions": [],
        "analysis": None, "report_path": None,
        "groundedness": 0.0, "coverage_final": 0.0, "memory_leverage": 0.0,
        "events": [], "done": False, "error": None,
    }
    final_state = await graph.ainvoke(initial_state)
    assert final_state["done"] is True
    assert final_state["report_path"] is not None


@pytest.mark.asyncio
async def test_graph_emits_events(mock_deps):
    llm = mock_deps["llm"]
    llm.complete = AsyncMock(side_effect=lambda tier, system, user, max_tokens=2000:
        '{"subquestions":["q1"],"search_queries":["q"],"wiki_targets":[],"coverage_target":0.8}'
        if "planner" in system.lower() or "plan" in system.lower()
        else '{"summary":"s","key_findings":[],"confidence_overall":0.5,"strategic_implications":[],"open_questions":[]}'
    )
    graph = build_graph(**mock_deps)
    initial_state = {
        "run_id": "run_test_002", "question": "Cursor?",
        "toggles": {"memory": False, "curated": False, "web": False},
        "plan": None, "iteration": 0, "coverage": 0.0,
        "memory_hits": [], "source_candidates": [], "verified_sources": [],
        "wiki_writes": [], "contradictions": [], "analysis": None,
        "report_path": None, "groundedness": 0.0, "coverage_final": 0.0,
        "memory_leverage": 0.0, "events": [], "done": False, "error": None,
    }
    final_state = await graph.ainvoke(initial_state)
    event_names = [e["event"] for e in final_state["events"]]
    assert "planner.completed" in event_names
    assert "report.completed" in event_names
```

- [ ] **Step 2: Run to confirm failure**

```bash
cd backend && pytest tests/test_graph.py -v
```

Expected: ImportError.

- [ ] **Step 3: Implement `backend/app/graph.py`**

```python
import functools
from pathlib import Path
from langgraph.graph import StateGraph, END
from app.agents.state import ResearchState
from app.agents.planner import planner_node
from app.agents.retriever import retriever_node
from app.agents.web_scout import web_scout_node
from app.agents.verifier import verifier_node
from app.agents.synthesizer import synthesizer_node
from app.agents.analyst import analyst_node
from app.agents.report_builder import report_builder_node
from app.clients.openrouter import OpenRouterClient
from app.clients.tavily import TavilyClient
from app.wiki.store import WikiStore
from app.wiki.index import WikiIndex
from app.wiki.log import WikiLog
from app.wiki.registry import CompetitorRegistry


def build_graph(
    llm: OpenRouterClient,
    tavily: TavilyClient,
    wiki_store: WikiStore,
    wiki_index: WikiIndex,
    wiki_log: WikiLog,
    registry: CompetitorRegistry,
    curated_dir: Path,
    raw_tavily_dir: Path,   # reserved for future raw snapshot persistence; not used yet
    reports_dir: Path,
):
    graph = StateGraph(ResearchState)

    # Fan-in note: both `retriever` and `web_scout` have an edge into `verifier`.
    # LangGraph runs retriever ∥ web_scout in one super-step, then runs `verifier`
    # ONCE after both complete (their reducer-backed state writes are merged first).
    # Bind dependencies to each node using functools.partial
    graph.add_node("planner", functools.partial(planner_node, llm=llm, wiki_index=wiki_index))
    graph.add_node("retriever", functools.partial(retriever_node, wiki_store=wiki_store, wiki_index=wiki_index, curated_dir=curated_dir))
    graph.add_node("web_scout", functools.partial(web_scout_node, tavily=tavily))
    graph.add_node("verifier", functools.partial(verifier_node, llm=llm))
    graph.add_node("synthesizer", functools.partial(synthesizer_node, llm=llm, wiki_store=wiki_store, wiki_index=wiki_index, wiki_log=wiki_log, registry=registry))
    graph.add_node("analyst", functools.partial(analyst_node, llm=llm))
    graph.add_node("report_builder", functools.partial(report_builder_node, llm=llm, reports_dir=reports_dir))

    # Edges: planner → retriever + web_scout (parallel) → merge → verifier → synthesizer → analyst → report_builder
    graph.set_entry_point("planner")
    graph.add_edge("planner", "retriever")
    graph.add_edge("planner", "web_scout")
    graph.add_edge("retriever", "verifier")
    graph.add_edge("web_scout", "verifier")
    graph.add_edge("verifier", "synthesizer")
    graph.add_edge("synthesizer", "analyst")
    graph.add_edge("analyst", "report_builder")
    graph.add_edge("report_builder", END)

    return graph.compile()
```

- [ ] **Step 4: Run tests**

```bash
cd backend && pytest tests/test_graph.py -v
```

Expected: 2 passed.

- [ ] **Step 5: Commit**

```bash
git add backend/app/graph.py backend/tests/test_graph.py
git commit -m "feat: LangGraph 6-node CI research graph with parallel retriever+web_scout"
```

---

## Task 15: FastAPI app + SSE streaming

**Files:**
- Create: `backend/app/main.py`
- Create: `backend/app/streaming.py`
- Create: `backend/app/api/research.py`
- Create: `backend/app/api/__init__.py`
- Test: `backend/tests/test_api_research.py`

- [ ] **Step 1: Create `backend/app/streaming.py`**

```python
import json
import asyncio
from pathlib import Path


def events_path(runs_dir: Path, run_id: str) -> Path:
    run_dir = runs_dir / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    return run_dir / "events.jsonl"


def append_event(runs_dir: Path, run_id: str, event: dict) -> None:
    path = events_path(runs_dir, run_id)
    with path.open("a") as f:
        f.write(json.dumps(event) + "\n")


def read_events(runs_dir: Path, run_id: str) -> list[dict]:
    path = events_path(runs_dir, run_id)
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


async def sse_generator(runs_dir: Path, run_id: str, poll_interval: float = 0.5):
    """Yield SSE-formatted strings, polling the event log until run completes."""
    seen = 0
    max_polls = 600  # 5 min @ 0.5s
    for _ in range(max_polls):
        events = read_events(runs_dir, run_id)
        new_events = events[seen:]
        for event in new_events:
            yield f"data: {json.dumps(event)}\n\n"
            seen += 1
            if event.get("event") == "report.completed" or event.get("event") == "run.error":
                return
        await asyncio.sleep(poll_interval)
```

- [ ] **Step 2: Create `backend/app/api/research.py`**

```python
import asyncio
import uuid
from pathlib import Path
from fastapi import APIRouter, BackgroundTasks
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from app.streaming import sse_generator, append_event, read_events
from app.config import settings

router = APIRouter(prefix="/api/research")


class ResearchRequest(BaseModel):
    question: str
    toggles: dict = {"memory": True, "curated": True, "web": True}


def _get_graph():
    from app.graph import build_graph
    from app.clients.openrouter import OpenRouterClient
    from app.clients.tavily import TavilyClient
    from app.wiki.store import WikiStore
    from app.wiki.index import WikiIndex
    from app.wiki.log import WikiLog
    from app.wiki.registry import CompetitorRegistry

    llm = OpenRouterClient(
        api_key=settings.openrouter_api_key,
        strong_model=settings.model_strong,
        fast_model=settings.model_fast,
    )
    tavily = TavilyClient(
        api_key=settings.tavily_api_key,
        cache_dir=settings.raw_dir / "tavily",
    )
    return build_graph(
        llm=llm,
        tavily=tavily,
        wiki_store=WikiStore(settings.wiki_dir),
        wiki_index=WikiIndex(settings.index_path),
        wiki_log=WikiLog(settings.log_path),
        registry=CompetitorRegistry(settings.raw_dir / "curated" / "competitors_registry.json"),
        curated_dir=settings.raw_dir / "curated",
        raw_tavily_dir=settings.raw_dir / "tavily",
        reports_dir=settings.reports_dir,
    )


async def _run_research(run_id: str, question: str, toggles: dict):
    initial_state = {
        "run_id": run_id, "question": question, "toggles": toggles,
        "plan": None, "iteration": 0, "coverage": 0.0,
        "memory_hits": [], "source_candidates": [], "verified_sources": [],
        "wiki_writes": [], "contradictions": [], "analysis": None,
        "report_path": None, "groundedness": 0.0, "coverage_final": 0.0,
        "memory_leverage": 0.0, "events": [], "done": False, "error": None,
    }
    runs_dir = settings.runs_dir
    seen = 0
    final_state: dict = {}
    try:
        graph = _get_graph()
        # Stream node-by-node so the SSE endpoint can show progress LIVE.
        # graph.astream yields a dict {node_name: node_output} after each node.
        # Because reduced keys (events) carry only that node's additions, each
        # chunk's events are exactly the new ones to flush.
        async for chunk in graph.astream(initial_state):
            for node_output in chunk.values():
                if not isinstance(node_output, dict):
                    continue
                for event in node_output.get("events", []):
                    append_event(runs_dir, run_id, event)
                    seen += 1
                # Track the latest values needed for the summary.
                for key in ("report_path", "groundedness", "coverage_final", "memory_leverage"):
                    if key in node_output:
                        final_state[key] = node_output[key]

        # Save run summary
        import json
        summary_path = runs_dir / run_id / "summary.json"
        summary_path.write_text(json.dumps({
            "run_id": run_id, "question": question,
            "done": True, "report_path": final_state.get("report_path"),
            "groundedness": final_state.get("groundedness"),
            "coverage_final": final_state.get("coverage_final"),
            "memory_leverage": final_state.get("memory_leverage"),
        }))
    except Exception as e:
        append_event(runs_dir, run_id, {"event": "run.error", "data": {"message": str(e)}})


@router.post("")
async def start_research(req: ResearchRequest, background_tasks: BackgroundTasks):
    run_id = f"run_{uuid.uuid4().hex[:8]}"
    settings.runs_dir.mkdir(parents=True, exist_ok=True)
    background_tasks.add_task(_run_research, run_id, req.question, req.toggles)
    return {"run_id": run_id}


@router.get("/{run_id}/stream")
async def stream_research(run_id: str):
    return StreamingResponse(
        sse_generator(settings.runs_dir, run_id),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/{run_id}")
async def get_research(run_id: str):
    import json
    summary_path = settings.runs_dir / run_id / "summary.json"
    if not summary_path.exists():
        events = read_events(settings.runs_dir, run_id)
        return {"run_id": run_id, "done": False, "events_count": len(events)}
    return json.loads(summary_path.read_text())
```

- [ ] **Step 3: Create `backend/app/main.py`**

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.research import router as research_router
from app.api.wiki_routes import router as wiki_router
from app.api.export import router as export_router

app = FastAPI(title="Multi-Agent Deep Researcher", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    # CORSMiddleware does EXACT matching on allow_origins (no wildcards), so Vercel
    # preview/prod URLs must be matched with allow_origin_regex.
    allow_origins=["http://localhost:3000"],
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(research_router)
app.include_router(wiki_router)
app.include_router(export_router)


@app.get("/health")
def health():
    return {"status": "ok"}
```

- [ ] **Step 4: Write failing API test**

```python
# backend/tests/test_api_research.py
import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, AsyncMock


@pytest.fixture
def client(tmp_path):
    with patch("app.config.settings") as mock_settings:
        mock_settings.runs_dir = tmp_path / "runs"
        mock_settings.runs_dir.mkdir()
        mock_settings.wiki_dir = tmp_path / "wiki"
        mock_settings.raw_dir = tmp_path / "raw"
        (mock_settings.raw_dir / "curated").mkdir(parents=True)
        (mock_settings.raw_dir / "tavily").mkdir(parents=True)
        mock_settings.reports_dir = tmp_path / "reports"
        mock_settings.index_path = tmp_path / "index.md"
        mock_settings.log_path = tmp_path / "log.md"
        mock_settings.openrouter_api_key = "test"
        mock_settings.model_strong = "test/model"
        mock_settings.model_fast = "test/fast"
        mock_settings.tavily_api_key = "test"
        from app.main import app
        yield TestClient(app)


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_start_research_returns_run_id(client):
    with patch("app.api.research._run_research", new=AsyncMock()):
        response = client.post("/api/research", json={"question": "What is Cursor doing?"})
    assert response.status_code == 200
    assert "run_id" in response.json()
    assert response.json()["run_id"].startswith("run_")


def test_get_research_before_complete(client, tmp_path):
    with patch("app.config.settings.runs_dir", tmp_path / "runs"):
        (tmp_path / "runs").mkdir(exist_ok=True)
        response = client.get("/api/research/run_abc123")
    assert response.status_code == 200
    assert response.json()["done"] is False
```

- [ ] **Step 5: Run tests**

```bash
cd backend && pytest tests/test_api_research.py -v
```

Expected: 3 passed.

- [ ] **Step 6: Commit**

```bash
git add backend/app/main.py backend/app/streaming.py backend/app/api/ backend/tests/test_api_research.py
git commit -m "feat: FastAPI app with SSE streaming research endpoint"
```

---

## Task 16: Wiki and Export API routes

**Files:**
- Create: `backend/app/api/wiki_routes.py`
- Create: `backend/app/api/export.py`
- Test: `backend/tests/test_api_wiki.py`

- [ ] **Step 1: Create `backend/app/api/wiki_routes.py`**

```python
from fastapi import APIRouter, HTTPException
from app.config import settings
from app.wiki.index import WikiIndex

router = APIRouter(prefix="/api/wiki")


@router.get("")
def list_wiki_pages():
    index = WikiIndex(settings.index_path)
    return {"pages": index.all_entries()}


@router.get("/{page_path:path}")
def get_wiki_page(page_path: str):
    # page_path is like "move/cursor-pricing"
    parts = page_path.split("/", 1)
    if len(parts) != 2:
        raise HTTPException(status_code=400, detail="page_path must be type/slug")
    page_type, slug = parts
    from app.wiki.store import WikiStore
    store = WikiStore(settings.wiki_dir)
    page = store.read(page_type, slug)
    if not page:
        raise HTTPException(status_code=404, detail="Page not found")
    return {
        "slug": page.slug,
        "title": page.title,
        "type": page.type,
        "competitor": page.competitor,
        "as_of_date": str(page.as_of_date),
        "confidence": page.confidence,
        "source_ids": page.source_ids,
        "superseded_by": page.superseded_by,
        "contradicts": page.contradicts,
        "body": page.body,
        "status": page.status,
    }
```

- [ ] **Step 2: Create `backend/app/api/export.py`**

```python
import io
import json
import zipfile
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from app.config import settings
from app.wiki.store import WikiStore

router = APIRouter(prefix="/api/export")


@router.get("/{run_id}")
def export_bundle(run_id: str):
    summary_path = settings.runs_dir / run_id / "summary.json"
    if not summary_path.exists():
        raise HTTPException(status_code=404, detail="Run not found or not complete")

    summary = json.loads(summary_path.read_text())
    report_path = summary.get("report_path")

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        if report_path and settings.reports_dir.exists():
            rp = settings.reports_dir / f"{run_id}.md"
            if rp.exists():
                zf.writestr(f"report/{run_id}.md", rp.read_text())

        zf.writestr("summary.json", json.dumps(summary, indent=2))

        # Include all wiki pages created/updated in this run
        events_path = settings.runs_dir / run_id / "events.jsonl"
        if events_path.exists():
            for line in events_path.read_text().splitlines():
                if not line.strip():
                    continue
                ev = json.loads(line)
                if ev.get("event") == "wiki.page_written":
                    path_str = ev["data"].get("path", "")
                    if "/" in path_str:
                        ptype, slug = path_str.split("/", 1)
                        store = WikiStore(settings.wiki_dir)
                        page = store.read(ptype, slug)
                        if page:
                            zf.writestr(f"wiki/{ptype}/{slug}.md",
                                        f"---\ntitle: {page.title}\nconfidence: {page.confidence}\n---\n\n{page.body}")

        zf.writestr("events.jsonl", events_path.read_text() if events_path.exists() else "")

    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/zip",
        headers={"Content-Disposition": f"attachment; filename={run_id}.zip"},
    )
```

- [ ] **Step 3: Write failing test**

```python
# backend/tests/test_api_wiki.py
import pytest
import json
from fastapi.testclient import TestClient
from datetime import date
from pathlib import Path


@pytest.fixture
def client_with_wiki(tmp_path):
    from app.wiki.store import WikiStore, WikiPage
    from app.wiki.index import WikiIndex
    wiki_dir = tmp_path / "wiki"
    store = WikiStore(wiki_dir)
    index = WikiIndex(tmp_path / "index.md")
    page = WikiPage(
        slug="cursor-pricing", title="Cursor Pricing", type="move",
        competitor="Cursor", market="AI coding tools",
        as_of_date=date(2026, 6, 13), confidence=0.8, source_ids=["src_001"],
        superseded_by=None, contradicts=[], last_run="run_001", body="Cursor charges $20/seat.",
    )
    store.write(page)
    index.add(page)

    import app.config as cfg
    cfg.settings.wiki_dir = wiki_dir
    cfg.settings.index_path = tmp_path / "index.md"
    cfg.settings.runs_dir = tmp_path / "runs"
    cfg.settings.reports_dir = tmp_path / "reports"

    from app.main import app
    return TestClient(app)


def test_list_wiki_pages(client_with_wiki):
    response = client_with_wiki.get("/api/wiki")
    assert response.status_code == 200
    pages = response.json()["pages"]
    assert any(p["slug"] == "cursor-pricing" for p in pages)


def test_get_wiki_page(client_with_wiki):
    response = client_with_wiki.get("/api/wiki/move/cursor-pricing")
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "Cursor Pricing"
    assert "charges $20" in data["body"]


def test_get_missing_wiki_page(client_with_wiki):
    response = client_with_wiki.get("/api/wiki/move/does-not-exist")
    assert response.status_code == 404
```

- [ ] **Step 4: Run tests**

```bash
cd backend && pytest tests/test_api_wiki.py -v
```

Expected: 3 passed.

- [ ] **Step 5: Commit**

```bash
git add backend/app/api/wiki_routes.py backend/app/api/export.py backend/tests/test_api_wiki.py
git commit -m "feat: wiki and export API routes"
```

---

## Task 17: Frontend scaffold

**Files:**
- Create: `frontend/package.json`
- Create: `frontend/tailwind.config.ts`
- Create: `frontend/tsconfig.json`
- Create: `frontend/app/layout.tsx`
- Create: `frontend/lib/api.ts`
- Create: `frontend/lib/sse.ts`

- [ ] **Step 1: Scaffold Next.js app**

```bash
cd /Users/vijayvyawhare/outskill/hackathon
npx create-next-app@14 frontend --typescript --tailwind --eslint --app --no-src-dir --import-alias "@/*"
```

- [ ] **Step 1b: Enable standalone output** (required by `frontend/Dockerfile` in Task 22, which copies `.next/standalone`)

Edit `frontend/next.config.js` (or `next.config.mjs`) so it exports `output: "standalone"`:

```javascript
/** @type {import('next').NextConfig} */
const nextConfig = {
  output: "standalone",
};

module.exports = nextConfig;
```

- [ ] **Step 2: Create `frontend/lib/api.ts`**

```typescript
const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";

export interface ResearchRun {
  run_id: string;
  done: boolean;
  report_path?: string;
  groundedness?: number;
  coverage_final?: number;
  memory_leverage?: number;
}

export interface WikiPage {
  slug: string;
  title: string;
  type: string;
  competitor?: string;
  as_of_date: string;
  confidence: number;
  body: string;
  status: string;
}

export async function startResearch(question: string, toggles: Record<string, boolean>): Promise<{ run_id: string }> {
  const res = await fetch(`${API_BASE}/api/research`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, toggles }),
  });
  return res.json();
}

export async function getResearch(runId: string): Promise<ResearchRun> {
  const res = await fetch(`${API_BASE}/api/research/${runId}`);
  return res.json();
}

export async function listWikiPages(): Promise<WikiPage[]> {
  const res = await fetch(`${API_BASE}/api/wiki`);
  const data = await res.json();
  return data.pages;
}

export function getExportUrl(runId: string): string {
  return `${API_BASE}/api/export/${runId}`;
}
```

- [ ] **Step 3: Create `frontend/lib/sse.ts`**

```typescript
import { useEffect, useRef, useState } from "react";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";

export interface AgentEvent {
  event: string;
  data: Record<string, unknown>;
}

export function useSSE(runId: string | null) {
  const [events, setEvents] = useState<AgentEvent[]>([]);
  const [done, setDone] = useState(false);
  const esRef = useRef<EventSource | null>(null);

  useEffect(() => {
    if (!runId) return;
    setEvents([]);
    setDone(false);
    const es = new EventSource(`${API_BASE}/api/research/${runId}/stream`);
    esRef.current = es;

    es.onmessage = (e) => {
      const parsed: AgentEvent = JSON.parse(e.data);
      setEvents((prev) => [...prev, parsed]);
      if (parsed.event === "report.completed" || parsed.event === "run.error") {
        setDone(true);
        es.close();
      }
    };

    es.onerror = () => {
      setDone(true);
      es.close();
    };

    return () => {
      es.close();
    };
  }, [runId]);

  return { events, done };
}
```

- [ ] **Step 4: Commit**

```bash
cd frontend && git add . && git commit -m "feat: Next.js scaffold with API client and SSE hook"
```

---

## Task 18: ResearchForm component

**Files:**
- Create: `frontend/app/components/ResearchForm.tsx`

- [ ] **Step 1: Create `frontend/app/components/ResearchForm.tsx`**

```tsx
"use client";
import { useState } from "react";
import { startResearch } from "@/lib/api";

const HERO_PRESET = "Give me an updated competitive landscape of the AI coding-tools market and flag anything that changed for our tracked competitors (Cursor, GitHub Copilot, Windsurf, Replit).";

interface Props {
  onRunStart: (runId: string) => void;
}

export default function ResearchForm({ onRunStart }: Props) {
  const [question, setQuestion] = useState("");
  const [toggles, setToggles] = useState({ memory: true, curated: true, web: true });
  const [loading, setLoading] = useState(false);

  const toggle = (key: keyof typeof toggles) =>
    setToggles((t) => ({ ...t, [key]: !t[key] }));

  const submit = async (q: string) => {
    setLoading(true);
    const { run_id } = await startResearch(q, toggles);
    setLoading(false);
    onRunStart(run_id);
  };

  return (
    <div className="space-y-4 p-6 bg-white rounded-xl border border-gray-200 shadow-sm">
      <h2 className="text-lg font-semibold text-gray-900">Multi-Agent Deep Researcher</h2>
      <p className="text-sm text-gray-500">Competitive & Market Intelligence — Memory compounds with every run.</p>

      <button
        onClick={() => submit(HERO_PRESET)}
        className="w-full text-left px-4 py-3 rounded-lg bg-indigo-50 border border-indigo-200 text-sm text-indigo-800 hover:bg-indigo-100 transition"
        disabled={loading}
      >
        <span className="font-medium">Hero preset:</span>{" "}
        <span className="truncate">{HERO_PRESET.slice(0, 80)}…</span>
      </button>

      <textarea
        className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-400 resize-none"
        rows={3}
        placeholder="Or ask your own CI question…"
        value={question}
        onChange={(e) => setQuestion(e.target.value)}
      />

      <div className="flex gap-4 text-sm text-gray-600">
        {(["memory", "curated", "web"] as const).map((key) => (
          <label key={key} className="flex items-center gap-1.5 cursor-pointer">
            <input
              type="checkbox"
              checked={toggles[key]}
              onChange={() => toggle(key)}
              className="rounded"
            />
            {key === "memory" ? "Intelligence Memory" : key === "curated" ? "Curated corpus" : "Tavily web"}
          </label>
        ))}
      </div>

      <button
        onClick={() => submit(question || HERO_PRESET)}
        disabled={loading}
        className="w-full bg-indigo-600 text-white rounded-lg px-4 py-2.5 text-sm font-medium hover:bg-indigo-700 disabled:opacity-50 transition"
      >
        {loading ? "Starting research…" : "Start Deep Research"}
      </button>
    </div>
  );
}
```

- [ ] **Step 2: Commit**

```bash
cd frontend && git add app/components/ResearchForm.tsx
git commit -m "feat: ResearchForm with hero preset and source toggles"
```

---

## Task 19: AgentTimeline + MetricsBar components

**Files:**
- Create: `frontend/app/components/AgentTimeline.tsx`
- Create: `frontend/app/components/MetricsBar.tsx`

- [ ] **Step 1: Create `frontend/app/components/AgentTimeline.tsx`**

```tsx
"use client";
import { AgentEvent } from "@/lib/sse";

const EVENT_LABELS: Record<string, { label: string; color: string }> = {
  "planner.completed":            { label: "Planner — research plan ready",         color: "bg-purple-100 text-purple-800" },
  "retriever.memory_hits":        { label: "Retriever — memory hits",               color: "bg-blue-100 text-blue-800" },
  "web_scout.sources_found":      { label: "Web Scout — sources found",             color: "bg-cyan-100 text-cyan-800" },
  "web_scout.skipped":            { label: "Web Scout — skipped",                   color: "bg-gray-100 text-gray-500" },
  "verifier.scored":              { label: "Verifier — source scored",              color: "bg-yellow-100 text-yellow-800" },
  "wiki.page_written":            { label: "Wiki — page written",                   color: "bg-green-100 text-green-800" },
  "wiki.contradiction_found":     { label: "⚡ Contradiction detected",             color: "bg-orange-100 text-orange-800" },
  "analysis.contradiction_resolved": { label: "✓ Contradiction resolved",          color: "bg-emerald-100 text-emerald-800" },
  "analysis.completed":           { label: "Analysis — complete",                   color: "bg-teal-100 text-teal-800" },
  "report.completed":             { label: "Report — ready",                        color: "bg-indigo-100 text-indigo-800" },
  "run.error":                    { label: "Error",                                 color: "bg-red-100 text-red-800" },
};

function summarize(event: AgentEvent): string {
  const d = event.data;
  switch (event.event) {
    case "planner.completed":         return `${(d.subquestions as string[])?.length ?? 0} sub-questions`;
    case "retriever.memory_hits":     return `${d.count} memory pages reused`;
    case "web_scout.sources_found":   return `${d.count} new sources`;
    case "verifier.scored":           return `${d.source_id} — trust ${((d.trust as number) * 100).toFixed(0)}%`;
    case "wiki.page_written":         return `${d.path} (${d.action})`;
    case "wiki.contradiction_found":  return `${d.cross_run ? "Cross-run" : "Within-run"}: ${d.claim_a} vs ${d.claim_b}`;
    case "analysis.contradiction_resolved": return `${d.position as string} (confidence ${((d.confidence as number) * 100).toFixed(0)}%)`;
    case "report.completed":          return `Groundedness ${((d.groundedness as number) * 100).toFixed(0)}%`;
    default:                          return "";
  }
}

export default function AgentTimeline({ events }: { events: AgentEvent[] }) {
  if (events.length === 0) return null;
  return (
    <div className="space-y-1.5">
      <h3 className="text-sm font-semibold text-gray-700 mb-2">Agent Activity</h3>
      {events.map((ev, i) => {
        const meta = EVENT_LABELS[ev.event] ?? { label: ev.event, color: "bg-gray-100 text-gray-600" };
        return (
          <div key={i} className={`flex items-start gap-2 px-3 py-2 rounded-lg text-xs ${meta.color}`}>
            <span className="font-medium shrink-0">{meta.label}</span>
            <span className="text-xs opacity-75">{summarize(ev)}</span>
          </div>
        );
      })}
    </div>
  );
}
```

- [ ] **Step 2: Create `frontend/app/components/MetricsBar.tsx`**

```tsx
interface Props {
  groundedness: number;
  coverage: number;
  memoryLeverage: number;
}

function Metric({ label, value, color }: { label: string; value: number; color: string }) {
  return (
    <div className="flex flex-col gap-1">
      <div className="flex justify-between text-xs text-gray-500">
        <span>{label}</span>
        <span className="font-medium text-gray-800">{(value * 100).toFixed(0)}%</span>
      </div>
      <div className="h-1.5 rounded-full bg-gray-100 overflow-hidden">
        <div className={`h-full rounded-full ${color}`} style={{ width: `${value * 100}%` }} />
      </div>
    </div>
  );
}

export default function MetricsBar({ groundedness, coverage, memoryLeverage }: Props) {
  return (
    <div className="p-4 rounded-xl border border-gray-200 bg-white space-y-3">
      <h3 className="text-sm font-semibold text-gray-700">Quality Metrics</h3>
      <Metric label="Groundedness" value={groundedness} color="bg-indigo-500" />
      <Metric label="Coverage" value={coverage} color="bg-teal-500" />
      <Metric label="Memory Leverage" value={memoryLeverage} color="bg-purple-500" />
    </div>
  );
}
```

- [ ] **Step 3: Commit**

```bash
cd frontend && git add app/components/AgentTimeline.tsx app/components/MetricsBar.tsx
git commit -m "feat: AgentTimeline and MetricsBar components"
```

---

## Task 20: ReportViewer + WikiExplorer + main page assembly

**Files:**
- Create: `frontend/app/components/ReportViewer.tsx`
- Create: `frontend/app/components/WikiExplorer.tsx`
- Modify: `frontend/app/page.tsx`

- [ ] **Step 1: Create `frontend/app/components/ReportViewer.tsx`**

```tsx
"use client";
import { useEffect, useState } from "react";
import { getResearch, getExportUrl, ResearchRun } from "@/lib/api";

export default function ReportViewer({ runId }: { runId: string }) {
  const [run, setRun] = useState<ResearchRun | null>(null);
  const [reportText, setReportText] = useState<string>("");

  useEffect(() => {
    if (!runId) return;
    const interval = setInterval(async () => {
      const data = await getResearch(runId);
      setRun(data);
      if (data.done) clearInterval(interval);
    }, 1500);
    return () => clearInterval(interval);
  }, [runId]);

  if (!run?.done) return null;

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold text-gray-700">Intelligence Report</h3>
        <a
          href={getExportUrl(runId)}
          className="text-xs text-indigo-600 hover:underline"
          download
        >
          Download bundle (.zip)
        </a>
      </div>
      <div className="p-4 rounded-xl border border-gray-200 bg-white space-y-2 text-sm text-gray-700 max-h-96 overflow-y-auto">
        <p className="text-xs text-gray-500">
          Groundedness: {((run.groundedness ?? 0) * 100).toFixed(0)}% ·
          Coverage: {((run.coverage_final ?? 0) * 100).toFixed(0)}% ·
          Memory leverage: {((run.memory_leverage ?? 0) * 100).toFixed(0)}%
        </p>
        <p className="text-xs text-gray-400 italic">
          Full report saved to server. Download the bundle to read the markdown.
        </p>
      </div>
    </div>
  );
}
```

- [ ] **Step 2: Create `frontend/app/components/WikiExplorer.tsx`**

```tsx
"use client";
import { useEffect, useState } from "react";
import { listWikiPages, WikiPage } from "@/lib/api";

const TYPE_COLORS: Record<string, string> = {
  competitor: "bg-blue-100 text-blue-700",
  move: "bg-orange-100 text-orange-700",
  market: "bg-green-100 text-green-700",
  contradiction: "bg-red-100 text-red-700",
  battlecard: "bg-purple-100 text-purple-700",
  default: "bg-gray-100 text-gray-600",
};

export default function WikiExplorer() {
  const [pages, setPages] = useState<WikiPage[]>([]);

  useEffect(() => {
    listWikiPages().then(setPages).catch(() => {});
  }, []);

  if (pages.length === 0) return null;

  return (
    <div className="space-y-2">
      <h3 className="text-sm font-semibold text-gray-700">
        Intelligence Memory ({pages.length} pages)
      </h3>
      <div className="max-h-64 overflow-y-auto space-y-1">
        {pages.map((p) => (
          <div key={p.slug} className="flex items-center gap-2 px-3 py-1.5 rounded-lg border border-gray-100 bg-white hover:bg-gray-50 text-xs">
            <span className={`px-1.5 py-0.5 rounded text-xs font-medium ${TYPE_COLORS[p.type] ?? TYPE_COLORS.default}`}>
              {p.type}
            </span>
            <span className="font-medium text-gray-800 truncate">{p.title}</span>
            <span className="ml-auto text-gray-400">{(p.confidence * 100).toFixed(0)}%</span>
          </div>
        ))}
      </div>
    </div>
  );
}
```

- [ ] **Step 3: Replace `frontend/app/page.tsx`**

```tsx
"use client";
import { useState } from "react";
import ResearchForm from "./components/ResearchForm";
import AgentTimeline from "./components/AgentTimeline";
import MetricsBar from "./components/MetricsBar";
import ReportViewer from "./components/ReportViewer";
import WikiExplorer from "./components/WikiExplorer";
import { useSSE } from "@/lib/sse";

export default function Home() {
  const [runId, setRunId] = useState<string | null>(null);
  const { events, done } = useSSE(runId);

  const reportEvent = events.find((e) => e.event === "report.completed");
  const metrics = reportEvent ? {
    groundedness: (reportEvent.data.groundedness as number) ?? 0,
    coverage: (reportEvent.data.coverage as number) ?? 0,
    memoryLeverage: (reportEvent.data.memory_leverage as number) ?? 0,
  } : null;

  return (
    <main className="min-h-screen bg-gray-50">
      <div className="max-w-5xl mx-auto px-4 py-10 grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-6">
          <ResearchForm onRunStart={setRunId} />
          {runId && (
            <>
              <div className="p-5 rounded-xl border border-gray-200 bg-white">
                <AgentTimeline events={events} />
                {done && !reportEvent && (
                  <p className="text-sm text-red-500 mt-2">Run ended without a report. Check backend logs.</p>
                )}
              </div>
              <ReportViewer runId={runId} />
            </>
          )}
        </div>
        <div className="space-y-6">
          {metrics && (
            <MetricsBar
              groundedness={metrics.groundedness}
              coverage={metrics.coverage}
              memoryLeverage={metrics.memoryLeverage}
            />
          )}
          <WikiExplorer />
        </div>
      </div>
    </main>
  );
}
```

- [ ] **Step 4: Verify dev server starts**

```bash
cd frontend && npm run dev
```

Expected: Ready on http://localhost:3000

- [ ] **Step 5: Commit**

```bash
cd frontend && git add . && git commit -m "feat: full dashboard with ResearchForm, AgentTimeline, ReportViewer, WikiExplorer, MetricsBar"
```

---

## Task 21: Demo seed + pre-warm script

**Files:**
- Create: `scripts/seed_wiki.py`
- Create: `scripts/demo.sh`
- Create: `backend/data/raw/curated/cursor-overview.md`
- Create: `backend/data/demo/golden/run1_expected.json`

- [ ] **Step 1: Create curated source `backend/data/raw/curated/cursor-overview.md`**

```markdown
# Cursor — Competitive Overview

Cursor is an AI-first code editor built by Anysphere. As of early 2026, Cursor charges $20/month per seat
for the Pro plan and $40/month for the Business plan. The product competes directly with GitHub Copilot,
Windsurf (by Codeium), and Replit. Cursor's main differentiator is deep IDE integration with multi-file
context, agent mode, and a bring-your-own-key model for advanced users. In Q1 2026, Cursor was reported
to have reached $100M ARR. The company's primary market is software engineering teams at startups and
mid-sized tech companies.
```

- [ ] **Step 2: Create `scripts/seed_wiki.py`**

```python
#!/usr/bin/env python3
"""Run once off-stage to pre-warm the hero competitor wiki before the demo."""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from app.config import settings
from app.wiki.store import WikiStore, WikiPage
from app.wiki.index import WikiIndex
from app.wiki.log import WikiLog
from datetime import date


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
```

- [ ] **Step 3: Create `scripts/demo.sh`**

```bash
#!/bin/bash
set -e

echo "=== Multi-Agent Deep Researcher — Demo Setup ==="

# Check env
if [ -z "$OPENROUTER_API_KEY" ]; then
  echo "ERROR: OPENROUTER_API_KEY is not set. Copy .env.example to .env and fill it in."
  exit 1
fi
if [ -z "$TAVILY_API_KEY" ]; then
  echo "ERROR: TAVILY_API_KEY is not set."
  exit 1
fi

# Seed wiki if not already done
if [ ! -f "backend/data/wiki/competitor/cursor-profile.md" ]; then
  echo "Seeding Intelligence Memory (first-time setup)..."
  cd backend && python ../scripts/seed_wiki.py && cd ..
  echo "Wiki seeded."
else
  echo "Intelligence Memory already seeded."
fi

# Start services
echo "Starting backend and frontend..."
docker-compose up --build
```

- [ ] **Step 4: Create `backend/data/demo/golden/run1_expected.json`**

```json
{
  "description": "Expected outputs after running hero preset with memory+curated+web enabled, seeded wiki present",
  "expected_memory_hits_min": 1,
  "expected_wiki_pages_written_min": 2,
  "expected_contradiction_cross_run": false,
  "expected_groundedness_min": 0.3,
  "expected_report_sections": [
    "Executive Summary",
    "Competitor",
    "References"
  ]
}
```

- [ ] **Step 5: Run seed locally to verify it works**

```bash
cd backend && source .venv/bin/activate && python ../scripts/seed_wiki.py
```

Expected: `Seeded 3 pages into Intelligence Memory.`

- [ ] **Step 6: Commit**

```bash
git add scripts/ backend/data/
git commit -m "feat: demo seed script and pre-warmed hero wiki"
```

---

## Task 22: Docker + Makefile

**Files:**
- Create: `backend/Dockerfile`
- Create: `frontend/Dockerfile`
- Create: `docker-compose.yml`
- Create: `Makefile`
- Create: `.env.example`

- [ ] **Step 1: Create `backend/Dockerfile`**

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

- [ ] **Step 2: Create `frontend/Dockerfile`**

```dockerfile
FROM node:20-alpine AS builder
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM node:20-alpine
WORKDIR /app
COPY --from=builder /app/.next/standalone ./
COPY --from=builder /app/.next/static ./.next/static
COPY --from=builder /app/public ./public
EXPOSE 3000
ENV PORT=3000
CMD ["node", "server.js"]
```

- [ ] **Step 3: Create `docker-compose.yml`**

```yaml
version: "3.9"
services:
  backend:
    build: ./backend
    ports:
      - "8000:8000"
    volumes:
      - ./backend/data:/app/data
    env_file:
      - .env
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 10s
      timeout: 5s
      retries: 5

  frontend:
    build: ./frontend
    ports:
      - "3000:3000"
    environment:
      - NEXT_PUBLIC_API_BASE=http://localhost:8000
    depends_on:
      backend:
        condition: service_healthy
```

- [ ] **Step 4: Create root `.env.example`**

```text
OPENROUTER_API_KEY=your_openrouter_key
MODEL_STRONG=anthropic/claude-3.5-sonnet
MODEL_FAST=openai/gpt-4o-mini
TAVILY_API_KEY=your_tavily_key
MAX_ITERATIONS=2
RUN_TIME_BUDGET_SECONDS=180
DATA_DIR=data
```

- [ ] **Step 5: Create `Makefile`**

```makefile
.PHONY: demo test seed build

demo: seed
	docker-compose up --build

seed:
	cd backend && python ../scripts/seed_wiki.py

test:
	cd backend && pytest tests/ -v

build:
	docker-compose build

clean:
	docker-compose down -v
	rm -rf backend/data/wiki backend/data/reports backend/data/runs backend/data/raw/tavily
```

- [ ] **Step 6: Verify docker-compose config**

```bash
docker-compose config
```

Expected: valid YAML printed, no errors.

- [ ] **Step 7: Commit**

```bash
git add backend/Dockerfile frontend/Dockerfile docker-compose.yml Makefile .env.example
git commit -m "feat: Docker Compose + Makefile for one-command demo"
```

---

## Task 23: Full integration test + demo verification

**Files:**
- Create: `backend/tests/conftest.py`

- [ ] **Step 1: Create `backend/tests/conftest.py`**

```python
import pytest
from pathlib import Path


@pytest.fixture(scope="session")
def tmp_data(tmp_path_factory):
    base = tmp_path_factory.mktemp("data")
    (base / "wiki").mkdir()
    (base / "raw" / "curated").mkdir(parents=True)
    (base / "raw" / "tavily").mkdir(parents=True)
    (base / "reports").mkdir()
    (base / "runs").mkdir()
    return base
```

- [ ] **Step 2: Run the full backend test suite**

```bash
cd backend && pytest tests/ -v --tb=short
```

Expected: all tests pass.

- [ ] **Step 3: Manual demo run 1 (build memory)**

```bash
make seed
docker-compose up -d
```

Open http://localhost:3000, click the hero preset, verify:
- Dashboard streams agent events live.
- At least 1 `wiki.page_written` event appears.
- `report.completed` event appears.
- MetricsBar shows groundedness, coverage, memory-leverage.
- WikiExplorer shows 3+ pages.

- [ ] **Step 4: Manual demo run 2 (the magic moment — cross-run contradiction)**

Run a second question:
> "Did Cursor change their pricing model recently? Check for any new announcements in 2026."

Verify:
- `wiki.contradiction_found` event fires with `cross_run: true` (if Tavily returns a conflicting source).
- `analysis.contradiction_resolved` event fires with a position and confidence.
- Report "What Changed Since Last Run" section mentions the contradiction.
- MetricsBar `memory_leverage` > 0 (prior pages reused).

- [ ] **Step 5: Download bundle**

Click "Download bundle (.zip)", verify the zip contains:
- `report/<run_id>.md`
- `summary.json`
- at least one `wiki/move/*.md` file

- [ ] **Step 6: Final commit**

```bash
git add backend/tests/conftest.py
git commit -m "test: conftest and integration test checklist complete"
```

---

## Self-review against spec

Spec section → task implementing it:

| Spec requirement | Task |
|-----------------|-------|
| 6-node LangGraph spine with parallel Retriever ∥ Web Scout | Task 14 |
| Wiki store + frontmatter provenance schema | Task 2 |
| Competitor registry / entity resolution | Task 3 |
| index.md + log.md | Task 4 |
| OpenRouter tiered client (MODEL_STRONG / MODEL_FAST) | Task 5 |
| Tavily cached client | Task 6 |
| Reconcile-on-ingest (confirm/extend/update/contradict) | Task 11 |
| Cross-run contradiction detection | Task 11 |
| 5-factor trust scoring | Task 10 |
| Contradiction resolution with adjudication | Task 12 |
| Report Builder with quality metrics | Task 13 |
| SSE streaming events | Task 15 |
| FastAPI routes (research, wiki, export) | Tasks 15–16 |
| Source toggles (memory/curated/web) | Task 18 |
| Live agent timeline | Task 19 |
| Quality metrics bar (groundedness/coverage/memory-leverage) | Task 19 |
| Wiki explorer | Task 20 |
| Report viewer + download bundle | Task 20 |
| Hero CI preset | Task 18 |
| Pre-warmed demo wiki seed | Task 21 |
| Docker Compose + one-command run | Task 22 |
| Prompt injection mitigation (untrusted data blocks) | Tasks 8, 9 |
| Competitor types in wiki (competitors/, moves/, markets/) | Task 2, 21 |
| Demo-day resilience (cache, pre-warm, fallback) | Task 21–23 |

---

## Execution handoff

Plan complete and saved to `docs/superpowers/plans/2026-06-13-multi-agent-deep-researcher.md`.

**Two execution options:**

**1. Subagent-Driven (recommended)** — dispatch a fresh subagent per task, review between tasks, fast iteration.

**2. Inline Execution** — execute tasks in this session using executing-plans, batch execution with checkpoints.

Which approach?
