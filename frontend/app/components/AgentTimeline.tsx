"use client";
import { AgentEvent } from "@/lib/sse";
import AgentFlowLink from "./AgentFlowLink";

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
  "verifier.scored": {
    label: "Verifier — source scored",
    color: "bg-yellow-100 text-yellow-800",
  },
  "wiki.page_written": {
    label: "Wiki — page written",
    color: "bg-green-100 text-green-800",
  },
  "wiki.contradiction_found": {
    label: "Contradiction detected",
    color: "bg-orange-100 text-orange-800",
  },
  "analysis.contradiction_resolved": {
    label: "Contradiction resolved",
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
    case "run.error":
      return String(d.message ?? "Unknown error");
    default:
      return "";
  }
}

export default function AgentTimeline({
  events,
  onViewPipeline,
}: {
  events: AgentEvent[];
  onViewPipeline?: () => void;
}) {
  const filtered = events.filter((e) => e.event !== "web_scout.skipped");
  if (filtered.length === 0) return null;

  return (
    <details className="group">
      <summary className="text-sm font-semibold text-gray-500 cursor-pointer list-none flex items-center gap-2">
        <span className="group-open:rotate-90 transition-transform">▸</span>
        Agent activity (advanced)
      </summary>
      <div className="space-y-1.5 mt-3">
        {filtered.map((ev, i) => {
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
      {onViewPipeline && (
        <div className="mt-3 pt-3 border-t border-gray-100">
          <AgentFlowLink onClick={onViewPipeline} />
        </div>
      )}
    </details>
  );
}
