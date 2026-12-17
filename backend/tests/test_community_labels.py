import networkx as nx

from app.models.exploration import Paper
from app.services.search.community_labels import representative_terms
from app.services.search.graph import _communities


def make_paper(paper_id: int, title: str, abstract: str) -> Paper:
    return Paper(
        id=paper_id, source="arxiv", external_id=str(paper_id), title=title, abstract=abstract,
        authors=[], primary_category="cs.LG", additional_categories=[],
        published_at="2024-12-01T00:00:00Z", updated_at=None, ingested_at="2026-12-17T00:00:00Z",
        original_url=f"https://arxiv.org/abs/{paper_id}",
    )


def test_content_labels_distinguish_same_category_and_are_deterministic():
    papers = {
        1: make_paper(1, "Robot grasping", "Robot grasping with cameras."),
        2: make_paper(2, "Robot grasping", "Robot grasping with tactile sensors."),
        3: make_paper(3, "Speech recognition", "Speech recognition with acoustic signals."),
        4: make_paper(4, "Speech recognition", "Speech recognition for recorded audio."),
    }
    assert representative_terms([[1, 2], [3, 4]], papers) == ["Robot grasping", "Speech recognition"]
    assert representative_terms([[2, 1], [4, 3]], dict(reversed(list(papers.items())))) == [
        "Robot grasping", "Speech recognition",
    ]
    graph = nx.Graph([(1, 2), (3, 4)])
    communities = _communities(graph, papers)
    assert [community.label for community in communities] == ["Robot grasping", "Speech recognition"]
    assert [community.node_ids for community in communities] == [["1", "2"], ["3", "4"]]


def test_missing_descriptive_terms_yield_unique_category_fallbacks():
    papers = {
        1: make_paper(1, "Using model methods", "This paper proposes a new method."),
        2: make_paper(2, "New framework", "We use data in this study."),
    }
    graph = nx.Graph()
    graph.add_nodes_from(papers)
    communities = _communities(graph, papers)
    assert [community.label for community in communities] == [
        "Community 1 · Machine learning", "Community 2 · Machine learning",
    ]


def test_repeated_term_is_not_reused_for_different_communities():
    papers = {i: make_paper(i, "Grasping", "Grasping") for i in range(1, 5)}
    assert representative_terms([[1, 2], [3, 4]], papers) == ["Grasping", None]
