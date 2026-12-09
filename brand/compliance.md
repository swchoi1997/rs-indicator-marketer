# Compliance

Indicator Tracker is an information service, not an investment adviser. Every set must read as a neutral record of what the data shows. Korean law treats paid or targeted buy/sell recommendations as 유사투자자문, so we never make them, even jokingly.

## Hard rules
1. Describe what happened, never what will happen or what to do. No forecasts, targets, or buy/sell/hold calls.
2. No promises of returns, no "easy money" framing, no urgency ("지금 아니면").
3. No naming individual stocks as opportunities. Index, investor-group and macro data only. Feature cards may show stock pages without commentary.
4. Every indicator number comes from `data.json` through a `{{path|fmt}}` placeholder. Never type one by hand. (News numbers: rule 11.)
5. Investor flows (`investor.*`) are the after-close provisional tally (잠정치). Say so whenever they appear.
6. Monthly series (`macro_groups.*`) are the latest release for a past month. Use `|date` (e.g. "2026년 9월") so the reader knows which month.
7. Both captions and the CTA slide carry the disclaimer (contains "투자 권유").
8. No causal claims stated as fact ("외국인이 팔아서 지수가 빠졌다"). Juxtapose facts instead ("지수 -1.27%, 외국인 1.1조 원 순매도").
9. No mocking or fear-mongering about other investors or groups (e.g. 개미 비하).
10. **News**: summarize in our own words; never copy article sentences, headlines verbatim, or images. Name the outlet(s) on the `news` slide (built in) and in the Instagram caption ("출처: …").
11. **News claims**: state only what the cited items (`issue.sources` in `news.json`) say. A number from a news item may appear as plain text only if that exact number is in the cited title/summary (`check.py` enforces this). Attribute opinions and forecasts to their source ("○○는 … 전망했다"), never adopt them as ours.
12. **News + data**: put the issue and the indicators side by side. Do not claim the issue caused the move unless the cited source says so, and then attribute it.
13. US values in `data.json` are the close dated `target_date` (final at 07:30 KST). Do not call them "오늘".

## Banned phrases
`scripts/check.py` fails on any of these in slides or captions. Keep one phrase per line.
- 매수 추천
- 매도 추천
- 지금 사
- 지금 팔
- 사야 할
- 팔아야 할
- 담아야
- 줍줍
- 급등 예상
- 폭등 예상
- 상승 예상
- 하락 예상
- 목표가
- 수익 보장
- 원금 보장
- 무조건
- 확실한 수익
- 대박
- 떡상
- 떡락
- 리딩
- 종목 추천
- 개미 털
- 단독 입수

## Required disclaimer
- Captions: `※ 정보 제공 목적이며 투자 권유가 아닙니다.` (Instagram) / `(정보 제공용, 투자 권유 아님)` (Threads)
- CTA slide: built in by `build.py`.
