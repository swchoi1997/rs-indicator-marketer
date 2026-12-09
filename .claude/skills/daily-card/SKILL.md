---
name: daily-card
description: Make today's Indicator Tracker card-news set (carousel PNGs + Instagram/Threads captions): pick yesterday's market issue from the news, show the related indicators (or the day's notable ones), review it, and open a PR for approval. Use when asked to make today's card news, run the daily marketing set, or when the scheduled routine fires. Pass "local" to stop before git (dry run), or a run date YYYYMMDD.
---

# Daily card set

Arguments: optional `local` (dry run: no branch, no commit, no PR) and optional run date `YYYYMMDD` (default: today in KST). The set covers `target_date` = the previous weekday.

Work from the repo root. Never post anything to Instagram or Threads. The PR is the output.

## 0. Setup
```bash
RUN=${RUN:-$(TZ=Asia/Seoul date +%Y%m%d)}; DIR=posts/${RUN:0:4}-${RUN:4:2}-${RUN:6:2}
PY=python3; [ -x .venv/bin/python ] && PY=.venv/bin/python
$PY -c "import playwright" 2>/dev/null || { $PY -m pip install -q -r requirements.txt && $PY -m playwright install --with-deps chromium; }
```
If `$DIR/cards.json` already exists, or (not local) the branch `post/<YYYY-MM-DD>` already exists on the remote, stop and report "already made".

## 1. Collect
```bash
$PY scripts/fetch_data.py --date $RUN   # → $DIR/data.json (target_date = previous weekday)
$PY scripts/fetch_news.py --date $RUN   # → $DIR/news.json (target_date 00:00 → now; Mon includes the weekend)
```
If either exits non-zero, stop and report the error. Never invent data or news.

## 2. Pick the issue
Read `brand/calendar.md`, `brand/topics.md`, `brand/compliance.md`, `brand/voice.md`, `brand/product.md`, and the last 10 lines of `history.md`. Skim the titles in `news.json` and pick one issue by the rules in `calendar.md`. Choose 1–4 item ids that report it (prefer different outlets).
You may use web search to confirm the facts of the issue. Anything you state must still be supported by the cited items' title/summary; if search adds a fact the items do not contain, leave it out.

Decide:
- **related**: the `topics.md` row and 1–3 refs with data for `target_date`, or
- **fallback**: no row fits → the notable-indicator rule in `calendar.md`.
- **feature**: the row's app page, if any and not used in the last 5 sets.

Write the angle as one sentence.

## 3. Write
Follow the `card-design` skill. Write three files in `$DIR`:
- `cards.json` — `issue {topic, sources, related}`; slides: `cover` → `news` → related or fallback slides → optional `feature` → `cta` (4–7 slides).
- `caption_instagram.tpl.md`, `caption_threads.tpl.md` — per `brand/voice.md`.

Indicator numbers only through `{{path|fmt}}` placeholders. News numbers only if they appear verbatim in the cited items. Look at `examples/news-day/` for a complete set; do not copy its wording.

## 4. Build and look
```bash
$PY scripts/build.py $DIR && $PY scripts/check.py $DIR
```
Fix every check failure and rebuild. Then Read every PNG in `$DIR/png/` and fix anything that looks wrong: overflowing or badly wrapped text, a near-empty slide, a title that no longer matches the numbers (e.g. "순매도" over a positive value), an indicator that did not move the way the copy implies. Rebuild after each fix.

## 5. Review
Run the `compliance-reviewer` subagent with: the post directory path and the angle sentence. It returns `PASS` or a numbered list of fixes.
- Fixes → apply, rebuild, re-run check, then run the reviewer again. At most 2 review rounds.
- Still not PASS after round 2 → keep going, but the PR is opened as a **draft** and its body lists the open findings.

## 6. Record
- Write `$DIR/meta.json`: `{"run_date", "target_date", "topic", "related": true|false, "angle", "sources": [{"outlet", "title", "url"}], "slides": <count>, "review": "PASS" | "OPEN", "findings": [...]}`.
- Append one line to `history.md`: `- <run date YYYY-MM-DD> | <topic> | related|fallback | <angle> | <main refs> | <feature page or ->`.

If `local`: stop here and report the directory, the issue, related or fallback, the check result, and the review verdict.

## 7. Branch, commit, PR
```bash
BR=post/${DIR#posts/}
git checkout -b $BR
git add $DIR history.md
git commit -m "post: ${DIR#posts/} <angle>"
git push -u origin $BR
```
Open a PR to `main` (use `gh pr create` if available, otherwise this session's GitHub tools). Draft if the review is not PASS.
- Title: `카드뉴스 YYYY-MM-DD: <angle>`
- Body (Korean):
  - 한 줄 요약 (issue, related/fallback, slide count)
  - 인용한 기사 (outlet, title, URL) — for the approver to check
  - 검수 결과 (PASS, or the open findings)
  - `### Instagram 캡션` with the full text of `caption_instagram.md` in a code block
  - `### Threads 캡션` likewise
  - 게시 방법: "Files changed 탭에서 PNG 확인 → merge = 승인 → `png/` 이미지를 순서대로 올리고 캡션 붙여넣기. 반려는 close."

Report the PR URL.
