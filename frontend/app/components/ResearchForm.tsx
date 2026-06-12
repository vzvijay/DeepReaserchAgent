"use client";
import { useState } from "react";
import { startResearch } from "@/lib/api";

const HERO_PRESET =
  "Give me an updated competitive landscape of the AI coding-tools market and flag anything that changed for our tracked competitors (Cursor, GitHub Copilot, Windsurf, Replit).";

interface Props {
  onRunStart: (runId: string) => void;
}

export default function ResearchForm({ onRunStart }: Props) {
  const [question, setQuestion] = useState("");
  const [toggles, setToggles] = useState({
    memory: true,
    curated: true,
    web: true,
  });
  const [loading, setLoading] = useState(false);

  const toggle = (key: keyof typeof toggles) =>
    setToggles((t) => ({ ...t, [key]: !t[key] }));

  const submit = async (q: string) => {
    setLoading(true);
    const { run_id } = await startResearch(q, toggles);
    setLoading(false);
    onRunStart(run_id);
  };

  return (
    <div className="space-y-4 p-6 bg-white rounded-xl border border-gray-200 shadow-sm">
      <h2 className="text-lg font-semibold text-gray-900">
        Multi-Agent Deep Researcher
      </h2>
      <p className="text-sm text-gray-500">
        Competitive & Market Intelligence — Memory compounds with every run.
      </p>

      <button
        onClick={() => submit(HERO_PRESET)}
        className="w-full text-left px-4 py-3 rounded-lg bg-indigo-50 border border-indigo-200 text-sm text-indigo-800 hover:bg-indigo-100 transition"
        disabled={loading}
      >
        <span className="font-medium">Hero preset:</span>{" "}
        <span className="truncate">{HERO_PRESET.slice(0, 80)}…</span>
      </button>

      <textarea
        className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-400 resize-none"
        rows={3}
        placeholder="Or ask your own CI question…"
        value={question}
        onChange={(e) => setQuestion(e.target.value)}
      />

      <div className="flex gap-4 text-sm text-gray-600">
        {(["memory", "curated", "web"] as const).map((key) => (
          <label key={key} className="flex items-center gap-1.5 cursor-pointer">
            <input
              type="checkbox"
              checked={toggles[key]}
              onChange={() => toggle(key)}
              className="rounded"
            />
            {key === "memory"
              ? "Intelligence Memory"
              : key === "curated"
                ? "Curated corpus"
                : "Tavily web"}
          </label>
        ))}
      </div>

      <button
        onClick={() => submit(question || HERO_PRESET)}
        disabled={loading}
        className="w-full bg-indigo-600 text-white rounded-lg px-4 py-2.5 text-sm font-medium hover:bg-indigo-700 disabled:opacity-50 transition"
      >
        {loading ? "Starting research…" : "Start Deep Research"}
      </button>
    </div>
  );
}
