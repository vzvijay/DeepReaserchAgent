import { AgentEvent } from "./sse";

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

export type RunStatus = "idle" | "starting" | "running" | "complete" | "error";

export function latestPhase(events: AgentEvent[]): string {
  let label = "Starting agents…";
  for (const ev of events) {
    if (PHASE_LABELS[ev.event]) label = PHASE_LABELS[ev.event];
  }
  return label;
}

export function aggregateFromEvents(events: AgentEvent[]) {
  let memoryHits: string[] = [];
  const wikiWrites: { path: string; action: string }[] = [];
  const contradictions: {
    claim_a: string;
    claim_b: string;
    cross_run: boolean;
    resolution?: string | null;
    confidence?: number;
  }[] = [];

  for (const ev of events) {
    const d = ev.data;
    if (ev.event === "retriever.memory_hits") {
      memoryHits = (d.slugs as string[]) ?? memoryHits;
    } else if (ev.event === "wiki.page_written") {
      wikiWrites.push({
        path: String(d.path ?? ""),
        action: String(d.action ?? ""),
      });
    } else if (ev.event === "wiki.contradiction_found") {
      contradictions.push({
        claim_a: String(d.claim_a ?? ""),
        claim_b: String(d.claim_b ?? ""),
        cross_run: Boolean(d.cross_run),
      });
    } else if (ev.event === "analysis.contradiction_resolved") {
      const match = contradictions.find((c) => c.claim_a === d.claim_a);
      if (match) {
        match.resolution = d.position as string;
        match.confidence = d.confidence as number;
      }
    }
  }

  return { memoryHits, wikiWrites, contradictions };
}
