import assert from "node:assert/strict";
import test from "node:test";
import { apa, bibtex, paperKey, recordSearch, researchTrailsSchema } from "../lib/research-records.ts";

const paper = {
  id: 22, source: "arxiv", external_id: "2401.01234", title: "Graph & robot learning",
  authors: ["Jean-Luc Picard", "Doe, Jane"], published_at: "2024-01-03T09:00:00Z",
  primary_category: "cs.RO", original_url: "https://arxiv.org/abs/2401.01234",
};

test("BibTeX preserves authors and arXiv identifiers, escapes special characters, and omits absent fields", () => {
  assert.match(bibtex(paper), /title = \{\{Graph \\& robot learning\}\}/);
  assert.match(bibtex(paper), /author = \{Jean-Luc Picard and Doe, Jane\}/);
  assert.match(bibtex(paper), /eprint = \{2401\.01234\}/);
  const minimal = bibtex({ ...paper, source: "", external_id: "", authors: [], published_at: "", original_url: "" });
  assert.doesNotMatch(minimal, /year|author|journal|doi|url|eprint/);
  assert.equal(paperKey(paper), paperKey({ ...paper, id: 300 }));
});

test("APA retains citation metadata and uses a no-date marker if needed", () => {
  assert.equal(apa(paper), "Picard, J.-L., & Doe, J. (2024). Graph & robot learning [Preprint]. arXiv. https://arxiv.org/abs/2401.01234");
  assert.equal(apa({ ...paper, authors: [], published_at: "" }),
    "Graph & robot learning [Preprint]. (n.d.). arXiv. https://arxiv.org/abs/2401.01234");
});

test("trails deduplicate equivalent requests and replay the original mode, year range, and categories", () => {
  const input = { query: "robot   learning", mode: "hybrid", top_k: 24, sort: "publication_date",
    categories: ["cs.RO", "cs.AI", "cs.RO"], year_from: 2021, year_to: 2025 };
  const first = recordSearch([], input, 1);
  const again = recordSearch(first, { ...input, categories: ["cs.AI", "cs.RO"] }, 2);
  assert.equal(again.length, 1);
  assert.equal(again[0].searchedAt, 2);
  assert.deepEqual(again[0].input, { ...input, query: "robot learning", categories: ["cs.AI", "cs.RO"] });
  assert.equal(recordSearch(again, { ...input, mode: "semantic" }, 3).length, 2);
  assert.equal(researchTrailsSchema.safeParse(again).success, true);
});
