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

  let memoryHits = 0;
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
      case "planner.completed": {
        const subquestions = (d.subquestions as string[])?.length ?? 0;
        setNode(nodes, "planner", "done", `${subquestions} sub-questions`);
        break;
      }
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
      case "web_scout.sources_found": {
        const webSources = (d.count as number) ?? 0;
        setNode(nodes, "web_scout", "done", `${webSources} new sources`);
        break;
      }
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
