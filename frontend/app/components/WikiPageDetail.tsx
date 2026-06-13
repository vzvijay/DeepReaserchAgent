"use client";
import { useEffect, useState } from "react";
import { getWikiPage, WikiPage } from "@/lib/api";

export default function WikiPageDetail({
  type,
  slug,
  onClose,
}: {
  type: string;
  slug: string;
  onClose: () => void;
}) {
  const [page, setPage] = useState<WikiPage | null>(null);

  useEffect(() => {
    getWikiPage(type, slug).then(setPage).catch(() => setPage(null));
  }, [type, slug]);

  return (
    <div
      className="fixed inset-0 bg-black/30 flex items-center justify-center z-50 p-4"
      onClick={onClose}
      role="dialog"
      aria-modal
    >
      <div
        className="bg-white rounded-xl max-w-lg w-full max-h-[80vh] overflow-y-auto p-5 shadow-lg"
        onClick={(e) => e.stopPropagation()}
      >
        {page ? (
          <>
            <h4 className="font-semibold text-gray-900">{page.title}</h4>
            <p className="text-xs text-gray-500 mb-3">
              {page.type} · {(page.confidence * 100).toFixed(0)}% confidence
            </p>
            <pre className="text-sm whitespace-pre-wrap text-gray-700 font-sans">
              {page.body}
            </pre>
          </>
        ) : (
          <p className="text-sm text-gray-500">Loading…</p>
        )}
        <button
          type="button"
          onClick={onClose}
          className="mt-4 text-sm text-indigo-600 hover:underline"
        >
          Close
        </button>
      </div>
    </div>
  );
}
