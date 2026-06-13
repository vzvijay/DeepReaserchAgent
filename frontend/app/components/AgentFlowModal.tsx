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
