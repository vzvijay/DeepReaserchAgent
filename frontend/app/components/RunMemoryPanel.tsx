"use client";
import { useState } from "react";
import WikiPageDetail from "./WikiPageDetail";

interface Props {
  memoryHits: string[];
  wikiWrites: { path: string; action: string }[];
}

function parsePath(path: string): { type: string; slug: string } | null {
  const parts = path.split("/");
  if (parts.length !== 2) return null;
  return { type: parts[0], slug: parts[1] };
}

function slugToType(slug: string): string {
  if (slug.includes("market")) return "market";
  if (slug.includes("profile")) return "competitor";
  return "move";
}

export default function RunMemoryPanel({ memoryHits, wikiWrites }: Props) {
  const [selected, setSelected] = useState<{ type: string; slug: string } | null>(
    null
  );

  if (memoryHits.length === 0 && wikiWrites.length === 0) {
    return (
      <section className="p-4 rounded-xl border border-gray-200 bg-white">
        <h3 className="text-base font-semibold text-gray-900">What We Remembered</h3>
        <p className="text-sm text-gray-500 mt-2">
          No prior memory reused and no wiki pages written this run.
        </p>
      </section>
    );
  }

  return (
    <section className="space-y-3 p-4 rounded-xl border border-gray-200 bg-white">
      <h3 className="text-base font-semibold text-gray-900">What We Remembered</h3>

      {memoryHits.length > 0 && (
        <div>
          <p className="text-xs font-medium text-gray-500 mb-1">
            Reused from prior runs ({memoryHits.length})
          </p>
          <ul className="space-y-1">
            {memoryHits.map((slug) => (
              <li key={slug}>
                <button
                  type="button"
                  className="text-sm text-indigo-600 hover:underline text-left"
                  onClick={() =>
                    setSelected({ type: slugToType(slug), slug })
                  }
                >
                  {slug}
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}

      {wikiWrites.length > 0 && (
        <div>
          <p className="text-xs font-medium text-gray-500 mb-1">
            Wiki updated this run ({wikiWrites.length})
          </p>
          <ul className="space-y-1">
            {wikiWrites.map((w, i) => {
              const parsed = parsePath(w.path);
              return (
                <li key={i} className="text-sm flex gap-2 items-baseline">
                  <span className="text-gray-400 capitalize shrink-0">
                    {w.action}
                  </span>
                  {parsed ? (
                    <button
                      type="button"
                      className="text-indigo-600 hover:underline text-left"
                      onClick={() => setSelected(parsed)}
                    >
                      {w.path}
                    </button>
                  ) : (
                    <span>{w.path}</span>
                  )}
                </li>
              );
            })}
          </ul>
        </div>
      )}

      {selected && (
        <WikiPageDetail
          type={selected.type}
          slug={selected.slug}
          onClose={() => setSelected(null)}
        />
      )}
    </section>
  );
}
