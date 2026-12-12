"""Offline tests — parse the real captured freiepresse.de Atom
feed (5 entries) and three real article pages (paywalled
Vogtland, paywalled Chemnitz, free Kultur) plus synthetic
edge cases. Captured live 2026-12-12."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))

from freiepresse_mcp import domain as dom
from freiepresse_mcp import http as _http

FIXTURES = pathlib.Path(__file__).resolve().parent / "fixtures"


def _feed():
    return dom.parse_atom((FIXTURES / "feed.atom").read_text(encoding="utf-8"))


def _article(name, url):
    return dom.parse_article(
        (FIXTURES / name).read_text(encoding="utf-8"), url
    )


class TestFeed(unittest.TestCase):
    def test_feed_title_and_count(self):
        parsed = _feed()
        self.assertIn("Freie Presse", parsed["feed_title"])
        self.assertEqual(parsed["count"], 5)

    def test_first_item_shape(self):
        item = _feed()["items"][0]
        self.assertIn("Möglichmacherei", item["title"])
        self.assertTrue(item["link"].endswith("-artikel14514352"))
        self.assertNotIn("ref=", item["link"])  # tracking stripped
        self.assertEqual(item["section"], "vogtland")
        self.assertEqual(item["topics"], ["Oberes Vogtland"])
        self.assertEqual(item["author"], "Ronny Hager")
        self.assertIn("DYNIMG", item["image_url"])
        self.assertEqual(item["published"], "2026-12-12T10:00:00+00:00")
        self.assertFalse(item["paywalled"])

    def test_all_items_complete(self):
        for item in _feed()["items"]:
            self.assertTrue(item["title"])
            self.assertTrue(item["link"].startswith("https://www.freiepresse.de/"))
            self.assertTrue(item["description"])
            self.assertTrue(item["author"])
            self.assertTrue(item["topics"])
            self.assertTrue(item["image_url"])

    def test_topics_directory(self):
        topics = dom.topics_directory(_feed()["items"])
        names = [t["topic"] for t in topics]
        self.assertIn("Chemnitz", names)
        self.assertIn("Zwickau", names)
        self.assertTrue(all(t["count"] >= 1 for t in topics))

    def test_search(self):
        hits = dom.search_items(_feed()["items"], "chemnitz")
        self.assertGreaterEqual(len(hits), 1)
        with self.assertRaises(ValueError):
            dom.search_items(_feed()["items"], "  ")

    def test_filter_by_city_exact(self):
        hits = dom.filter_by_topic(_feed()["items"], "chemnitz")
        self.assertEqual(len(hits), 1)
        self.assertEqual(dom.filter_by_topic(_feed()["items"], "Chem"), [])

    def test_filter_by_author(self):
        hits = dom.filter_by_author(_feed()["items"], "hager")
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["author"], "Ronny Hager")

    def test_dedupe_sort_newest_first(self):
        items = _feed()["items"]
        merged = dom.dedupe_sort(items + items[:2])
        self.assertEqual(len(merged), 5)
        published = [i["published"] or "" for i in merged]
        self.assertEqual(published, sorted(published, reverse=True))

    def test_parse_atom_rejects_garbage(self):
        with self.assertRaises(ValueError):
            dom.parse_atom("<html>not a feed</html>")
        with self.assertRaises(ValueError):
            dom.parse_atom("not xml at all <<<")

    def test_section_feed_url(self):
        self.assertEqual(
            dom.section_feed_url("chemnitz"),
            "https://www.freiepresse.de/chemnitz/feed.atom",
        )
        self.assertEqual(
            dom.section_feed_url("Deutschland"),
            "https://www.freiepresse.de/nachrichten/deutschland/feed.atom",
        )
        with self.assertRaises(ValueError):
            dom.section_feed_url("sachsen")  # 302s live — not a section
        with self.assertRaises(ValueError):
            dom.section_feed_url("../../etc")

    def test_validate_limit(self):
        self.assertEqual(dom.validate_limit(1), 1)
        self.assertEqual(dom.validate_limit(40), 40)
        with self.assertRaises(ValueError):
            dom.validate_limit(0)
        with self.assertRaises(ValueError):
            dom.validate_limit(41)


class TestArticle(unittest.TestCase):
    def test_paywalled_article_sample_only(self):
        art = _article(
            "article-paywalled.html",
            "https://www.freiepresse.de/vogtland/oberes-vogtland/"
            "moeglichmacherei-artikel14514352",
        )
        self.assertIn("Möglichmacherei", art["title"])
        self.assertEqual(art["author"], "Ronny Hager")
        self.assertEqual(art["section"], "vogtland")
        self.assertTrue(art["paywalled"])
        self.assertTrue(art["teaser_only"])
        # Body is exactly the published shorttext sample.
        self.assertTrue(art["body"].startswith("In Adorf ist vielen"))
        self.assertTrue(art["body"].endswith("..."))
        self.assertLess(art["word_count"], 80)
        self.assertNotIn("6 Wochen gratis", art["body"])
        self.assertEqual(
            art["audio_url"],
            "https://www.freiepresse.de/articleAudioVersion/14514352.mp3",
        )

    def test_paywalled_chemnitz(self):
        art = _article(
            "article-chemnitz.html",
            "https://www.freiepresse.de/chemnitz/imbiss-artikel14517614",
        )
        self.assertEqual(art["author"], "Elisa Leimert-Röhlig")
        self.assertTrue(art["paywalled"])
        self.assertTrue(art["body"].startswith("Die Fritteuse dampft"))

    def test_free_article_full_body(self):
        art = _article(
            "article-free.html",
            "https://www.freiepresse.de/kultur/alben-artikel14518400",
        )
        self.assertIn("Grönemeyer", art["title"])
        self.assertFalse(art["paywalled"])
        self.assertFalse(art["teaser_only"])
        self.assertGreater(art["word_count"], 500)
        # <h2> subheadings kept as section lines.
        self.assertIn("Blondie: New-Wave-Ikonen", art["body"])
        # Teaser paragraph not repeated in the body.
        self.assertNotIn("Nach Jahren kehren Kruder", art["body"])
        # Agency author kept.
        self.assertIn("dpa", art["author"])

    def test_article_without_content_raises(self):
        with self.assertRaises(ValueError):
            dom.parse_article(
                "<html><body><h1>Leer</h1></body></html>",
                "https://www.freiepresse.de/chemnitz/x-artikel1",
            )


class TestHttpGuards(unittest.TestCase):
    def test_fetch_feed_refuses_unknown_url(self):
        with self.assertRaises(_http.FreiepresseError):
            _http.fetch_feed("https://www.freiepresse.de/rss/news")
        with self.assertRaises(_http.FreiepresseError):
            _http.fetch_feed("https://example.com/feed.atom")

    def test_fetch_article_refuses_non_articles(self):
        for url in (
            "https://www.freiepresse.de/",
            "https://www.freiepresse.de/feed.atom",
            "https://www.freiepresse.de/chemnitz",
            "https://example.com/chemnitz/x-artikel123",
            "https://www.freiepresse.de/chemnitz/x-artikel123#frag",
        ):
            with self.assertRaises(_http.FreiepresseError, msg=url):
                _http.fetch_article(url)


if __name__ == "__main__":
    unittest.main()
