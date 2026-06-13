# Dashboard Product UI — Design Spec

> **Status:** Approved for planning (derived from live usage feedback, 2026-06-13)
> **Parent product:** Multi-Agent Deep Researcher (CI/MI)
> **Problem:** The current dashboard behaves like a debug console. The main deliverable (the report) is hidden behind a zip download; memory and contradictions — the product differentiators — are not narrated for the user.

## 1. Problem statement (from usage)

After running a research job, users see:
- Agent event chips (some meaningless: "Web Scout skipped", "0 memory pages reused")
- Duplicate metrics (sidebar + report box)
- **Intelligence Memory** listing seeded pages with unexplained confidence % — not connected to the current run
- **Intelligence Report** that says "download the bundle" instead of showing the answer
- No visible **contradiction** or **what changed** story
- Weak loading state: button briefly says "Starting…" but no run-level lockout; user can click again or feel lost during a 1–3 minute run

The UI must answer three questions **in the browser**:

| Question | Product meaning |
|----------|-----------------|
| **What did we learn?** | The cited intelligence report (Executive Summary, findings, references) |
| **What did we remember?** | Pages reused from prior runs + pages written/updated this run |
| **What changed vs last time?** | Cross-run contradictions detected and how they were resolved |

## 2. Goals

- Render the full report markdown inline after a run completes
- Show **run-scoped** memory activity (hits + wiki writes), not only the global wiki catalog
- Surface contradictions prominently when they occur (hero demo moment)
- Full-run loading UX: disable form, show progress, prevent double-submit until SSE completes or errors
- Reduce noise: hide skipped agents, collapse technical timeline, label metrics clearly
- Keep zip export as secondary action

## 3. Non-goals

- Markdown editing in UI
- Real-time partial report streaming (report appears when complete; progress shows agent phase)
- Rebuilding the agent pipeline
- Auth / multi-user

## 4. Approaches considered

### A. Event-driven UI + report API (recommended)

- **Backend:** Add `GET /api/research/{run_id}/report` (markdown body). Enrich `summary.json` with memory hits, wiki writes, contradictions parsed from `events.jsonl`.
- **Frontend:** Derive run panels from SSE events live; fetch report markdown when `report.completed` fires.
- **Pros:** Minimal backend change, aligns with existing SSE architecture, fast to ship.
- **Cons:** Some aggregation logic duplicated client-side until summary is enriched.

### B. Single enriched summary endpoint

- One `GET /api/research/{run_id}/full` returns report + memory + contradictions + metrics.
- **Pros:** One fetch at end.
- **Cons:** Larger payload; live progress still needs SSE separately.

### C. WebSocket full state sync

- **Pros:** Real-time everything.
- **Cons:** Over-engineered for hackathon; SSE already works.

**Decision:** **Approach A** — report endpoint + enriched summary + event-driven run panels.

## 5. Information architecture (new layout)

```text
┌─────────────────────────────────────────────────────────────────┐
│ ResearchForm (disabled while run in progress)                    │
├─────────────────────────────────────────────────────────────────┤
│ RunProgressPanel (visible while run active)                      │
│   spinner + phase label + elapsed time                           │
├─────────────────────────────────────────────────────────────────┤
│ WHEN COMPLETE:                                                   │
│                                                                  │
│ § What We Learned          [Download bundle]                     │
│   ReportMarkdown (Executive Summary, findings, refs…)            │
│                                                                  │
│ § What We Remembered                                             │
│   Memory reused (N pages) · Wiki updated (M pages)             │
│   clickable rows → expand wiki body                              │
│                                                                  │
│ § What Changed                                                   │
│   Contradiction cards OR "No changes vs prior memory"            │
│                                                                  │
│ ▸ Agent activity (collapsed by default)                          │
└─────────────────────────────────────────────────────────────────┘
Sidebar: Quality metrics (single place) · Global memory catalog (optional, collapsed)
```

## 6. Run loading & double-submit prevention

**State machine (page level):**

| State | UI |
|-------|-----|
| `idle` | Form enabled |
| `starting` | Form disabled; POST in flight |
| `running` | Form disabled; RunProgressPanel visible; SSE connected |
| `complete` | Form enabled; three answer sections visible |
| `error` | Form enabled; error banner with message from `run.error` |

**Rules:**
- `ResearchForm`, hero preset, toggles, textarea — all `disabled` when state ≠ `idle`
- Only one active `runId` at a time; starting a new run replaces the previous view
- RunProgressPanel shows human phase derived from latest SSE event (Planner → Gathering → Verifying → Writing memory → Analysis → Report)
- Do not hide the progress panel behind a tiny button label

## 7. Component responsibilities

| Component | Responsibility |
|-----------|----------------|
| `RunProgressPanel` | Spinner, phase text, optional mini step indicator |
| `ReportMarkdown` | Fetch + render report; extract/prioritize "What Changed Since Last Run" if present |
| `RunMemoryPanel` | This-run memory hits + wiki writes from events/summary; click → `WikiPageDetail` |
| `WhatChangedPanel` | Contradiction found + resolved events; cross_run badge |
| `WikiPageDetail` | Modal or accordion showing page body from `GET /api/wiki/{type}/{slug}` |
| `AgentTimeline` | Collapsed "Advanced" section; filter out `web_scout.skipped` |
| `WikiExplorer` | Renamed context: "All memory" catalog; confidence labeled; refresh after run |

## 8. Backend changes

### 8.1 `GET /api/research/{run_id}/report`

Returns:

```json
{
  "run_id": "run_abc",
  "markdown": "# ... full report body without YAML frontmatter ...",
  "what_changed_section": "## What Changed...\n..." 
}
```

- 404 if run not complete or report file missing
- Strip YAML frontmatter server-side for clean rendering

### 8.2 Enriched `summary.json`

At end of `_run_research`, include:

```json
{
  "run_id": "...",
  "question": "...",
  "done": true,
  "report_path": "...",
  "groundedness": 0.42,
  "coverage_final": 0.0,
  "memory_leverage": 0.0,
  "memory_hits": ["cursor-pricing-jan-2026"],
  "wiki_writes": [{"slug": "...", "type": "move", "action": "created"}],
  "contradictions": [{"claim_a": "...", "claim_b": "...", "cross_run": true, "resolution": "..."}]
}
```

Parsed from accumulated events + final graph state where available.

## 9. Metrics display rules

- Show metrics **once** (sidebar only)
- Hide or gray out a metric when misleading:
  - **Coverage 0%** with 0 verified sources → show "No sources verified" instead of 0% bar
  - **Memory leverage 0%** → show "No prior memory reused" when hits = 0
- Groundedness only shown when report exists

## 10. Success criteria (demo-ready)

1. User clicks Hero preset → form locks → progress panel shows phases → cannot double-click
2. On completion, report text visible without download
3. "What We Remembered" lists pages reused/written **this run**
4. Run 2 with pricing contradiction shows orange "What Changed" card with cross-run badge
5. Agent timeline hidden by default; export remains available

## 11. Testing

- Backend: `test_api_research_report.py` — report endpoint 404/200, summary enrichment
- Frontend: manual demo checklist (hero run 1 + run 2)
- Existing pytest suite remains green
