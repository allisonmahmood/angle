from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query
from gnews_io import BadRequestError, GNews, GNewsError, QuotaExceededError
from openai import OpenAI, OpenAIError

from . import db
from .analysis import Analysis, analyze
from .models import Search, SearchPage


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.initialize()
    yield


api = FastAPI(title="Angle", lifespan=lifespan)


@api.post("/api/searches", status_code=201)
def create_search(query: str) -> Search:
    query = query.strip()
    if not 1 <= len(query) <= 200:
        raise HTTPException(422, "Enter a search term of 1 to 200 characters.")
    try:
        page = GNews(max_retries=0).search(query, lang="en", max=10)
    except BadRequestError as error:
        raise HTTPException(400, "GNews couldn't parse this search.") from error
    except QuotaExceededError as error:
        raise HTTPException(429, "The daily GNews search limit has been reached.") from error
    except GNewsError as error:
        raise HTTPException(502, "GNews is unavailable. Try again later.") from error
    search_id = db.save_search(query, page.articles)
    return get_search(search_id)


@api.get("/api/searches")
def recent_searches(
    limit: Annotated[int, Query(ge=1, le=50)] = 5,
    before: Annotated[int | None, Query(gt=0, le=2**63 - 1)] = None,
) -> SearchPage:
    return db.recent_searches(limit, before)


@api.get("/api/searches/{search_id}")
def get_search(search_id: int) -> Search:
    search = db.get_search(search_id)
    if search is None:
        raise HTTPException(404, "Search not found.")
    return search


@api.post("/api/results/{result_id}/analysis")
def analyze_result(result_id: int) -> Analysis:
    with db.connect() as conn:
        result = db.lock_result(conn, result_id)
        if result is None:
            raise HTTPException(404, "Article not found.")
        if result.analysis is not None:
            return result.analysis

        try:
            with OpenAI() as client:
                analysis = analyze(client, result.article)
        except (OpenAIError, ValueError) as error:
            raise HTTPException(502, "Luna couldn't analyze this article. Try again.") from error
        db.save(conn, analysis)
        return analysis


@api.get("/api/analyses")
def history() -> list[Analysis]:
    return db.history()


# Only the existing Reflex page still uses batch analysis.
def search(query: str) -> list[Analysis]:
    page = GNews(max_retries=0).search(query, lang="en", max=10)
    saved = {item.article_id: item for item in db.history()}
    results = []
    with OpenAI() as client:
        for article in page.articles:
            key = article.id or article.url
            if key not in saved:
                saved[key] = analyze(client, article)
                with db.connect() as conn:
                    db.save(conn, saved[key])
            results.append(saved[key])
    return results
