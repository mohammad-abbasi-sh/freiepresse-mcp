"""MCP server: unofficial read-only access to freiepresse.de
(Freie Presse — the largest daily newspaper in East Germany,
Chemnitz / Erzgebirge / Vogtland / Zwickau) via its official
Atom feeds (no key, no login) and article pages."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone

from mcp.server.fastmcp import FastMCP

from . import domain as _dom
from . import http as _http

INSTRUCTIONS = """\
Unofficial read-only MCP server for freiepresse.de (Freie
Presse — the largest daily newspaper in East Germany, for
Chemnitz, the Erzgebirge, Mittelsachsen, the Vogtland and
Zwickau) via its official Atom feeds (no key, no login) and
article pages. The latest news (the main feed, 50 entries,
newest first), news by section (14 verified section feeds,
30 entries each: chemnitz, erzgebirge, mittelsachsen,
vogtland, zwickau, kultur, sport, ratgeber, meinungen,
wissenschaft, nachrichten/deutschland, nachrichten/welt,
nachrichten/panorama, nachrichten/wirtschaft), news by city
(the feed <category> place values: Chemnitz, Freiberg,
Flöha, Plauen, Zwickau, ...), keyword search across the main
feed (title + teaser + section + topics + author), news by
author, the cities/topics directory with counts, and article
text. Feed entries carry an author (50/50 sampled), a city
category, an image (media:content, www.freiepresse.de/DYNIMG)
and a teaser; they carry no paywall flag. Article honesty:
most local pieces are paywalled (JSON-LD
isAccessibleForFree=false) — the page then exposes only the
teaser plus the first body paragraph as a truncated sample,
returned with paywalled=true and teaser_only=true, never
fabricated text. Free articles (isAccessibleForFree=true)
return the full body from #artikel-content (<p> text plus
<h2> subheadings). Every article also reports its audio
version URL (/articleAudioVersion/<id>.mp3). Built by
Mohammad Abbasi (mohammad-abbasi-sh) — https://almanibama.ir
· https://mabbasi.ir — Germany MCP factory.\
"""


_SOURCE = "freiepresse.de"
_DISCLAIMER = "Unofficial read-only data from freiepresse.de's public Atom feeds and article pages; verify on the site before acting on it."


def _envelope() -> dict:
    return {
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "source": _SOURCE,
        "disclaimer": _DISCLAIMER,
    }


def _ok(payload: dict) -> str:
    return json.dumps({**_envelope(), **payload}, ensure_ascii=False)


def _err(e: Exception) -> str:
    return _ok({"error": str(e)})


mcp = FastMCP("freiepresse-mcp", instructions=INSTRUCTIONS)


def _feed_items(url: str) -> dict:
    parsed = _dom.parse_atom(_http.fetch_feed(url))
    merged = _dom.dedupe_sort(parsed["items"])
    return {
        "feed_title": parsed["feed_title"],
        "total_results": len(merged),
        "items": merged,
    }


def _feed_page(url: str, limit: int) -> dict:
    data = _feed_items(url)
    return {
        "feed_title": data["feed_title"],
        "total_results": data["total_results"],
        "count": min(limit, data["total_results"]),
        "items": data["items"][:limit],
    }


def _main_items() -> list:
    return _feed_items(_dom.MAIN_FEED)["items"]


@mcp.tool()
def freiepresse_latest(limit: int = 10) -> str:
    """Top freiepresse.de news (the official Atom feed, 50
    entries, newest first). limit: 1..40 (default 10). Every
    item carries a title, a per-article link for
    freiepresse_get_article, a teaser, the section (from the
    link path: chemnitz, vogtland, zwickau, mittelsachsen,
    sport, ...), the topics (the feed <category> city/place:
    Chemnitz, Freiberg, Flöha, Plauen, ...), the author, an
    image URL and publish time."""
    try:
        lim = _dom.validate_limit(limit)
        out = _feed_page(_dom.MAIN_FEED, lim)
    except (_http.FreiepresseError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def freiepresse_by_section(section: str, limit: int = 10) -> str:
    """Latest freiepresse.de news from one section feed (30
    entries each). section: "chemnitz", "erzgebirge",
    "mittelsachsen", "vogtland", "zwickau", "kultur", "sport",
    "ratgeber", "meinungen", "wissenschaft",
    "nachrichten/deutschland", "nachrichten/welt",
    "nachrichten/panorama" or "nachrichten/wirtschaft" (the
    display names "Deutschland", "Welt", ... also work).
    limit: 1..40 (default 10). Newest first. Same item shape
    as freiepresse_latest."""
    try:
        lim = _dom.validate_limit(limit)
        url = _dom.section_feed_url(section)
        out = _feed_page(url, lim)
        out["section"] = section.strip()
    except (_http.FreiepresseError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def freiepresse_by_city(city: str, limit: int = 10) -> str:
    """Latest freiepresse.de news about one city/place (the
    feed <category> values in the main feed). city: e.g.
    "Chemnitz", "Freiberg", "Flöha", "Plauen" or "Zwickau"
    (exact match, case-insensitive — use freiepresse_topics
    for the full list with counts). limit: 1..40 (default
    10). Newest first. Same item shape as freiepresse_latest."""
    try:
        if not (city or "").strip():
            return _ok({"error": "city must not be empty"})
        lim = _dom.validate_limit(limit)
        found = _dom.filter_by_topic(_main_items(), city.strip())
        out = {
            "city": city.strip(),
            "total_results": len(found),
            "count": min(lim, len(found)),
            "items": found[:lim],
        }
    except (_http.FreiepresseError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def freiepresse_search_news(query: str, limit: int = 10) -> str:
    """Search freiepresse.de news by keyword (title + teaser +
    section + topics + author) across the official main Atom
    feed (50 entries). query: free text, e.g. "Chemnitz" or
    "Erzgebirge". limit: 1..40 (default 10). Newest first,
    de-duplicated by link."""
    try:
        if not (query or "").strip():
            return _ok({"error": "query must not be empty"})
        lim = _dom.validate_limit(limit)
        found = _dom.search_items(_main_items(), query.strip())
        out = {
            "query": query.strip(),
            "total_results": len(found),
            "count": min(lim, len(found)),
            "items": found[:lim],
        }
    except (_http.FreiepresseError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def freiepresse_by_author(author: str, limit: int = 10) -> str:
    """Latest freiepresse.de news by one author (the Atom
    author field) across the official main feed (50 entries).
    author: free text, e.g. "Heike Hubricht" (substring
    match, case-insensitive). limit: 1..40 (default 10).
    Newest first, de-duplicated by link."""
    try:
        if not (author or "").strip():
            return _ok({"error": "author must not be empty"})
        lim = _dom.validate_limit(limit)
        found = _dom.filter_by_author(_main_items(), author.strip())
        out = {
            "author": author.strip(),
            "total_results": len(found),
            "count": min(lim, len(found)),
            "items": found[:lim],
        }
    except (_http.FreiepresseError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def freiepresse_topics() -> str:
    """The freiepresse.de cities/topics (the feed <category>
    place values) with their item counts in the main feed,
    most frequent first — Chemnitz, Freiberg, Flöha, Plauen,
    Zwickau, ... — plus the 14 section feeds available to
    freiepresse_by_section. Use freiepresse_by_city to read
    one city's stories."""
    try:
        topics = _dom.topics_directory(_main_items())
        out = {
            "total_results": len(topics),
            "count": len(topics),
            "topics": topics,
            "sections": [
                {"section": slug, "name": name}
                for slug, name in _dom.SECTIONS.items()
            ],
        }
    except (_http.FreiepresseError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def freiepresse_get_article(url: str) -> str:
    """Text of one freiepresse.de article page. url: a
    freiepresse.de article URL, e.g. from freiepresse_latest
    (/chemnitz/<slug>-artikel<digits>). Returns title, publish
    time, author, section, body text, word count and the
    audio version URL. Honesty: most local pieces are
    paywalled (JSON-LD isAccessibleForFree=false) — then
    paywalled=true, teaser_only=true and body is only the
    published first-paragraph sample (truncated with "..."),
    never fabricated text. Free articles return the full
    body (<p> text plus <h2> subheadings from
    #artikel-content). Feed URLs, the home page and off-site
    links are refused."""
    try:
        if not (url or "").strip():
            return _ok({"error": "url must not be empty"})
        url = url.strip()
        article = _dom.parse_article(_http.fetch_article(url), url)
        note = ""
        if article["paywalled"]:
            note = (
                "This article is paywalled: the body below is "
                "only the published first-paragraph sample, "
                "the full text is not available."
            )
        out = {
            "url": url,
            "title": article["title"],
            "author": article["author"],
            "published": article["published"],
            "section": article["section"],
            "kind": article["kind"],
            "teaser_only": article["teaser_only"],
            "paywalled": article["paywalled"],
            "word_count": article["word_count"],
            "body": article["body"],
            "description": article["description"],
            "audio_url": article["audio_url"],
            "note": note,
        }
    except (_http.FreiepresseError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def freiepresse_health() -> str:
    """Check whether the freiepresse.de Atom feed is reachable
    right now.

    Returns status ok (HTTP 200), blocked (HTTP 403/429 — bot
    wall or rate limit) or error, plus the HTTP status and
    the probed URL. One polite request; it does not fetch
    any listings."""
    return _ok(_http.health_check())


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    sys.exit(main())
