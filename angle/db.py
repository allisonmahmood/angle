import os

import psycopg
from gnews_io import Article
from psycopg.rows import class_row, dict_row
from psycopg.types.json import Jsonb
from pydantic import TypeAdapter

from .analysis import Analysis
from .models import AnalysisPage, RecentSearch, Search, SearchPage, SearchResult

ARTICLE = TypeAdapter(Article)


def connect():
    return psycopg.connect(os.environ["DATABASE_URL"])


def initialize():
    with connect() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS analyses (
                article_id text PRIMARY KEY,
                title text NOT NULL,
                source text NOT NULL,
                url text NOT NULL,
                summary text NOT NULL,
                sentiment text NOT NULL,
                created_at timestamptz NOT NULL DEFAULT now()
            );

            CREATE TABLE IF NOT EXISTS searches (
                id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                query text NOT NULL,
                created_at timestamptz NOT NULL DEFAULT now()
            );

            CREATE TABLE IF NOT EXISTS search_results (
                result_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                search_id bigint NOT NULL REFERENCES searches(id),
                article_id text NOT NULL,
                article jsonb NOT NULL,
                recommended boolean NOT NULL DEFAULT false
            );

            CREATE INDEX IF NOT EXISTS results_by_search ON search_results (search_id, result_id);
        """)

        # ALTER TABLE takes an exclusive lock even with IF NOT EXISTS. Only run
        # each migration once, so restarts don't wait for active readers.
        columns = db.execute("""
            SELECT table_name, column_name FROM information_schema.columns
            WHERE table_schema = current_schema()
              AND table_name IN ('analyses', 'search_results')
        """).fetchall()
        if ("search_results", "recommended") not in columns:
            db.execute("""
                ALTER TABLE search_results
                    ADD COLUMN IF NOT EXISTS recommended boolean NOT NULL DEFAULT false;
            """)
        if ("analyses", "id") not in columns:
            db.execute("""
                ALTER TABLE analyses ADD COLUMN IF NOT EXISTS id bigint GENERATED ALWAYS AS IDENTITY;
                CREATE UNIQUE INDEX IF NOT EXISTS analyses_by_id ON analyses (id);
                CREATE INDEX IF NOT EXISTS analyses_by_date ON analyses (created_at, id);
            """)


def save_search(
    query: str, articles: list[Article], recommended_index: int | None = None
) -> int:
    """Save the page in GNews order, including searches with no matches."""
    with connect() as db:
        (search_id,) = db.execute(
            "INSERT INTO searches (query) VALUES (%s) RETURNING id", (query,)
        ).fetchone()
        db.cursor().executemany(
            """
            INSERT INTO search_results (search_id, article_id, article, recommended)
            VALUES (%s, %s, %s, %s)
        """,
            [
                (
                    search_id,
                    article.id or article.url,
                    Jsonb(article, dumps=ARTICLE.dump_json),
                    index == recommended_index,
                )
                for index, article in enumerate(articles)
            ],
        )
        return search_id


def recent_searches(limit: int, before: int | None) -> SearchPage:
    with connect() as db:
        rows = (
            db.cursor(row_factory=class_row(RecentSearch))
            .execute(
                """
            SELECT id, query, created_at FROM searches
            WHERE (%(before)s::bigint IS NULL OR id < %(before)s)
            ORDER BY id DESC LIMIT %(count)s
        """,
                {"before": before, "count": limit + 1},
            )
            .fetchall()
        )
    searches = rows[:limit]
    next_before = searches[-1].id if len(rows) > limit else None
    return SearchPage(searches=searches, next_before=next_before)


# A result belongs to one search. An analysis is shared by every appearance of the article.
RESULTS = """
    SELECT r.result_id, r.article, r.recommended, to_jsonb(a) AS analysis
    FROM search_results r LEFT JOIN analyses a USING (article_id)
"""


def get_search(search_id: int) -> Search | None:
    with connect() as db:
        search = (
            db.cursor(row_factory=dict_row)
            .execute(
                "SELECT id, query, created_at FROM searches WHERE id = %s", (search_id,)
            )
            .fetchone()
        )
        if search is None:
            return None
        results = (
            db.cursor(row_factory=class_row(SearchResult))
            .execute(
                RESULTS + " WHERE search_id = %s ORDER BY recommended DESC, result_id",
                (search_id,),
            )
            .fetchall()
        )
        return Search(**search, results=results)


def lock_result(db: psycopg.Connection, result_id: int) -> SearchResult | None:
    # Two searches can contain the same article. Wait for any analysis in progress
    # before checking for its saved answer. Commit or rollback releases the lock.
    db.execute(
        """
        SELECT pg_advisory_xact_lock(hashtextextended(article_id, 0))
        FROM search_results WHERE result_id = %s
    """,
        (result_id,),
    )
    return (
        db.cursor(row_factory=class_row(SearchResult))
        .execute(RESULTS + " WHERE result_id = %s", (result_id,))
        .fetchone()
    )


def history(limit: int, before: int | None) -> AnalysisPage:
    # IDs assigned to legacy rows need not follow the original save order.
    with connect() as db, db.cursor(row_factory=dict_row) as cursor:
        cursor.execute(
            """
            SELECT id, article_id, title, source, url, summary, sentiment
            FROM analyses
            WHERE %(before)s::bigint IS NULL OR (created_at, id) < (
                SELECT created_at, id FROM analyses WHERE id = %(before)s
            )
            ORDER BY created_at DESC, id DESC LIMIT %(count)s
            """,
            {"before": before, "count": limit + 1},
        )
        rows = cursor.fetchall()
    analyses = [Analysis(**row) for row in rows[:limit]]
    next_before = rows[limit - 1]["id"] if len(rows) > limit else None
    return AnalysisPage(analyses=analyses, next_before=next_before)


def save(db: psycopg.Connection, result: Analysis):
    db.execute(
        """
        INSERT INTO analyses (article_id, title, source, url, summary, sentiment)
        VALUES (%(article_id)s, %(title)s, %(source)s, %(url)s, %(summary)s, %(sentiment)s)
        ON CONFLICT (article_id) DO NOTHING
    """,
        result.model_dump(),
    )
