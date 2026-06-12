"use client";
import { useEffect, useState } from "react";
import { listWikiPages, WikiPage } from "@/lib/api";

const TYPE_COLORS: Record<string, string> = {
  competitor: "bg-blue-100 text-blue-700",
  move: "bg-orange-100 text-orange-700",
  market: "bg-green-100 text-green-700",
  contradiction: "bg-red-100 text-red-700",
  battlecard: "bg-purple-100 text-purple-700",
  default: "bg-gray-100 text-gray-600",
};

export default function WikiExplorer() {
  const [pages, setPages] = useState<WikiPage[]>([]);

  useEffect(() => {
    listWikiPages().then(setPages).catch(() => {});
  }, []);

  if (pages.length === 0) return null;

  return (
    <div className="space-y-2">
      <h3 className="text-sm font-semibold text-gray-700">
        Intelligence Memory ({pages.length} pages)
      </h3>
      <div className="max-h-64 overflow-y-auto space-y-1">
        {pages.map((p) => (
          <div
            key={p.slug}
            className="flex items-center gap-2 px-3 py-1.5 rounded-lg border border-gray-100 bg-white hover:bg-gray-50 text-xs"
          >
            <span
              className={`px-1.5 py-0.5 rounded text-xs font-medium ${TYPE_COLORS[p.type] ?? TYPE_COLORS.default}`}
            >
              {p.type}
            </span>
            <span className="font-medium text-gray-800 truncate">{p.title}</span>
            <span className="ml-auto text-gray-400">
              {(p.confidence * 100).toFixed(0)}%
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}
