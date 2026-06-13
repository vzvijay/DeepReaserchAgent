# Dashboard Product UI Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Transform the dashboard from a debug console into a narrative CI product that answers "What did we learn?", "What did we remember?", and "What changed?" — with a proper run loader that prevents double-submit.

**Architecture:** Extend backend with report + enriched summary APIs; refactor frontend into three answer sections driven by SSE events and summary data; add page-level run state machine for loading UX.

**Tech Stack:** FastAPI, Next.js 14, Tailwind, `react-markdown` (new dependency)

**Design spec:** `docs/superpowers/specs/2026-06-13-dashboard-product-ui-design.md`

---

## File map

| File | Action | Responsibility |
|------|--------|----------------|
| `backend/app/api/research.py` | Modify | Report endpoint, enriched summary |
| `backend/tests/test_api_research_report.py` | Create | API tests |
| `frontend/lib/api.ts` | Modify | Types + fetch helpers |
| `frontend/lib/runState.ts` | Create | Phase labels from SSE events |
| `frontend/app/page.tsx` | Modify | Run state machine, new layout |
| `frontend/app/components/ResearchForm.tsx` | Modify | Accept `disabled` prop |
| `frontend/app/components/RunProgressPanel.tsx` | Create | Spinner + phase |
| `frontend/app/components/ReportMarkdown.tsx` | Create | Inline report |
| `frontend/app/components/RunMemoryPanel.tsx` | Create | This-run memory |
| `frontend/app/components/WhatChangedPanel.tsx` | Create | Contradictions |
| `frontend/app/components/WikiPageDetail.tsx` | Create | Expandable wiki body |
| `frontend/app/components/AgentTimeline.tsx` | Modify | Collapsible, filter skipped |
| `frontend/app/components/WikiExplorer.tsx` | Modify | Label confidence, refresh |
| `frontend/app/components/ReportViewer.tsx` | Delete | Replaced by ReportMarkdown |
| `frontend/package.json` | Modify | Add react-markdown |

---

## Task 1: Backend — report endpoint + enriched summary

**Files:**
- Modify: `backend/app/api/research.py`
- Create: `backend/tests/test_api_research_report.py`

- [ ] **Step 1: Add helper to parse run events**

Add to `backend/app/api/research.py`:

```python
def _aggregate_run_events(events: list[dict]) -> dict:
    memory_hits: list[str] = []
    wiki_writes: list[dict] = []
    contradictions: list[dict] = []

    for ev in events:
        name = ev.get("event", "")
        data = ev.get("data", {})
        if name == "retriever.memory_hits":
            memory_hits = data.get("slugs", memory_hits)
        elif name == "wiki.page_written":
            wiki_writes.append({
                "path": data.get("path", ""),
                "action": data.get("action", ""),
            })
        elif name == "wiki.contradiction_found":
            contradictions.append({
                "claim_a": data.get("claim_a"),
                "claim_b": data.get("claim_b"),
                "cross_run": data.get("cross_run", False),
                "resolved": False,
                "resolution": None,
            })
        elif name == "analysis.contradiction_resolved":
            for c in contradictions:
                if c["claim_a"] == data.get("claim_a"):
                    c["resolved"] = True
                    c["resolution"] = data.get("position")
                    c["confidence"] = data.get("confidence")
    return {
        "memory_hits": memory_hits,
        "wiki_writes": wiki_writes,
        "contradictions": contradictions,
    }


def _strip_frontmatter(text: str) -> str:
    if text.startswith("---"):
        end = text.find("\n---\n", 4)
        if end != -1:
            return text[end + 5 :]
    return text


def _extract_section(markdown: str, heading: str) -> str | None:
    marker = f"## {heading}"
    if marker not in markdown:
        return None
    start = markdown.index(marker)
    rest = markdown[start + len(marker) :].lstrip("\n")
    next_h = rest.find("\n## ")
    return rest[:next_h].strip() if next_h != -1 else rest.strip()
```

- [ ] **Step 2: Enrich summary.json in `_run_research`**

After the graph completes, before writing summary:

```python
events = read_events(runs_dir, run_id)
aggregated = _aggregate_run_events(events)
summary = {
    "run_id": run_id,
    "question": question,
    "done": True,
    "report_path": final_state.get("report_path"),
    "groundedness": final_state.get("groundedness"),
    "coverage_final": final_state.get("coverage_final"),
    "memory_leverage": final_state.get("memory_leverage"),
    **aggregated,
}
summary_path.write_text(json.dumps(summary))
```

- [ ] **Step 3: Add report endpoint**

```python
@router.get("/{run_id}/report")
def get_research_report(run_id: str):
    summary_path = settings.runs_dir / run_id / "summary.json"
    if not summary_path.exists():
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Run not complete")

    report_file = settings.reports_dir / f"{run_id}.md"
    if not report_file.exists():
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Report not found")

    raw = report_file.read_text()
    body = _strip_frontmatter(raw)
    return {
        "run_id": run_id,
        "markdown": body,
        "what_changed_section": _extract_section(body, "What Changed Since Last Run"),
    }
```

- [ ] **Step 4: Write tests**

```python
# backend/tests/test_api_research_report.py
import json
from fastapi.testclient import TestClient
from unittest.mock import patch


def test_report_404_when_incomplete(client, tmp_path):
    with patch("app.config.settings.runs_dir", tmp_path / "runs"):
        (tmp_path / "runs").mkdir()
        r = client.get("/api/research/run_missing/report")
    assert r.status_code == 404


def test_report_returns_markdown(client, tmp_path):
    runs = tmp_path / "runs" / "run_test"
    runs.mkdir(parents=True)
    reports = tmp_path / "reports"
    reports.mkdir()
    (runs / "summary.json").write_text(json.dumps({"run_id": "run_test", "done": True}))
    (reports / "run_test.md").write_text("---\ntitle: t\n---\n\n## Executive Summary\nHello [1].")

    with patch("app.config.settings.runs_dir", tmp_path / "runs"), \
         patch("app.config.settings.reports_dir", reports):
        from app.main import app
        c = TestClient(app)
        r = c.get("/api/research/run_test/report")
    assert r.status_code == 200
    assert "Executive Summary" in r.json()["markdown"]
    assert not r.json()["markdown"].startswith("---")
```

- [ ] **Step 5: Run tests**

```bash
cd backend && pytest tests/test_api_research_report.py -v
```

Expected: 2 passed

- [ ] **Step 6: Commit**

```bash
git add backend/app/api/research.py backend/tests/test_api_research_report.py
git commit -m "feat: report API and enriched run summary"
```

---

## Task 2: Frontend API client + run phase helper

**Files:**
- Modify: `frontend/lib/api.ts`
- Create: `frontend/lib/runState.ts`

- [ ] **Step 1: Extend types and add fetchers**

```typescript
// frontend/lib/api.ts additions
export interface RunSummary extends ResearchRun {
  question?: string;
  memory_hits?: string[];
  wiki_writes?: { path: string; action: string }[];
  contradictions?: {
    claim_a: string;
    claim_b: string;
    cross_run: boolean;
    resolved?: boolean;
    resolution?: string | null;
    confidence?: number;
  }[];
}

export interface ReportResponse {
  run_id: string;
  markdown: string;
  what_changed_section: string | null;
}

export async function getReport(runId: string): Promise<ReportResponse> {
  const res = await fetch(`${API_BASE}/api/research/${runId}/report`);
  if (!res.ok) throw new Error("Report not ready");
  return res.json();
}

export async function getWikiPage(type: string, slug: string): Promise<WikiPage> {
  const res = await fetch(`${API_BASE}/api/wiki/${type}/${slug}`);
  return res.json();
}
```

- [ ] **Step 2: Create phase helper**

```typescript
// frontend/lib/runState.ts
import { AgentEvent } from "./sse";

const PHASE_ORDER = [
  "planner.completed",
  "retriever.memory_hits",
  "web_scout.sources_found",
  "web_scout.skipped",
  "verifier.scored",
  "wiki.page_written",
  "wiki.contradiction_found",
  "analysis.contradiction_resolved",
  "analysis.completed",
  "report.completed",
];

const PHASE_LABELS: Record<string, string> = {
  "planner.completed": "Planning research…",
  "retriever.memory_hits": "Searching intelligence memory…",
  "web_scout.sources_found": "Scouting the web…",
  "web_scout.skipped": "Gathering sources…",
  "verifier.scored": "Verifying sources…",
  "wiki.page_written": "Writing to intelligence memory…",
  "wiki.contradiction_found": "Checking for contradictions…",
  "analysis.contradiction_resolved": "Resolving contradictions…",
  "analysis.completed": "Analyzing findings…",
  "report.completed": "Building report…",
};

export function latestPhase(events: AgentEvent[]): string {
  let label = "Starting agents…";
  for (const ev of events) {
    if (PHASE_LABELS[ev.event]) label = PHASE_LABELS[ev.event];
  }
  return label;
}

export type RunStatus = "idle" | "starting" | "running" | "complete" | "error";
```

- [ ] **Step 3: Commit**

```bash
git add frontend/lib/api.ts frontend/lib/runState.ts
git commit -m "feat: frontend API for report and run phase helper"
```

---

## Task 3: Run progress panel + form lockout

**Files:**
- Create: `frontend/app/components/RunProgressPanel.tsx`
- Modify: `frontend/app/components/ResearchForm.tsx`
- Modify: `frontend/app/page.tsx`

- [ ] **Step 1: Create RunProgressPanel**

```tsx
"use client";

export default function RunProgressPanel({ phase }: { phase: string }) {
  return (
    <div className="p-5 rounded-xl border border-indigo-200 bg-indigo-50 flex items-center gap-4">
      <div className="h-8 w-8 rounded-full border-2 border-indigo-600 border-t-transparent animate-spin" />
      <div>
        <p className="text-sm font-semibold text-indigo-900">Research in progress</p>
        <p className="text-xs text-indigo-700">{phase}</p>
        <p className="text-xs text-indigo-500 mt-1">Please wait — do not start another run.</p>
      </div>
    </div>
  );
}
```

- [ ] **Step 2: Update ResearchForm to accept `disabled`**

```tsx
interface Props {
  onRunStart: (runId: string) => void;
  disabled?: boolean;
}

// Add disabled={disabled} to hero button, textarea, checkboxes, submit button
// Wrap submit:
const submit = async (q: string) => {
  if (disabled) return;
  ...
};
```

- [ ] **Step 3: Page-level state machine**

In `page.tsx`:

```tsx
const [runStatus, setRunStatus] = useState<RunStatus>("idle");
const formDisabled = runStatus === "starting" || runStatus === "running";

// ResearchForm onRunStart:
onRunStart={(id) => {
  setRunId(id);
  setRunStatus("running");
}}

// In useSSE effect wrapper or page logic:
// when events include run.error → setRunStatus("error")
// when done && report.completed → setRunStatus("complete")
// when done && !report → setRunStatus("error")

// Render:
{formDisabled && runStatus === "running" && (
  <RunProgressPanel phase={latestPhase(events)} />
)}
<ResearchForm disabled={formDisabled} ... />
```

- [ ] **Step 4: Commit**

```bash
git add frontend/app/components/RunProgressPanel.tsx frontend/app/components/ResearchForm.tsx frontend/app/page.tsx
git commit -m "feat: run progress panel and form lockout during research"
```

---

## Task 4: Inline report — "What We Learned"

**Files:**
- Create: `frontend/app/components/ReportMarkdown.tsx`
- Modify: `frontend/package.json`
- Delete: `frontend/app/components/ReportViewer.tsx`

- [ ] **Step 1: Install react-markdown**

```bash
cd frontend && npm install react-markdown
```

- [ ] **Step 2: Create ReportMarkdown**

```tsx
"use client";
import { useEffect, useState } from "react";
import ReactMarkdown from "react-markdown";
import { getExportUrl, getReport } from "@/lib/api";

export default function ReportMarkdown({ runId, ready }: { runId: string; ready: boolean }) {
  const [markdown, setMarkdown] = useState<string | null>(null);

  useEffect(() => {
    if (!ready) return;
    getReport(runId).then((r) => setMarkdown(r.markdown)).catch(() => setMarkdown(null));
  }, [runId, ready]);

  if (!ready || !markdown) return null;

  return (
    <section className="space-y-3">
      <div className="flex items-center justify-between">
        <h3 className="text-base font-semibold text-gray-900">What We Learned</h3>
        <a href={getExportUrl(runId)} className="text-xs text-indigo-600 hover:underline">
          Download bundle
        </a>
      </div>
      <article className="prose prose-sm max-w-none p-5 rounded-xl border border-gray-200 bg-white max-h-[32rem] overflow-y-auto">
        <ReactMarkdown>{markdown}</ReactMarkdown>
      </article>
    </section>
  );
}
```

- [ ] **Step 3: Wire in page.tsx, remove ReportViewer**

- [ ] **Step 4: Commit**

```bash
git add frontend/package.json frontend/package-lock.json frontend/app/components/ReportMarkdown.tsx frontend/app/page.tsx
git rm frontend/app/components/ReportViewer.tsx
git commit -m "feat: inline markdown report — What We Learned"
```

---

## Task 5: Run memory panel — "What We Remembered"

**Files:**
- Create: `frontend/app/components/RunMemoryPanel.tsx`
- Create: `frontend/app/components/WikiPageDetail.tsx`

- [ ] **Step 1: WikiPageDetail (modal/accordion)**

```tsx
"use client";
import { useEffect, useState } from "react";
import { getWikiPage, WikiPage } from "@/lib/api";

export default function WikiPageDetail({
  type,
  slug,
  onClose,
}: {
  type: string;
  slug: string;
  onClose: () => void;
}) {
  const [page, setPage] = useState<WikiPage | null>(null);
  useEffect(() => {
    getWikiPage(type, slug).then(setPage).catch(() => setPage(null));
  }, [type, slug]);

  return (
    <div className="fixed inset-0 bg-black/30 flex items-center justify-center z-50 p-4" onClick={onClose}>
      <div className="bg-white rounded-xl max-w-lg w-full max-h-[80vh] overflow-y-auto p-5" onClick={(e) => e.stopPropagation()}>
        {page ? (
          <>
            <h4 className="font-semibold">{page.title}</h4>
            <p className="text-xs text-gray-500 mb-3">{page.type} · confidence {(page.confidence * 100).toFixed(0)}%</p>
            <pre className="text-sm whitespace-pre-wrap text-gray-700">{page.body}</pre>
          </>
        ) : (
          <p className="text-sm text-gray-500">Loading…</p>
        )}
      </div>
    </div>
  );
}
```

- [ ] **Step 2: RunMemoryPanel**

Derive from SSE events OR fetch `getResearch(runId)` summary when complete:

```tsx
"use client";
import { useState } from "react";
import WikiPageDetail from "./WikiPageDetail";

interface Props {
  memoryHits: string[];
  wikiWrites: { path: string; action: string }[];
}

function parsePath(path: string): { type: string; slug: string } | null {
  const parts = path.split("/");
  if (parts.length !== 2) return null;
  return { type: parts[0], slug: parts[1] };
}

export default function RunMemoryPanel({ memoryHits, wikiWrites }: Props) {
  const [selected, setSelected] = useState<{ type: string; slug: string } | null>(null);

  if (memoryHits.length === 0 && wikiWrites.length === 0) {
    return (
      <section className="p-4 rounded-xl border border-gray-200 bg-white">
        <h3 className="text-base font-semibold text-gray-900">What We Remembered</h3>
        <p className="text-sm text-gray-500 mt-2">No prior memory reused and no wiki pages written this run.</p>
      </section>
    );
  }

  return (
    <section className="space-y-3 p-4 rounded-xl border border-gray-200 bg-white">
      <h3 className="text-base font-semibold text-gray-900">What We Remembered</h3>
      {memoryHits.length > 0 && (
        <div>
          <p className="text-xs font-medium text-gray-500 mb-1">Reused from prior runs ({memoryHits.length})</p>
          <ul className="space-y-1">
            {memoryHits.map((slug) => (
              <li key={slug}>
                <button type="button" className="text-sm text-indigo-600 hover:underline" onClick={() => setSelected({ type: "move", slug })}>
                  {slug}
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}
      {wikiWrites.length > 0 && (
        <div>
          <p className="text-xs font-medium text-gray-500 mb-1">Wiki updated this run ({wikiWrites.length})</p>
          <ul className="space-y-1">
            {wikiWrites.map((w, i) => {
              const parsed = parsePath(w.path);
              return (
                <li key={i} className="text-sm flex gap-2">
                  <span className="text-gray-400">{w.action}</span>
                  {parsed ? (
                    <button type="button" className="text-indigo-600 hover:underline" onClick={() => setSelected(parsed)}>
                      {w.path}
                    </button>
                  ) : (
                    <span>{w.path}</span>
                  )}
                </li>
              );
            })}
          </ul>
        </div>
      )}
      {selected && <WikiPageDetail type={selected.type} slug={selected.slug} onClose={() => setSelected(null)} />}
    </section>
  );
}
```

- [ ] **Step 3: Wire data from page — parse events or summary on complete**

- [ ] **Step 4: Commit**

```bash
git add frontend/app/components/RunMemoryPanel.tsx frontend/app/components/WikiPageDetail.tsx frontend/app/page.tsx
git commit -m "feat: What We Remembered panel with clickable wiki pages"
```

---

## Task 6: What Changed panel — contradictions

**Files:**
- Create: `frontend/app/components/WhatChangedPanel.tsx`

- [ ] **Step 1: Implement panel**

```tsx
"use client";

interface Contradiction {
  claim_a: string;
  claim_b: string;
  cross_run: boolean;
  resolution?: string | null;
  confidence?: number;
}

export default function WhatChangedPanel({
  contradictions,
  reportSection,
}: {
  contradictions: Contradiction[];
  reportSection?: string | null;
}) {
  return (
    <section className="space-y-3 p-4 rounded-xl border border-gray-200 bg-white">
      <h3 className="text-base font-semibold text-gray-900">What Changed</h3>
      {contradictions.length === 0 ? (
        <p className="text-sm text-gray-500">No contradictions detected vs prior intelligence memory.</p>
      ) : (
        <ul className="space-y-3">
          {contradictions.map((c, i) => (
            <li key={i} className="p-3 rounded-lg bg-orange-50 border border-orange-200 text-sm">
              {c.cross_run && (
                <span className="text-xs font-semibold text-orange-700 uppercase">Cross-run</span>
              )}
              <p className="text-gray-800 mt-1">
                <span className="font-medium">{c.claim_a}</span> vs <span className="font-medium">{c.claim_b}</span>
              </p>
              {c.resolution && (
                <p className="text-gray-600 mt-2">
                  Resolved: {c.resolution}
                  {c.confidence != null && ` (${(c.confidence * 100).toFixed(0)}% confidence)`}
                </p>
              )}
            </li>
          ))}
        </ul>
      )}
      {reportSection && (
        <details className="text-sm text-gray-600">
          <summary className="cursor-pointer text-indigo-600">From report: What Changed Since Last Run</summary>
          <pre className="mt-2 whitespace-pre-wrap">{reportSection}</pre>
        </details>
      )}
    </section>
  );
}
```

- [ ] **Step 2: Wire from summary + report `what_changed_section`**

- [ ] **Step 3: Commit**

```bash
git add frontend/app/components/WhatChangedPanel.tsx frontend/app/page.tsx
git commit -m "feat: What Changed panel for contradictions"
```

---

## Task 7: Polish — timeline, metrics, wiki explorer

**Files:**
- Modify: `frontend/app/components/AgentTimeline.tsx`
- Modify: `frontend/app/components/MetricsBar.tsx`
- Modify: `frontend/app/components/WikiExplorer.tsx`
- Modify: `frontend/app/page.tsx`

- [ ] **Step 1: AgentTimeline — collapsible, hide skipped**

```tsx
// Filter: events.filter(e => e.event !== "web_scout.skipped")
// Wrap in <details><summary>Agent activity (advanced)</summary>...</details>
// Only show when events.length > 0
```

- [ ] **Step 2: MetricsBar — human labels when zero**

```tsx
// If coverage === 0, show "No sources verified" instead of 0% bar
// If memoryLeverage === 0, show "No prior memory reused"
```

- [ ] **Step 3: WikiExplorer — rename + refresh**

```tsx
// Title: "All Intelligence Memory"
// Label: "{confidence}% confidence" not bare number
// Accept refreshKey prop; re-fetch when run completes
```

- [ ] **Step 4: Final page layout**

Order when complete:
1. What We Learned (ReportMarkdown)
2. What We Remembered (RunMemoryPanel)
3. What Changed (WhatChangedPanel)
4. Agent activity (collapsed)
Sidebar: MetricsBar only (remove duplicate metrics from old ReportViewer)

- [ ] **Step 5: Manual test checklist**

```text
[ ] Hero preset with all toggles → loader shows → form disabled
[ ] Cannot click Start again during run
[ ] Report visible inline after complete
[ ] Memory panel shows hits/writes for CI question
[ ] Run 2 pricing question shows contradiction card
[ ] Download still works
```

- [ ] **Step 6: Commit**

```bash
git add frontend/app/components/ frontend/app/page.tsx
git commit -m "feat: polish dashboard layout, collapse noise, fix metrics labels"
```

---

## Task 8: Docker rebuild + demo verification

- [ ] **Step 1: Rebuild containers**

```bash
docker compose up --build
```

- [ ] **Step 2: Run hero demo Run 1 + Run 2 per design spec §10**

- [ ] **Step 3: Final commit if any fixes**

---

## Summary

| Task | Delivers |
|------|----------|
| 1 | Report API + enriched summary |
| 2 | Frontend API + phase helper |
| 3 | Loader + double-submit prevention |
| 4 | What We Learned (inline report) |
| 5 | What We Remembered (run memory) |
| 6 | What Changed (contradictions) |
| 7 | UI polish |
| 8 | Demo verification |

**Estimated effort:** 4–6 hours focused implementation

**After approval:** Execute with `@executing-plans` or `@subagent-driven-development`
