"use client";
import { useCallback, useEffect, useState } from "react";
import ResearchForm from "./components/ResearchForm";
import AgentTimeline from "./components/AgentTimeline";
import MetricsBar from "./components/MetricsBar";
import ReportMarkdown from "./components/ReportMarkdown";
import RunMemoryPanel from "./components/RunMemoryPanel";
import WhatChangedPanel from "./components/WhatChangedPanel";
import WikiExplorer from "./components/WikiExplorer";
import RunProgressPanel from "./components/RunProgressPanel";
import AgentFlowModal from "./components/AgentFlowModal";
import { useSSE } from "@/lib/sse";
import {
  aggregateFromEvents,
  latestPhase,
  RunStatus,
} from "@/lib/runState";

export default function Home() {
  const [runId, setRunId] = useState<string | null>(null);
  const [runStatus, setRunStatus] = useState<RunStatus>("idle");
  const [lastQuestion, setLastQuestion] = useState("");
  const [flowModalOpen, setFlowModalOpen] = useState(false);
  const [whatChangedSection, setWhatChangedSection] = useState<string | null>(
    null
  );
  const [refreshWiki, setRefreshWiki] = useState(0);
  const { events, done } = useSSE(runId);

  const reportEvent = events.find((e) => e.event === "report.completed");
  const errorEvent = events.find((e) => e.event === "run.error");

  useEffect(() => {
    if (!runId || !done) return;
    if (errorEvent) {
      setRunStatus("error");
      return;
    }
    if (reportEvent) {
      setRunStatus("complete");
      setRefreshWiki((k) => k + 1);
    } else {
      setRunStatus("error");
    }
  }, [runId, done, reportEvent, errorEvent]);

  const handleRunStart = useCallback((id: string, question: string) => {
    setRunId(id);
    setLastQuestion(question);
    setRunStatus("running");
    setWhatChangedSection(null);
  }, []);

  const openFlowModal = useCallback(() => setFlowModalOpen(true), []);

  const formDisabled = runStatus === "running" || runStatus === "starting";
  const runComplete = runStatus === "complete" && !!reportEvent;

  const { memoryHits, wikiWrites, contradictions } = aggregateFromEvents(events);

  const metrics = reportEvent
    ? {
        groundedness: (reportEvent.data.groundedness as number) ?? 0,
        coverage: (reportEvent.data.coverage as number) ?? 0,
        memoryLeverage: (reportEvent.data.memory_leverage as number) ?? 0,
      }
    : null;

  const hasSources =
    events.some((e) => e.event === "web_scout.sources_found") ||
    events.some((e) => e.event === "verifier.scored") ||
    memoryHits.length > 0;

  return (
    <main className="min-h-screen bg-gray-50">
      <div className="max-w-5xl mx-auto px-4 py-10 grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-6">
          <ResearchForm onRunStart={handleRunStart} disabled={formDisabled} />

          {runStatus === "running" && (
            <RunProgressPanel
              phase={latestPhase(events)}
              onViewPipeline={openFlowModal}
            />
          )}

          {runStatus === "error" && (
            <div className="p-4 rounded-xl border border-red-200 bg-red-50 text-sm text-red-800">
              {errorEvent
                ? String(errorEvent.data.message ?? "Research failed")
                : "Run ended without a report. Check backend logs."}
            </div>
          )}

          {runId && runComplete && (
            <>
              <ReportMarkdown
                runId={runId}
                ready={runComplete}
                onWhatChangedSection={setWhatChangedSection}
              />
              <RunMemoryPanel
                memoryHits={memoryHits}
                wikiWrites={wikiWrites}
              />
              <WhatChangedPanel
                contradictions={contradictions}
                reportSection={whatChangedSection}
              />
            </>
          )}

          {runId && events.length > 0 && (
            <div className="p-5 rounded-xl border border-gray-200 bg-white">
              <AgentTimeline
                events={events}
                onViewPipeline={openFlowModal}
              />
            </div>
          )}
        </div>

        <div className="space-y-6">
          {metrics && runComplete && (
            <MetricsBar
              groundedness={metrics.groundedness}
              coverage={metrics.coverage}
              memoryLeverage={metrics.memoryLeverage}
              hasSources={hasSources}
            />
          )}
          <div className="p-4 rounded-xl border border-gray-200 bg-white">
            <WikiExplorer
              refreshKey={refreshWiki}
              showPipelineLink={!!runId}
              onViewPipeline={openFlowModal}
            />
          </div>
        </div>
      </div>

      <AgentFlowModal
        open={flowModalOpen}
        onClose={() => setFlowModalOpen(false)}
        events={events}
        runStatus={runStatus}
        question={lastQuestion}
      />
    </main>
  );
}
