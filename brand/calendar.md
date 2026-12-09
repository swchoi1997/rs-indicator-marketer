# Calendar

The routine runs Mon–Fri at 07:30 KST. `target_date` (in `data.json`) is the previous weekday: Mon covers Fri (and weekend news), Tue covers Mon, and so on. At 07:30 the KR close and the US close dated `target_date` are both final.

## Every set
1. **Issue**: one market issue from `news.json` (published on `target_date`, or Fri–Sun on Mondays).
2. **Related indicators**: 1–3 slides from `brand/topics.md` for that issue.
3. **Fallback** when no related indicator exists: 1–2 slides of the day's notable indicators instead (see below). The `news` slide stays.
4. **Feature** (optional): one `feature` slide when the issue's topic row has an app page that is not in the last 5 lines of `history.md`.
5. **CTA**.

## Choosing the issue (in order)
1. Market-wide over single-company. A story that several outlets covered (similar titles in `news.json`) beats a one-off.
2. Has a row in `topics.md` and data for its refs.
3. Not the same topic as the last 3 lines of `history.md`.
4. Avoid breaking news that may still change (e.g. "[속보]" with no follow-up), stories about one person's opinion, and anything political beyond its market effect.

## Fallback: the day's notable indicators
Pick from `data.json` in this order and stop at 2 slides:
1. Any series with `is_52w_high` / `is_52w_low` true.
2. KOSPI or KOSDAQ with `|change_pct|` ≥ 1.5 → `stat`; investor flows of that market → `flows`.
3. Otherwise a `grid` of the 4 largest `|change_pct|` among indices and macro.

## Holidays
`is_kr_trading_day` false (KR holiday on `target_date`): skip KR index/flow slides; US and macro data still work. If the issue is about the KR market and there is no KR data, pick another issue.
