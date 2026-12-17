"use client";

import Link from "next/link";
import { ArrowUpRight, Bookmark, ChevronRight, Copy, Network, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { api, type Mode, type Paper, type Related } from "../lib/api";
import { apa, bibtex, paperKey } from "../lib/research-records";
import { useRequest } from "../lib/use-request";
import { useWorkspace } from "../lib/workspace";
import { formatDate, StatePanel } from "./ui";

function BookmarkButton({ paper }: { paper: Paper }) {
  const { recordsReady, saved, toggleSaved } = useWorkspace();
  const selected = saved.some((item) => paperKey(item) === paperKey(paper));
  return <button type="button" className="text-button" disabled={!recordsReady}
    aria-pressed={selected} aria-label={`${selected ? "Remove saved paper" : "Save paper"}: ${paper.title}`}
    onClick={() => toggleSaved(paper)}><Bookmark size={14} fill={selected ? "currentColor" : "none"} />
    {selected ? "Remove bookmark" : "Save paper"}</button>;
}

export function PaperRow({ paper, position, score, mode, onDetails, compact = false }: {
  paper: Paper; position?: number; score?: number; mode?: Mode; onDetails: (paper: Paper) => void; compact?: boolean;
}) {
  const [expanded, setExpanded] = useState(false);
  const preview = paper.abstract.length > 300 && !expanded
    ? paper.abstract.slice(0, 300).replace(/\s+\S*$/, "") + "…" : paper.abstract;

  return (
    <article className={`paper-row ${compact ? "paper-compact" : ""}`}>
      {position !== undefined && <span className="paper-index mono" aria-label={`Rank ${position}`}>{String(position).padStart(2, "0")}</span>}
      <div className="paper-main">
        <div className="paper-eyebrow"><span>{paper.primary_category}</span><span className="divider-dot" />{formatDate(paper.published_at)}</div>
        <h3><button type="button" className="title-button" onClick={() => onDetails(paper)}>{paper.title}</button></h3>
        <p className="authors" title={paper.authors.join(", ")}>{paper.authors.slice(0, 4).join(", ")}{paper.authors.length > 4 && ` +${paper.authors.length - 4} more`}</p>
        {!compact && (
          <p className="abstract-preview">{preview} {paper.abstract.length > 300 &&
            <button className="text-button" aria-expanded={expanded} onClick={() => setExpanded(!expanded)}>{expanded ? "Show less" : "Read more"}</button>}
          </p>
        )}
        <div className="paper-actions">
          <BookmarkButton paper={paper} />
          <button type="button" className="text-button" onClick={() => onDetails(paper)}>View details <ChevronRight size={13} /></button>
          <Link href={`/explore?paper=${paper.id}`}><Network size={14} /> Explore related papers</Link>
          <a href={paper.original_url} target="_blank" rel="noreferrer">Original paper <ArrowUpRight size={13} /></a>
        </div>
      </div>
      {score !== undefined && <div className="paper-score"><strong className="mono">{score.toFixed(3)}</strong><span>{mode === "keyword" ? "BM25" : mode === "hybrid" ? "RRF score" : "Cosine similarity"}</span></div>}
    </article>
  );
}

export function PaperDetails({ paper, onPaper, onClose, currentNeighbourhood }: {
  paper: Paper; onPaper: (paper: Paper) => void; onClose?: () => void; currentNeighbourhood?: number;
}) {
  const related = useRequest<Related>();
  const { run } = related;
  const [copyMessage, setCopyMessage] = useState("");
  const [copyFallback, setCopyFallback] = useState("");
  useEffect(() => { void run(String(paper.id), (signal) => api.related(paper.id, signal)); }, [paper.id, run]);

  async function copy(text: string, label: string) {
    try {
      await navigator.clipboard.writeText(text);
      setCopyMessage(`${label} copied`);
      setCopyFallback("");
    } catch {
      setCopyMessage(`Select and copy the ${label} below.`);
      setCopyFallback(text);
    }
  }

  return (
    <div className="paper-detail" key={paper.id}>
      <div className="detail-top">
        <span className="micro">{paper.source === "arxiv" ? "ARXIV PREPRINT" : paper.source}</span>
        {onClose && <button className="icon-button clean" aria-label="Close paper details" onClick={onClose}><X size={19} /></button>}
      </div>
      <h2>{paper.title}</h2>
      <p className="detail-authors">{paper.authors.join(", ")}</p>
      <dl className="paper-facts">
        <div><dt>Published</dt><dd>{formatDate(paper.published_at)}</dd></div>
        <div><dt>Categories</dt><dd>{[paper.primary_category, ...paper.additional_categories].join(", ")}</dd></div>
        <div><dt>Source ID</dt><dd className="mono">{paper.external_id}</dd></div>
      </dl>
      <div className="detail-actions">
        <a className="button primary" href={paper.original_url} target="_blank" rel="noreferrer">Read original <ArrowUpRight size={15} /></a>
        {currentNeighbourhood !== paper.id && <Link className="button" href={`/explore?paper=${paper.id}`} onClick={onClose}><Network size={15} /> Explore neighbourhood</Link>}
        <button type="button" className="icon-button" onClick={() => copy(paper.original_url, "Link")} aria-label="Copy paper link" title="Copy paper link"><Copy size={15} /></button>
      </div>
      <div className="paper-actions">
        <BookmarkButton paper={paper} />
        <button type="button" className="text-button" onClick={() => copy(bibtex(paper), "BibTeX")}>Copy BibTeX</button>
        <button type="button" className="text-button" onClick={() => copy(apa(paper), "APA citation")}>Copy APA</button>
      </div>
      <span role="status" className="copy-feedback">{copyMessage}</span>
      {copyFallback && <textarea className="citation-fallback" readOnly aria-label="Text to copy"
        value={copyFallback} onFocus={(event) => event.currentTarget.select()} />}
      <section className="detail-section" aria-label="Abstract"><h3>Abstract</h3><p>{paper.abstract}</p></section>
      <section className="detail-section" aria-label="Related papers">
        <h3>Related papers</h3>
        {(related.state.status === "loading" || related.state.status === "idle") && <StatePanel title="Finding related papers" variant="loading" />}
        {related.state.status === "error" && <StatePanel title="Related papers unavailable" variant="error" action={<button className="button" onClick={() => run(String(paper.id), (signal) => api.related(paper.id, signal))}>Retry</button>}>{related.state.error.message}</StatePanel>}
        {related.state.status === "success" && (related.state.data.results.length
          ? <ul className="related-list">{related.state.data.results.map((row) => <li key={row.paper.id}>
            <button type="button" className="title-button" onClick={() => onPaper(row.paper)}>{row.paper.title}</button>
            <span className="mono" title="Cosine similarity">{row.score.toFixed(3)}</span>
          </li>)}</ul>
          : <p className="muted">No related papers were returned.</p>)}
      </section>
    </div>
  );
}

export function PaperDrawer({ paper, onPaper, onClose }: { paper: Paper; onPaper: (paper: Paper) => void; onClose: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => { dialog.current?.showModal(); }, []);
  return <dialog ref={dialog} className="paper-drawer" aria-label="Paper details" onClose={onClose}
    onClick={(event) => { if (event.currentTarget === event.target) onClose(); }}>
    <PaperDetails key={paper.id} paper={paper} onPaper={onPaper} onClose={onClose} />
  </dialog>;
}
