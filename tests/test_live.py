"""Live tests — hit the real freiepresse.de Atom feeds and
article pages. Cautious: few requests.

Run:  pytest tests/test_live.py -v
Skip: pytest -m "not live"  (or set FREIEPRESSE_SKIP_LIVE=1)
"""
import json
import os
import pathlib
import sys
import unittest

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))

from freiepresse_mcp import server as srv

pytestmark = pytest.mark.live
SKIP = os.environ.get("FREIEPRESSE_SKIP_LIVE") == "1"


@pytest.mark.skipif(SKIP, reason="FREIEPRESSE_SKIP_LIVE=1")
class TestLive(unittest.TestCase):
    def test_latest_live(self):
        out = json.loads(srv.freiepresse_latest(limit=3))
        self.assertNotIn("error", out)
        self.assertGreaterEqual(out["count"], 1)
        self.assertTrue(all(i["title"] and i["link"] for i in out["items"]))
        self.assertTrue(all(
            i["link"].startswith("https://www.freiepresse.de/")
            for i in out["items"]
        ))
        self.assertTrue(all(i["image_url"] for i in out["items"]))
        self.assertTrue(all(i["topics"] for i in out["items"]))
        print(f"\nLIVE latest: {out['count']} items, first: {out['items'][0]['title']}")

    def test_by_section_live(self):
        out = json.loads(srv.freiepresse_by_section("chemnitz", limit=3))
        self.assertNotIn("error", out)
        self.assertGreaterEqual(out["count"], 1)
        print(f"\nLIVE section chemnitz: {out['count']} items")

    def test_by_section_invalid_live(self):
        out = json.loads(srv.freiepresse_by_section("sachsen", limit=3))
        self.assertIn("error", out)

    def test_topics_live(self):
        out = json.loads(srv.freiepresse_topics())
        self.assertNotIn("error", out)
        self.assertGreaterEqual(out["total_results"], 1)
        self.assertEqual(len(out["sections"]), 14)
        print(f"\nLIVE topics: {out['total_results']} topics, top: {out['topics'][:3]}")

    def test_by_city_live(self):
        topics = json.loads(srv.freiepresse_topics())
        self.assertNotIn("error", topics)
        city = topics["topics"][0]["topic"]
        out = json.loads(srv.freiepresse_by_city(city, limit=3))
        self.assertNotIn("error", out)
        self.assertGreaterEqual(out["count"], 1)
        print(f"\nLIVE by_city {city}: {out['count']} items")

    def test_search_live(self):
        # "chemnitz" matches section/topics/teasers, so it hits.
        out = json.loads(srv.freiepresse_search_news("chemnitz", limit=3))
        self.assertNotIn("error", out)
        self.assertGreaterEqual(out["total_results"], 1)
        print(f"\nLIVE search chemnitz: {out['total_results']} hits")

    def test_by_author_live(self):
        latest = json.loads(srv.freiepresse_latest(limit=40))
        self.assertNotIn("error", latest)
        authors = [i["author"] for i in latest["items"] if i["author"]]
        self.assertTrue(authors, "no authored items in the latest 40")
        out = json.loads(srv.freiepresse_by_author(authors[0], limit=3))
        self.assertNotIn("error", out)
        self.assertGreaterEqual(out["total_results"], 1)
        print(f"\nLIVE by_author {authors[0]}: {out['total_results']} hits")

    def test_get_article_live(self):
        latest = json.loads(srv.freiepresse_latest(limit=10))
        self.assertNotIn("error", latest)
        out = json.loads(
            srv.freiepresse_get_article(latest["items"][0]["link"])
        )
        self.assertNotIn("error", out)
        self.assertTrue(out["title"])
        self.assertGreater(out["word_count"], 10)
        # Local pieces are usually paywalled (sample only) —
        # either way the body must be real published text.
        print(
            f"\nLIVE article: {out['title'][:60]} — "
            f"{out['word_count']} words, paywalled={out['paywalled']}"
        )

    def test_health_live(self):
        out = json.loads(srv.freiepresse_health())
        self.assertEqual(out["status"], "ok")
        self.assertEqual(out["http_status"], 200)


if __name__ == "__main__":
    unittest.main()
