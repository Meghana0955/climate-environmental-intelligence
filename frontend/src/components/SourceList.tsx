import type { Source } from "@/lib/types";

/** Passages an answer was built from, with how closely each matched the question. */
export function SourceList({ sources }: { sources: Source[] }) {
  if (sources.length === 0) return null;
  return (
    <details className="mt-4 border-t border-line pt-3 text-sm">
      <summary className="cursor-pointer select-none font-medium text-primary">
        Sources <span className="num text-muted">({sources.length})</span>
      </summary>
      <ol className="mt-3 flex flex-col gap-4">
        {sources.map((s, i) => (
          <li key={`${s.source}-${i}`} className="border-l-2 border-line pl-4">
            <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
              <span className="font-medium">{s.title}</span>
              <span className="num text-muted" title="Cosine similarity between your question and this passage">
                {Math.round(s.similarity_score * 100)}% match
              </span>
            </div>
            <p className="text-muted">{s.category} · {s.source}</p>
            <p className="mt-1.5 text-muted">“{s.snippet.replace(/[#*_`>]+/g, "").replace(/\s+/g, " ").trim()}…”</p>
          </li>
        ))}
      </ol>
    </details>
  );
}
