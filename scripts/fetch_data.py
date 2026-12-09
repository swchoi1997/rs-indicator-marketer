"""공개 API에서 카드뉴스용 데이터를 모아 posts/<run_date>/data.json 으로 저장한다.

07:30 KST 실행 기준: 기준일(base date) = 직전 평일. 그 시각에는 기준일의 국내 종가와
기준일 날짜의 미국 종가가 모두 확정돼 있으므로 모든 시리즈를 기준일까지 쓴다.
표준 라이브러리만 사용한다 (클라우드 실행 환경에서 추가 설치 없이 동작).

사용법:
    python scripts/fetch_data.py                 # 오늘(KST) 실행 기준
    python scripts/fetch_data.py --date 20261210 # 실행일 지정 → 기준일 20261209
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dates import KST, base_date_for, post_dir_for  # noqa: E402

BASE_URL = "https://api.rsindicatortracker.xyz/api/v1"
SITE_URL = "https://www.rsindicatortracker.xyz"

# 코드 → (표시 이름, 사이트 경로)
INDICES = {
    "KOSPI": ("코스피", "/market/kospi"),
    "KOSDAQ": ("코스닥", "/market/kosdaq"),
    "NASDAQ": ("나스닥", "/market/nasdaq"),
    "SNP500": ("S&P500", "/market/sp500"),
    "SOX": ("필라델피아 반도체", "/market/sox"),
    "VIX": ("VIX 변동성 지수", "/market/vix"),
}
MACROS = {
    "US10Y": ("미국채 10년물 금리", "/macro/us10y"),
    "KR_BOND_3Y": ("국고채 3년물 금리", "/macro/kr-bond-3y"),
    "USDKRW": ("원/달러 환율", "/macro/usdkrw"),
    "USDJPY": ("달러/엔 환율", "/macro/usdjpy"),
    "GOLD": ("금 선물", "/macro/gold"),
    "WTI": ("WTI 유가", "/macro/wti"),
}
RATE_SYMBOLS = {"US10Y", "KR_BOND_3Y"}  # API 단위가 잘못 오는 경우가 있어 % 로 고정
POLICY_RATES = {
    "RATE_US": "미국 연준",
    "RATE_KR": "한국은행",
    "RATE_JP": "일본은행",
    "RATE_EU": "유럽중앙은행",
    "RATE_GB": "영란은행",
    "RATE_CN": "중국 인민은행",
}
MACRO_GROUPS = {"INFLATION": "/macro/inflation", "EMPLOYMENT": "/macro/employment"}
INVESTOR_MARKETS = {"KOSPI": "/investor/daily-net", "KOSDAQ": "/investor/daily-net"}
SERIES_DAYS = 30  # 차트에 쓰는 최근 거래일 수
GROUP_POINTS = 13  # 월간 지표 차트 길이 (약 1년)
LOOKBACK_DAYS = 400  # 52주 최고·최저 계산용


def get(path: str, **params) -> object:
    url = f"{BASE_URL}{path}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"User-Agent": "rs-indicator-marketer/1.0"})
    with urllib.request.urlopen(req, timeout=30) as res:
        return json.loads(res.read().decode("utf-8"))


def summarize(rows: list[dict], value_key: str, base: str) -> dict | None:
    """날짜순 행 목록 → 최신값, 전일 대비, 52주 최고·최저, 최근 시계열."""
    rows = sorted((r for r in rows if r.get(value_key) is not None and r["date"] <= base),
                  key=lambda r: r["date"])
    if len(rows) < 2:
        return None
    last, prev = rows[-1], rows[-2]
    close, prev_close = float(last[value_key]), float(prev[value_key])
    year_ago = (datetime.strptime(last["date"], "%Y%m%d") - timedelta(days=365)).strftime("%Y%m%d")
    year = [float(r[value_key]) for r in rows if r["date"] > year_ago]
    change = close - prev_close
    return {
        "period": "D",
        "date": last["date"],
        "close": round(close, 4),
        "prev_date": prev["date"],
        "prev_close": round(prev_close, 4),
        "change": round(change, 4),
        "change_pct": round(change / prev_close * 100, 2) if prev_close else None,
        "high_52w": round(max(year), 4),
        "low_52w": round(min(year), 4),
        "is_52w_high": close >= max(year),
        "is_52w_low": close <= min(year),
        "series": [{"date": r["date"], "close": round(float(r[value_key]), 4)} for r in rows[-SERIES_DAYS:]],
    }


def fetch_indices(start: str, base: str) -> dict:
    rows = get("/market/index-candles", start_date=start, end_date=base,
               index_code=",".join(INDICES), period_type="D")
    out = {}
    for code, (name, path) in INDICES.items():
        s = summarize([r for r in rows if r["index_code"] == code], "close", base)
        if s:
            out[code] = {"name": name, "unit": "pt", "url": SITE_URL + path, **s}
    return out


def fetch_macros(start: str, base: str) -> dict:
    rows = get("/market/macro-indicators", start_date=start, end_date=base,
               symbol=",".join(MACROS), period_type="D")
    out = {}
    for sym, (name, path) in MACROS.items():
        mine = [r for r in rows if r["symbol"] == sym]
        s = summarize(mine, "value", base)
        if s:
            unit = "%" if sym in RATE_SYMBOLS else (mine[-1].get("unit") or "")
            out[sym] = {"name": name, "unit": unit, "url": SITE_URL + path, **s}
    return out


def fetch_policy_rates(start: str, base: str) -> dict:
    """중앙은행별 현재 기준금리와 마지막 변경 (1년 안)."""
    d = get("/market/policy-rates", start_date=start, end_date=base)
    timeline = sorted(d.get("timeline") or [], key=lambda r: r["date"])
    out = {}
    for sym, name in POLICY_RATES.items():
        latest = (d.get("latest_rates") or {}).get(sym)
        if not latest:
            continue
        last_change = None
        prev = None
        for row in timeline:
            v = row.get(sym)
            if v is None:
                continue
            if prev is not None and v != prev:
                last_change = {"date": row["date"], "from": prev, "to": v, "diff": round(v - prev, 4)}
            prev = v
        out[sym] = {"name": name, "unit": "%", "close": latest["value"], "date": latest["date"],
                    "last_change": last_change, "url": SITE_URL + "/macro/policy-rates"}
    return out


def fetch_macro_groups(start: str, base: str) -> dict:
    """물가(전년 대비 %)·고용(전월 대비 증감, 실업률 등) 최신 발표치."""
    out = {}
    for group, path in MACRO_GROUPS.items():
        d = get("/market/macro-series-group", group=group, start_date=start, end_date=base)
        series = {}
        for s in d.get("series", []):
            tr = s.get("transform")
            if tr == "yoy":
                pts = [(p["date"], p["change"]) for p in s["points"] if p.get("change") is not None]
                unit = "%"
            elif tr == "mom_diff":
                pts = [(p["date"], p["change"]) for p in s["points"] if p.get("change") is not None]
                unit = "천 명"
            else:
                pts = [(p["date"], p["value"]) for p in s["points"] if p.get("value") is not None]
                unit = s.get("unit") or ""
            if len(pts) < 2:
                continue
            (pd, pv), (ld, lv) = pts[-2], pts[-1]
            weekly = len(pts) > 2 and (datetime.strptime(ld, "%Y%m%d") - datetime.strptime(pd, "%Y%m%d")).days < 10
            if tr == "yoy":
                name = f"미국 {s['name']} 상승률(전년 대비)"
            elif tr == "mom_diff":
                name = f"미국 {s['name']} 증감(전월 대비)"
            else:
                name = f"미국 {s['name']}"
            series[s["symbol"]] = {
                "name": name, "unit": unit, "transform": tr, "core": s.get("core", False),
                "period": "W" if weekly else "M", "source": s.get("source"),
                "date": ld, "close": round(lv, 4), "prev_date": pd, "prev_close": round(pv, 4),
                "change": round(lv - pv, 4), "change_pct": None,
                "series": [{"date": dt, "close": round(v, 4)} for dt, v in pts[-GROUP_POINTS:]],
                "url": SITE_URL + path,
            }
        out[group] = {"title": d.get("title", group), "url": SITE_URL + path, "series": series}
    return out


def fetch_investor(base: str) -> dict:
    out = {}
    for market, path in INVESTOR_MARKETS.items():
        d = get("/market/investor-daily-net", market_type=market, dt=base)
        items = d.get("items") or []
        if not items or d.get("dt") != base:
            continue
        last = items[-1]
        if not any(last.get(k) for k in ("foreigner_net", "institution_net", "individual_net")):
            continue
        out[market] = {
            "dt": d["dt"],
            "provisional": True,  # 장후 가집계 (확정치 아님)
            "last_sync_at": d.get("last_sync_at"),
            "unit": "원",
            "foreigner_net": last.get("foreigner_net"),
            "institution_net": last.get("institution_net"),
            "individual_net": last.get("individual_net"),
            "pension_fund_net": last.get("pension_fund_net"),
            "url": SITE_URL + path,
        }
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=datetime.now(KST).strftime("%Y%m%d"), help="실행일 YYYYMMDD (KST)")
    args = ap.parse_args()

    run_date = args.date
    base = base_date_for(run_date)
    start = (datetime.strptime(base, "%Y%m%d") - timedelta(days=LOOKBACK_DAYS)).strftime("%Y%m%d")
    errors: list[str] = []
    data: dict = {
        "run_date": run_date,
        "target_date": base,  # 카드가 다루는 날 (= 기준일)
        "generated_at": datetime.now(KST).isoformat(timespec="seconds"),
        "site_url": SITE_URL,
    }
    for key, fn, fargs in (
        ("indices", fetch_indices, (start, base)),
        ("macro", fetch_macros, (start, base)),
        ("policy_rates", fetch_policy_rates, (start, base)),
        ("macro_groups", fetch_macro_groups, (start, base)),
        ("investor", fetch_investor, (base,)),
    ):
        try:
            data[key] = fn(*fargs)
        except Exception as e:  # 일부 실패해도 나머지로 카드를 만들 수 있게 기록만 한다
            data[key] = {}
            errors.append(f"{key}: {e}")
    kospi = data["indices"].get("KOSPI")
    data["is_kr_trading_day"] = bool(kospi and kospi["date"] == base)
    data["errors"] = errors

    out = post_dir_for(run_date) / "data.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"saved {out}")
    print(f"base_date={base} is_kr_trading_day={data['is_kr_trading_day']} indices={list(data['indices'])} "
          f"macro={list(data['macro'])} policy_rates={list(data['policy_rates'])} "
          f"macro_groups={ {k: list(v['series']) for k, v in data['macro_groups'].items()} } "
          f"investor={list(data['investor'])} errors={errors}")
    return 0 if data["indices"] or data["macro"] else 1


if __name__ == "__main__":
    sys.exit(main())
