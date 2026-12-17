"use client";

import Link from "next/link";
import { Download } from "lucide-react";
import { useState } from "react";
import type { Paper } from "../lib/api";
import { bibtex, paperKey } from "../lib/research-records";
import { useWorkspace } from "../lib/workspace";
import { PaperDrawer, PaperRow } from "./papers";
import { formatCount, StatePanel } from "./ui";

export function SavedPapers() {
  const { saved, recordsReady } = useWorkspace();
  const [paper, setPaper] = useState<Paper | null>(null);

  function exportPapers() {
    const url = URL.createObjectURL(new Blob([saved.map(bibtex).join("\n\n") + "\n"],
      { type: "application/x-bibtex;charset=utf-8" }));
    const link = document.createElement("a");
    link.href = url;
    link.download = "researchgraph-saved.bib";
    link.click();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  return <div className="content-width route-content">
    <header className="page-heading"><h1>Saved papers</h1><p>Keep a reading list in this browser.</p></header>
    {!recordsReady ? <StatePanel title="Loading saved papers" variant="loading" />
      : !saved.length ? <StatePanel title="No saved papers"
        action={<Link className="button" href="/">Discover papers</Link>}>Use Save paper to add to your reading list.</StatePanel>
        : <section aria-label="Saved paper list">
          <div className="list-heading research-tools">
            <h2>{formatCount(saved.length)} saved {saved.length === 1 ? "paper" : "papers"}</h2>
            <button type="button" className="button" onClick={exportPapers}><Download size={15} /> Export BibTeX</button>
          </div>
          {saved.map((item) => <PaperRow key={paperKey(item)} paper={item} compact onDetails={setPaper} />)}
        </section>}
    {paper && <PaperDrawer paper={paper} onPaper={setPaper} onClose={() => setPaper(null)} />}
  </div>;
}
