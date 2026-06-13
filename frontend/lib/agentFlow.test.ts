import { describe, expect, it } from "vitest";
import { deriveAgentFlowState } from "./agentFlow";
import { AgentEvent } from "./sse";

describe("deriveAgentFlowState", () => {
  it("returns all pending when no events and idle", () => {
    const nodes = deriveAgentFlowState([], "idle");
    expect(nodes.find((n) => n.id === "planner")?.status).toBe("pending");
  });

  it("marks planner done after planner.completed", () => {
    const events: AgentEvent[] = [
      {
        event: "planner.completed",
        data: { subquestions: ["a", "b", "c"] },
      },
    ];
    const nodes = deriveAgentFlowState(events, "running");
    const planner = nodes.find((n) => n.id === "planner");
    expect(planner?.status).toBe("done");
    expect(planner?.detail).toBe("3 sub-questions");
    expect(nodes.find((n) => n.id === "retriever")?.status).toBe("active");
  });

  it("marks web_scout skipped when web_scout.skipped", () => {
    const events: AgentEvent[] = [
      { event: "planner.completed", data: { subquestions: [] } },
      { event: "web_scout.skipped", data: {} },
      { event: "retriever.memory_hits", data: { count: 0, slugs: [] } },
    ];
    const nodes = deriveAgentFlowState(events, "running");
    expect(nodes.find((n) => n.id === "web_scout")?.status).toBe("skipped");
    expect(nodes.find((n) => n.id === "web_scout")?.detail).toBe("Disabled");
  });

  it("marks full pipeline done after report.completed", () => {
    const events: AgentEvent[] = [
      { event: "planner.completed", data: { subquestions: ["q"] } },
      { event: "retriever.memory_hits", data: { count: 2, slugs: ["a", "b"] } },
      { event: "web_scout.sources_found", data: { count: 5 } },
      { event: "verifier.scored", data: { source_id: "src_1", trust: 0.8 } },
      { event: "wiki.page_written", data: { path: "move/x", action: "create" } },
      { event: "analysis.completed", data: { confidence: 0.9 } },
      {
        event: "report.completed",
        data: { groundedness: 0.31, coverage: 1.0, memory_leverage: 0.5 },
      },
    ];
    const nodes = deriveAgentFlowState(events, "complete");
    expect(nodes.every((n) => n.status === "done" || n.id === "query")).toBe(
      true
    );
    expect(nodes.find((n) => n.id === "retriever")?.detail).toBe(
      "2 memory pages reused"
    );
    expect(nodes.find((n) => n.id === "report_builder")?.detail).toContain(
      "31%"
    );
  });

  it("marks error state on run.error", () => {
    const events: AgentEvent[] = [
      { event: "planner.completed", data: { subquestions: [] } },
      { event: "run.error", data: { message: "LLM timeout" } },
    ];
    const nodes = deriveAgentFlowState(events, "error");
    const errored = nodes.filter((n) => n.status === "error");
    expect(errored.length).toBeGreaterThan(0);
  });
});
