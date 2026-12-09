# Topics → related indicators

Use this table to decide whether the chosen issue has related indicators (step 2 of the set) and which app page fits (optional `feature` slide). Pick 1–3 refs that the reader can see moved with the issue. If the issue matches no row, or the matching refs have no data for `target_date`, the set has no related part: use the fallback in `calendar.md`.

| Topic (Korean keywords in news) | Related refs (`data.json`) | Slide types | App page |
|---|---|---|---|
| 환율, 달러, 원화, 엔화, 엔저, 외환 | `macro.USDKRW`, `macro.USDJPY` | `stat`, `grid` | `/macro/usdkrw` |
| 연준, Fed, FOMC, 파월, 금리 인상/인하, 기준금리, 한은, 금통위, BOJ, ECB | `policy_rates`, `macro.US10Y`, `macro.KR_BOND_3Y` | `rates`, `stat`, `grid` | `/macro/policy-rates` |
| 국채, 미국채, 채권 금리, 국채 금리 | `macro.US10Y`, `macro.KR_BOND_3Y` | `stat`, `grid` | `/macro/us10y` |
| 물가, CPI, PCE, PPI, 인플레이션 | `macro_groups.INFLATION.series.*` (US_CPI, US_CORE_CPI, US_PCE, US_PPI…) | `stat`, `grid` | `/macro/inflation` |
| 고용, 일자리, 비농업, 실업률, 실업수당 | `macro_groups.EMPLOYMENT.series.*` (US_NFP, US_UNRATE, US_ICSA) | `stat`, `grid` | `/macro/employment` |
| 반도체, AI, 엔비디아, 메모리, HBM, 삼성전자, SK하이닉스 | `indices.SOX`, `indices.NASDAQ`, `indices.KOSPI` | `grid`, `stat` | `/market/sox` |
| 뉴욕증시, 미국 증시, 나스닥, S&P | `indices.NASDAQ`, `indices.SNP500`, `indices.VIX` | `grid`, `stat` | `/market/nasdaq` |
| 코스피, 코스닥, 국내 증시, 증시 마감 | `indices.KOSPI`, `indices.KOSDAQ`, `investor.KOSPI` | `stat`, `flows` | `/summary` |
| 외국인 매도/매수, 기관, 개인, 수급, 연기금 | `investor.KOSPI`, `investor.KOSDAQ` | `flows` | `/investor/daily-net` |
| 유가, 원유, OPEC, 중동, 이란, 이스라엘(에너지 관련일 때) | `macro.WTI` | `stat` | `/macro/wti` |
| 금값, 금 시세, 안전자산 | `macro.GOLD`, `indices.VIX` | `stat`, `grid` | `/macro/gold` |
| 변동성, 공포지수, 급락, 폭락(시장 전체) | `indices.VIX`, `indices.KOSPI`, `indices.SNP500` | `grid`, `stat` | `/market/vix` |

Not related (use the fallback): single-company events without a market-wide angle, real estate policy, politics without a market link, crypto, earnings of one firm. A single-company story may still lead if it moved an index we track (e.g. a chip export ban → `indices.SOX`); then talk about the index, not the stock.
