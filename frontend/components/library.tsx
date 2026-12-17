"use client";

import { ArrowLeft, ArrowRight, ArrowUpRight } from "lucide-react";
import { useEffect, useState } from "react";
import { api, type CategoryCount, type Filters, type Page, type Paper, type Stats } from "../lib/api";
import { useRequest } from "../lib/use-request";
import { useWorkspace } from "../lib/workspace";
import { PaperDrawer, PaperRow } from "./papers";
import { FilterControls, formatCount, StatePanel } from "./ui";

const pageSize = 15;

function CorpusStatistics({ stats }: { stats: Stats }) {
  return <details className="filter-section corpus-statistics">
    <summary>Corpus statistics · {formatCount(stats.indexed_papers)} indexed papers</summary>
    <dl className="paper-facts">
      <div><dt>Embedding model</dt><dd>{stats.embedding_model ?? "Index unavailable"}</dd></div>
      <div><dt>Dimensions</dt><dd>{stats.embedding_dimension ?? "Unavailable"}</dd></div>
      <div><dt>Offline inference</dt><dd>{stats.offline_inference ? "Ready" : "Unavailable"}</dd></div>
    </dl>
    {stats.index_available && <div className="corpus-distributions">
      <section aria-label="Category distribution"><h2>Primary category</h2><dl>
        {stats.indexed_categories.map(({ category, paper_count }) =>
          <div key={category}><dt>{category}</dt><dd>{formatCount(paper_count)}</dd></div>)}
      </dl></section>
      <section aria-label="Publication-year distribution"><h2>Publication year</h2><dl>
        {stats.publication_years.map(({ year, paper_count }) =>
          <div key={year}><dt>{year}</dt><dd>{formatCount(paper_count)}</dd></div>)}
      </dl></section>
    </div>}
  </details>;
}
export function Library() {
  const { catalog } = useWorkspace();
  const categories = useRequest<CategoryCount[]>();
  const listing = useRequest<{ key: string; page: Page }>();
  const { run: list } = listing;
  const { run: loadCategories } = categories;
  const [filters, setFilters] = useState<Filters>({});
  const [offset, setOffset] = useState(0);
  const [paper, setPaper] = useState<Paper | null>(null);
  const stats = catalog.state.status === "success" ? catalog.state.data : undefined;
  const key = JSON.stringify({ ...filters, limit: pageSize, offset });
  const page = listing.state.status === "success" && listing.state.data.key === key ? listing.state.data.page : undefined;

  useEffect(() => { void loadCategories("categories", api.categories); }, [loadCategories]);
  useEffect(() => {
    const options = { ...filters, limit: pageSize, offset };
    void list(key, async (signal) => ({ key, page: await api.papers(options, signal) }));
  }, [filters, offset, key, list]);

  function setPage(next: number) {
    setOffset(next);
    document.getElementById("library-results")?.scrollIntoView({ block: "start" });
  }

  return (
    <div className="content-width route-content">
      <div className="page-heading"><h1>Library</h1><p>Browse the arXiv papers indexed in ResearchGraph.</p></div>
      {stats && <CorpusStatistics stats={stats} />}
      <div className="library-controls">
        <FilterControls filters={filters} onChange={(value) => { setFilters(value); setOffset(0); }}
          stats={stats} categories={categories.state.status === "success" ? categories.state.data : stats?.categories ?? []} />
        <span className="muted library-sort">Publication date <ArrowUpRight size={13} /> newest first</span>
      </div>
      <section id="library-results" aria-label="Library papers">
        {listing.state.status === "error" && <StatePanel title="Library unavailable" variant="error"
          action={<button className="button" onClick={() => setFilters({ ...filters })}>Retry</button>}>{listing.state.error.message}</StatePanel>}
        {!page && listing.state.status !== "error" && <StatePanel title="Loading papers" variant="loading" />}
        {page && <>
          <div className="list-heading"><h2>{formatCount(page.total)} papers</h2>
            {page.total > 0 && <span>{offset + 1}–{offset + page.papers.length} shown</span>}</div>
          {page.papers.length === 0 ? <StatePanel title="No papers in this selection"
            action={<button className="button" onClick={() => { setFilters({}); setOffset(0); }}>Clear filters</button>}>Choose a different category or publication year.</StatePanel>
            : page.papers.map((item) => <PaperRow key={item.id} paper={item} compact onDetails={setPaper} />)}
          {page.total > pageSize && <div className="pagination">
            <button className="button" onClick={() => setPage(Math.max(0, offset - pageSize))} disabled={!offset}><ArrowLeft size={15} /> Previous</button>
            <span>Page {Math.floor(offset / pageSize) + 1} of {Math.ceil(page.total / pageSize)}</span>
            <button className="button" onClick={() => setPage(offset + pageSize)} disabled={offset + pageSize >= page.total}>Next <ArrowRight size={15} /></button>
          </div>}
        </>}
      </section>
      {paper && <PaperDrawer paper={paper} onPaper={setPaper} onClose={() => setPaper(null)} />}
    </div>
  );
}
