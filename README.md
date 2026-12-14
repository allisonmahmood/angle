# Angle

Search GNews and pick the articles you want Luna to summarize and label as positive, neutral or negative. Angle saves searches, articles and analyses in PostgreSQL so you can pick up where you left off.

## Local setup

1. Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and start PostgreSQL with an empty database.
2. Copy `.env.example` to `.env`. Add your GNews and OpenAI keys and the PostgreSQL connection URL.
3. Run `uv run reflex run` and open [localhost:3000](http://localhost:3000). Angle creates the tables on startup.

Type a query and press Enter or click the arrow to fetch up to ten articles in English. Each new result shows the description from GNews. Click the article or **Analyze** to replace the description with a summary and sentiment.

When a search returns at least two articles, Angle makes one Luna Decisions call with the query, headlines and descriptions. The **Recommended** article appears first. The remaining articles keep their GNews order. If Luna is unavailable, the results still appear. The suggestion stays with the saved search.

Click the Angle logo to return home. Reopen a recent search without spending API quota, or choose **Past analyses** to read saved summaries. Both lists show five entries at a time. Choose **Show more** for older entries. Everyone using the app shares the same history.

Each new analysis uses one GPT-6 Luna Responses call for the summary and one Decisions call for sentiment. Both read the headline, description, and available excerpt.

Editing [prompts.toml](prompts.toml) affects new recommendations and analyses. Saved results keep their original labels. See the tests for [recommendations](agent/article-ranking/README.md) and [summaries and sentiment](agent/prompt-optimization/README.md).

## Search API

Try it at [localhost:8000/docs](http://localhost:8000/docs). The Reflex page calls the same Python functions as these endpoints.

| Request | What happens |
| --- | --- |
| `POST /api/searches?query=night%20train` | Make one GNews request and save the term and up to ten results. Return the recommended article first when available. Each result includes a `result_id`, the article, a `recommended` flag and any existing analysis. |
| `POST /api/results/{result_id}/analysis` | Analyze the selected article or return its saved analysis. |
| `GET /api/searches` | List recent searches in `searches`. |
| `GET /api/searches/{search_id}` | Reopen a search with its saved articles and analyses without using API quota. |
| `GET /api/analyses` | List saved analyses in `analyses`, including those from before Angle recorded search terms. |

Both lists return an object with the entries, newest first, and a `next_before` cursor. Set `limit` to 1–50 entries (default 5). Pass the cursor back as `before` on the same endpoint, for example `GET /api/analyses?limit=5&before=42`. Stop when `next_before` is `null`.

On startup, Angle assigns numeric IDs to existing analyses. It uses these IDs to break ties between analyses saved at the same time.

Invalid parameters return HTTP 422. Validation errors and other handled API errors use the same JSON shape, with a single message and no submitted values. For example, `GET /api/analyses?limit=0` returns `{"detail":"limit must be an integer from 1 to 50."}`.

## Python tooling

Install the recommended Ruff extension in Cursor or VS Code to format Python on save. To format manually, run `uv run ruff format`.

Run `git config core.hooksPath .githooks` once per clone to enable the pre-commit hook. Ruff checks formatting and ty checks types on staged Python code. Both skip `agent/`. If formatting fails, format the file and stage your changes again.

## Railway

Railway deploys `main` automatically. Edit [railpack.json](railpack.json) to change the Node and Bun versions or the command that serves Reflex on Railway's `PORT`.

Keep the custom start command and `RAILPACK_PACKAGES` unset in Railway so the repo controls both. Set the health check to `/ping` and keep `DATABASE_URL`, `GNEWS_API_KEY`, `OPENAI_API_KEY` and `REFLEX_SECRET_KEY` in Railway.
