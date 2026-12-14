# How an article gets analyzed

On December 14, 2026, we searched for `British Foreign Office` once. GNews found **920 matches and returned 10 articles**. We analyzed all 10 to test the APIs.

## 1. Search GNews

```python
from gnews_io import GNews

page = GNews(max_retries=0).search("British Foreign Office", lang="en", max=10)
```

[Search](https://docs.gnews.io/endpoints/search-endpoint) accepts up to 200 characters. The [free plan](https://gnews.io/pricing) allows 100 requests a day, up to 10 articles per request, and delays news by 12 hours. Fetching another page costs another request.

- The [JSON response](https://docs.gnews.io/json-response) has `totalArticles`, `articles` and sometimes `information` with plan notices. In Python, use `page.total_articles` for the match count and `len(page.articles)` for the page size.
- Each article has `id`, `title`, `description`, `content`, `url`, `image`, `publishedAt`, `lang` and `source`. A source has `id`, `name`, `url` and `country`. The client parses `publishedAt` as `published_at`, a UTC datetime.
- Free content stops at 250 characters with a suffix like `... [2675 chars]`. Remove that suffix before analysis. Keep the original URL so readers can check the full story.

## 2. Ask Luna twice

Both requests use `gpt-6-luna` and receive the same original headline, description and excerpt. The summary never goes into the sentiment prompt.

**Summary.** The saved sample used [structured output](https://developers.openai.com/api/docs/guides/structured-outputs) with a single `summary` field. Angle asks for the sentence directly and reads `client.responses.create(...).output_text`.

**Sentiment.** The saved sample asked [Decisions](https://developers.openai.com/api/docs/guides/decisions) about the writer’s tone. Angle now [classifies the main development](../prompt-optimization/README.md), so a matter-of-fact report of a setback can be negative. The example below comes from WTOP’s original `answers[0]`.

```json
{
  "type": "choice",
  "name": "sentiment",
  "choice": "negative",
  "confidence": 0.52,
  "probabilities": [
    {"value": "positive", "probability": 0.0},
    {"value": "neutral", "probability": 0.32},
    {"value": "negative", "probability": 0.68}
  ]
}
```

Use `choice` as the label. The winning probability and the separate confidence score mean different things. No threshold was applied. A refusal or a missing output is a failed analysis.

## 3. Reuse the sample

[Ten saved results](british-foreign-office.json) include the query, article IDs, source links, summaries and scores in search order. Five came back neutral, four negative and one positive. This is a test of the APIs, not a measure of public opinion.

- The first result was off topic. The ninth excerpt contained community guidelines.
- The tenth URL points to a different story. Luna also supplied a name absent from the input. That name is omitted in the shared copy. Treat the summaries as model output, not verified reporting.

The original capture stays in the ignored `results/british-foreign-office/` folder. Read `articles.json` for joined rows, `search.json` and `gnews.json` for the search, or each article ID's `responses.json` and `decisions.json` for the full requests and replies. The local PostgreSQL copy is in `samples.searches` and `samples.articles`, separate from app history. Reading either copy uses no API quota.
