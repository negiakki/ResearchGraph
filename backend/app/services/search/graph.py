from collections import Counter

import networkx as nx
import numpy as np

from app.models.exploration import (
    CategoryCount, Community, GraphEdge, GraphEdgeData, GraphElements, GraphNode,
    GraphNodeData, GraphOptions, GraphResult, Paper, RankedPaper, RelatedParams,
)
from app.services.search.community_labels import representative_terms
from app.services.search.retrieval import Retrieval

NEIGHBORS_PER_NODE = 3
CATEGORY_LABELS = {
    "cs.AI": "Artificial intelligence",
    "cs.LG": "Machine learning",
    "cs.CV": "Computer vision",
    "cs.CL": "Computation and language",
    "cs.RO": "Robotics",
    "cs.CR": "Cryptography and security",
    "cs.DS": "Data structures and algorithms",
    "cs.SE": "Software engineering",
}


def _communities(graph: nx.Graph, papers: dict[int, Paper]) -> list[Community]:
    groups = []
    for component in nx.connected_components(graph):
        if len(component) == 1:
            groups.append(component)
        else:
            groups.extend(nx.community.greedy_modularity_communities(graph.subgraph(component), weight="weight"))
    results = []
    memberships = [sorted(group) for group in sorted(groups, key=min)]
    for group, term in zip(memberships, representative_terms(memberships, papers), strict=True):
        counts = Counter(papers[paper_id].primary_category for paper_id in group)
        categories = sorted(counts, key=lambda name: (-counts[name], name))
        dominant = [name for name in categories if counts[name] == counts[categories[0]]]
        category_label = " / ".join(CATEGORY_LABELS.get(name, name) for name in dominant)
        results.append(Community(
            id=f"community-{min(group)}",
            label=term or f"Community {min(group)} · {category_label}",
            paper_count=len(group),
            node_ids=[str(paper_id) for paper_id in group],
            dominant_categories=[CategoryCount(category=name, paper_count=counts[name]) for name in dominant],
        ))
    return results


def build_graph(
    retrieval: Retrieval,
    results: list[RankedPaper],
    options: GraphOptions,
    *,
    center: Paper | None = None,
    cache_hit: bool | None = None,
) -> GraphResult:
    papers = {result.paper.id: result.paper for result in results}
    scores = {result.paper.id: result.score for result in results}
    if center is not None:
        papers[center.id] = center
    ids = sorted(papers)
    graph = nx.Graph()
    graph.add_nodes_from(ids)
    if ids:
        vectors = retrieval.vectors_for(ids)
        cosine = np.clip(vectors @ vectors.T, -1, 1)
        edges = {}
        for row, source in enumerate(ids):
            neighbors = sorted(
                [
                    (target, float(cosine[row, col]))
                    for col, target in enumerate(ids)
                    if source != target and float(cosine[row, col]) > 0
                    and float(cosine[row, col]) >= options.min_similarity
                ],
                key=lambda candidate: (-candidate[1], candidate[0]),
            )
            for target, weight in neighbors[:NEIGHBORS_PER_NODE]:
                edges[min(source, target), max(source, target)] = weight
        for (source, target), weight in sorted(edges.items()):
            graph.add_edge(source, target, weight=weight)

    communities = _communities(graph, papers)
    assignment = {node: community.id for community in communities for node in community.node_ids}
    nodes = [
        GraphNode(data=GraphNodeData(
            id=str(paper_id), paper=papers[paper_id], community_id=assignment[str(paper_id)],
            score=scores.get(paper_id),
        ))
        for paper_id in ids
    ]
    edges = [
        GraphEdge(data=GraphEdgeData(id=f"semantic-{source}-{target}", source=str(source),
                                    target=str(target), weight=data["weight"]))
        for source, target, data in graph.edges(data=True)
    ]
    return GraphResult(
        mode="paper" if center is not None else "search",
        center_id=str(center.id) if center is not None else None,
        elements=GraphElements(nodes=nodes, edges=edges), communities=communities, cache_hit=cache_hit,
    )


def paper_graph(retrieval: Retrieval, paper_id: int, options: GraphOptions) -> GraphResult:
    center = retrieval.paper(paper_id)
    results = retrieval.related(paper_id, RelatedParams(
        categories=options.categories, year_from=options.year_from, year_to=options.year_to,
        top_k=max(1, options.node_count - 1), min_similarity=options.min_similarity,
    ))
    return build_graph(retrieval, results[:options.node_count - 1], options, center=center)
