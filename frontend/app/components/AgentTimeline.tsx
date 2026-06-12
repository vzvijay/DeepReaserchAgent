"use client";
import { AgentEvent } from "@/lib/sse";

const EVENT_LABELS: Record<string, { label: string; color: string }> = {
  "planner.completed": {
    label: "Planner — research plan ready",
    color: "bg-purple-100 text-purple-800",
  },
  "retriever.memory_hits": {
    label: "Retriever — memory hits",
    color: "bg-blue-100 text-blue-800",
  },
  "web_scout.sources_found": {
    label: "Web Scout — sources found",
    color: "bg-cyan-100 text-cyan-800",
  },
  "web_scout.skipped": {
    label: "Web Scout — skipped",
    color: "bg-gray-100 text-gray-500",
  },
  "verifier.scored": {
    label: "Verifier — source scored",
    color: "bg-yellow-100 text-yellow-800",
  },
  "wiki.page_written": {
    label: "Wiki — page written",
    color: "bg-green-100 text-green-800",
  },
  "wiki.contradiction_found": {
    label: "⚡ Contradiction detected",
    color: "bg-orange-100 text-orange-800",
  },
  "analysis.contradiction_resolved": {
    label: "✓ Contradiction resolved",
    color: "bg-emerald-100 text-emerald-800",
  },
  "analysis.completed": {
    label: "Analysis — complete",
    color: "bg-teal-100 text-teal-800",
  },
  "report.completed": {
    label: "Report — ready",
    color: "bg-indigo-100 text-indigo-800",
  },
  "run.error": { label: "Error", color: "bg-red-100 text-red-800" },
};

function summarize(event: AgentEvent): string {
  const d = event.data;
  switch (event.event) {
    case "planner.completed":
      return `${(d.subquestions as string[])?.length ?? 0} sub-questions`;
    case "retriever.memory_hits":
      return `${d.count} memory pages reused`;
    case "web_scout.sources_found":
      return `${d.count} new sources`;
    case "verifier.scored":
      return `${d.source_id} — trust ${((d.trust as number) * 100).toFixed(0)}%`;
    case "wiki.page_written":
      return `${d.path} (${d.action})`;
    case "wiki.contradiction_found":
      return `${d.cross_run ? "Cross-run" : "Within-run"}: ${d.claim_a} vs ${d.claim_b}`;
    case "analysis.contradiction_resolved":
      return `${d.position as string} (confidence ${((d.confidence as number) * 100).toFixed(0)}%)`;
    case "report.completed":
      return `Groundedness ${((d.groundedness as number) * 100).toFixed(0)}%`;
    default:
      return "";
  }
}

export default function AgentTimeline({ events }: { events: AgentEvent[] }) {
  if (events.length === 0) return null;
  return (
    <div className="space-y-1.5">
      <h3 className="text-sm font-semibold text-gray-700 mb-2">Agent Activity</h3>
      {events.map((ev, i) => {
        const meta = EVENT_LABELS[ev.event] ?? {
          label: ev.event,
          color: "bg-gray-100 text-gray-600",
        };
        return (
          <div
            key={i}
            className={`flex items-start gap-2 px-3 py-2 rounded-lg text-xs ${meta.color}`}
          >
            <span className="font-medium shrink-0">{meta.label}</span>
            <span className="text-xs opacity-75">{summarize(ev)}</span>
          </div>
        );
      })}
    </div>
  );
}
