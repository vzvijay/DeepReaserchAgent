const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";

export interface ResearchRun {
  run_id: string;
  done: boolean;
  report_path?: string;
  groundedness?: number;
  coverage_final?: number;
  memory_leverage?: number;
}

export interface RunSummary extends ResearchRun {
  question?: string;
  memory_hits?: string[];
  wiki_writes?: { path: string; action: string }[];
  contradictions?: {
    claim_a: string;
    claim_b: string;
    cross_run: boolean;
    resolved?: boolean;
    resolution?: string | null;
    confidence?: number;
  }[];
}

export interface ReportResponse {
  run_id: string;
  markdown: string;
  what_changed_section: string | null;
}

export interface WikiPage {
  slug: string;
  title: string;
  type: string;
  competitor?: string;
  as_of_date: string;
  confidence: number;
  body: string;
  status: string;
}

export async function startResearch(
  question: string,
  toggles: Record<string, boolean>
): Promise<{ run_id: string }> {
  const res = await fetch(`${API_BASE}/api/research`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, toggles }),
  });
  return res.json();
}

export async function getResearch(runId: string): Promise<RunSummary> {
  const res = await fetch(`${API_BASE}/api/research/${runId}`);
  return res.json();
}

export async function getReport(runId: string): Promise<ReportResponse> {
  const res = await fetch(`${API_BASE}/api/research/${runId}/report`);
  if (!res.ok) throw new Error("Report not ready");
  return res.json();
}

export async function listWikiPages(): Promise<WikiPage[]> {
  const res = await fetch(`${API_BASE}/api/wiki`);
  const data = await res.json();
  return data.pages;
}

export async function getWikiPage(type: string, slug: string): Promise<WikiPage> {
  const res = await fetch(`${API_BASE}/api/wiki/${type}/${slug}`);
  if (!res.ok) throw new Error("Page not found");
  return res.json();
}

export function getExportUrl(runId: string): string {
  return `${API_BASE}/api/export/${runId}`;
}
