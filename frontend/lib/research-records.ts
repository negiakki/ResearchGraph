import { z } from "zod";
import type { Paper, SearchRequest } from "./api";

const category = z.string().regex(/^[a-zA-Z][a-zA-Z.\-]*$/).max(32);
const year = z.number().int().min(1990).max(2100);
export const researchTrailsSchema = z.array(z.object({
  input: z.object({
    query: z.string().min(1).max(512),
    mode: z.enum(["semantic", "keyword", "hybrid"]),
    sort: z.enum(["relevance", "publication_date"]),
    top_k: z.number().int().min(1).max(50),
    categories: z.array(category).max(16).optional(),
    year_from: year.optional(),
    year_to: year.optional(),
  }),
  searchedAt: z.number().int().min(0).max(8_640_000_000_000_000),
}));
export type ResearchTrail = z.infer<typeof researchTrailsSchema>[number];

export function paperKey(paper: Pick<Paper, "source" | "external_id">): string {
  return JSON.stringify([paper.source, paper.external_id]);
}

export function recordSearch(trails: ResearchTrail[], input: SearchRequest, searchedAt: number): ResearchTrail[] {
  const normalized = {
    ...input,
    query: input.query.trim().replace(/\s+/gu, " "),
    categories: [...new Set(input.categories ?? [])].sort(),
  };
  if (!normalized.query) return trails;
  const key = (request: SearchRequest) => JSON.stringify([
    request.query, request.mode, request.sort, request.top_k, request.categories ?? [],
    request.year_from ?? null, request.year_to ?? null,
  ]);
  return [{ input: normalized, searchedAt }, ...trails.filter((trail) => key(trail.input) !== key(normalized))]
    .slice(0, 50);
}

const latex: Record<string, string> = {
  "\\": "\\textbackslash{}", "{": "\\{", "}": "\\}", "#": "\\#", "%": "\\%",
  "&": "\\&", "_": "\\_", "$": "\\$", "~": "\\textasciitilde{}", "^": "\\textasciicircum{}",
};
const tex = (value: string) => value.replace(/\s+/gu, " ").replace(/[\\{}#%&_$~^]/gu, (char) => latex[char]);
const publicationYear = (value: string) => /^\d{4}(?=-)/u.exec(value)?.[0];
type CitationPaper = Pick<Paper, "id" | "source" | "external_id" | "title" | "authors" |
  "published_at" | "original_url" | "primary_category">;

export function bibtex(paper: CitationPaper): string {
  const identity = `${paper.source}-${paper.external_id || paper.id}`.replace(/[^\w./:-]/gu, "-");
  const title = tex(paper.title);
  const fields = [
    ["title", title ? `{${title}}` : ""],
    ["author", paper.authors.map((name) => tex(name.trim())).filter(Boolean).join(" and ")],
    ["year", publicationYear(paper.published_at)],
    ["archivePrefix", paper.source === "arxiv" ? "arXiv" : undefined],
    ["eprint", paper.source === "arxiv" ? tex(paper.external_id) : undefined],
    ["primaryClass", paper.source === "arxiv" ? tex(paper.primary_category) : undefined],
    ["url", tex(paper.original_url)],
  ];
  return `@misc{${identity},\n${fields.filter(([, value]) => value)
    .map(([field, value]) => `  ${field} = {${value}}`).join(",\n")}\n}`;
}

function apaAuthor(name: string): string {
  const words = name.trim().split(/\s+/u);
  const comma = name.indexOf(",");
  if (comma < 0 && words.length < 2) return name.trim();
  const family = comma < 0 ? words.pop()! : name.slice(0, comma).trim();
  const given = comma < 0 ? words : name.slice(comma + 1).trim().split(/\s+/u);
  const initials = given.filter(Boolean).map((word) =>
    word.split("-").filter(Boolean).map((part) => /^(?:\p{L}\.)+$/u.test(part)
      ? part : `${Array.from(part)[0]}.`).join("-"),
  ).join(" ");
  return initials ? `${family}, ${initials}` : family;
}

export function apa(paper: CitationPaper): string {
  const names = paper.authors.filter((name) => name.trim()).map(apaAuthor);
  const authors = names.length > 20 ? `${names.slice(0, 19).join(", ")}, … ${names.at(-1)}`
    : names.length > 1 ? `${names.slice(0, -1).join(", ")}, & ${names.at(-1)}` : (names[0] ?? "");
  const year = `(${publicationYear(paper.published_at) ?? "n.d."}).`;
  const title = paper.title ? paper.source === "arxiv" ? `${paper.title} [Preprint].`
    : `${paper.title}${/[.!?]$/u.test(paper.title) ? "" : "."}` : "";
  return [authors && `${authors.replace(/\.$/u, "")}.`, ...(authors ? [year, title] : [title, year]),
    paper.source === "arxiv" ? "arXiv." : "", paper.original_url].filter(Boolean).join(" ");
}
