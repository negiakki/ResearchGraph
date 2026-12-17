"use client";

import dynamic from "next/dynamic";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { ArrowLeft, ArrowRight, List, Network, SlidersHorizontal } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { api, type Graph, type GraphOptions, type Paper } from "../lib/api";
import { communityColor, landscapePresentation } from "../lib/graph";
import { useRequest } from "../lib/use-request";
import { initialGraph, useWorkspace } from "../lib/workspace";
import { PaperDetails } from "./papers";
import { helpText, TermHelp } from "./term-help";
import { formatCount, StatePanel } from "./ui";

const GraphCanvas = dynamic(() => import("./graph-canvas"), { ssr: false, loading: () => <StatePanel title="Loading graph canvas" variant="loading" /> });

function GraphWorkspace({ paperId, minSimilarity }: { paperId?: number; minSimilarity: number }) {
  const { landscape, setLandscape } = useWorkspace();
  const graphRequest = useRequest<Graph>();
  const { run } = graphRequest;
  const [query, setQuery] = useState(landscape?.input.query ?? "");
  const [options, setOptions] = useState<GraphOptions>(() => {
    const defaults = { ...initialGraph, min_similarity: minSimilarity };
    return paperId ? defaults : (landscape?.input ?? defaults);
  });
  const [appliedQuery, setAppliedQuery] = useState(landscape?.input.query ?? "");
  const [loadedKey, setLoadedKey] = useState(!paperId && landscape?.graph ? JSON.stringify(landscape.input) : "");
  const initial = useRef({ landscape, options });
  const [coloring, setColoring] = useState<"community" | "category">("community");
  const [labels, setLabels] = useState(false);
  const [selected, setSelected] = useState<Paper | null>(null);
  const [focus, setFocus] = useState<string>();
  const [tab, setTab] = useState<"communities" | "papers" | "details">(paperId ? "details" : "communities");
  const requestKey = JSON.stringify(paperId ? [paperId, options] : { ...options, query });
  const fetchGraph = useCallback((key: string, fetch: (signal: AbortSignal) => Promise<Graph>) => {
    void run(key, async (signal) => {
      const graph = await fetch(signal);
      if (!signal.aborted) setLoadedKey(key);
      return graph;
    });
  }, [run]);

  function load() {
    if ((!paperId && !query.trim()) || (graph && loadedKey === requestKey)) return;
    setSelected(null);
    setFocus(undefined);
    setAppliedQuery(query);
    const input = { ...options, query };
    if (paperId) fetchGraph(requestKey, (signal) => api.neighbourhood(paperId, options, signal));
    else fetchGraph(requestKey, async (signal) => {
      const result = await api.landscape(input, signal);
      if (!signal.aborted) setLandscape({ input, graph: result });
      return result;
    });
  }

  useEffect(() => {
    if (paperId) {
      const options = initial.current.options;
      fetchGraph(JSON.stringify([paperId, options]), (signal) => api.neighbourhood(paperId, options, signal));
    } else {
      const prior = initial.current.landscape;
      if (!prior || prior.graph) return;
      fetchGraph(JSON.stringify(prior.input), async (signal) => {
        const graph = await api.landscape(prior.input, signal);
        if (!signal.aborted) setLandscape({ input: prior.input, graph });
        return graph;
      });
    }
  }, [paperId, fetchGraph, setLandscape]);

  const graph = graphRequest.state.status === "success" ? graphRequest.state.data
    : graphRequest.state.status === "idle" && !paperId ? landscape?.graph : undefined;
  const centered = graph?.elements.nodes.find(({ data }) => data.id === graph.center_id)?.data.paper;
  const paper = selected ?? (focus ? undefined : centered);
  const loading = graphRequest.state.status === "loading" || (Boolean(paperId) && graphRequest.state.status === "idle");

  function selectPaper(value: Paper) {
    setSelected(value);
    setFocus(undefined);
    setTab("details");
  }

  const labelId = paper?.id !== undefined ? String(paper.id) : undefined;
  const topId = graph ? landscapePresentation(graph).topId : undefined;
  return (
    <div className="explore-page">
      <div className="explore-heading">
        <div className="page-heading">
          <div className="micro">{paperId ? "PAPER NEIGHBOURHOOD" : "SEARCH LANDSCAPE"}</div>
          <h1>{paperId ? "Paper neighbourhood" : "Research landscape"}</h1>
          <p dir="auto">{paperId ? centered?.title ?? "Explore papers connected by semantic similarity." : appliedQuery || "Map the semantic relationships within a research topic."}</p>
        </div>
        {paperId ? <Link href={landscape ? "/explore" : "/library"} className="button"><ArrowLeft size={15} /> {landscape ? "Back to landscape" : "Back to Library"}</Link>
          : <Link href="/" className="button"><ArrowLeft size={15} /> Back to Discover</Link>}
      </div>
      <form className="graph-options" onSubmit={(event) => { event.preventDefault(); load(); }}>
        {!paperId && <label className="landscape-input"><span>Research topic</span>
          <input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Describe a topic…" maxLength={512} dir="auto" />
        </label>}
        <label><span>Nodes</span><select value={options.node_count} onChange={(event) => setOptions({ ...options, node_count: Number(event.target.value) })}>
          {[8, 12, 16, 24, 32, 40].map((count) => <option key={count}>{count}</option>)}
        </select></label>
        <label><span>Min. similarity</span><input aria-label="Minimum similarity" type="number" min="0" max="1" step="0.01"
          value={options.min_similarity} onChange={(event) => setOptions({ ...options, min_similarity: Number(event.target.value) })} /></label>
        <label><span>Color by</span><select value={coloring} onChange={(event) => setColoring(event.target.value === "category" ? "category" : "community")}>
          <option value="community">Community</option><option value="category">Category</option>
        </select></label>
        <label className="label-toggle"><input type="checkbox" checked={labels} onChange={(event) => setLabels(event.target.checked)} /> Node labels</label>
        <button className="button primary" disabled={loading || (Boolean(graph) && loadedKey === requestKey) || (!paperId && !query.trim())} type="submit"><SlidersHorizontal size={15} /> Apply</button>
      </form>
      <div className="graph-workspace">
        <section className="graph-stage" aria-label="Research graph">
          {loading && <StatePanel title="Building the research graph" variant="loading">Calculating the semantic relationships between papers.</StatePanel>}
          {graphRequest.state.status === "error" && <StatePanel title="Graph unavailable" variant="error" action={<button className="button" onClick={load}>Retry</button>}>
            {graphRequest.state.error.status === 503 && !paperId ? <>Try <Link href="/library">Library</Link> to open a paper neighbourhood using the retained index.</> : graphRequest.state.error.message}
          </StatePanel>}
          {!graph && !loading && graphRequest.state.status !== "error" && <div className="graph-empty">
            <Network size={34} />
            <h2>Start with a research topic</h2>
            <p>Enter a topic here or open a landscape from Discover.</p>
            <Link href="/" className="button">Open Discover <ArrowRight size={15} /></Link>
          </div>}
          {graph && <>
            <div className="graph-strip">
              <span><Network size={16} /> Semantic network</span>
              <span className="graph-counts mono">{formatCount(graph.elements.nodes.length)} nodes · {formatCount(graph.elements.edges.length)} edges · {formatCount(graph.communities.length)} communities</span>
            </div>
            {graph.elements.nodes.length > 0 ? <GraphCanvas graph={graph} selected={labelId} community={focus}
              coloring={coloring} labels={labels} onSelect={(id) => {
                const node = graph.elements.nodes.find(({ data }) => data.id === id);
                if (node) selectPaper(node.data.paper);
              }} /> : <StatePanel title="No papers in this graph">Try a broader topic or fewer filters in Discover.</StatePanel>}
            <div className="graph-legend">
              <span><i /> {paperId ? "Papers" : "Papers sized by query similarity"}</span>
              <span><i className="graph-legend-ring" /> {paperId ? "Centre paper" : "Top match"}</span>
              <span><b /> Semantic similarity only <TermHelp label="semantic edges">{helpText.edges}</TermHelp></span>
              {focus && <span className="graph-focus-status" role="status">Focused on {graph.communities.find(({ id }) => id === focus)?.label}</span>}
            </div>
          </>}
        </section>
        {graph && <aside className="graph-inspector" aria-label="Graph inspector">
          <div className="inspector-tabs" role="group" aria-label="Inspector view">
            <button aria-pressed={tab === "details"} onClick={() => setTab("details")}>Details</button>
            <button aria-pressed={tab === "communities"} onClick={() => setTab("communities")}>Communities</button>
            <button aria-pressed={tab === "papers"} onClick={() => setTab("papers")}><List size={14} /> Papers</button>
          </div>
          {tab === "details" && (paper ? <PaperDetails key={paper.id} paper={paper} onPaper={selectPaper} currentNeighbourhood={paperId} /> :
            <StatePanel title="Select a paper">Choose a graph node or use the Papers list.</StatePanel>)}
          {tab === "communities" && <div className="inspector-content">
            <h2>Research communities <TermHelp label="communities">{helpText.communities}</TermHelp></h2>
            <p>Communities are automatically grouped using semantic relationships between indexed papers.</p>
            <ul className="communities">
              {graph.communities.map((group, index) => <li key={group.id}>
                <button className="community" aria-pressed={focus === group.id} onClick={() => {
                  setSelected(null);
                  setFocus(focus === group.id ? undefined : group.id);
                }}>
                  <span className="community-dot" style={{ backgroundColor: coloring === "community" ? communityColor(index) : undefined }} />
                  <span><strong>{group.label}</strong><small>{group.dominant_categories.map((item) => item.category).join(" · ")}</small></span>
                  <span className="mono" aria-label={`${group.paper_count} papers`}>{group.paper_count}</span>
                </button>
              </li>)}
            </ul>
            {!graph.communities.length && <p>No communities in this view.</p>}
          </div>}
          {tab === "papers" && <div className="inspector-content">
            <h2>Papers in this graph</h2>
            <ul className="node-list">{graph.elements.nodes.map(({ data }) => <li key={data.id}>
              <button type="button" className="title-button" onClick={() => selectPaper(data.paper)} aria-pressed={labelId === data.id}>
                <span className="paper-eyebrow">
                  {data.paper.primary_category} · {data.paper.published_at.slice(0, 4)}
                  {data.id === graph.center_id && " · Centre paper"}
                  {data.id === topId && " · Top match"}
                  {data.score !== null && ` · Cosine ${data.score.toFixed(3)}`}
                </span>{data.paper.title}</button>
            </li>)}</ul>
          </div>}
        </aside>}
      </div>
    </div>
  );
}

export function Explore() {
  const { catalog } = useWorkspace();
  const paper = useSearchParams().get("paper");
  const paperId = paper === null ? undefined : Number(paper);
  if (paperId !== undefined && (!Number.isSafeInteger(paperId) || paperId < 1)) {
    return <div className="content-width route-content"><StatePanel title="Invalid paper ID" variant="error" action={<Link href="/library" className="button">Open Library</Link>} /></div>;
  }
  if (catalog.state.status === "idle" || catalog.state.status === "loading") {
    return <div className="content-width route-content"><StatePanel title="Loading the paper index" variant="loading" /></div>;
  }
  const minSimilarity = catalog.state.status === "success" ? catalog.state.data.graph_min_similarity : initialGraph.min_similarity;
  return <GraphWorkspace key={paperId ?? "landscape"} paperId={paperId} minSimilarity={minSimilarity} />;
}
