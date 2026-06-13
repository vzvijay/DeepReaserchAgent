# Agent Flow Modal — Design Spec

> **Status:** Approved for planning (2026-06-13)
> **Parent product:** Multi-Agent Deep Researcher (CI/MI)
> **Problem:** Judges and users see report output and metrics but cannot easily understand *how* the multi-agent pipeline processed their query. The collapsed "Agent activity" list is too technical and disconnected from the product story.

## 1. Problem statement

After a research run, users see:
- Quality metrics (groundedness, coverage, memory leverage) without knowing which agents produced them
- "All Intelligence Memory" growing without understanding which agent wrote pages
- A hidden event log ("Agent activity") that reads like debug output

The UI must show **how a query flows through specialist agents** — in plain language, tied to **this run's actual SSE events**.

## 2. Goals

- Visual DAG of the LangGraph pipeline: Query → Planner → (Retriever ∥ Web Scout) → Verifier → Synthesizer → Analyst → Report
- **Dynamic node states** driven by existing SSE events: pending, active, done, skipped
- Per-node summary badges (e.g. "9 sources", "0 memory hits", "8 wiki writes")
- Modal popup (does not clutter main dashboard)
- Link accessible from sidebar (below All Intelligence Memory) and from Agent activity section
- Live updates while run is in progress (modal can stay open)

## 3. Non-goals

- New backend endpoints or LangGraph changes
- React Flow / D3 / interactive graph editor
- Click-to-drill into raw JSON events (v2)
- Replacing AgentTimeline (keep as advanced detail)

## 4. Architecture decision

**Approach:** Pure frontend — derive node states from `AgentEvent[]` already consumed by `useSSE`. Static layout + dynamic styling. No new dependencies.

**Event → node mapping:**

| SSE event | Node affected | Detail |
|-----------|---------------|--------|
| `planner.completed` | planner → done | N sub-questions |
| `retriever.memory_hits` | retriever → done | N pages reused |
| `web_scout.sources_found` | web_scout → done | N sources |
| `web_scout.skipped` | web_scout → skipped | "Disabled" |
| `verifier.scored` | verifier → done (after ≥1) | N sources verified |
| `wiki.page_written` | synthesizer → done | N pages written |
| `wiki.contradiction_found` | synthesizer badge | N contradictions |
| `analysis.completed` | analyst → done | — |
| `report.completed` | report_builder → done | groundedness % |
| `run.error` | active node → error | message |

**Active node inference:** While `runStatus === "running"`, the first pipeline node not yet done/skipped is `active`. After parallel Retriever/Web Scout, Verifier activates when both branches complete.

## 5. UI layout (modal)

```text
┌─────────────────────────────────────────────────────────┐
│  How This Run Worked                              [×]   │
├─────────────────────────────────────────────────────────┤
│                    [ User Query ]                        │
│                          ↓                               │
│                    [ Planner ✓ ]                         │
│                     ↙         ↘                          │
│         [ Retriever ✓ ]   [ Web Scout ✓ ]               │
│                     ↘         ↙                          │
│                    [ Verifier ✓ ]                        │
│                          ↓                               │
│                  [ Synthesizer ✓ ]                       │
│                          ↓                               │
│                    [ Analyst ✓ ]                         │
│                          ↓                               │
│                 [ Report Builder ✓ ]                     │
│                          ↓                               │
│              Report + Intelligence Memory                │
└─────────────────────────────────────────────────────────┘
```

Node colors:
- pending: gray border
- active: indigo border + pulse
- done: green check
- skipped: gray dashed + "Skipped"
- error: red border

## 6. Link placement

| Location | Label | When visible |
|----------|-------|--------------|
| Below `WikiExplorer` (sidebar) | "View agent pipeline →" | `runId` set |
| Below `AgentTimeline` (main) | "View agent pipeline →" | events.length > 0 |
| Optional: `RunProgressPanel` | "View pipeline" text link | runStatus === "running" |

## 7. Acceptance criteria

- [ ] Modal opens/closes via link and × button; backdrop click closes
- [ ] All 7 agent nodes reflect correct status after a full run
- [ ] Web Scout shows "skipped" when toggle off
- [ ] Retriever shows "0 memory hits" vs "N reused" correctly
- [ ] Modal updates live during SSE stream
- [ ] `npm run build` passes
- [ ] Unit tests pass for `deriveAgentFlowState`

## 8. Demo pitch line

> "Every question runs through seven specialist agents — plan, retrieve memory, scout the web, verify, write to intelligence memory, analyze contradictions, and build a cited report. Click here to see exactly what happened on this run."
