# Product

**Indicator Tracker** (https://www.rsindicatortracker.xyz): a free market-indicator dashboard. No sign-up. Updated every day.

One-liner (Korean, reuse freely): 코스피·코스닥·나스닥 지수, 외국인·기관·개인 수급, 금리·환율·원자재 거시지표를 한 화면에서 보는 무료 대시보드.

Why it exists: to understand the market you need indices, rates, FX, and investor flows together, but they are scattered across sites. This puts them on the same period buttons and the same chart style.

## Target persona
- Korean retail investors, 20s–40s, who check the market after work and want context, not tips.
- Finance-curious beginners who want to learn what moves the market (rates, FX, flows).
- Tone they like: clear numbers, short sentences, no hype.

## Pages (use these exact paths for `feature` slides and links)
| Area | Page | Path |
|---|---|---|
| Summary | 오늘 시장 요약 | `/summary` |
| Market index | 코스피 / 코스닥 / 나스닥 / S&P500 / 필라델피아 반도체 / VIX (candles, MA, Bollinger, Ichimoku) | `/market/kospi`, `/market/kosdaq`, `/market/nasdaq`, `/market/sp500`, `/market/sox`, `/market/vix` |
| Investor flows | 주체별 순매수 (1일, intraday 5-min provisional) | `/investor/daily-net` |
| Investor flows | 주체별 누적 수급 | `/investor/cumulative` |
| Investor flows | 주체별 수급 이력 | `/investor/net` |
| Macro | 미국채 10년물 / 국고채 3년물 / 금 / WTI / 원·달러 / 달러·엔 | `/macro/us10y`, `/macro/kr-bond-3y`, `/macro/gold`, `/macro/wti`, `/macro/usdkrw`, `/macro/usdjpy` |
| Macro | 주요국 기준금리 비교 (Fed, BOK, BOJ, ECB, BOE, PBOC) | `/macro/policy-rates` |
| Macro | 물가 지표 (CPI, PCE, PPI; YoY) | `/macro/inflation` |
| Macro | 고용 지표 (NFP, unemployment, jobless claims) | `/macro/employment` |
| Stocks | 관심 종목 (KR) / US stocks via TradingView | `/stock/005930`, `/us/nvda`, `/us/other` |
| Fun | 그때 샀더라면 (what-if calculator) | `/fun/what-if` |
| Fun | 오늘의 상승·하락 투표 | `/fun/vote` |
| Guide | 사용 가이드 | `/guide` |

## Data available to cards (`data.json`)
- `indices.<KOSPI|KOSDAQ|NASDAQ|SNP500|SOX|VIX>` and `macro.<US10Y|KR_BOND_3Y|USDKRW|USDJPY|GOLD|WTI>`: `name, unit, date, close, prev_close, change, change_pct, high_52w, low_52w, is_52w_high, is_52w_low, series[30], url`.
- `investor.<KOSPI|KOSDAQ>`: `dt, foreigner_net, institution_net, individual_net, pension_fund_net` (KRW, provisional).
- `policy_rates.<RATE_US|RATE_KR|RATE_JP|RATE_EU|RATE_GB|RATE_CN>`: `name, close, date, last_change {date, from, to, diff}` (within the last year, or null).
- `macro_groups.<INFLATION|EMPLOYMENT>.series.<SYMBOL>`: latest release, same fields as a daily series plus `period` (`M` or `W`), `transform`; `change_pct` is null (use `|chg`). INFLATION values are YoY %; US_NFP is the monthly change in thousands; US_UNRATE %; US_ICSA count.
- `target_date`: the day the set covers (previous weekday). `is_kr_trading_day`: false on a KR holiday.
- `news.json` (separate file): `items[] {id, title, outlet, url, published, summary}`.
