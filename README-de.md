# freiepresse-mcp 📰

mcp-name: io.github.mohammad-abbasi-sh/freiepresse-mcp

Inoffizieller **schreibgeschützter** MCP-Server für **[freiepresse.de](https://www.freiepresse.de)** (Freie Presse) — die größte Tageszeitung Ostdeutschlands, für Chemnitz, das Erzgebirge, Mittelsachsen, das Vogtland und Zwickau — über die offiziellen Atom-Feeds (kein Schlüssel, kein Login) und Artikelseiten. Neueste Meldungen, Nachrichten nach Ressort und Stadt, Stichwortsuche, Nachrichten nach Autor, Themenverzeichnis und Artikeltexte. Kein Schlüssel, kein Login.

> Gebaut von Mohammad Abbasi im Rahmen der „Germany MCP factory". Nicht mit freiepresse.de verbunden.

## Für KI-Agenten

In die MCP-Client-Konfiguration eintragen (stdio):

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

Oder lokal starten: `python -m freiepresse_mcp.server` (benötigt `mcp<2`, `httpx`).

## Werkzeuge

| Werkzeug | Beschreibung |
|------|-------------|
| `freiepresse_latest` | Neueste Meldungen von freiepresse.de (offizieller Atom-Feed, 50 Einträge), neueste zuerst — `limit` 1..40. Jeder Eintrag hat Titel, Artikel-Link, Teaser, Ressort (aus dem Linkpfad), Themen (die `<category>`-Stadt: Chemnitz, Freiberg, Flöha, Plauen, ...), Autor, Bild-URL (media:content, www.freiepresse.de/DYNIMG) und Veröffentlichungszeit |
| `freiepresse_by_section` | Neueste Meldungen aus einem Ressort-Feed (je 30 Einträge) — `section`: `chemnitz`, `erzgebirge`, `mittelsachsen`, `vogtland`, `zwickau`, `kultur`, `sport`, `ratgeber`, `meinungen`, `wissenschaft`, `nachrichten/deutschland`, `nachrichten/welt`, `nachrichten/panorama`, `nachrichten/wirtschaft` (Anzeigenamen wie `Deutschland` gehen auch); `limit` 1..40 |
| `freiepresse_by_city` | Neueste Meldungen zu einer Stadt (die `<category>`-Werte) — `city`: `Chemnitz`, `Freiberg`, `Flöha`, `Plauen`, `Zwickau`, ... (exakter Treffer, Groß-/Kleinschreibung egal); `limit` 1..40 |
| `freiepresse_search_news` | Stichwortsuche (Titel + Teaser + Ressort + Themen + Autor) im Haupt-Feed (50 Einträge) — `query` (z. B. „Chemnitz"), `limit` 1..40 |
| `freiepresse_by_author` | Neueste Meldungen eines Autors (Atom-Autorfeld) im Haupt-Feed — `author` (z. B. „Heike Hubricht", Teilstring), `limit` 1..40 |
| `freiepresse_topics` | Städte/Themen (`<category>`-Orte) mit Eintragszahlen, häufigste zuerst, plus die 14 Ressort-Feeds |
| `freiepresse_get_article` | Text einer Artikelseite — `url`: freiepresse.de-Artikel-URL (/chemnitz/<slug>-artikel<Ziffern>). **Paywall-Ehrlichkeit:** Die meisten lokalen Artikel sind kostenpflichtig (JSON-LD `isAccessibleForFree=false`) — dann `paywalled: true`, `teaser_only: true` und der Text ist nur die veröffentlichte Leseprobe (erster Absatz, mit „..." gekürzt). Freie Artikel liefern den Volltext. Feed-URLs, Startseite und fremde Links werden abgelehnt |
| `freiepresse_health` | Erreichbarkeitsprobe (ok / blocked / error) — eine höfliche Anfrage |

Hinweise:
- Der Server liest die offiziellen **Atom-Feeds** — Haupt-Feed `https://www.freiepresse.de/feed.atom` (50 Einträge, live geprüft 2026-12-12; `/rss/news` leitet per 301 dorthin) plus **14 Ressort-Feeds** unter `/<section>/feed.atom` (je 30 Einträge; `sachsen` und `wohin` haben keinen Feed).
- **Artikeltext, ehrlich:** Die meisten lokalen Artikel sind kostenpflichtig (3/5 geprüft) — die Seite zeigt dann nur Teaser plus Leseprobe (erster Absatz, gekürzt). Freie Artikel (2/5 geprüft) liefern den Volltext aus `#artikel-content`. Jeder Artikel meldet seine Audio-Version (`/articleAudioVersion/<id>.mp3`).
- **Namensnotiz:** `freiepresse-mcp` ist auf PyPI und npm frei (je 404), Registry und Glama kennen keinen freiepresse.de-Server — eine völlig freie Spur.
- Daten: öffentliche Atom-Feeds und Artikelseiten von freiepresse.de — kein Schlüssel, kein Login, nur lesend.

## Entwicklung

```bash
python3 -m venv .venv && .venv/bin/pip install "mcp<2" httpx pytest
.venv/bin/pip install -e .
.venv/bin/python -m pytest tests/ -q
```

Tests: 26/26 grün (17 offline + 9 live, 2026-12-12).

## Lizenz

[PolyForm Noncommercial 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0/) — kostenlos für private und nichtkommerzielle Nutzung; kommerzielle Nutzung braucht eine separate Lizenz (siehe LICENSE).

---

Built by [Mohammad Abbasi](https://github.com/mohammad-abbasi-sh) — [Almanibama](https://almanibama.ir) · [mabbasi.ir](https://mabbasi.ir)
