"use client";

import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { api, type Graph, type LandscapeRequest, type SearchRequest, type SearchResult, type Stats } from "./api";
import { useRequest } from "./use-request";

export const initialSearch: SearchRequest = { query: "", mode: "semantic", top_k: 24, sort: "relevance" };
export const initialGraph = { node_count: 24, min_similarity: 0.65 };

function useWorkspaceState() {
  const catalog = useRequest<Stats>();
  const health = useRequest<{ status: "ok"; service: "ResearchGraph" }>();
  const search = useRequest<SearchResult>();
  const [draft, setDraft] = useState(initialSearch);
  const [submitted, setSubmitted] = useState<SearchRequest | null>(null);
  const [landscape, setLandscape] = useState<{ input: LandscapeRequest; graph?: Graph } | null>(null);
  const { run: loadStats } = catalog;
  const { run: checkHealth } = health;

  useEffect(() => {
    void loadStats("stats", api.stats);
    void checkHealth("health", api.health);
  }, [checkHealth, loadStats]);

  function retryConnection() {
    void loadStats("stats", api.stats);
    void checkHealth("health", api.health);
  }

  function submit(input: SearchRequest) {
    if (!input.query.trim()) return;
    setDraft(input);
    setSubmitted(input);
    void search.run(JSON.stringify(input), (signal) => api.search(input, signal));
  }

  return { catalog, health, retryConnection, draft, setDraft, submitted, search, submit, landscape, setLandscape };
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
