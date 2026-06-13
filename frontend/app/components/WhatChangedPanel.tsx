"use client";

interface Contradiction {
  claim_a: string;
  claim_b: string;
  cross_run: boolean;
  resolution?: string | null;
  confidence?: number;
}

export default function WhatChangedPanel({
  contradictions,
  reportSection,
}: {
  contradictions: Contradiction[];
  reportSection?: string | null;
}) {
  return (
    <section className="space-y-3 p-4 rounded-xl border border-gray-200 bg-white">
      <h3 className="text-base font-semibold text-gray-900">What Changed</h3>

      {contradictions.length === 0 ? (
        <p className="text-sm text-gray-500">
          No contradictions detected vs prior intelligence memory.
        </p>
      ) : (
        <ul className="space-y-3">
          {contradictions.map((c, i) => (
            <li
              key={i}
              className="p-3 rounded-lg bg-orange-50 border border-orange-200 text-sm"
            >
              {c.cross_run && (
                <span className="text-xs font-semibold text-orange-700 uppercase tracking-wide">
                  Cross-run
                </span>
              )}
              <p className="text-gray-800 mt-1">
                <span className="font-medium">{c.claim_a}</span>
                {" vs "}
                <span className="font-medium">{c.claim_b}</span>
              </p>
              {c.resolution && (
                <p className="text-gray-600 mt-2">
                  Resolved: {c.resolution}
                  {c.confidence != null &&
                    ` (${(c.confidence * 100).toFixed(0)}% confidence)`}
                </p>
              )}
            </li>
          ))}
        </ul>
      )}

      {reportSection && (
        <details className="text-sm text-gray-600">
          <summary className="cursor-pointer text-indigo-600 font-medium">
            From report: What Changed Since Last Run
          </summary>
          <pre className="mt-2 whitespace-pre-wrap text-gray-700 bg-gray-50 p-3 rounded-lg">
            {reportSection}
          </pre>
        </details>
      )}
    </section>
  );
}
