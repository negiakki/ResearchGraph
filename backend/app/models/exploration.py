from datetime import datetime
from typing import Annotated, Literal, Self

from pydantic import BaseModel, Field, StringConstraints, field_validator, model_validator

Category = Annotated[str, StringConstraints(min_length=1, max_length=32, pattern=r"^[a-zA-Z][a-zA-Z.\-]*$")]
Year = Annotated[int, Field(ge=1990, le=2100)]
PaperId = Annotated[int, Field(gt=0, le=2**63 - 1)]
Mode = Literal["semantic", "keyword", "hybrid"]
Sort = Literal["relevance", "publication_date"]


class Filters(BaseModel):
    categories: list[Category] = Field(default_factory=list, max_length=16)
    year_from: Year | None = None
    year_to: Year | None = None

    @model_validator(mode="after")
    def validate_year_range(self) -> Self:
        if self.year_from is not None and self.year_to is not None and self.year_from > self.year_to:
            raise ValueError("year_from must be at most year_to")
        return self


class BrowseParams(Filters):
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0, le=1_000_000)


class QueryFilters(Filters):
    query: str = Field(max_length=512)

    @field_validator("query")
    @classmethod
    def normalize_query(cls, query: str) -> str:
        normalized = " ".join(query.split())
        if not normalized:
            raise ValueError("Enter a non-empty query")
        return normalized


class CompareRequest(QueryFilters):
    top_k: int = Field(default=10, ge=1, le=50)
    sort: Sort = "relevance"


class SearchRequest(CompareRequest):
    mode: Mode = "semantic"


class RelatedParams(Filters):
    top_k: int = Field(default=10, ge=1, le=50)
    min_similarity: float = Field(default=0, ge=-1, le=1)


class GraphOptions(Filters):
    node_count: int = Field(default=24, ge=1, le=40, description="Maximum nodes, including the center")
    min_similarity: float = Field(default=0.65, ge=0, le=1)


class SearchGraphRequest(QueryFilters, GraphOptions):
    pass


class Paper(BaseModel):
    id: int
    source: str
    external_id: str
    title: str
    abstract: str
    authors: list[str]
    primary_category: str
    additional_categories: list[str]
    published_at: datetime
    updated_at: datetime | None
    original_url: str
    ingested_at: datetime


class CategoryCount(BaseModel):
    category: str
    paper_count: int


class PublicationYearCount(BaseModel):
    year: int
    paper_count: int


class Stats(BaseModel):
    total_papers: int
    indexed_papers: int
    categories: list[CategoryCount]
    year_from: int | None
    year_to: int | None
    embedding_model: str | None
    embedding_dimension: int | None
    index_available: bool
    graph_min_similarity: float = 0.65
    indexed_categories: list[CategoryCount] = Field(default_factory=list)
    publication_years: list[PublicationYearCount] = Field(default_factory=list)
    offline_inference: bool = False


class PaperPage(BaseModel):
    papers: list[Paper]
    total: int
    limit: int
    offset: int


class RankedPaper(BaseModel):
    rank: int
    score: float
    paper: Paper


class SearchResult(BaseModel):
    query: str
    mode: Mode
    results: list[RankedPaper]
    result_count: int
    latency_ms: float
    retrieval_ms: float
    embedding_ms: float | None = None
    cache_hit: bool | None = None


class CompareResult(BaseModel):
    semantic: SearchResult
    keyword: SearchResult


class RelatedResult(BaseModel):
    paper_id: int
    results: list[RankedPaper]
    result_count: int


class GraphNodeData(BaseModel):
    id: str
    paper: Paper
    community_id: str
    score: float | None


class GraphNode(BaseModel):
    data: GraphNodeData


class GraphEdgeData(BaseModel):
    id: str
    source: str
    target: str
    weight: float
    relationship: Literal["semantic"] = "semantic"


class GraphEdge(BaseModel):
    data: GraphEdgeData


class GraphElements(BaseModel):
    nodes: list[GraphNode]
    edges: list[GraphEdge]


class Community(BaseModel):
    id: str
    label: str
    paper_count: int
    node_ids: list[str]
    dominant_categories: list[CategoryCount]


class GraphResult(BaseModel):
    mode: Literal["search", "paper"]
    center_id: str | None = None
    elements: GraphElements
    communities: list[Community]
    cache_hit: bool | None = None


class ErrorResponse(BaseModel):
    detail: str
