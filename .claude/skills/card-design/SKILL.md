---
name: card-design
description: How to write cards.json slides and caption templates for Indicator Tracker card news (slide types, fields, placeholders, length limits). Use whenever writing or editing cards.json or caption .tpl.md files.
---

# Card design

Slides are 1080x1350 (Instagram 4:5) in the "HTS" style: each slide is a trading-software window with a numbered title bar (`[0003] 현재가`, from `WINDOW_TITLES` in `build.py`), white panel, table rules, red up / blue down. Pretendard only. Styling lives in `templates/card.css` and `scripts/build.py`. You only write content. Do not add decoration (emoji, extra highlights) through the copy. `*…*` is for one thing only: the key number in the cover title, which then takes the market's up/down color.

## cards.json
```json
{"date": "YYYY-MM-DD", "angle": "<one sentence>",
 "issue": {"topic": "<topics.md row, e.g. 연준·금리>", "sources": ["n1a2b3c4", "..."], "related": true},
 "slides": [ ... ]}
```
`issue.sources` = ids from `news.json`. `related` = false when the set uses the fallback.

| type | fields | what it shows |
|---|---|---|
| `cover` | `kicker`, `title`, `subtitle` | big title; `*text*` = accent color; `\n` = line break |
| `news` | `headline`, `body` (2–3 lines), `sources` (ids), `kicker`? | the issue in our own words + "출처: outlets" (built from `sources`). Default kicker: "<target date> 시장 이슈" |
| `stat` | `ref`, `note` | name, date, big value, ▲▼ change, chart (30 days, or ~13 releases for monthly), 52w tag |
| `grid` | `title`, `refs` (2–4), `note` | tiles: name, value, change, sparkline |
| `flows` | `market` (`KOSPI`/`KOSDAQ`), `title`, `note` | foreigner / institution / individual net-buy bars (provisional label built in) |
| `rates` | `title`, `note`, `refs`? (default all 6 `RATE_*`) | policy rates with bars and each bank's last hike/cut |
| `text` | `title`, `body` (2–4 bullets) | plain bullets (e.g. "이 이슈, 왜 중요할까" in neutral terms) |
| `feature` | `page`, `kicker`?, `title`, `body` (2–4 bullets) | bullets + live phone screenshot of that app page |
| `cta` | `title`? | site URL button + disclaimer (always last) |

Refs: `indices.KOSPI`, `macro.US10Y`, `macro_groups.INFLATION.series.US_CPI`, `macro_groups.EMPLOYMENT.series.US_NFP`, … (see `brand/product.md`).

Shape: `cover` → `news` → 1–3 related (or 1–2 fallback) → optional `feature` → `cta`.

## Placeholders
Indicator numbers only through `{{path|fmt}}`. Formats: default value, `pct`, `pctabs`, `chg`, `updown`, `date`, `krw`, `krwabs`, `buysell`; `{{target_date|date}}`. Monthly series and rates have no `pct`: use `chg` (%p). Full list at the top of `scripts/build.py`.
Direction words must come from data: `{{…|updown}}` / `{{…|buysell}}`, or check the sign in `data.json` first.
News numbers (e.g. "25%" in a cited headline) may be plain text only if the exact number is in a cited item's title/summary; `check.py` verifies.

## Length limits (otherwise text overflows)
- cover `title`: ≤ 2 lines, ~9 Korean chars per line. `subtitle`: ≤ 2 lines.
- `news` `headline`: ≤ 2 lines (~14 chars per line); `body` lines ≤ 32 chars, 2–3 lines.
- `stat`/`grid`/`flows`/`rates` `note`: 1 sentence, ≤ 45 chars after filling.
- `text`/`feature` bullets: ≤ 30 chars each (feature bullets wrap beside the phone; ≤ 22 is safer).
- `flows`/`grid`/`rates` `title`: ≤ 22 chars.
After building, always Read the PNGs: the check script cannot see overflow.

## Captions
`caption_instagram.tpl.md` and `caption_threads.tpl.md` use the same placeholders and the same news-number rule. Structure and hashtags: `brand/voice.md`. Disclaimer: `brand/compliance.md`.
