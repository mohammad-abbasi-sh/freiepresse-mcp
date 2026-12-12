# freiepresse-mcp 📰

mcp-name: io.github.mohammad-abbasi-sh/freiepresse-mcp

Unofficial **read-only** MCP server for **[freiepresse.de](https://www.freiepresse.de)** (Freie Presse) — East Germany's largest daily newspaper, for Chemnitz, the Erzgebirge, Mittelsachsen, the Vogtland and Zwickau — via its official Atom feeds (no key, no login) and article pages. Latest news, news by section and city, keyword search, news by author, the topics directory, and article text. No key, no login.

> Built by Mohammad Abbasi as part of the "Germany MCP factory". Not affiliated with freiepresse.de.

## For AI agents

Add to your MCP client config (stdio):

```json
{
  "mcpServers": {
    "freiepresse": {
      "command": "uvx",
      "args": ["freiepresse-mcp==0.1.0"]
    }
  }
}
```

Or run locally: `python -m freiepresse_mcp.server` (needs `mcp<2`, `httpx`).

## Tools

| Tool | Description |
|------|-------------|
| `freiepresse_latest` | Latest freiepresse.de news (the official Atom feed, 50 entries), newest first — `limit` 1..40. Every item carries a title, a per-article link, a teaser, the section (from the link path), the topics (the feed `<category>` city/place: Chemnitz, Freiberg, Flöha, Plauen, ...), the author, an image URL (media:content, www.freiepresse.de/DYNIMG) and publish time |
| `freiepresse_by_section` | Latest news from one section feed (30 entries each) — `section`: `chemnitz`, `erzgebirge`, `mittelsachsen`, `vogtland`, `zwickau`, `kultur`, `sport`, `ratgeber`, `meinungen`, `wissenschaft`, `nachrichten/deutschland`, `nachrichten/welt`, `nachrichten/panorama`, `nachrichten/wirtschaft` (display names like `Deutschland` also work); `limit` 1..40 |
| `freiepresse_by_city` | Latest news about one city/place (the feed `<category>` values) — `city`: `Chemnitz`, `Freiberg`, `Flöha`, `Plauen`, `Zwickau`, ... (exact match, case-insensitive); `limit` 1..40 |
| `freiepresse_search_news` | Search news by keyword (title + teaser + section + topics + author) across the main Atom feed (50 entries) — `query` (e.g. "Chemnitz"), `limit` 1..40. Newest first, de-duplicated by link |
| `freiepresse_by_author` | Latest news by one author (the Atom author field) across the main feed — `author` (e.g. "Heike Hubricht", substring match, case-insensitive), `limit` 1..40 |
| `freiepresse_topics` | The cities/topics (feed `<category>` place values) with item counts, most frequent first, plus the 14 section feeds |
| `freiepresse_get_article` | Text of one article page — `url`: a freiepresse.de article URL (/chemnitz/<slug>-artikel<digits>). Returns title, publish time, author, section, body, word count and the audio version URL. **Paywall honesty:** most local pieces are paywalled (JSON-LD `isAccessibleForFree=false`) — then `paywalled: true`, `teaser_only: true` and the body is only the published first-paragraph sample (truncated with "..."). Free articles return the full body. Feed URLs, the home page and off-site links are refused |
| `freiepresse_health` | Reachability probe (ok / blocked / error) — one polite request |

Example output (`freiepresse_latest`, `limit` 1):

```json
{"feed_title": "Freie Presse - Nachrichten aus Chemnitz, dem Erzgebirge & Vogtland",
 "total_results": 50, "count": 1,
 "items": [
  {"title": "„Möglichmacherei“ in Adorf für zwei weitere Jahre gesichert",
   "link": "https://www.freiepresse.de/vogtland/oberes-vogtland/moeglichmacherei-in-adorf-fuer-zwei-weitere-jahre-gesichert-artikel14514352",
   "description": "Aufatmen in Adorf: Die Finanzierung der Netzwerkstelle „Möglichmacherei“ ist dank einer Stiftung für die kommenden beiden Jahre gesichert. ...",
   "published": "2026-12-12T10:00:00+00:00",
   "section": "vogtland", "topics": ["Oberes Vogtland"],
   "author": "Ronny Hager",
   "image_url": "https://www.freiepresse.de/DYNIMG/85/01/19768501_M2040x1360C2040x1360o0x0.jpg",
   "paywalled": false},
  ...]}
```

Notes:
- The server reads the official **Atom feeds** — main feed `https://www.freiepresse.de/feed.atom` (50 entries, verified live 2026-12-12; `/rss/news` 301-redirects to it, `/rss/` serves the homepage HTML) plus **14 section feeds** at `/<section>/feed.atom` (30 entries each, all verified live 2026-12-12; `sachsen` and `wohin` 302-redirect and have no feed). Feed links carry a `?ref=rss-fp-latest` tracking param, stripped here.
- **Feed items carry an author, a city and an image, but no paywall flag** — the author is the Atom `<author><name>` (50/50 in the sampled main feed), the city is the single `<category term>` (Chemnitz, Freiberg, Flöha, Plauen, Zwickau, ...), the image is `media:content` (www.freiepresse.de/DYNIMG), the teaser is the HTML `<summary>` with the thumbnail link stripped. Search, by-city and by-author run over the main feed; by-section reads the section's own feed.
- **Article text, honestly:** pages carry separate JSON-LD blocks (Person + NewsArticle with headline, teaser, date, `isAccessibleForFree`, author as `@id` references; NO `articleBody`). The body lives in `#artikel-content`. **Most local pieces are paywalled** (3/5 sampled, all Chemnitz/Vogtland/Zwickau local news): the page then exposes only the teaser plus `.article__shorttext` — the first body paragraph, truncated with "..." — returned as `body` with `paywalled: true` and `teaser_only: true`, never fabricated text. **Free articles** (2/5 sampled: a Deutschland newsblog, a Kultur piece with 17 paragraphs / 815 words + 15 `<h2>` subheadings) return the full body (`<p>` text plus `<h2>` section lines, teaser paragraph dropped, recommendations/newsletter chrome bounded out). Agency authors arrive as `{"@type": "Organization", "name": "Sebastian Fischer, dpa"}` and are kept. Every article reports its audio version (`/articleAudioVersion/<id>.mp3`, reported, never fetched). Article URLs end in `-artikel<digits>`; the fetcher enforces that.
- **Name note:** `freiepresse-mcp` is free on PyPI and npm (both 404), the official MCP registry and Glama list no freiepresse.de server, and GitHub search finds none — a totally free lane.
- Data: freiepresse.de's public Atom feeds and article pages — no key, no login, read-only.

## Development

```bash
python3 -m venv .venv && .venv/bin/pip install "mcp<2" httpx pytest
.venv/bin/pip install -e .
.venv/bin/python -m pytest tests/ -q
```

- `tests/test_domain.py` — offline, parses the real captured feed (5 entries) plus three real article pages (paywalled Vogtland, paywalled Chemnitz, free Kultur) and synthetic edge cases
- `tests/test_live.py` — cautious live requests against freiepresse.de

Tests: 26/26 green (17 offline + 9 live, 2026-12-12).

## License

[PolyForm Noncommercial 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0/) — free for personal and non-commercial use; commercial use needs a separate license (see LICENSE).

---

Built by [Mohammad Abbasi](https://github.com/mohammad-abbasi-sh) — [Almanibama](https://almanibama.ir) · [mabbasi.ir](https://mabbasi.ir)
