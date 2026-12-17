import type { Mode, SearchResult } from "./api";

export const defaultLowSimilarityThreshold = 0.60;

export function parseLowSimilarityThreshold(value?: string) {
  if (!value?.trim()) return defaultLowSimilarityThreshold;
  const threshold = Number(value);
  return Number.isFinite(threshold) && threshold >= -1 && threshold <= 1 ? threshold : defaultLowSimilarityThreshold;
}

export function lowSimilarityBest(
  mode: Mode, results: Pick<SearchResult["results"][number], "score">[], threshold: number,
) {
  if (mode !== "semantic" || !results.length) return null;
  // Date sorting can place the highest cosine below the first displayed row.
  const best = Math.max(...results.map(({ score }) => score));
  return best < threshold ? best : null;
}
