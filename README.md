# Angle

Search GNews and pick the articles you want Luna to summarize and label as positive, neutral or negative. Angle saves searches, articles and analyses in PostgreSQL so you can pick up where you left off.

## Local setup

1. Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and start PostgreSQL with an empty database.
2. Copy `.env.example` to `.env`. Add your GNews and OpenAI keys and the PostgreSQL connection URL.
3. Run `uv run reflex run` and open [localhost:3000](http://localhost:3000). Angle creates the tables on startup.

Type a query and press Enter or click the arrow to fetch up to ten articles in English. Each new result shows the description from GNews. Click the article or **Analyze** to replace the description with a summary and sentiment.

Click the Angle logo to return home. Reopen a recent search without spending API quota, or choose **Show more** to see older searches. **Past analyses** lists every saved analysis. Everyone using the app shares the same history.

Each new analysis uses one GPT-6 Luna Responses call for the summary and one Decisions call for sentiment. Both read the headline, description, and available excerpt.

Editing [prompts.toml](prompts.toml) affects new analyses only. Searches reuse saved results, so you may see older labels for the writer’s tone alongside newer labels for the news itself. See the [prompt comparison](agent/prompt-optimization/README.md) for the test results.

## Search API

Try it at [localhost:8000/docs](http://localhost:8000/docs). The Reflex page calls the same Python functions as these endpoints.

| Request | What happens |
| --- | --- |
| `POST /api/searches?query=night%20train` | Make one GNews request and save the term and up to ten results in order. Each result includes a `result_id`, the article and any existing analysis. |
| `POST /api/results/{result_id}/analysis` | Analyze the selected article or return its saved analysis. |
| `GET /api/searches` | List the five most recent searches. Pass `next_before` as `before` to get older searches. A null cursor means there are no more pages. |
| `GET /api/searches/{search_id}` | Reopen a search with its saved articles and analyses without using API quota. |
| `GET /api/analyses` | List saved analyses, including those from before Angle recorded search terms. |

## Python tooling

Install the recommended Ruff extension in Cursor or VS Code to format Python on save. To format manually, run `uv run ruff format`.

Run `git config core.hooksPath .githooks` once per clone to enable the pre-commit hook. Ruff checks formatting and ty checks types on staged Python code. Both skip `agent/`. If formatting fails, format the file and stage your changes again.

## Railway

Railway deploys `main` automatically. Edit [railpack.json](railpack.json) to change the Node and Bun versions or the command that serves Reflex on Railway's `PORT`.

Keep the custom start command and `RAILPACK_PACKAGES` unset in Railway so the repo controls both. Set the health check to `/ping` and keep `DATABASE_URL`, `GNEWS_API_KEY`, `OPENAI_API_KEY` and `REFLEX_SECRET_KEY` in Railway.
