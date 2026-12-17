"use client";

import { Info } from "lucide-react";
import { useId, useState, type ReactNode } from "react";

export const helpText = {
  semantic: "Compares the meaning of your query with paper titles and abstracts, even when they use different words.",
  bm25: "Ranks papers using shared words. Title matches count more, and common words contribute less.",
  hybrid: "Combines the positions of papers in the semantic and BM25 lists using reciprocal rank fusion.",
  cosine: "Compares the direction of two text embeddings on a scale from −1 to 1. Higher means more similar. This score measures similarity only.",
  communities: "The graph groups papers with related links. Representative terms come from the group's titles and abstracts.",
  edges: "Edges encode similarity between paper embeddings. A citation is a reference from one paper to another.",
};

export function TermHelp({ label, children }: { label: string; children: ReactNode }) {
  const id = useId();
  const [pinned, setPinned] = useState(false);
  return (
    <span className="term-help" onBlur={() => setPinned(false)}>
      <button type="button" aria-label={`About ${label}`} aria-describedby={id}
        aria-expanded={pinned} onClick={() => setPinned(!pinned)}
        onKeyDown={(event) => { if (event.key === "Escape") { setPinned(false); event.currentTarget.blur(); } }}>
        <Info size={13} />
      </button>
      <span id={id} role="tooltip" className={`term-tooltip ${pinned ? "pinned" : ""}`}>{children}</span>
    </span>
  );
}
