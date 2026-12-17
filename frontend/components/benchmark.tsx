"use client";

import Link from "next/link";
import { ArrowUpRight, Braces, Layers3 } from "lucide-react";
import { useState } from "react";
import { api, type Comparison, type Paper, type SearchResult } from "../lib/api";
import { useRequest } from "../lib/use-request";
import { PaperDrawer } from "./papers";
import { formatLatency, QueryBox, StatePanel } from "./ui";

function BenchmarkColumn({ mode, result, overlap, onPaper }: {
  mode: "semantic" | "keyword"; result?: SearchResult; overlap: Set<number>; onPaper: (paper: Paper) => void;
}) {
  const semantic = mode === "semantic";
  const Icon = semantic ? Layers3 : Braces;

  return <section className="benchmark-column" aria-label={semantic ? "Semantic ranking" : "Keyword ranking"}>
    <div className="benchmark-head">
      <Icon size={18} />
      <div><h2>{semantic ? "BharatGen semantic" : "BM25 keyword"}</h2>
        <p>{semantic ? "Contextual similarity between embeddings" : "Term matching across titles and abstracts"}</p></div>
      {result && <span className="mono benchmark-time">{formatLatency(result.latency_ms)}</span>}
    </div>
    {result && (result.results.length ? <ol className="comparison-list">
      {result.results.map((row) => <li key={row.paper.id} className={overlap.has(row.paper.id) ? "overlap" : undefined}>
        <span className="mono comparison-rank">{String(row.rank).padStart(2, "0")}</span>
        <div><div className="paper-eyebrow">{row.paper.primary_category}</div>
          <button className="title-button" onClick={() => onPaper(row.paper)}>{row.paper.title}</button>
          <div className="comparison-meta">{overlap.has(row.paper.id) && <span>In both lists</span>}<a href={row.paper.original_url} target="_blank" rel="noreferrer">Original <ArrowUpRight size={12} /></a></div>
        </div>
        <span className="comparison-score mono" title={semantic ? "Cosine similarity" : "BM25 score"}>{row.score.toFixed(3)}</span>
      </li>)}
    </ol> : <StatePanel title="No matching papers" />)}
  </section>;
}

export function Benchmark() {
  const [query, setQuery] = useState("");
  const [submitted, setSubmitted] = useState("");
  const [paper, setPaper] = useState<Paper | null>(null);
  const compare = useRequest<Comparison>();
  const result = compare.state.status === "success" ? compare.state.data : undefined;
  const keywordIds = new Set(result?.keyword.results.map((row) => row.paper.id));
  const overlap = new Set(result?.semantic.results.map((row) => row.paper.id).filter((id) => keywordIds.has(id)));

  function submit(value: string) {
    if (!value.trim()) return;
    setSubmitted(value);
    void compare.run(value, (signal) => api.compare({ query: value, sort: "relevance", top_k: 8 }, signal));
  }

  return (
    <div className="content-width route-content">
      <header className="page-heading"><h1>Benchmark</h1><p>Compare semantic and keyword rankings for the same research query.</p></header>
      <form onSubmit={(event) => { event.preventDefault(); submit(query); }}>
        <QueryBox value={query} onChange={setQuery} busy={compare.state.status === "loading"} button="Compare retrieval" compact />
      </form>
      <p className="mode-note">Cosine similarity and BM25 use separate score scales. Timings are measured by the backend.</p>
      {compare.state.status === "loading" && <StatePanel title="Comparing rankings" variant="loading" />}
      {compare.state.status === "error" && <StatePanel title={compare.state.error.status === 503 ? "Live comparison is temporarily unavailable" : "Comparison failed"}
        variant="error" action={<div className="inline-actions"><button className="button" onClick={() => submit(submitted)}>Retry</button><Link href="/" className="button">Open Discover</Link></div>}>
        {compare.state.error.status === 503 ? "Run a standalone keyword search in Discover." : compare.state.error.message}
      </StatePanel>}
      {result && <div className="list-heading"><h2>Rankings</h2><span dir="auto">{submitted}</span></div>}
      <div className="benchmark-grid">
        <BenchmarkColumn mode="semantic" result={result?.semantic} overlap={overlap} onPaper={setPaper} />
        <BenchmarkColumn mode="keyword" result={result?.keyword} overlap={overlap} onPaper={setPaper} />
      </div>
      {paper && <PaperDrawer paper={paper} onPaper={setPaper} onClose={() => setPaper(null)} />}
    </div>
  );
}
