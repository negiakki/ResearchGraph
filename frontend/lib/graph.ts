import type { Graph } from "./api";

const palette = ["#8296D0", "#8EAAA1", "#B19BBE", "#C1A477", "#BA8993", "#7BA6AE", "#A2AB7B", "#A49480"];
const categories = ["cs.AI", "cs.LG", "cs.CV", "cs.CL", "cs.RO", "cs.CR", "cs.DS", "cs.SE"];
export const communityColor = (index: number) => palette[Math.max(0, index) % palette.length];
export const categoryColor = (category: string) => communityColor(categories.indexOf(category));

export function landscapePresentation({ mode, elements }: Graph) {
  const scored = mode === "search"
    ? elements.nodes.flatMap(({ data }) => data.score === null ? [] : [{ id: data.id, score: data.score }])
    : [];
  scored.sort((a, b) => b.score - a.score || Number(a.id) - Number(b.id));
  const top = scored[0];
  const bottom = scored.at(-1);
  const scale = new Map(scored.map(({ id, score }) => {
    const relative = top && bottom && top.score > bottom.score ? (score - bottom.score) / (top.score - bottom.score) : 0.5;
    return [id, 12 + 8 * relative];
  }));
  return { topId: top?.id, scale };
}
