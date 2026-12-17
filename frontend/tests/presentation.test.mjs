import assert from "node:assert/strict";
import { test } from "node:test";
import { landscapePresentation } from "../lib/graph.ts";
import { lowSimilarityBest, parseLowSimilarityThreshold } from "../lib/relevance.ts";

test("warning uses best cosine even when date sorting changes rank, with no keyword cutoff", () => {
  const results = [{ score: 0.51 }, { score: 0.57 }];
  assert.equal(lowSimilarityBest("semantic", results, 0.60), 0.57);
  assert.equal(lowSimilarityBest("semantic", [...results, { score: 0.62 }], 0.60), null);
  assert.equal(lowSimilarityBest("keyword", results, 0.60), null);
  assert.equal(lowSimilarityBest("semantic", [], 0.60), null);
});

test("the provisional warning threshold accepts valid overrides and falls back safely", () => {
  assert.equal(parseLowSimilarityThreshold("0.55"), 0.55);
  assert.equal(parseLowSimilarityThreshold(" "), 0.60);
  assert.equal(parseLowSimilarityThreshold("Infinity"), 0.60);
  assert.equal(parseLowSimilarityThreshold("2"), 0.60);
});

test("landscape node sizes are bounded, ignore missing scores and break top ties by stable ID", () => {
  const nodes = [
    { data: { id: "11", score: 0.79 } },
    { data: { id: "3", score: 0.79 } },
    { data: { id: "4", score: 0.41 } },
    { data: { id: "5", score: null } },
  ];
  const { topId, scale } = landscapePresentation({ mode: "search", elements: { nodes } });
  assert.equal(topId, "3");
  assert.equal(scale.get("11"), 20);
  assert.equal(scale.get("4"), 12);
  assert.equal(scale.get("5"), undefined);
  assert.equal(landscapePresentation({ mode: "paper", elements: { nodes } }).scale.size, 0);
});
