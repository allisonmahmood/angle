from contextlib import asynccontextmanager

from fastapi import FastAPI
from gnews_io import GNews
from openai import OpenAI

from . import db
from .analysis import Analysis, analyze


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.initialize()
    yield


api = FastAPI(title="Angle", lifespan=lifespan)


@api.get("/api/analyses")
def history() -> list[Analysis]:
    return db.history()


@api.post("/api/analyses")
def search(query: str) -> list[Analysis]:
    page = GNews(max_retries=0).search(query, lang="en", max=10)
    saved = {item.article_id: item for item in db.history()}
    results = []
    with OpenAI() as client:
        for article in page.articles:
            key = article.id or article.url
            if key not in saved:
                saved[key] = analyze(client, article)
                db.save(saved[key])
            results.append(saved[key])
    return results
