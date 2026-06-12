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
  const metrics = reportEvent
    ? {
        groundedness: (reportEvent.data.groundedness as number) ?? 0,
        coverage: (reportEvent.data.coverage as number) ?? 0,
        memoryLeverage: (reportEvent.data.memory_leverage as number) ?? 0,
      }
    : null;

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
                  <p className="text-sm text-red-500 mt-2">
                    Run ended without a report. Check backend logs.
                  </p>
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
