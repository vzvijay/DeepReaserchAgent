# Agent Flow Modal Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Show a dynamic visual of the multi-agent pipeline (user query → report) in a modal, driven by existing SSE events, with links from the sidebar and agent activity section.

**Architecture:** Pure frontend — add `deriveAgentFlowState()` to map `AgentEvent[]` to node statuses; render a static CSS-grid DAG in `AgentFlowModal`; wire links from `WikiExplorer`, `AgentTimeline`, and `RunProgressPanel`. No backend changes.

**Tech Stack:** Next.js 14, Tailwind CSS, Vitest (dev-only, for flow-state unit tests)

**Design spec:** `docs/superpowers/specs/2026-06-13-agent-flow-modal-design.md`

---

## File map

| File | Action | Responsibility |
|------|--------|----------------|
| `frontend/lib/agentFlow.ts` | Create | Derive node statuses + details from SSE events |
| `frontend/lib/agentFlow.test.ts` | Create | Unit tests for flow state derivation |
| `frontend/package.json` | Modify | Add vitest + test script |
| `frontend/vitest.config.ts` | Create | Vitest config |
| `frontend/app/components/AgentFlowModal.tsx` | Create | Modal + DAG visualization |
| `frontend/app/components/AgentFlowLink.tsx` | Create | Reusable "View agent pipeline" trigger |
| `frontend/app/components/WikiExplorer.tsx` | Modify | Link below memory list |
| `frontend/app/components/AgentTimeline.tsx` | Modify | Link below timeline |
| `frontend/app/components/RunProgressPanel.tsx` | Modify | Optional inline link while running |
| `frontend/app/page.tsx` | Modify | Modal state + pass props to children |

---

## Task 1: Flow state derivation + unit tests

**Files:**
- Create: `frontend/lib/agentFlow.ts`
- Create: `frontend/lib/agentFlow.test.ts`
- Create: `frontend/vitest.config.ts`
- Modify: `frontend/package.json`

- [ ] **Step 1: Add vitest dev dependency**

In `frontend/package.json`, add scripts and devDependency:

```json
{
  "scripts": {
    "dev": "next dev",
    "build": "next build",
    "start": "next start",
    "lint": "next lint",
    "test": "vitest run",
    "test:watch": "vitest"
  },
  "devDependencies": {
    "@types/node": "^20",
    "@types/react": "^18",
    "@types/react-dom": "^18",
    "eslint": "^8",
    "eslint-config-next": "14.2.35",
    "postcss": "^8",
    "tailwindcss": "^3.4.1",
    "typescript": "^5",
    "vitest": "^3.0.5"
  }
}
```

Run: `cd frontend && npm install`

- [ ] **Step 2: Create vitest config**

Create `frontend/vitest.config.ts`:

```typescript
import { defineConfig } from "vitest/config";
import path from "path";

export default defineConfig({
  test: {
    environment: "node",
  },
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "."),
    },
  },
});
```

- [ ] **Step 3: Write failing tests**

Create `frontend/lib/agentFlow.test.ts`:

```typescript
import { describe, expect, it } from "vitest";
import { deriveAgentFlowState } from "./agentFlow";
import { AgentEvent } from "./sse";

describe("deriveAgentFlowState", () => {
  it("returns all pending when no events and idle", () => {
    const nodes = deriveAgentFlowState([], "idle");
    expect(nodes.find((n) => n.id === "planner")?.status).toBe("pending");
  });

  it("marks planner done after planner.completed", () => {
    const events: AgentEvent[] = [
      {
        event: "planner.completed",
        data: { subquestions: ["a", "b", "c"] },
      },
    ];
    const nodes = deriveAgentFlowState(events, "running");
    const planner = nodes.find((n) => n.id === "planner");
    expect(planner?.status).toBe("done");
    expect(planner?.detail).toBe("3 sub-questions");
    expect(nodes.find((n) => n.id === "retriever")?.status).toBe("active");
  });

  it("marks web_scout skipped when web_scout.skipped", () => {
    const events: AgentEvent[] = [
      { event: "planner.completed", data: { subquestions: [] } },
      { event: "web_scout.skipped", data: {} },
      { event: "retriever.memory_hits", data: { count: 0, slugs: [] } },
    ];
    const nodes = deriveAgentFlowState(events, "running");
    expect(nodes.find((n) => n.id === "web_scout")?.status).toBe("skipped");
    expect(nodes.find((n) => n.id === "web_scout")?.detail).toBe("Disabled");
  });

  it("marks full pipeline done after report.completed", () => {
    const events: AgentEvent[] = [
      { event: "planner.completed", data: { subquestions: ["q"] } },
      { event: "retriever.memory_hits", data: { count: 2, slugs: ["a", "b"] } },
      { event: "web_scout.sources_found", data: { count: 5 } },
      { event: "verifier.scored", data: { source_id: "src_1", trust: 0.8 } },
      { event: "wiki.page_written", data: { path: "move/x", action: "create" } },
      { event: "analysis.completed", data: { confidence: 0.9 } },
      {
        event: "report.completed",
        data: { groundedness: 0.31, coverage: 1.0, memory_leverage: 0.5 },
      },
    ];
    const nodes = deriveAgentFlowState(events, "complete");
    expect(nodes.every((n) => n.status === "done" || n.id === "query")).toBe(
      true
    );
    expect(nodes.find((n) => n.id === "retriever")?.detail).toBe(
      "2 memory pages reused"
    );
    expect(nodes.find((n) => n.id === "report_builder")?.detail).toContain(
      "31%"
    );
  });

  it("marks error state on run.error", () => {
    const events: AgentEvent[] = [
      { event: "planner.completed", data: { subquestions: [] } },
      { event: "run.error", data: { message: "LLM timeout" } },
    ];
    const nodes = deriveAgentFlowState(events, "error");
    const errored = nodes.filter((n) => n.status === "error");
    expect(errored.length).toBeGreaterThan(0);
  });
});
```

- [ ] **Step 4: Run tests to verify they fail**

Run: `cd frontend && npm test`
Expected: FAIL — `deriveAgentFlowState` not defined

- [ ] **Step 5: Implement agentFlow.ts**

Create `frontend/lib/agentFlow.ts`:

```typescript
import { AgentEvent } from "./sse";
import { RunStatus } from "./runState";

export type NodeId =
  | "query"
  | "planner"
  | "retriever"
  | "web_scout"
  | "verifier"
  | "synthesizer"
  | "analyst"
  | "report_builder";

export type NodeStatus = "pending" | "active" | "done" | "skipped" | "error";

export interface FlowNode {
  id: NodeId;
  label: string;
  status: NodeStatus;
  detail?: string;
}

const NODE_LABELS: Record<NodeId, string> = {
  query: "User Query",
  planner: "Planner",
  retriever: "Retriever",
  web_scout: "Web Scout",
  verifier: "Verifier",
  synthesizer: "Synthesizer",
  analyst: "Analyst",
  report_builder: "Report Builder",
};

const PIPELINE_ORDER: NodeId[] = [
  "planner",
  "retriever",
  "web_scout",
  "verifier",
  "synthesizer",
  "analyst",
  "report_builder",
];

function initNodes(): FlowNode[] {
  return (["query", ...PIPELINE_ORDER] as NodeId[]).map((id) => ({
    id,
    label: NODE_LABELS[id],
    status: id === "query" ? "done" : "pending",
    detail: id === "query" ? "Research question" : undefined,
  }));
}

function setNode(
  nodes: FlowNode[],
  id: NodeId,
  status: NodeStatus,
  detail?: string
) {
  const node = nodes.find((n) => n.id === id);
  if (!node) return;
  node.status = status;
  if (detail !== undefined) node.detail = detail;
}

export function deriveAgentFlowState(
  events: AgentEvent[],
  runStatus: RunStatus
): FlowNode[] {
  const nodes = initNodes();

  let subquestions = 0;
  let memoryHits = 0;
  let webSources = 0;
  let webSkipped = false;
  let verifiedCount = 0;
  let wikiWrites = 0;
  let contradictions = 0;
  let groundedness: number | null = null;
  let hasError = false;
  let errorMessage = "";

  for (const ev of events) {
    const d = ev.data;
    switch (ev.event) {
      case "planner.completed":
        subquestions = (d.subquestions as string[])?.length ?? 0;
        setNode(nodes, "planner", "done", `${subquestions} sub-questions`);
        break;
      case "retriever.memory_hits":
        memoryHits = (d.count as number) ?? 0;
        setNode(
          nodes,
          "retriever",
          "done",
          memoryHits === 0
            ? "0 memory pages reused"
            : `${memoryHits} memory pages reused`
        );
        break;
      case "web_scout.skipped":
        webSkipped = true;
        setNode(nodes, "web_scout", "skipped", "Disabled");
        break;
      case "web_scout.sources_found":
        webSources = (d.count as number) ?? 0;
        setNode(nodes, "web_scout", "done", `${webSources} new sources`);
        break;
      case "verifier.scored":
        verifiedCount += 1;
        setNode(
          nodes,
          "verifier",
          "done",
          `${verifiedCount} source${verifiedCount === 1 ? "" : "s"} verified`
        );
        break;
      case "wiki.page_written":
        wikiWrites += 1;
        setNode(
          nodes,
          "synthesizer",
          "done",
          `${wikiWrites} wiki page${wikiWrites === 1 ? "" : "s"} written`
        );
        break;
      case "wiki.contradiction_found":
        contradictions += 1;
        break;
      case "analysis.completed":
        setNode(nodes, "analyst", "done", "Analysis complete");
        break;
      case "report.completed":
        groundedness = (d.groundedness as number) ?? null;
        setNode(
          nodes,
          "report_builder",
          "done",
          groundedness !== null
            ? `Report ready · ${(groundedness * 100).toFixed(0)}% grounded`
            : "Report ready"
        );
        break;
      case "run.error":
        hasError = true;
        errorMessage = String(d.message ?? "Run failed");
        break;
    }
  }

  if (contradictions > 0) {
    const synth = nodes.find((n) => n.id === "synthesizer");
    if (synth?.status === "done") {
      synth.detail = `${wikiWrites} pages · ${contradictions} contradiction${contradictions === 1 ? "" : "s"}`;
    }
  }

  const plannerDone = nodes.find((n) => n.id === "planner")?.status === "done";
  const retrieverDone =
    nodes.find((n) => n.id === "retriever")?.status === "done";
  const webDone =
    nodes.find((n) => n.id === "web_scout")?.status === "done" ||
    nodes.find((n) => n.id === "web_scout")?.status === "skipped";
  const verifierDone =
    nodes.find((n) => n.id === "verifier")?.status === "done";
  const synthesizerDone =
    nodes.find((n) => n.id === "synthesizer")?.status === "done";
  const analystDone = nodes.find((n) => n.id === "analyst")?.status === "done";
  const reportDone =
    nodes.find((n) => n.id === "report_builder")?.status === "done";

  if (hasError && runStatus === "error") {
    const nextPending = PIPELINE_ORDER.find((id) => {
      const s = nodes.find((n) => n.id === id)?.status;
      return s === "pending" || s === "active";
    });
    if (nextPending) setNode(nodes, nextPending, "error", errorMessage);
  } else if (runStatus === "running") {
    if (!plannerDone) {
      setNode(nodes, "planner", "active");
    } else if (!retrieverDone) {
      setNode(nodes, "retriever", "active");
    } else if (!webDone && !webSkipped) {
      setNode(nodes, "web_scout", "active");
    } else if (!verifierDone && retrieverDone && webDone) {
      setNode(nodes, "verifier", "active");
    } else if (!synthesizerDone && verifierDone) {
      setNode(nodes, "synthesizer", "active");
    } else if (!analystDone && synthesizerDone) {
      setNode(nodes, "analyst", "active");
    } else if (!reportDone && analystDone) {
      setNode(nodes, "report_builder", "active");
    }
  }

  return nodes;
}
```

- [ ] **Step 6: Run tests to verify they pass**

Run: `cd frontend && npm test`
Expected: 5 passed

- [ ] **Step 7: Commit**

```bash
git add frontend/lib/agentFlow.ts frontend/lib/agentFlow.test.ts frontend/vitest.config.ts frontend/package.json frontend/package-lock.json
git commit -m "feat: add agent flow state derivation with unit tests"
```

---

## Task 2: AgentFlowModal component

**Files:**
- Create: `frontend/app/components/AgentFlowModal.tsx`

- [ ] **Step 1: Create modal component**

Create `frontend/app/components/AgentFlowModal.tsx`:

```tsx
"use client";
import { deriveAgentFlowState, FlowNode, NodeStatus } from "@/lib/agentFlow";
import { RunStatus } from "@/lib/runState";
import { AgentEvent } from "@/lib/sse";

interface Props {
  open: boolean;
  onClose: () => void;
  events: AgentEvent[];
  runStatus: RunStatus;
  question?: string;
}

const STATUS_STYLES: Record<
  NodeStatus,
  { box: string; icon: string; iconChar: string }
> = {
  pending: {
    box: "border-gray-200 bg-gray-50 text-gray-500",
    icon: "bg-gray-200 text-gray-500",
    iconChar: "○",
  },
  active: {
    box: "border-indigo-400 bg-indigo-50 text-indigo-900 ring-2 ring-indigo-200 animate-pulse",
    icon: "bg-indigo-600 text-white",
    iconChar: "…",
  },
  done: {
    box: "border-green-300 bg-green-50 text-green-900",
    icon: "bg-green-600 text-white",
    iconChar: "✓",
  },
  skipped: {
    box: "border-gray-300 bg-gray-50 text-gray-400 border-dashed",
    icon: "bg-gray-300 text-gray-600",
    iconChar: "—",
  },
  error: {
    box: "border-red-400 bg-red-50 text-red-900",
    icon: "bg-red-600 text-white",
    iconChar: "!",
  },
};

function FlowNodeCard({ node }: { node: FlowNode }) {
  const style = STATUS_STYLES[node.status];
  return (
    <div
      className={`flex flex-col items-center gap-1 px-4 py-3 rounded-xl border min-w-[140px] max-w-[180px] text-center ${style.box}`}
    >
      <div
        className={`h-6 w-6 rounded-full flex items-center justify-center text-xs font-bold ${style.icon}`}
      >
        {style.iconChar}
      </div>
      <span className="text-xs font-semibold">{node.label}</span>
      {node.detail && (
        <span className="text-[10px] opacity-80 leading-tight">{node.detail}</span>
      )}
    </div>
  );
}

function Arrow({ label }: { label?: string }) {
  return (
    <div className="flex flex-col items-center text-gray-300 py-1">
      <span className="text-lg leading-none">↓</span>
      {label && <span className="text-[10px] text-gray-400">{label}</span>}
    </div>
  );
}

export default function AgentFlowModal({
  open,
  onClose,
  events,
  runStatus,
  question,
}: Props) {
  if (!open) return null;

  const nodes = deriveAgentFlowState(events, runStatus);
  const byId = (id: string) => nodes.find((n) => n.id === id)!;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/40"
      onClick={onClose}
      role="dialog"
      aria-modal="true"
      aria-labelledby="agent-flow-title"
    >
      <div
        className="bg-white rounded-2xl shadow-xl max-w-lg w-full max-h-[90vh] overflow-y-auto p-6"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start justify-between mb-4">
          <div>
            <h2 id="agent-flow-title" className="text-lg font-semibold text-gray-900">
              How This Run Worked
            </h2>
            <p className="text-xs text-gray-500 mt-1">
              Multi-agent pipeline driven by live events
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="text-gray-400 hover:text-gray-600 text-xl leading-none"
            aria-label="Close"
          >
            ×
          </button>
        </div>

        {question && (
          <p className="text-sm text-gray-700 mb-4 p-3 rounded-lg bg-gray-50 border border-gray-100 line-clamp-2">
            &ldquo;{question.trim()}&rdquo;
          </p>
        )}

        <div className="flex flex-col items-center">
          <FlowNodeCard node={byId("query")} />
          <Arrow />
          <FlowNodeCard node={byId("planner")} />
          <Arrow label="parallel gather" />
          <div className="flex gap-4 items-start justify-center w-full">
            <FlowNodeCard node={byId("retriever")} />
            <FlowNodeCard node={byId("web_scout")} />
          </div>
          <Arrow label="merge" />
          <FlowNodeCard node={byId("verifier")} />
          <Arrow />
          <FlowNodeCard node={byId("synthesizer")} />
          <Arrow />
          <FlowNodeCard node={byId("analyst")} />
          <Arrow />
          <FlowNodeCard node={byId("report_builder")} />
          <Arrow />
          <div className="px-4 py-2 rounded-lg border border-indigo-200 bg-indigo-50 text-xs text-indigo-800 font-medium">
            Report + Intelligence Memory
          </div>
        </div>
      </div>
    </div>
  );
}
```

- [ ] **Step 2: Verify build**

Run: `cd frontend && npm run build`
Expected: success

- [ ] **Step 3: Commit**

```bash
git add frontend/app/components/AgentFlowModal.tsx
git commit -m "feat: add agent flow modal with pipeline visualization"
```

---

## Task 3: AgentFlowLink + wire into page

**Files:**
- Create: `frontend/app/components/AgentFlowLink.tsx`
- Modify: `frontend/app/page.tsx`

- [ ] **Step 1: Create reusable link**

Create `frontend/app/components/AgentFlowLink.tsx`:

```tsx
"use client";

interface Props {
  onClick: () => void;
  disabled?: boolean;
  className?: string;
}

export default function AgentFlowLink({
  onClick,
  disabled = false,
  className = "",
}: Props) {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled}
      className={`text-xs text-indigo-600 hover:text-indigo-800 hover:underline disabled:text-gray-300 disabled:no-underline disabled:cursor-not-allowed ${className}`}
    >
      View agent pipeline →
    </button>
  );
}
```

- [ ] **Step 2: Add modal state to page.tsx**

In `frontend/app/page.tsx`:

Add imports:

```tsx
import AgentFlowModal from "./components/AgentFlowModal";
```

Add state:

```tsx
const [flowModalOpen, setFlowModalOpen] = useState(false);
```

Add modal render before closing `</main>`:

```tsx
<AgentFlowModal
  open={flowModalOpen}
  onClose={() => setFlowModalOpen(false)}
  events={events}
  runStatus={runStatus}
  question={reportEvent ? undefined : undefined}
/>
```

Pass `question` from form — store last submitted question in state on `handleRunStart`:

```tsx
const [lastQuestion, setLastQuestion] = useState<string>("");
```

Update `handleRunStart` to accept question or set from ResearchForm callback. Simplest: extend `ResearchForm` `onRunStart` to `(id: string, question: string)`.

Alternatively pass question via a ref — **prefer extending callback**:

In `ResearchForm.tsx`, change prop to:
```tsx
onRunStart: (runId: string, question: string) => void;
```
And call `onRunStart(data.run_id, question)` in submit handler.

In `page.tsx`:
```tsx
const handleRunStart = useCallback((id: string, question: string) => {
  setRunId(id);
  setLastQuestion(question);
  setRunStatus("running");
  setWhatChangedSection(null);
}, []);
```

Modal:
```tsx
<AgentFlowModal
  open={flowModalOpen}
  onClose={() => setFlowModalOpen(false)}
  events={events}
  runStatus={runStatus}
  question={lastQuestion}
/>
```

- [ ] **Step 3: Commit**

```bash
git add frontend/app/components/AgentFlowLink.tsx frontend/app/page.tsx frontend/app/components/ResearchForm.tsx
git commit -m "feat: wire agent flow modal state on main page"
```

---

## Task 4: Placement — sidebar, timeline, progress panel

**Files:**
- Modify: `frontend/app/components/WikiExplorer.tsx`
- Modify: `frontend/app/components/AgentTimeline.tsx`
- Modify: `frontend/app/components/RunProgressPanel.tsx`
- Modify: `frontend/app/page.tsx`

- [ ] **Step 1: WikiExplorer — link below memory list**

Add props to `WikiExplorer`:

```tsx
export default function WikiExplorer({
  refreshKey = 0,
  onViewPipeline,
  showPipelineLink = false,
}: {
  refreshKey?: number;
  onViewPipeline?: () => void;
  showPipelineLink?: boolean;
}) {
```

After closing `</details>`, add:

```tsx
{showPipelineLink && onViewPipeline && (
  <div className="mt-3 pt-3 border-t border-gray-100">
    <AgentFlowLink onClick={onViewPipeline} />
  </div>
)}
```

- [ ] **Step 2: AgentTimeline — link below events**

Add props `onViewPipeline?: () => void` and render link after event list inside `<details>`.

- [ ] **Step 3: RunProgressPanel — inline link**

Add optional `onViewPipeline?: () => void` prop; render `AgentFlowLink` below phase text when provided.

- [ ] **Step 4: Wire props from page.tsx**

```tsx
<RunProgressPanel
  phase={latestPhase(events)}
  onViewPipeline={() => setFlowModalOpen(true)}
/>

<WikiExplorer
  refreshKey={refreshWiki}
  showPipelineLink={!!runId}
  onViewPipeline={() => setFlowModalOpen(true)}
/>

<AgentTimeline
  events={events}
  onViewPipeline={() => setFlowModalOpen(true)}
/>
```

- [ ] **Step 5: Manual smoke test**

1. Start dev stack (`make demo` or `npm run dev` + backend)
2. Run hero preset with all toggles ON
3. While running, click "View agent pipeline" from progress panel — nodes should pulse active
4. After complete, open from sidebar — all nodes green with details
5. Run with web OFF — Web Scout shows "Skipped"

- [ ] **Step 6: Commit**

```bash
git add frontend/app/components/WikiExplorer.tsx frontend/app/components/AgentTimeline.tsx frontend/app/components/RunProgressPanel.tsx frontend/app/page.tsx
git commit -m "feat: add agent pipeline links in sidebar, timeline, and progress panel"
```

---

## Task 5: Docker rebuild + verification

- [ ] **Step 1: Run full test suite**

```bash
cd frontend && npm test && npm run build
cd ../backend && pytest -q
```

Expected: all pass

- [ ] **Step 2: Rebuild Docker**

```bash
docker compose up --build -d
```

- [ ] **Step 3: Demo checklist**

```text
[ ] Modal opens from sidebar link (below All Intelligence Memory)
[ ] Modal opens from Agent activity link
[ ] Modal opens during run from progress panel
[ ] Live node updates while SSE streams
[ ] Web Scout skipped state when toggle off
[ ] Retriever shows 0 vs N memory hits correctly
[ ] Report node shows groundedness % after complete
[ ] Backdrop click and × close modal
```

- [ ] **Step 4: Final commit if any fixes**

```bash
git commit -m "fix: agent flow modal polish after demo verification"
```

---

## Summary

| Task | Delivers |
|------|----------|
| 1 | `deriveAgentFlowState` + vitest unit tests |
| 2 | `AgentFlowModal` visual DAG |
| 3 | Page-level modal state + question display |
| 4 | Links in sidebar, timeline, progress panel |
| 5 | Docker rebuild + demo verification |

**Estimated effort:** 2–3 hours focused implementation

**No backend changes required.**

---

## Self-review (spec coverage)

| Spec requirement | Task |
|------------------|------|
| Visual DAG of pipeline | Task 2 |
| Dynamic node states from SSE | Task 1 |
| Per-node summary badges | Task 1 + 2 |
| Modal popup | Task 2 |
| Link below All Intelligence Memory | Task 4 |
| Link from Agent activity | Task 4 |
| Live updates during run | Task 1 (active inference) + Task 4 |
| Web Scout skipped state | Task 1 tests |
| Unit tests | Task 1 |
| No new backend | ✓ throughout |

**Placement note:** Primary link under Agent activity; secondary under WikiExplorer per design spec §6.
