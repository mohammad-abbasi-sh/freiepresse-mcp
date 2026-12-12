# freiepresse-mcp 📰

mcp-name: io.github.mohammad-abbasi-sh/freiepresse-mcp

سرور MCP **فقط‌خواندنی** و غیررسمی برای **[freiepresse.de](https://www.freiepresse.de)** (Freie Presse) — بزرگ‌ترین روزنامهٔ روزانهٔ شرق آلمان، برای کمنیتس، ارتس‌گبیرگه، میتل‌زاکسن، فوگتلاند و تسویکاو — از طریق فیدهای رسمی Atom (بدون کلید، بدون ورود) و صفحه‌های مقاله. آخرین خبرها، خبر بر اساس بخش و شهر، جستجوی کلیدواژه، خبر بر اساس نویسنده، فهرست موضوع‌ها و متن مقاله. بدون کلید، بدون ورود.

> ساخته‌شده توسط محمد عباسی در چارچوب «Germany MCP factory». وابستگی به freiepresse.de ندارد.

## برای ایجنت‌های هوش مصنوعی

به پیکربندی کلاینت MCP اضافه کنید (stdio):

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

یا محلی اجرا کنید: `python -m freiepresse_mcp.server` (نیازمند `mcp<2` و `httpx`).

## ابزارها

| ابزار | توضیح |
|------|-------------|
| `freiepresse_latest` | آخرین خبرهای freiepresse.de (فید رسمی Atom، ۵۰ ورودی)، جدیدترین اول — `limit` از ۱ تا ۴۰. هر ورودی عنوان، لینک مقاله، تیزر، بخش (از مسیر لینک)، موضوع‌ها (شهرِ `<category>`: کمنیتس، فرایبرگ، فلوها، پلاوئن، ...)، نویسنده، لینک عکس و زمان انتشار دارد |
| `freiepresse_by_section` | آخرین خبرهای یک بخش (هر فید ۳۰ ورودی) — `section`: ‏`chemnitz`، `erzgebirge`، `mittelsachsen`، `vogtland`، `zwickau`، `kultur`، `sport`، `ratgeber`، `meinungen`، `wissenschaft`، `nachrichten/deutschland`، `nachrichten/welt`، `nachrichten/panorama`، `nachrichten/wirtschaft`؛ `limit` از ۱ تا ۴۰ |
| `freiepresse_by_city` | آخرین خبرهای یک شهر (مقادیر `<category>`) — `city`: ‏`Chemnitz`، `Freiberg`، `Flöha`، `Plauen`، `Zwickau` و... (تطابق دقیق)؛ `limit` از ۱ تا ۴۰ |
| `freiepresse_search_news` | جستجوی کلیدواژه (عنوان + تیزر + بخش + موضوع + نویسنده) در فید اصلی (۵۰ ورودی) — `query`، `limit` از ۱ تا ۴۰ |
| `freiepresse_by_author` | آخرین خبرهای یک نویسنده در فید اصلی — `author` (تطابق جزئی)، `limit` از ۱ تا ۴۰ |
| `freiepresse_topics` | شهرها/موضوع‌ها با تعداد ورودی، پرتکرارترین اول، به‌همراه ۱۴ فید بخشی |
| `freiepresse_get_article` | متن یک مقاله — `url`: لینک مقالهٔ freiepresse.de. **صداقت پی‌وال:** بیشتر مقاله‌های محلی پولی‌اند (JSON-LD ‏`isAccessibleForFree=false`) — آن‌وقت `paywalled: true` و متن فقط نمونهٔ منتشرشدهٔ پاراگراف اول است (با «...» بریده‌شده). مقاله‌های رایگان متن کامل را برمی‌گردانند |
| `freiepresse_health` | بررسی دسترسی (ok / blocked / error) — یک درخواست مؤدبانه |

نکته‌ها:
- سرور فیدهای رسمی **Atom** را می‌خواند — فید اصلی `https://www.freiepresse.de/feed.atom` (۵۰ ورودی، بررسی زنده ۲۰۲۶-۱۲-۱۲) به‌همراه **۱۴ فید بخشی** در `/<section>/feed.atom` (هرکدام ۳۰ ورودی).
- **متن مقاله، صادقانه:** بیشتر مقاله‌های محلی پولی‌اند (۳ از ۵ نمونه) — صفحه فقط تیزر و نمونهٔ پاراگراف اول را نشان می‌دهد. مقاله‌های رایگان (۲ از ۵) متن کامل را از `#artikel-content` می‌دهند. هر مقاله لینک نسخهٔ صوتی‌اش را هم گزارش می‌کند (`/articleAudioVersion/<id>.mp3`).
- **یادداشت نام:** `freiepresse-mcp` در PyPI و npm آزاد است (هر دو 404) و در رجیستری و Glama سروری برای freiepresse.de نیست — لین کاملاً خالی است.
- داده: فیدهای عمومی Atom و صفحه‌های مقالهٔ freiepresse.de — بدون کلید، بدون ورود، فقط‌خواندنی.

## توسعه

```bash
python3 -m venv .venv && .venv/bin/pip install "mcp<2" httpx pytest
.venv/bin/pip install -e .
.venv/bin/python -m pytest tests/ -q
```

تست‌ها: ۲۶/۲۶ سبز (۱۷ آفلاین + ۹ لایو، ۲۰۲۶-۱۲-۱۲).

## مجوز

[PolyForm Noncommercial 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0/) — برای استفادهٔ شخصی و غیرتجاری رایگان؛ استفادهٔ تجاری نیازمند مجوز جداگانه است (LICENSE را ببینید).

---

Built by [Mohammad Abbasi](https://github.com/mohammad-abbasi-sh) — [Almanibama](https://almanibama.ir) · [mabbasi.ir](https://mabbasi.ir)
