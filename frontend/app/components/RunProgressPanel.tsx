"use client";
import AgentFlowLink from "./AgentFlowLink";

export default function RunProgressPanel({
  phase,
  onViewPipeline,
}: {
  phase: string;
  onViewPipeline?: () => void;
}) {
  return (
    <div className="p-5 rounded-xl border border-indigo-200 bg-indigo-50 flex items-center gap-4">
      <div
        className="h-8 w-8 rounded-full border-2 border-indigo-600 border-t-transparent animate-spin shrink-0"
        aria-hidden
      />
      <div className="flex-1">
        <p className="text-sm font-semibold text-indigo-900">Research in progress</p>
        <p className="text-xs text-indigo-700">{phase}</p>
        <p className="text-xs text-indigo-500 mt-1">
          Please wait — do not start another run.
        </p>
        {onViewPipeline && (
          <div className="mt-2">
            <AgentFlowLink onClick={onViewPipeline} className="text-indigo-700" />
          </div>
        )}
      </div>
    </div>
  );
}
