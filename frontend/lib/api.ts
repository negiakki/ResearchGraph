import { z } from "zod";

const category = z.object({ category: z.string(), paper_count: z.number().int().nonnegative() });
const year = z.number().int().nullable();
const date = z.string().refine((value) => Number.isFinite(Date.parse(value)));
const link = z.url({ protocol: /^https?$/ });
export const paperSchema = z.object({
  id: z.number().int().positive(), source: z.string(), external_id: z.string(),
  title: z.string(), abstract: z.string(), authors: z.array(z.string()),
  primary_category: z.string(), additional_categories: z.array(z.string()),
  published_at: date, updated_at: date.nullable(), original_url: link, ingested_at: date,
});
const paper = paperSchema;
const ranked = z.object({ rank: z.number().int(), score: z.number(), paper });
const mode = z.enum(["semantic", "keyword", "hybrid"]);
const search = z.object({
  query: z.string(), mode, results: z.array(ranked), result_count: z.number(),
  latency_ms: z.number(), retrieval_ms: z.number(), embedding_ms: z.number().nullable(), cache_hit: z.boolean().nullable(),
});
const stats = z.object({
  total_papers: z.number(), indexed_papers: z.number(), categories: z.array(category),
  year_from: year, year_to: year, embedding_model: z.string().nullable(),
  embedding_dimension: z.number().nullable(), index_available: z.boolean(),
  graph_min_similarity: z.number().default(0.65),
  indexed_categories: z.array(category).default([]),
  publication_years: z.array(z.object({ year: z.number().int(), paper_count: z.number().int().nonnegative() })).default([]),
  offline_inference: z.boolean().default(false),
});
const graph = z.object({
  mode: z.enum(["search", "paper"]), center_id: z.string().nullable(), cache_hit: z.boolean().nullable(),
  elements: z.object({
    nodes: z.array(z.object({ data: z.object({
      id: z.string(), paper, community_id: z.string(), score: z.number().nullable(),
    }) })),
    edges: z.array(z.object({ data: z.object({
      id: z.string(), source: z.string(), target: z.string(), weight: z.number().min(0).max(1),
      relationship: z.literal("semantic"),
    }) })),
  }),
  communities: z.array(z.object({
    id: z.string(), label: z.string(), paper_count: z.number(), node_ids: z.array(z.string()),
    dominant_categories: z.array(category),
  })),
}).superRefine((value, context) => {
  const nodes = new Set(value.elements.nodes.map(({ data }) => data.id));
  const communities = new Set(value.communities.map(({ id }) => id));
  const elementIds = new Set(nodes);
  const invalid = value.elements.nodes.some(({ data }) => data.id !== String(data.paper.id) || !communities.has(data.community_id))
    || (value.center_id !== null && !nodes.has(value.center_id))
    || nodes.size !== value.elements.nodes.length
    || value.elements.edges.some(({ data }) => {
      if (elementIds.has(data.id) || !nodes.has(data.source) || !nodes.has(data.target) || data.source === data.target) return true;
      elementIds.add(data.id);
      return false;
    });
  if (invalid) context.addIssue({ code: "custom", message: "Invalid graph references" });
});
const page = z.object({ papers: z.array(paper), total: z.number(), limit: z.number(), offset: z.number() });
const related = z.object({ paper_id: z.number(), results: z.array(ranked), result_count: z.number() });
const comparison = z.object({ semantic: search, keyword: search });

export type Paper = z.infer<typeof paper>;
export type Mode = z.infer<typeof mode>;
export type SearchResult = z.infer<typeof search>;
export type Stats = z.infer<typeof stats>;
export type CategoryCount = z.infer<typeof category>;
export type Graph = z.infer<typeof graph>;
export type Community = Graph["communities"][number];
export type Page = z.infer<typeof page>;
export type Related = z.infer<typeof related>;
export type Comparison = z.infer<typeof comparison>;
export type Sort = "relevance" | "publication_date";
export type Filters = { categories?: string[]; year_from?: number; year_to?: number };
export type SearchRequest = Filters & { query: string; top_k: number; mode: Mode; sort: Sort };
export type GraphOptions = Filters & { node_count: number; min_similarity: number };
export type LandscapeRequest = GraphOptions & { query: string };

export class ApiError extends Error {
  constructor(message: string, readonly status: number) {
    super(message);
    this.name = "ApiError";
  }
}

const apiBase = (process.env.NEXT_PUBLIC_API_BASE_URL || "http://127.0.0.1:8000").replace(/\/+$/, "");

async function request<T>(path: string, schema: z.ZodType<T>, signal: AbortSignal, body?: object): Promise<T> {
  const timeout = AbortSignal.timeout(body ? 90_000 : 12_000);
  let response: Response;
  try {
    response = await fetch(apiBase + path, {
      cache: "no-store", signal: AbortSignal.any([signal, timeout]),
      ...(body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {}),
    });
  } catch (error) {
    if (signal.aborted) throw error;
    throw new ApiError(timeout.aborted ? "The request took too long. Try again." : "Could not reach ResearchGraph. Check the backend and retry.", 0);
  }
  if (!response.ok) {
    const message = response.status === 503
      ? "The requested research service is temporarily unavailable."
      : response.status === 404 ? "This paper could not be found."
      : response.status === 422 ? "Check your query and filter values."
      : "ResearchGraph could not complete this request.";
    throw new ApiError(message, response.status);
  }
  const payload: unknown = await response.json().catch(() => null);
  const result = schema.safeParse(payload);
  if (!result.success) throw new ApiError("The backend returned unexpected data. Try again.", 502);
  return result.data;
}

function queryString(options: Filters & Record<string, unknown>) {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(options)) {
    if (Array.isArray(value)) value.forEach((item) => params.append(key, String(item)));
    else if (value !== undefined) params.set(key, String(value));
  }
  return params.toString();
}

export const api = {
  health: (signal: AbortSignal) => request("/health", z.object({ status: z.literal("ok"), service: z.literal("ResearchGraph") }), signal),
  stats: (signal: AbortSignal) => request("/api/stats", stats, signal),
  categories: (signal: AbortSignal) => request("/api/categories", z.array(category), signal),
  papers: (options: Filters & { limit: number; offset: number }, signal: AbortSignal) =>
    request("/api/papers?" + queryString(options), page, signal),
  related: (id: number, signal: AbortSignal) => request(`/api/papers/${id}/related?top_k=5`, related, signal),
  search: (input: SearchRequest, signal: AbortSignal) => request("/api/search", search, signal, input),
  compare: (input: Omit<SearchRequest, "mode">, signal: AbortSignal) => request("/api/search/compare", comparison, signal, input),
  landscape: (input: LandscapeRequest, signal: AbortSignal) => request("/api/graph/search", graph, signal, input),
  neighbourhood: (id: number, options: GraphOptions, signal: AbortSignal) =>
    request(`/api/graph/paper/${id}?` + queryString(options), graph, signal),
};
