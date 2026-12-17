"use client";

import cytoscape, { type Core, type CoseLayoutOptions, type EdgeSingular, type Position } from "cytoscape";
import { Focus, Maximize, Minus, Plus, RotateCcw } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import type { Graph } from "../lib/api";
import { categoryColor, communityColor, landscapePresentation } from "../lib/graph";

function edgeWidth(edge: EdgeSingular) {
  return 0.35 + 1.15 * Math.max(0, Math.min(1, Number(edge.data("weight"))));
}
const layoutOptions: CoseLayoutOptions = {
  name: "cose", randomize: false, animate: false, fit: false,
  nodeRepulsion: () => 4800, idealEdgeLength: () => 76, nodeOverlap: 15,
  componentSpacing: 76, gravity: 0.35, numIter: 850,
};

export default function GraphCanvas({ graph, selected, community, coloring, labels, onSelect }: {
  graph: Graph; selected?: string; community?: string; coloring: "community" | "category";
  labels: boolean; onSelect: (id: string) => void;
}) {
  const element = useRef<HTMLDivElement>(null);
  const frame = useRef<HTMLDivElement>(null);
  const instance = useRef<Core | null>(null);
  const positions = useRef(new Map<string, Position>());
  const select = useRef(onSelect);
  const [tip, setTip] = useState<{
    title: string; year: string; category: string; score: number | null; scoreLabel: string; x: number; y: number;
  }>();

  useEffect(() => { select.current = onSelect; }, [onSelect]);

  useEffect(() => {
    if (!element.current) return;
    const cy = cytoscape({
      container: element.current, elements: [], layout: { name: "preset" },
      minZoom: 0.15, maxZoom: 4, boxSelectionEnabled: false, selectionType: "single",
      style: [
        { selector: "node", style: {
          width: "data(size)", height: "data(size)", "background-color": "data(color)", "border-width": 1.35, "border-color": "#0b0e13",
          color: "#e8eaf3", "font-size": 9, "text-wrap": "wrap", "text-max-width": "88px",
          "text-valign": "bottom", "text-margin-y": 5, "min-zoomed-font-size": 7,
          "text-outline-color": "#11141b", "text-outline-width": 2,
        } },
        { selector: "node.anchor", style: { width: 20, height: 20, "border-color": "#cbd4f0", "border-width": 2.5 } },
        { selector: "node.top-match", style: { "border-color": "#cbd4f0", "border-width": 2.5 } },
        { selector: "edge", style: {
          "curve-style": "straight", "line-color": "#626b83",
          width: edgeWidth,
          opacity: (edge: EdgeSingular) => 0.16 + 0.49 * Number(edge.data("weight")),
        } },
        { selector: "node.labelled, node.active, node.top-match, node.anchor", style: { label: "data(shortTitle)" } },
        { selector: "node.in-community", style: { "border-color": "#cbd4f0", "border-width": 2.5 } },
        { selector: "node.active", style: { "border-color": "#eef1f8", "border-width": 3, "z-index": 9 } },
        { selector: "edge.in-community", style: { "line-color": "#899bc1", opacity: 0.85, width: (edge: EdgeSingular) => 1.2 * edgeWidth(edge) } },
        { selector: "edge.active", style: { "line-color": "#a2b3e4", opacity: 0.95, width: (edge: EdgeSingular) => 1.35 * edgeWidth(edge), "z-index": 6 } },
        { selector: ".dimmed", style: { opacity: 0.2 } },
      ],
    });
    instance.current = cy;
    cy.on("tap", "node", (event) => { setTip(undefined); select.current(event.target.id()); });
    cy.on("mouseover", "node", (event) => {
      const { x, y } = event.target.renderedPosition();
      const { title, year, category, score, scoreLabel } = event.target.data();
      setTip({ title, year, category, score, scoreLabel, x, y });
    });
    cy.on("mouseout grab pan zoom", () => setTip(undefined));
    const resize = new ResizeObserver(() => cy.resize());
    resize.observe(element.current);
    return () => {
      resize.disconnect();
      cy.destroy();
      instance.current = null;
    };
  }, []);

  useEffect(() => {
    const cy = instance.current;
    if (!cy) return;
    const { topId, scale } = landscapePresentation(graph);
    cy.batch(() => {
      cy.elements().remove();
      cy.add(graph.elements.nodes.map(({ data }, index) => {
        const radius = 24 + 23 * Math.sqrt(index);
        const angle = index * 2.399963;
        return {
          group: "nodes", position: { x: radius * Math.cos(angle), y: radius * Math.sin(angle) },
          classes: data.id === graph.center_id ? "anchor" : data.id === topId ? "top-match" : "",
          data: {
            id: data.id, title: data.paper.title, category: data.paper.primary_category, community: data.community_id,
            size: scale.get(data.id) ?? 13, year: data.paper.published_at.slice(0, 4), score: data.score,
            scoreLabel: graph.mode === "search" ? "Query cosine" : "Centre-paper cosine",
            color: communityColor(graph.communities.findIndex((group) => group.id === data.community_id)),
            shortTitle: data.paper.title.length > 34 ? data.paper.title.slice(0, 32) + "…" : data.paper.title,
          },
        };
      }));
      cy.add(graph.elements.edges.map(({ data }) => ({ group: "edges", data })));
    });
    cy.layout(layoutOptions).run();
    const bounds = cy.nodes().boundingBox();
    if (cy.width() > cy.height() * 1.2 && bounds.h > bounds.w * 1.2) {
      cy.nodes().positions((node) => {
        const { x, y } = node.position();
        return { x: -y, y: x };
      });
    }
    cy.fit(cy.elements(), 50);
    positions.current = new Map(cy.nodes().map((node) => [node.id(), { ...node.position() }]));
    setTip(undefined);
  }, [graph]);

  useEffect(() => {
    const cy = instance.current;
    if (!cy) return;
    const groups = new Map(graph.communities.map(({ id }, index) => [id, index]));
    cy.batch(() => {
      cy.nodes().forEach((node) => {
        const color = coloring === "community" ? communityColor(groups.get(node.data("community")) ?? 0)
          : categoryColor(node.data("category"));
        node.data("color", color);
        node.toggleClass("labelled", labels);
      });
      cy.elements().removeClass("active dimmed in-community");
      const target = selected ? cy.getElementById(selected) : cy.collection();
      if (target.nonempty()) {
        const hood = target.closedNeighborhood();
        cy.elements().not(hood).addClass("dimmed");
        target.addClass("active");
        target.connectedEdges().addClass("active");
      } else if (community) {
        const group = cy.nodes().filter((node) => node.data("community") === community);
        const highlighted = group.union(group.edgesWith(group));
        cy.elements().not(highlighted).addClass("dimmed");
        highlighted.addClass("in-community");
      }
    });
  }, [graph, selected, community, coloring, labels]);

  function zoom(factor: number) {
    const cy = instance.current;
    if (cy) cy.zoom({ level: cy.zoom() * factor, renderedPosition: { x: cy.width() / 2, y: cy.height() / 2 } });
  }

  function reset() {
    const cy = instance.current;
    if (!cy) return;
    cy.nodes().positions((node) => positions.current.get(node.id()) ?? node.position());
    cy.fit(cy.elements(), 50);
  }

  return <div className="graph-frame" ref={frame}>
    <div ref={element} className="graph-canvas" aria-label="Interactive semantic graph" />
    {tip && <div className="graph-tooltip" role="tooltip" style={{ left: `clamp(10px, ${tip.x + 13}px, calc(100% - 236px))`,
      top: `clamp(10px, ${tip.y + 12}px, calc(100% - 126px))` }}>
      <span>{tip.category} · {tip.year}</span>
      {tip.title}
      {tip.score !== null && <small>{tip.scoreLabel} <span className="mono">{tip.score.toFixed(3)}</span></small>}
    </div>}
    <div className="graph-zoom" role="group" aria-label="Graph view controls">
      <button className="icon-button" aria-label="Zoom in" title="Zoom in" onClick={() => zoom(1.25)}><Plus size={17} /></button>
      <button className="icon-button" aria-label="Zoom out" title="Zoom out" onClick={() => zoom(0.8)}><Minus size={17} /></button>
      <button className="icon-button" aria-label="Fit graph" title="Fit graph" onClick={() => instance.current?.fit(instance.current.elements(), 50)}><Focus size={17} /></button>
      <button className="icon-button" aria-label="Reset graph view" title="Reset view" onClick={reset}><RotateCcw size={15} /></button>
      <button className="icon-button" aria-label="Toggle fullscreen" title="Toggle fullscreen" onClick={() => {
        if (document.fullscreenElement) void document.exitFullscreen().catch(() => undefined);
        else void frame.current?.requestFullscreen?.().catch(() => undefined);
      }}><Maximize size={15} /></button>
    </div>
  </div>;
}
