# Angle

Angle searches GNews, summarizes each article and labels the news it reports as positive, neutral or negative. It saves results in PostgreSQL so you can scroll through past analyses and reuse them when the same article turns up again.

## Local setup

1. Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and start PostgreSQL with an empty database.
2. Copy `.env.example` to `.env`. Add your GNews and OpenAI keys and the PostgreSQL connection URL.
3. Run `uv run reflex run` and open [localhost:3000](http://localhost:3000). Angle creates the table on startup.

Type a query and press Enter or click the arrow to fetch up to ten articles in English. Open **Past analyses** to see saved results.

Each new article uses one GPT-6 Luna Responses call for the summary and one Decisions call for sentiment. Both read the headline, description, and available excerpt.

Editing [prompts.toml](prompts.toml) affects new analyses only. Searches reuse saved results, so you may see older labels for the writer’s tone alongside newer labels for the news itself. See the [prompt comparison](agent/prompt-optimization/README.md) for the test results.

Try the API at [localhost:8000/docs](http://localhost:8000/docs). `POST /api/analyses?query=example` runs a search and `GET /api/analyses` returns the saved history.

## Python tooling

Install the recommended Ruff extension in Cursor or VS Code to format Python on save. Ruff skips scripts in `agent/`. To format the app manually, run `uv run ruff format angle rxconfig.py`.

Run `git config core.hooksPath .githooks` once per clone to enable the pre-commit hook. Ruff checks formatting and ty checks types on the staged versions of `angle/` and `rxconfig.py`. If formatting fails, format the file and stage your changes again.

## Railway

Railway deploys `main` automatically. Edit [railpack.json](railpack.json) to change the Node and Bun versions or the command that serves Reflex on Railway's `PORT`.

Keep the custom start command and `RAILPACK_PACKAGES` unset in Railway so the repo controls both. Set the health check to `/ping` and keep `DATABASE_URL`, `GNEWS_API_KEY`, `OPENAI_API_KEY` and `REFLEX_SECRET_KEY` in Railway.
