import logging
from contextlib import asynccontextmanager
from typing import Annotated

import psycopg
from fastapi import FastAPI, HTTPException, Path, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from gnews_io import BadRequestError, GNews, GNewsError, QuotaExceededError
from openai import OpenAI, OpenAIError
from pydantic import BaseModel

from . import db
from .analysis import Analysis, analyze, recommend
from .models import AnalysisPage, Search, SearchPage

Limit = Annotated[int, Query(ge=1, le=50)]
Before = Annotated[int | None, Query(gt=0, le=2**63 - 1)]
RowId = Annotated[int, Path(gt=0, le=2**63 - 1)]

QUERY_ERROR = "Enter a search term of 1 to 200 characters."


class ErrorResponse(BaseModel):
    detail: str

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.initialize()
    yield


ERROR = {"model": ErrorResponse}
api = FastAPI(title="Angle", lifespan=lifespan, responses={422: ERROR})


@api.exception_handler(RequestValidationError)
async def validation_error(request: Request, error: RequestValidationError):
    # FastAPI's default response includes the raw input for each invalid field.
    field = error.errors()[0]["loc"][-1]
    messages = {
        "query": QUERY_ERROR,
        "limit": "limit must be an integer from 1 to 50.",
        "before": "before must be a positive integer cursor.",
        "search_id": "search_id must be a positive integer.",
        "result_id": "result_id must be a positive integer.",
    }
    return JSONResponse(
        {"detail": messages.get(field, "Invalid request.")}, status_code=422
    )


@api.post(
    "/api/searches", status_code=201, responses={400: ERROR, 429: ERROR, 502: ERROR}
)
def create_search(query: str) -> Search:
    query = query.strip()
    if not 1 <= len(query) <= 200 or "\x00" in query:
        raise HTTPException(422, QUERY_ERROR)
    try:
        page = GNews(max_retries=0).search(query, lang="en", max=10)
    except BadRequestError as error:
        raise HTTPException(400, "GNews couldn't parse this search.") from error
    except QuotaExceededError as error:
        raise HTTPException(
            429, "The daily GNews search limit has been reached."
        ) from error
    except GNewsError as error:
        raise HTTPException(502, "GNews is unavailable. Try again later.") from error

    recommended_position = None
    if len(page.articles) > 1:
        try:
            with OpenAI(timeout=2, max_retries=0) as client:
                recommended_position = recommend(client, query, page.articles)
        except (OpenAIError, OSError, ValueError) as error:
            logger.warning("Skipping article recommendation (%s)", type(error).__name__)

    search_id = db.save_search(query, page.articles, recommended_position)
    return get_search(search_id)


@api.get("/api/searches", responses={503: ERROR})
def recent_searches(limit: Limit = 5, before: Before = None) -> SearchPage:
    try:
        return db.recent_searches(limit, before)
    except psycopg.Error as error:
        raise HTTPException(503, "Couldn't load recent searches. Try again.") from error


@api.get("/api/searches/{search_id}", responses={404: ERROR})
def get_search(search_id: RowId) -> Search:
    search = db.get_search(search_id)
    if search is None:
        raise HTTPException(404, "Search not found.")
    return search


@api.post("/api/results/{result_id}/analysis", responses={404: ERROR, 502: ERROR})
def analyze_result(result_id: RowId) -> Analysis:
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
            raise HTTPException(
                502, "Luna couldn't analyze this article. Try again."
            ) from error
        db.save(conn, analysis)
        return analysis


@api.get("/api/analyses", responses={503: ERROR})
def history(limit: Limit = 5, before: Before = None) -> AnalysisPage:
    try:
        return db.history(limit, before)
    except psycopg.Error as error:
        raise HTTPException(503, "Couldn't load past analyses. Try again.") from error
