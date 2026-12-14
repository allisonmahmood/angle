from datetime import datetime

from gnews_io import Article
from pydantic import BaseModel

from .analysis import Analysis


class SearchResult(BaseModel):
    result_id: int
    article: Article
    recommended: bool
    analysis: Analysis | None


class RecentSearch(BaseModel):
    id: int
    query: str
    created_at: datetime


class Search(RecentSearch):
    results: list[SearchResult]


class SearchPage(BaseModel):
    searches: list[RecentSearch]
    next_before: int | None


class AnalysisPage(BaseModel):
    analyses: list[Analysis]
    next_before: int | None
