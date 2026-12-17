"use client";

import Link from "next/link";
import { ArrowUpRight, BookOpen, GitFork, ListFilter, Network, Waypoints } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState } from "react";
import type { Paper, SearchRequest, SearchResult } from "../lib/api";
import { lowSimilarityBest, parseLowSimilarityThreshold } from "../lib/relevance";
import { initialGraph, useWorkspace } from "../lib/workspace";
import { PaperDrawer, PaperRow } from "./papers";
import { helpText, TermHelp } from "./term-help";
import { FilterControls, formatCount, formatLatency, QueryBox, StatePanel } from "./ui";

const examples = [
  { label: "Robotics", text: "How can robots learn without human supervision?" },
  { label: "Machine learning · Hindi", text: "कम लेबल वाले डेटा से मशीन लर्निंग मॉडल कैसे सीख सकते हैं?", lang: "hi" },
  { label: "Security", text: "Methods for detecting phishing emails and malicious links." },
  { label: "Machine learning · Hinglish", text: "Kam labelled data se machine learning model kaise train karein?" },
];
const lowSimilarityThreshold = parseLowSimilarityThreshold(process.env.NEXT_PUBLIC_LOW_SIMILARITY_THRESHOLD);

function Results({ result, input, onPaper }: { result: SearchResult; input: SearchRequest; onPaper: (paper: Paper) => void }) {
  const [visible, setVisible] = useState(10);
  const { catalog, setLandscape } = useWorkspace();
  const router = useRouter();
  const { categories, year_from, year_to } = input;
  const activeFilters = [...(categories ?? []), ...(year_from || year_to ? [`${year_from ?? "Any"}–${year_to ?? "Any"}`] : [])];
  const stats = catalog.state.status === "success" ? catalog.state.data : undefined;
  const lowBest = stats?.embedding_model === "param2-embedding"
    ? lowSimilarityBest(result.mode, result.results, lowSimilarityThreshold) : null;
  const scoreLabel = result.mode === "semantic" ? "Cosine similarity" : result.mode === "keyword" ? "BM25" : "Reciprocal rank fusion";

  return <section className="results" aria-label="Search results">
    <div className="result-head">
      <div>
        <h2>{result.result_count} {result.mode === "semantic" && input.sort === "relevance"
          ? result.result_count === 1 ? "closest available match" : "closest available matches"
          : result.result_count === 1 ? "paper returned" : "papers returned"}</h2>
        <p className="result-query" dir="auto">{input.query}</p>
        <p className="result-meta">
          <span>{scoreLabel}</span>
          <TermHelp label={scoreLabel}>
            {result.mode === "semantic" ? helpText.cosine : result.mode === "keyword" ? helpText.bm25 : helpText.hybrid}
          </TermHelp><span className="divider-dot" />
          <span className="mono">{formatLatency(result.latency_ms)}</span>
          {activeFilters.map((filter) => <span className="meta-tag" key={filter}>{filter}</span>)}
        </p>
      </div>
      {result.mode === "semantic" && result.result_count > 0 && <button className="button" onClick={() => {
        setLandscape({ input: { ...initialGraph, min_similarity: stats?.graph_min_similarity ?? initialGraph.min_similarity,
          query: input.query, categories, year_from, year_to } });
        router.push("/explore");
      }}><Network size={16} /> Explore research landscape</button>}
    </div>
    {lowBest !== null && <StatePanel title="Low semantic similarity" variant="warning">
      The strongest returned match scored {lowBest.toFixed(3)}, below the provisional warning threshold of {lowSimilarityThreshold.toFixed(3)}.
      Results come from the Computer Science index. Check their abstracts for relevance.
    </StatePanel>}
    {!result.results.length && <StatePanel title="No matching papers">Try a different query or broaden your category and year filters.</StatePanel>}
    {result.results.slice(0, visible).map((row) => <PaperRow key={row.paper.id} {...row} position={row.rank} mode={result.mode} onDetails={onPaper} />)}
    {visible < result.results.length && <div className="pagination"><button className="button" onClick={() => setVisible(visible + 10)}>Show more results</button><span>Showing {visible} of {result.result_count} returned</span></div>}
  </section>;
}

export function Discover() {
  const { catalog, draft, setDraft, search, submitted, submit } = useWorkspace();
  const [paper, setPaper] = useState<Paper | null>(null);
  const stats = catalog.state.status === "success" ? catalog.state.data : undefined;
  const busy = search.state.status === "loading";
  const initial = search.state.status === "idle";
  const semanticUnavailable = search.state.status === "error" && search.state.error.status === 503 && submitted?.mode !== "keyword";

  return (
    <div className={`discover content-width ${initial ? "discover-initial" : "discover-active"}`}>
      {initial ? <div className="discover-intro">
        <h1>Explore the unknown.</h1>
        <p>Discover scientific literature beyond keywords and language barriers.</p>
      </div> : <div className="page-heading compact-heading"><h1>Discover papers</h1></div>}
      <form onSubmit={(event) => { event.preventDefault(); submit(draft); }}>
        <QueryBox value={draft.query} onChange={(query) => setDraft({ ...draft, query })} busy={busy} compact={!initial}>
          <div className="mode-switch" role="group" aria-label="Search mode">
            <button type="button" aria-pressed={draft.mode === "semantic"} onClick={() => setDraft({ ...draft, mode: "semantic" })}><Waypoints size={15} /> Semantic</button>
            <button type="button" aria-pressed={draft.mode === "keyword"} onClick={() => setDraft({ ...draft, mode: "keyword" })}><ListFilter size={15} /> Keyword</button>
            <button type="button" aria-pressed={draft.mode === "hybrid"} onClick={() => setDraft({ ...draft, mode: "hybrid" })}><GitFork size={15} /> Hybrid</button>
          </div>
        </QueryBox>
        <div className="mode-note">{draft.mode === "semantic" ? "Find papers by meaning across languages."
          : draft.mode === "keyword" ? "Find papers using BM25 text retrieval." : "Combine semantic and keyword rankings."}
          {" "}<TermHelp label={`${draft.mode} retrieval`}>
            {draft.mode === "semantic" ? helpText.semantic : draft.mode === "keyword" ? helpText.bm25 : helpText.hybrid}
          </TermHelp>
        </div>
        <p className="corpus-scope"><BookOpen size={14} /> This index covers Computer Science papers from arXiv.</p>
        <details className="filter-section" open={initial ? undefined : true}>
          <summary>Search filters</summary>
          <FilterControls filters={draft} onChange={(filters) => setDraft({ ...draft, ...filters })}
            stats={stats} categories={stats?.categories ?? []} sort={draft.sort} onSort={(sort) => setDraft({ ...draft, sort })} />
        </details>
      </form>
      {initial && <>
        <div className="example-section">
          <h2>Try a research question</h2>
          <div className="example-grid">{examples.map((example) => (
            <button key={example.text} onClick={() => setDraft({ ...draft, query: example.text })} className="example">
              <span><span className="example-label">{example.label}</span><span className="example-query" lang={example.lang}>{example.text}</span></span>
              <ArrowUpRight size={17} aria-hidden="true" />
            </button>
          ))}</div>
        </div>
        {stats && <div className="corpus-line"><BookOpen size={16} /><span><strong>{formatCount(stats.indexed_papers)}</strong> indexed arXiv papers</span><span className="divider-dot" />
          <span>{stats.categories.length} CS categories</span>{stats.year_from && stats.year_to &&
          <><span className="divider-dot" /><span>{stats.year_from}–{stats.year_to}</span></>}</div>}
        {catalog.state.status === "error" && <Link className="text-button" href="/library">Open Library <GitFork size={15} /></Link>}
      </>}
      {busy && <StatePanel title="Searching the corpus" variant="loading">Waiting for {submitted?.mode} retrieval.</StatePanel>}
      {search.state.status === "error" && <StatePanel title={semanticUnavailable ? "Live semantic search is temporarily unavailable" : "Search could not finish"}
        variant="error" action={<div className="inline-actions">
          {semanticUnavailable && submitted && <button type="button" className="button primary" onClick={() => submit({ ...submitted, mode: "keyword" })}>Search with keywords</button>}
          {submitted && <button type="button" className="button" onClick={() => submit(submitted)}>Retry</button>}
        </div>}>
        {semanticUnavailable ? <>Keyword search and <Link href="/library">Library</Link> are available.</> : search.state.error.message}
      </StatePanel>}
      {search.state.status === "success" && submitted && <Results key={JSON.stringify(submitted)} result={search.state.data} input={submitted} onPaper={setPaper} />}
      {paper && <PaperDrawer paper={paper} onPaper={setPaper} onClose={() => setPaper(null)} />}
    </div>
  );
}
