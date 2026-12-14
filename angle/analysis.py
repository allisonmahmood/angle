import re
import tomllib
from pathlib import Path
from typing import Literal, get_args

from gnews_io import Article
from openai import OpenAI
from pydantic import BaseModel

MODEL = "gpt-6-luna"
PROMPTS_FILE = Path(__file__).resolve().parent.parent / "prompts.toml"

Sentiment = Literal["positive", "neutral", "negative"]
SENTIMENTS: tuple[Sentiment, ...] = get_args(Sentiment)


class Analysis(BaseModel):
    article_id: str
    title: str
    source: str
    url: str
    summary: str
    sentiment: Sentiment


def analyze(client: OpenAI, article: Article) -> Analysis:
    """Give both Luna calls the same original text, without GNews's truncation marker."""
    with PROMPTS_FILE.open("rb") as file:
        prompts = tomllib.load(file)

    excerpt = re.sub(r"\.\.\. \[\d+ chars\]$", "", article.content or "")
    text = (
        f"Headline: {article.title}\n"
        f"Description: {article.description or ''}\n"
        f"Excerpt: {excerpt}"
    )

    summary = client.responses.create(
        model=MODEL,
        input=text,
        instructions=prompts["summary"].strip(),
        reasoning={"effort": "none"},
        store=False,
    ).output_text.strip()

    sentiment = client.decisions.create(
        model=MODEL,
        input=text,
        questions=[
            {
                "type": "choice",
                "name": "sentiment",
                "instructions": prompts["sentiment"].strip(),
                "choices": [{"value": label} for label in SENTIMENTS],
            }
        ],
    ).answers[0]

    if not summary or sentiment.type != "choice" or sentiment.choice not in SENTIMENTS:
        raise ValueError("Luna could not analyze the article.")

    return Analysis(
        article_id=article.id or article.url,
        title=article.title,
        source=article.source.name,
        url=article.url,
        summary=summary,
        sentiment=sentiment.choice,
    )
