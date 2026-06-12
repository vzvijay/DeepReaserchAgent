"use client";
import { useEffect, useState } from "react";
import { getResearch, getExportUrl, ResearchRun } from "@/lib/api";

export default function ReportViewer({ runId }: { runId: string }) {
  const [run, setRun] = useState<ResearchRun | null>(null);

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
          Groundedness: {((run.groundedness ?? 0) * 100).toFixed(0)}% · Coverage:{" "}
          {((run.coverage_final ?? 0) * 100).toFixed(0)}% · Memory leverage:{" "}
          {((run.memory_leverage ?? 0) * 100).toFixed(0)}%
        </p>
        <p className="text-xs text-gray-400 italic">
          Full report saved to server. Download the bundle to read the markdown.
        </p>
      </div>
    </div>
  );
}
