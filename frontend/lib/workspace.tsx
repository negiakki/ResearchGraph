"use client";

import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { z } from "zod";
import { api, paperSchema, type Graph, type LandscapeRequest, type Paper, type SearchRequest, type SearchResult, type Stats } from "./api";
import { paperKey, recordSearch, researchTrailsSchema, type ResearchTrail } from "./research-records";
import { useRequest } from "./use-request";

export const initialSearch: SearchRequest = { query: "", mode: "semantic", top_k: 24, sort: "relevance" };
export const initialGraph = { node_count: 24, min_similarity: 0.65 };
const savedKey = "researchgraph.saved.v1";
const trailsKey = "researchgraph.trails.v1";
const savedSchema = z.array(paperSchema);

function readLocal<T>(key: string, schema: z.ZodType<T>, fallback: T): T {
  const serialized = localStorage.getItem(key);
  if (!serialized) return fallback;
  try {
    const result = schema.safeParse(JSON.parse(serialized));
    return result.success ? result.data : fallback;
  } catch {
    return fallback;
  }
}

function useWorkspaceState() {
  const catalog = useRequest<Stats>();
  const health = useRequest<{ status: "ok"; service: "ResearchGraph" }>();
  const search = useRequest<SearchResult>();
  const [draft, setDraft] = useState(initialSearch);
  const [submitted, setSubmitted] = useState<SearchRequest | null>(null);
  const [landscape, setLandscape] = useState<{ input: LandscapeRequest; graph?: Graph } | null>(null);
  const [saved, setSaved] = useState<Paper[]>([]);
  const [trails, setTrails] = useState<ResearchTrail[]>([]);
  const [recordsReady, setRecordsReady] = useState(false);
  const [storageWarning, setStorageWarning] = useState(false);
  const { run: loadStats } = catalog;
  const { run: checkHealth } = health;

  useEffect(() => {
    void loadStats("stats", api.stats);
    void checkHealth("health", api.health);
  }, [checkHealth, loadStats]);

  useEffect(() => {
    function refresh(event?: StorageEvent) {
      try {
        if (!event?.key || event.key === savedKey) setSaved(readLocal(savedKey, savedSchema, []));
        if (!event?.key || event.key === trailsKey) setTrails(readLocal(trailsKey, researchTrailsSchema, []));
      } catch {
        setStorageWarning(true);
      }
      setRecordsReady(true);
    }
    refresh();
    window.addEventListener("storage", refresh);
    return () => window.removeEventListener("storage", refresh);
  }, []);

  function persist<T>(key: string, schema: z.ZodType<T>, current: T,
                      update: (previous: T) => T, set: (value: T) => void) {
    let next = update(current);
    try {
      if (!storageWarning) next = update(readLocal(key, schema, current));
      localStorage.setItem(key, JSON.stringify(next));
      setStorageWarning(false);
    } catch {
      setStorageWarning(true);
    }
    set(next);
  }

  function toggleSaved(paper: Paper) {
    persist(savedKey, savedSchema, saved, (previous) => {
      const key = paperKey(paper);
      return previous.some((item) => paperKey(item) === key)
        ? previous.filter((item) => paperKey(item) !== key) : [paper, ...previous];
    }, setSaved);
  }

  function clearTrails() {
    persist(trailsKey, researchTrailsSchema, trails, () => [], setTrails);
  }

  function retryConnection() {
    void loadStats("stats", api.stats);
    void checkHealth("health", api.health);
  }

  function submit(input: SearchRequest) {
    if (!input.query.trim()) return;
    const searchedAt = Date.now();
    persist(trailsKey, researchTrailsSchema, trails, (previous) => recordSearch(previous, input, searchedAt), setTrails);
    setDraft(input);
    setSubmitted(input);
    void search.run(JSON.stringify(input), (signal) => api.search(input, signal));
  }

  return { catalog, health, retryConnection, draft, setDraft, submitted, search, submit, landscape, setLandscape,
    saved, toggleSaved, trails, clearTrails, recordsReady, storageWarning };
}

const WorkspaceContext = createContext<ReturnType<typeof useWorkspaceState> | null>(null);

export function WorkspaceProvider({ children }: { children: ReactNode }) {
  return <WorkspaceContext.Provider value={useWorkspaceState()}>{children}</WorkspaceContext.Provider>;
}

export function useWorkspace() {
  const context = useContext(WorkspaceContext);
  if (!context) throw new Error("WorkspaceProvider is required");
  return context;
}
