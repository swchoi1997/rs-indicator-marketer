# rs-indicator-marketer

AI marketer for Indicator Tracker. A Claude Code cloud routine makes one card-news set (carousel PNGs + Instagram/Threads captions) every weekday morning: yesterday's market issue from the news, then the related indicators from the app's live data, and opens a PR. A human reviews the PR, merges it to approve, and posts by hand. Nothing is posted automatically.

Agent instructions: [CLAUDE.md](CLAUDE.md).

## How a day works
1. 07:30 KST, Mon–Fri: the routine runs the `daily-card` skill. The set covers the previous weekday (Monday: Friday + weekend news).
2. `scripts/fetch_data.py` reads the public API → `data.json`; `scripts/fetch_news.py` reads economic-news RSS → `news.json`.
3. Claude picks one issue (`brand/calendar.md`), finds related indicators (`brand/topics.md`) or falls back to the day's notable ones, writes `cards.json` + caption templates, and runs `scripts/build.py` → `png/` + captions.
4. `scripts/check.py` and the `compliance-reviewer` subagent check the set.
5. Branch `post/<date>` + PR. Review in **Files changed** (PNGs render there); the captions are in the PR body.
6. Merge = approved. Post the `png/` images in order and paste the caption. Close = rejected.

## Local use
```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m playwright install chromium
claude            # then: /daily-card local          (dry run, no git)
```
Rebuild one set after editing it by hand:
```bash
.venv/bin/python scripts/build.py posts/2026-12-10 && .venv/bin/python scripts/check.py posts/2026-12-10
```

## Cloud routine setup (once)
1. Push this repo to GitHub and give Claude Code on the web access to it.
2. Create a cloud environment for the repo. Setup script: `bash scripts/setup_cloud.sh`. Network access must reach `api.rsindicatortracker.xyz`, `www.rsindicatortracker.xyz`, the RSS hosts in `brand/news_sources.md` (hankyung.com, yna.co.kr, mk.co.kr, news.google.com), PyPI, and the Playwright CDN.
3. In Claude Code: `/schedule` → weekdays 07:30 KST (cron `30 22 * * 0-4`, UTC = Sun–Thu 22:30), repo `rs-indicator-marketer`, prompt: `Run the daily-card skill.`
4. Run the routine once by hand and check the PR.

## Posting by hand
- Instagram: new post → select `png/01…` to `png/NN…` in order (4:5) → paste `caption_instagram.md`.
- Threads: new thread → attach the same PNGs (or the first 2–3) → paste `caption_threads.md`.

## Not here yet
- Auto-posting via the Meta Graph API (Instagram / Threads).
- Feedback from post metrics.

Fonts: Pretendard, SIL Open Font License (`assets/fonts/LICENSE.txt`).
