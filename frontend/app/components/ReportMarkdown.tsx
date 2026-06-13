"use client";
import { useEffect, useState } from "react";
import ReactMarkdown from "react-markdown";
import { getExportUrl, getReport } from "@/lib/api";

interface Props {
  runId: string;
  ready: boolean;
  onWhatChangedSection?: (section: string | null) => void;
}

export default function ReportMarkdown({
  runId,
  ready,
  onWhatChangedSection,
}: Props) {
  const [markdown, setMarkdown] = useState<string | null>(null);

  useEffect(() => {
    if (!ready) return;
    getReport(runId)
      .then((r) => {
        setMarkdown(r.markdown);
        onWhatChangedSection?.(r.what_changed_section);
      })
      .catch(() => {
        setMarkdown(null);
        onWhatChangedSection?.(null);
      });
  }, [runId, ready, onWhatChangedSection]);

  if (!ready || !markdown) return null;

  return (
    <section className="space-y-3">
      <div className="flex items-center justify-between">
        <h3 className="text-base font-semibold text-gray-900">What We Learned</h3>
        <a
          href={getExportUrl(runId)}
          className="text-xs text-indigo-600 hover:underline"
        >
          Download bundle
        </a>
      </div>
      <article className="prose prose-sm max-w-none p-5 rounded-xl border border-gray-200 bg-white max-h-[32rem] overflow-y-auto text-gray-800 [&_h1]:text-xl [&_h2]:text-lg [&_h3]:text-base">
        <ReactMarkdown>{markdown}</ReactMarkdown>
      </article>
    </section>
  );
}
