"""Domain logic: shape freiepresse.de's official Atom feeds and
article pages into compact dicts (stdlib only).

Data source: the official Freie Presse Atom feeds (no key, no
login) — main feed https://www.freiepresse.de/feed.atom (50
entries, newest first, verified live 2026-12-12; /rss/news
301-redirects to it, /rss/ serves the homepage HTML) plus 14
section feeds at https://www.freiepresse.de/<section>/feed.atom
(30 entries each, verified live 2026-12-12: chemnitz,
erzgebirge, mittelsachsen, vogtland, zwickau, kultur, sport,
ratgeber, meinungen, wissenschaft, nachrichten/deutschland,
nachrichten/welt, nachrichten/panorama,
nachrichten/wirtschaft; sachsen and wohin 302-redirect and are
NOT sections) — plus article pages.

Feed shape (verified live 2026-12-12): Atom entries carry a
title, a link with a ?ref=rss-fp-latest tracking param (stripped
here), published/updated timestamps (Europe/Berlin offset), an
author name (50/50 in the main feed), one <category term> (the
city/place: Chemnitz, Freiberg, Flöha, Plauen, Zwickau, ...),
media:content + media:thumbnail images (www.freiepresse.de/
DYNIMG/...) and an HTML summary (thumbnail <a><img> + teaser
text ending in "..."). The feed carries NO paywall flag.

Article pages (verified live 2026-12-12 on 5 samples):
- Separate JSON-LD blocks: BreadcrumbList, NewsMediaOrganization,
  WebSite, WebPage, Person (the author, @id ...#person) and
  NewsArticle (headline, description = teaser, datePublished,
  isAccessibleForFree, keywords, author as @id references,
  articleSection list; NO articleBody).
- The body lives in <div id="artikel-content"
  class="article__text behind-paywall"> (the class is present
  on free articles too). Its first <p class="bold"> is the
  teaser. On PAYWALLED articles (isAccessibleForFree=false,
  3/5 samples — all local Chemnitz/Vogtland/Zwickau pieces) the
  only further text is <div class="article__shorttext">: the
  first body paragraph, truncated with "...", followed by the
  "6 Wochen gratis lesen" subscription offer. On FREE articles
  (isAccessibleForFree=true, 2/5 samples — a Deutschland
  newsblog and a Kultur piece with 17 paragraphs / 6,382 chars
  + 15 <h2> subheadings) the full body is the <p>/<h2> sequence
  inside #artikel-content, bounded by the newsletter block /
  article recommendations.
- Paywall honesty: a paywalled article returns paywalled=true,
  teaser_only=true and body = the shorttext sample exactly as
  published (truncated, "..." kept) — never fabricated text.
- Article URLs end in -artikel<digits> (no .html), e.g.
  /chemnitz/<slug>-artikel14517614. An audio version exists at
  /articleAudioVersion/<id>.mp3 (linked in the page player);
  it is reported as audio_url, never fetched.
- Fixture hygiene: the recorded feed and article pages were
  grepped for API keys (AIza... and similar) before commit —
  clean; no test depends on key strings. Scripts (except
  JSON-LD), styles and inline SVG were stripped from the
  article fixtures to keep them reviewable.
"""
from __future__ import annotations

import html
import json
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

BASE = "https://www.freiepresse.de"
MAIN_FEED = f"{BASE}/feed.atom"
BERLIN_TZ = ZoneInfo("Europe/Berlin")

# Section feeds verified live 2026-12-12 (30 entries each).
# sachsen / wohin 302-redirect (no feed) and are excluded.
SECTIONS = {
    "chemnitz": "Chemnitz",
    "erzgebirge": "Erzgebirge",
    "mittelsachsen": "Mittelsachsen",
    "vogtland": "Vogtland",
    "zwickau": "Zwickau",
    "kultur": "Kultur",
    "sport": "Sport",
    "ratgeber": "Ratgeber",
    "meinungen": "Meinungen",
    "wissenschaft": "Wissenschaft",
    "nachrichten/deutschland": "Deutschland",
    "nachrichten/welt": "Welt",
    "nachrichten/panorama": "Panorama",
    "nachrichten/wirtschaft": "Wirtschaft",
}


def section_feed_url(section: str) -> str:
    slug = (section or "").strip().strip("/").casefold()
    # Accept the display name too ("Deutschland", "Chemnitz").
    for key, name in SECTIONS.items():
        if slug == key or slug == name.casefold():
            return f"{BASE}/{key}/feed.atom"
    raise ValueError(
        f"unknown section {section!r} (expected one of: "
        + ", ".join(SECTIONS)
        + ")"
    )


def validate_limit(limit: int) -> int:
    """Clamp/validate the page size (main feed 50, sections 30)."""
    if not 1 <= limit <= 40:
        raise ValueError(f"limit out of range: {limit} (expected 1..40)")
    return limit


_TAG_RE = re.compile(r"<[^>]+>")


def _strip_tags(raw: str) -> str:
    text = _TAG_RE.sub("", raw)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def _iso_datetime(date_text: str) -> str | None:
    """'2026-12-12T11:00:00+01:00' -> UTC ISO string."""
    if not date_text:
        return None
    text = date_text.strip()
    try:
        dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=BERLIN_TZ)
    return dt.astimezone(timezone.utc).isoformat()


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def canonical_link(link: str) -> str:
    """Strip tracking query params (?ref=rss-fp-latest) from a link."""
    parsed = urlparse(link)
    return f"{parsed.scheme}://{parsed.netloc}{parsed.path}"


def _section_from_link(link: str) -> str:
    """First path segment of a freiepresse.de article URL, e.g.
    'chemnitz' for /chemnitz/<slug>-artikel14517614,
    'nachrichten' for /nachrichten/deutschland/... — '' when
    there is no segment."""
    parts = [p for p in urlparse(link).path.split("/") if p]
    if not parts:
        return ""
    return parts[0].casefold()


def compact_entry(entry: ET.Element) -> dict | None:
    """One Atom <entry>: title, canonical link, teaser (the HTML
    summary with the thumbnail link stripped), publish time,
    section (from the link path), topics (the <category term>
    values — the city/place), author, image_url (media:content)
    and paywalled (always False — the feed carries no paywall
    flag; the article page decides).

    Returns None for off-site links and the home page.
    """
    link = ""
    title = ""
    description = ""
    published = None
    author = ""
    image_url = ""
    topics: list[str] = []
    for child in entry:
        name = _local(child.tag)
        if name == "link" and not link:
            link = canonical_link((child.get("href") or "").strip())
        elif name == "title":
            title = html.unescape((child.text or "").strip())
        elif name == "summary":
            description = _strip_tags(child.text or "")
        elif name == "published":
            published = _iso_datetime(child.text or "")
        elif name == "updated" and published is None:
            published = _iso_datetime(child.text or "")
        elif name == "author":
            for sub in child:
                if _local(sub.tag) == "name":
                    author = html.unescape((sub.text or "").strip())
        elif name == "category":
            topic = html.unescape((child.get("term") or "").strip())
            if topic and topic not in topics:
                topics.append(topic)
        elif name == "content" and not image_url:
            # media:content — the image URL is in the url attr.
            image_url = html.unescape((child.get("url") or "").strip())
        elif name == "thumbnail" and not image_url:
            image_url = html.unescape((child.get("url") or "").strip())
    if not link.startswith("https://www.freiepresse.de/"):
        return None
    if urlparse(link).path.rstrip("/") in ("", "/index.html"):
        return None
    if not title:
        title = description
    return {
        "title": title,
        "link": link,
        "description": description,
        "published": published,
        "section": _section_from_link(link),
        "topics": topics,
        "author": author,
        "image_url": image_url,
        "paywalled": False,
    }


def parse_atom(xml_text: str) -> dict:
    """Parse a freiepresse.de Atom feed into {feed_title, count,
    items}. Raises ValueError on malformed XML or a non-Atom
    document."""
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as e:
        raise ValueError(f"invalid Atom XML: {e}") from e
    if _local(root.tag) != "feed":
        raise ValueError("unexpected feed shape: no <feed> element")
    feed_title = ""
    items = []
    for child in root:
        name = _local(child.tag)
        if name == "title" and not feed_title:
            feed_title = html.unescape((child.text or "").strip())
        elif name == "entry":
            compacted = compact_entry(child)
            if compacted is not None:
                items.append(compacted)
    return {
        "feed_title": feed_title,
        "count": len(items),
        "items": items,
    }


def topics_directory(items: list) -> list:
    """The distinct feed <category> topics (cities/places) with
    their item counts, most frequent first — derived from the
    live feed."""
    counts: dict[str, int] = {}
    for it in items:
        for topic in it.get("topics") or []:
            counts[topic] = counts.get(topic, 0) + 1
    return [
        {"topic": topic, "count": count}
        for topic, count in sorted(
            counts.items(), key=lambda kv: (-kv[1], kv[0])
        )
    ]


_H1_RE = re.compile(r"<h1[^>]*>(.*?)</h1>", re.S | re.I)
_META_DESC_RE = re.compile(
    r'<meta[^>]*name="description"[^>]*content="([^"]*)"',
    re.S | re.I,
)
_META_DESC_RE2 = re.compile(
    r'<meta[^>]*content="([^"]*)"[^>]*name="description"',
    re.S | re.I,
)
_LD_JSON_RE = re.compile(
    r'<script[^>]*type=["\']?application/ld\+json["\']?[^>]*>'
    r"(.*?)</script>",
    re.S | re.I,
)
_ARTICLE_ID_RE = re.compile(r"-artikel(\d+)$")
# Chrome that bounds the body inside #artikel-content.
_BODY_END_MARKERS = (
    "article-recommendations",
    "Meine Region - Der Newsletter",
    "Das könnte Sie auch interessieren",
)


def _artikel_content(html_text: str) -> str:
    """The #artikel-content block, bounded by the newsletter /
    recommendations chrome. Returns "" when absent."""
    idx = html_text.find('id="artikel-content"')
    if idx < 0:
        return ""
    seg = html_text[idx:]
    end = len(seg)
    for marker in _BODY_END_MARKERS:
        pos = seg.find(marker)
        if 0 <= pos < end:
            end = pos
    return seg[:end]


def _ssr_body(html_text: str, teaser: str = "") -> tuple[str, bool]:
    """Body text from #artikel-content.

    Returns (body, is_sample). On a paywalled page the only
    body text is the .article__shorttext sample (first
    paragraph, truncated with "...") — returned with
    is_sample=True. On a free page the body is the <p>/<h2>
    sequence (the bold teaser paragraph dropped, <h2>
    subheadings kept as section lines, image captions in
    <div>s never taken). Raises ValueError when no usable
    text is found.
    """
    block = _artikel_content(html_text)
    if not block:
        raise ValueError(
            "no article text found on this page (no #artikel-content)"
        )
    short_idx = block.find('class="article__shorttext"')
    if short_idx >= 0:
        # The shorttext div nests an .article__text-fading div,
        # so take everything up to the subscription offer.
        seg = block[short_idx:]
        seg = seg[seg.find(">") + 1:]
        for marker in ("6 Wochen gratis", "zum Angebot"):
            pos = seg.find(marker)
            if pos > 0:
                seg = seg[:pos]
                break
        sample = _strip_tags(seg)
        if sample:
            return sample, True
    paras: list[str] = []
    seen: set[str] = set()
    for em in re.finditer(r"<(p|h2)[^>]*>(.*?)</\1>", block, re.S | re.I):
        text = _strip_tags(em.group(2))
        if not text:
            continue
        if teaser and text == teaser:
            continue  # the bold teaser paragraph
        if text.startswith("6 Wochen gratis"):
            continue  # subscription offer
        if text in seen:
            continue
        seen.add(text)
        paras.append(text)
    body = "\n\n".join(paras).strip()
    if not body:
        raise ValueError(
            "no article text found on this page (#artikel-content "
            "is empty after filtering)"
        )
    return body, False


def _meta_description(html_text: str) -> str:
    for rx in (_META_DESC_RE, _META_DESC_RE2):
        m = rx.search(html_text)
        if m:
            return html.unescape(m.group(1)).strip()
    return ""


def _author_name(author, people: dict) -> str:
    """Normalise a JSON-LD author value to a plain person name.
    freiepresse.de's author is a list of @id references resolved
    against the separate Person JSON-LD block."""
    if isinstance(author, str):
        return author.strip()
    if isinstance(author, dict):
        ref = author.get("@id") or author.get("id") or ""
        if ref and ref in people:
            return people[ref]
        # Agency pieces carry {"@type": "Organization",
        # "name": "Sebastian Fischer, dpa"} — keep the name.
        return str(author.get("name") or "").strip()
    if isinstance(author, list):
        for entry in author:
            name = _author_name(entry, people)
            if name:
                return name
    return ""


def _json_ld_news(html_text: str) -> dict:
    """The NewsArticle data from the page's JSON-LD blocks.
    freiepresse.de uses separate blocks per type (Person and
    NewsArticle apart); an @graph form is accepted too.
    Returns {} when no NewsArticle block is found."""
    people: dict[str, str] = {}
    news = None
    for m in _LD_JSON_RE.finditer(html_text):
        try:
            data = json.loads(m.group(1))
        except (ValueError, TypeError):
            continue
        nodes = data if isinstance(data, list) else [data]
        for node in nodes:
            if not isinstance(node, dict):
                continue
            if "@graph" in node and isinstance(node["@graph"], list):
                nodes = nodes + node["@graph"]
                continue
            if node.get("@type") == "Person" and node.get("@id"):
                people[node["@id"]] = str(node.get("name") or "").strip()
            if "NewsArticle" in str(node.get("@type")):
                news = node
    if not news:
        return {}
    section = news.get("articleSection")
    if isinstance(section, list):
        section = section[0] if section else ""
    return {
        "headline": str(news.get("headline") or "").strip(),
        "description": str(news.get("description") or "").strip(),
        "datePublished": str(news.get("datePublished") or "").strip(),
        "author": _author_name(news.get("author"), people),
        "isAccessibleForFree": news.get("isAccessibleForFree"),
        "articleSection": str(section or "").strip(),
        "keywords": str(news.get("keywords") or "").strip(),
    }


def parse_article(html_text: str, url: str = "") -> dict:
    """Extract the article from a freiepresse.de page.

    Headline, teaser, date and author come from the JSON-LD
    NewsArticle (author @id resolved against the Person block),
    falling back to the <h1> and meta description. The body
    comes from #artikel-content: full <p>/<h2> sequence on free
    articles (isAccessibleForFree=true); on paywalled articles
    (isAccessibleForFree=false) only the .article__shorttext
    sample exists — returned as body with paywalled=true and
    teaser_only=true, never fabricated text. Returns {title,
    description, body, author, published, section, word_count,
    teaser_only, kind, paywalled, audio_url}. Raises ValueError
    when no usable text is found.
    """
    ld = _json_ld_news(html_text)
    flagged = ld.get("isAccessibleForFree") is False
    h1 = _H1_RE.search(html_text)
    title = ld.get("headline") or (_strip_tags(h1.group(1)) if h1 else "")
    if not title:
        title_match = re.search(
            r"<title[^>]*>(.*?)</title>", html_text, re.S | re.I
        )
        if title_match:
            title = _strip_tags(title_match.group(1))
            title = re.sub(r"\s*\|\s*Freie Presse.*$", "", title)
    teaser = ld.get("description") or _meta_description(html_text)
    published = _iso_datetime(ld.get("datePublished") or "")
    body, is_sample = _ssr_body(html_text, teaser=teaser)
    paywalled = flagged or is_sample
    id_match = _ARTICLE_ID_RE.search(urlparse(url).path.rstrip("/"))
    audio_url = (
        f"{BASE}/articleAudioVersion/{id_match.group(1)}.mp3"
        if id_match
        else ""
    )
    return {
        "title": title,
        "description": teaser,
        "body": body,
        "author": ld.get("author") or "",
        "published": published,
        "section": _section_from_link(url) or ld.get("articleSection", ""),
        "word_count": len(body.split()),
        "teaser_only": paywalled,
        "kind": "article",
        "paywalled": paywalled,
        "audio_url": audio_url,
    }


def search_items(items: list, query: str) -> list:
    """Case-insensitive substring match over title + description
    + section + topics + author."""
    q = (query or "").strip().casefold()
    if not q:
        raise ValueError("query must not be empty")
    return [
        it for it in items
        if q in (it.get("title") or "").casefold()
        or q in (it.get("description") or "").casefold()
        or q in (it.get("section") or "").casefold()
        or q in " ".join(it.get("topics") or []).casefold()
        or q in (it.get("author") or "").casefold()
    ]


def filter_by_author(items: list, author: str) -> list:
    """Case-insensitive substring match over the Atom author."""
    q = (author or "").strip().casefold()
    if not q:
        raise ValueError("author must not be empty")
    return [
        it for it in items
        if q in (it.get("author") or "").casefold()
    ]


def filter_by_topic(items: list, topic: str) -> list:
    """Case-insensitive exact match over the feed <category>
    topics (the city/place)."""
    q = (topic or "").strip().casefold()
    if not q:
        raise ValueError("topic must not be empty")
    return [
        it for it in items
        if any(t.casefold() == q for t in (it.get("topics") or []))
    ]


def dedupe_sort(items: list) -> list:
    """De-duplicate by canonical link, newest first (empty publish
    time sorts last)."""
    seen: dict[str, dict] = {}
    order: list[dict] = []
    for it in items:
        if it["link"] not in seen:
            seen[it["link"]] = it
            order.append(it)
    order.sort(key=lambda it: it.get("published") or "", reverse=True)
    return order
