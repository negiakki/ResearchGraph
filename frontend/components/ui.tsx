"use client";

import { AlertCircle, ArrowDown, ArrowRight, Loader2, Search as SearchIcon, SlidersHorizontal, TriangleAlert } from "lucide-react";
import type { KeyboardEvent, ReactNode } from "react";
import type { CategoryCount, Filters, Sort, Stats } from "../lib/api";

export const formatCount = (value: number) => new Intl.NumberFormat("en").format(value);
export const formatDate = (value: string) => new Intl.DateTimeFormat("en", {
  year: "numeric", month: "short", day: "numeric", timeZone: "UTC",
}).format(new Date(value));
export const formatLatency = (value: number) => `${value.toFixed(value < 10 ? 2 : 0)} ms`;

export function onQueryKey(event: KeyboardEvent<HTMLTextAreaElement>) {
  if (event.key !== "Enter" || event.shiftKey || event.nativeEvent.isComposing) return;
  event.preventDefault();
  event.currentTarget.form?.requestSubmit();
}

export function QueryBox({ value, onChange, busy, button = "Search papers", children, compact = false }: {
  value: string; onChange: (value: string) => void; busy: boolean; button?: string; children?: ReactNode; compact?: boolean;
}) {
  return (
    <div className={`query-box ${compact ? "compact" : ""}`}>
      <div className="query-text">
        <SearchIcon size={20} aria-hidden="true" />
        <textarea aria-label="Research query" lang={/[\u0900-\u097f]/u.test(value) ? "hi" : undefined}
          dir="auto" placeholder="Describe a research topic, question, or idea..." rows={compact ? 1 : 2}
          value={value} maxLength={512} onChange={(event) => onChange(event.target.value)} onKeyDown={onQueryKey} />
      </div>
      <div className="query-actions">
        {children}
        <button type="submit" className="button primary search-button" disabled={busy || !value.trim()}>
          {busy ? <Loader2 className="spin" size={16} /> : null}
          {busy ? "Working…" : button}
          {!busy ? <ArrowRight size={16} aria-hidden="true" /> : null}
        </button>
      </div>
    </div>
  );
}

export function FilterControls({ filters, onChange, categories, stats, sort, onSort }: {
  filters: Filters; onChange: (filters: Filters) => void; categories: CategoryCount[]; stats?: Stats;
  sort?: Sort; onSort?: (sort: Sort) => void;
}) {
  const years = stats?.year_from && stats.year_to && stats.year_to >= stats.year_from
    ? Array.from({ length: Math.min(111, stats.year_to - stats.year_from + 1) }, (_, index) => stats?.year_to as number - index)
    : [];
  return (
    <div className="filter-controls">
      <span className="filter-caption"><SlidersHorizontal size={15} /> Filters</span>
      <label>Category
        <select aria-label="Research category" value={filters.categories?.[0] ?? ""}
          onChange={(event) => onChange({ ...filters, categories: event.target.value ? [event.target.value] : undefined })}>
          <option value="">All categories</option>
          {categories.map(({ category, paper_count }) => <option key={category} value={category}>{category} · {formatCount(paper_count)}</option>)}
        </select>
      </label>
      <label>From
        <select aria-label="Publication year from" value={filters.year_from ?? ""}
          onChange={(event) => onChange({ ...filters, year_from: Number(event.target.value) || undefined })}>
          <option value="">Any year</option>
          {years.filter((year) => !filters.year_to || year <= filters.year_to).map((year) => <option key={year}>{year}</option>)}
        </select>
      </label>
      <label>To
        <select aria-label="Publication year to" value={filters.year_to ?? ""}
          onChange={(event) => onChange({ ...filters, year_to: Number(event.target.value) || undefined })}>
          <option value="">Any year</option>
          {years.filter((year) => !filters.year_from || year >= filters.year_from).map((year) => <option key={year}>{year}</option>)}
        </select>
      </label>
      {onSort && <label>Sort <select aria-label="Sort by" value={sort} onChange={(event) => onSort(event.target.value as Sort)}>
        <option value="relevance">Relevance</option><option value="publication_date">Publication date</option>
      </select></label>}
    </div>
  );
}

export function StatePanel({ title, children, action, variant = "normal" }: {
  title: string; children?: ReactNode; action?: ReactNode; variant?: "normal" | "loading" | "error" | "warning";
}) {
  return (
    <section className={`state-panel ${variant}`} role={variant === "error" ? "alert" : "status"}>
      {variant === "loading" ? <Loader2 className="spin" size={20} /> : variant === "error" ? <AlertCircle size={20} />
        : variant === "warning" ? <TriangleAlert size={20} /> : <ArrowDown size={20} />}
      <div><strong>{title}</strong>{children && <div className="state-message">{children}</div>}</div>
      {action}
    </section>
  );
}
