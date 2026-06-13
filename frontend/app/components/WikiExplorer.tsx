"use client";
import { useCallback, useEffect, useState } from "react";
import { listWikiPages, WikiPage } from "@/lib/api";
import AgentFlowLink from "./AgentFlowLink";

const TYPE_COLORS: Record<string, string> = {
  competitor: "bg-blue-100 text-blue-700",
  move: "bg-orange-100 text-orange-700",
  market: "bg-green-100 text-green-700",
  contradiction: "bg-red-100 text-red-700",
  battlecard: "bg-purple-100 text-purple-700",
  default: "bg-gray-100 text-gray-600",
};

export default function WikiExplorer({
  refreshKey = 0,
  onViewPipeline,
  showPipelineLink = false,
}: {
  refreshKey?: number;
  onViewPipeline?: () => void;
  showPipelineLink?: boolean;
}) {
  const [pages, setPages] = useState<WikiPage[]>([]);

  const load = useCallback(() => {
    listWikiPages().then(setPages).catch(() => setPages([]));
  }, []);

  useEffect(() => {
    load();
  }, [load, refreshKey]);

  if (pages.length === 0) {
    if (!showPipelineLink || !onViewPipeline) return null;
    return (
      <AgentFlowLink onClick={onViewPipeline} />
    );
  }

  return (
    <>
    <details className="group">
      <summary className="text-sm font-semibold text-gray-700 cursor-pointer list-none flex items-center gap-2">
        <span className="group-open:rotate-90 transition-transform">▸</span>
        All Intelligence Memory ({pages.length} pages)
      </summary>
      <div className="max-h-64 overflow-y-auto space-y-1 mt-2">
        {pages.map((p) => (
          <div
            key={`${p.type}-${p.slug}`}
            className="flex items-center gap-2 px-3 py-1.5 rounded-lg border border-gray-100 bg-white hover:bg-gray-50 text-xs"
          >
            <span
              className={`px-1.5 py-0.5 rounded text-xs font-medium shrink-0 ${TYPE_COLORS[p.type] ?? TYPE_COLORS.default}`}
            >
              {p.type}
            </span>
            <span className="font-medium text-gray-800 truncate">{p.title}</span>
            <span className="ml-auto text-gray-400 shrink-0">
              {(p.confidence * 100).toFixed(0)}% conf.
            </span>
          </div>
        ))}
      </div>
    </details>
    {showPipelineLink && onViewPipeline && (
      <div className="mt-3 pt-3 border-t border-gray-100">
        <AgentFlowLink onClick={onViewPipeline} />
      </div>
    )}
  </>
  );
}
