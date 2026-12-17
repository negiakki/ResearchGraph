"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useWorkspace } from "../lib/workspace";
import { StatePanel } from "./ui";

export function ResearchTrails() {
  const router = useRouter();
  const { recordsReady, trails, submit, clearTrails } = useWorkspace();
  return <div className="content-width route-content">
    <header className="page-heading"><h1>Research trails</h1><p>Reopen recent searches with their original mode and filters.</p></header>
    {!recordsReady ? <StatePanel title="Loading search history" variant="loading" />
      : !trails.length ? <StatePanel title="No search history"
        action={<Link className="button" href="/">Start a search</Link>}>Searches from this browser will appear here.</StatePanel>
        : <section aria-label="Search history">
          <div className="list-heading research-tools"><h2>Recent searches</h2>
            <button type="button" className="button" onClick={clearTrails}>Clear search history</button>
          </div>
          <ul className="research-list">{trails.map(({ input, searchedAt }) => {
            const metadata = [
              input.mode === "keyword" ? "BM25" : input.mode,
              ...(input.categories ?? []),
              input.year_from || input.year_to ? `${input.year_from ?? "Any"}–${input.year_to ?? "Any"}` : "",
            ].filter(Boolean);
            return <li key={JSON.stringify(input)}><p className="paper-eyebrow">
              {metadata.join(" · ")} <span className="divider-dot" /> <time dateTime={new Date(searchedAt).toISOString()}>
                {new Date(searchedAt).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" })}
              </time></p><button type="button" className="title-button" dir="auto" onClick={() => {
                submit(input);
                router.push("/");
              }}>{input.query}</button></li>;
          })}</ul>
        </section>}
  </div>;
}
