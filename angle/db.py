import os

import psycopg
from psycopg.rows import class_row

from .analysis import Analysis


def initialize():
    with psycopg.connect(os.environ["DATABASE_URL"]) as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS analyses (
                article_id text PRIMARY KEY,
                title text NOT NULL,
                source text NOT NULL,
                url text NOT NULL,
                summary text NOT NULL,
                sentiment text NOT NULL,
                created_at timestamptz NOT NULL DEFAULT now()
            )
        """)


def history() -> list[Analysis]:
    # Without the row type, ty assumes fetchall() returns tuples.
    with psycopg.Connection[Analysis].connect(
        os.environ["DATABASE_URL"], row_factory=class_row(Analysis)
    ) as db:
        return db.execute("""
            SELECT article_id, title, source, url, summary, sentiment
            FROM analyses ORDER BY created_at DESC
        """).fetchall()


def save(result: Analysis):
    with psycopg.connect(os.environ["DATABASE_URL"]) as db:
        db.execute(
            """
            INSERT INTO analyses (article_id, title, source, url, summary, sentiment)
            VALUES (%(article_id)s, %(title)s, %(source)s, %(url)s, %(summary)s, %(sentiment)s)
            ON CONFLICT (article_id) DO NOTHING
        """,
            result.model_dump(),
        )
