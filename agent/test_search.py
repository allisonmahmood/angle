"""Run with TEST_DATABASE_URL set to a local test DB: uv run python -m unittest agent.test_search."""

import json
import os
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from uuid import uuid4

import psycopg
from fastapi.testclient import TestClient
from gnews_io import ArticlesResponse, QuotaExceededError
from psycopg.conninfo import make_conninfo

from angle.api import api

PAGES = json.loads((Path(__file__).parent / "mock-data/fermy.json").read_text())


class SearchTests(unittest.TestCase):
    def setUp(self):
        # Give each test its own tables, even when reusing the same test database.
        url = os.environ["TEST_DATABASE_URL"]
        schema = "test_" + uuid4().hex
        db = self.enterContext(psycopg.connect(url, autocommit=True))
        db.execute(f"CREATE SCHEMA {schema}")
        self.addCleanup(db.execute, f"DROP SCHEMA {schema} CASCADE")
        test_url = make_conninfo(url, options=f"-c search_path={schema}")
        self.enterContext(patch.dict(os.environ, DATABASE_URL=test_url))

        self.http = self.enterContext(TestClient(api))
        self.news = self.enterContext(patch("angle.api.GNews")).return_value.search
        self.news.return_value = ArticlesResponse._from_json(PAGES["night train"])
        self.openai = self.enterContext(patch("angle.api.OpenAI"))

    def search(self, query="night train"):
        response = self.http.post("/api/searches", params={"query": query})
        self.assertEqual(response.status_code, 201)
        return response.json()

    def test_only_selected_articles_use_luna(self):
        page = self.search()
        self.news.assert_called_once_with("night train", lang="en", max=10)
        self.openai.assert_not_called()
        titles = [item["article"]["title"] for item in page["results"]]
        self.assertEqual(titles, [a["title"] for a in PAGES["night train"]["articles"]])
        self.assertTrue(all(item["analysis"] is None for item in page["results"]))

        luna = self.openai.return_value.__enter__.return_value
        luna.responses.create.return_value.output_text = "A new train."
        decision = luna.decisions.create.return_value
        decision.answers = [Mock(type="choice", choice="positive")]
        selected = page["results"][1]
        url = f"/api/results/{selected['result_id']}/analysis"
        result = self.http.post(url).json()
        self.assertEqual(result["summary"], "A new train.")
        self.assertEqual(result["sentiment"], "positive")
        self.assertEqual(self.http.post(url).json(), result)
        self.assertEqual(self.http.get("/api/analyses").json(), [result])

        saved = self.http.get(f"/api/searches/{page['id']}").json()
        self.assertIsNone(saved["results"][0]["analysis"])
        self.assertEqual(saved["results"][1]["analysis"]["sentiment"], "positive")
        self.news.assert_called_once()
        repeated = self.search()
        self.assertNotEqual(page["id"], repeated["id"])
        self.assertEqual(repeated["results"][1]["analysis"], result)
        luna.responses.create.assert_called_once()
        luna.decisions.create.assert_called_once()
        text = luna.responses.create.call_args.kwargs["input"]
        self.assertIn(selected["article"]["title"], text)
        self.assertEqual(luna.decisions.create.call_args.kwargs["input"], text)

    def test_history_pages_stay_stable_when_new_searches_arrive(self):
        self.news.return_value = ArticlesResponse(total_articles=0, articles=[], raw={})
        for term in ("one", "two", "three"):
            self.search(term)
        first = self.http.get("/api/searches?limit=2").json()
        self.assertEqual([s["query"] for s in first["searches"]], ["three", "two"])
        self.search("four")
        last = self.http.get("/api/searches", params={"before": first["next_before"]}).json()
        self.assertEqual([s["query"] for s in last["searches"]], ["one"])
        self.assertIsNone(last["next_before"])
        self.openai.assert_not_called()

    def test_invalid_requests_use_no_quota(self):
        self.assertEqual(self.http.post("/api/searches?query=%20").status_code, 422)
        self.assertEqual(self.http.get("/api/searches?limit=0").status_code, 422)
        self.assertEqual(self.http.get(f"/api/searches?before={2**63}").status_code, 422)
        self.assertEqual(self.http.get("/api/searches/999").status_code, 404)
        self.assertEqual(self.http.post("/api/results/999/analysis").status_code, 404)
        self.news.assert_not_called()
        self.openai.assert_not_called()

    def test_quota_error_leaves_history_available(self):
        page = self.search()
        self.news.side_effect = QuotaExceededError("Limit reached")
        self.assertEqual(self.http.post("/api/searches?query=another").status_code, 429)
        self.assertEqual(self.http.get(f"/api/searches/{page['id']}").json(), page)
        self.assertEqual(len(self.http.get("/api/searches").json()["searches"]), 1)
        self.openai.assert_not_called()
