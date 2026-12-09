"""cards.json + data.json → 슬라이드 HTML·PNG와 최종 캡션.

숫자는 에이전트가 직접 쓰지 않는다. 텍스트 안의 {{경로|형식}} 자리표시자를 data.json 값으로 채운다.

사용법:
    python scripts/build.py posts/2026-12-09            # HTML + PNG + 캡션
    python scripts/build.py posts/2026-12-09 --html-only

자리표시자 형식 (경로 예: indices.KOSPI, macro.US10Y, investor.KOSPI.foreigner_net):
    {{indices.KOSPI.close}}          값 (단위에 맞춰: 5,260.88 / 4.98% / 1,319.53원)
    {{indices.KOSPI|pct}}            등락률, 부호 포함 (+0.84% / -1.27%)
    {{indices.KOSPI|pctabs}}         등락률, 부호 없음 (1.27%)
    {{indices.KOSPI|chg}}            전일 대비 변화, 부호 포함 (-67.53 / +0.05%p)
    {{indices.KOSPI|updown}}         상승 / 하락 / 보합
    {{indices.KOSPI|date}}           해당 값의 날짜 (12월 9일)
    {{investor.KOSPI.foreigner_net|krw}}     금액, 부호 포함 (-1.1조 원 / +583억 원)
    {{investor.KOSPI.foreigner_net|krwabs}}  금액, 부호 없음
    {{investor.KOSPI.foreigner_net|buysell}} 순매수 / 순매도
    {{target_date|date}}             기준일 (카드가 다루는 날)
    {{macro_groups.INFLATION.series.US_CPI}}         월간 지표 최신 발표치 (3.72%)
    {{macro_groups.INFLATION.series.US_CPI|chg}}     직전 발표 대비 (+0.37%p). 월간 지표는 |pct 대신 |chg
    {{macro_groups.INFLATION.series.US_CPI|date}}    기준 월 (2026년 9월)
    {{policy_rates.RATE_US}}         기준금리 (4.00%)
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import chart_svg  # noqa: E402
from chart_svg import flow_bars, line_chart, trend_color  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CSS = (ROOT / "templates" / "card.css").read_text(encoding="utf-8")


def load_theme(path: Path) -> None:
    """테마 CSS 를 읽고, 그 안의 /* chart {...} */ JSON 으로 차트 색을 맞춘다."""
    global CSS
    CSS = path.read_text(encoding="utf-8")
    m = re.search(r"/\*\s*chart\s*(\{.*?\})\s*\*/", CSS, re.S)
    if m:
        chart_svg.set_theme(json.loads(m.group(1)))


WINDOW_TITLES = {"cover": "오늘의 시장", "news": "뉴스", "stat": "현재가", "grid": "관심 지표",
                 "flows": "투자자별 매매동향", "rates": "주요국 기준금리", "text": "메모",
                 "feature": "화면 소개", "cta": "Indicator Tracker"}
FONT_DIR = (ROOT / "assets" / "fonts").as_uri()
BRAND = "Indicator Tracker"
SITE = "rsindicatortracker.xyz"
W, H = 1080, 1350
PLACEHOLDER = re.compile(r"\{\{\s*([\w.]+)\s*(?:\|\s*(\w+))?\s*\}\}")
FLOW_NAMES = (("foreigner_net", "외국인"), ("institution_net", "기관"), ("individual_net", "개인"))


class BuildError(Exception):
    pass


# ---------- 값 찾기·형식 ----------

def lookup(data: dict, path: str):
    cur = data
    for part in path.split("."):
        if not isinstance(cur, dict) or part not in cur:
            raise BuildError(f"data.json 에 없는 경로: {path}")
        cur = cur[part]
    return cur


def series_of(data: dict, path: str) -> dict:
    """경로가 지표(indices.X / macro.X)를 가리키면 그 dict, 값 필드를 가리키면 부모 dict."""
    obj = lookup(data, path)
    if isinstance(obj, dict):
        return obj
    return lookup(data, path.rsplit(".", 1)[0])


def fmt_date(d: str) -> str:
    dt = datetime.strptime(d, "%Y%m%d")
    return f"{dt.month}월 {dt.day}일"


def fmt_period(d: str, period: str = "D") -> str:
    """일간: 12월 9일 / 월간: 2026년 9월 / 주간: 11월 28일 주."""
    dt = datetime.strptime(d, "%Y%m%d")
    if period == "M":
        return f"{dt.year}년 {dt.month}월"
    if period == "W":
        return f"{dt.month}월 {dt.day}일 주"
    return f"{dt.month}월 {dt.day}일"


def fmt_value(v: float, unit: str) -> str:
    if unit == "천 명":
        return f"{v:+,.0f}천 명"
    if unit == "건":
        return f"{v:,.0f}건"
    if unit == "%":
        return f"{v:.2f}%"
    if unit == "KRW":
        return f"{v:,.2f}원"
    if unit == "USD":
        return f"${v:,.2f}"
    return f"{v:,.2f}"


def fmt_krw(v: float, signed: bool) -> str:
    a = abs(v)
    if a >= 1e12:
        s = f"{a / 1e12:.1f}조 원"
    elif a >= 1e8:
        s = f"{a / 1e8:,.0f}억 원"
    else:
        s = f"{a / 1e4:,.0f}만 원"
    if not signed:
        return s
    return ("+" if v > 0 else "-" if v < 0 else "") + s


def render_placeholder(data: dict, path: str, fmt: str | None) -> str:
    if path == "target_date":
        return fmt_date(data["target_date"])
    obj = lookup(data, path)
    if fmt in (None, "num"):
        if isinstance(obj, dict):
            return fmt_value(obj["close"], obj.get("unit", ""))
        parent = series_of(data, path)
        field = path.rsplit(".", 1)[1]
        if field in ("close", "prev_close", "high_52w", "low_52w"):
            return fmt_value(obj, parent.get("unit", ""))
        if field.endswith("_net"):
            return fmt_krw(obj, signed=True)
        return f"{obj:,}" if isinstance(obj, (int, float)) else str(obj)
    if fmt in ("krw", "krwabs", "buysell"):
        if fmt == "buysell":
            return "순매수" if obj > 0 else "순매도" if obj < 0 else "보합"
        return fmt_krw(obj, signed=fmt == "krw")
    s = series_of(data, path)
    if fmt in ("pct", "pctabs") and s.get("change_pct") is None:
        raise BuildError(f"{path} 는 등락률이 없는 지표 → |chg 를 쓸 것")
    if fmt == "pct":
        return f"{s['change_pct']:+.2f}%"
    if fmt == "pctabs":
        return f"{abs(s['change_pct']):.2f}%"
    if fmt == "chg":
        return change_text(s)
    if fmt == "updown":
        return "상승" if s["change"] > 0 else "하락" if s["change"] < 0 else "보합"
    if fmt == "date":
        return fmt_period(s.get("date") or s.get("dt"), s.get("period", "D"))
    raise BuildError(f"모르는 형식: {fmt} ({path})")


def fill(text: str, data: dict) -> str:
    return PLACEHOLDER.sub(lambda m: render_placeholder(data, m.group(1), m.group(2)), text)


def rich(text: str, data: dict) -> str:
    """자리표시자 채우기 + HTML 이스케이프 + *강조* → <em>."""
    s = html.escape(fill(text, data))
    s = re.sub(r"\*(.+?)\*", r"<em>\1</em>", s)
    return s.replace("\n", "<br/>")


# ---------- 슬라이드 ----------

def change_text(s: dict) -> str:
    """직전 값 대비 변화. % 단위는 %p, 인원·건수는 단위 포함."""
    c = s["change"]
    unit = s.get("unit", "")
    if unit == "%":
        return f"{c:+.2f}%p"
    if unit in ("천 명", "건"):
        return f"{c:+,.0f}{'천 명' if unit == '천 명' else '건'}"
    return f"{c:+,.2f}"


def change_badge(s: dict) -> str:
    color = trend_color(s["change"])
    arrow = "▲" if s["change"] > 0 else "▼" if s["change"] < 0 else "-"
    prev = "전월 대비" if s.get("period") == "M" else "전주 대비" if s.get("period") == "W" else ""
    if s.get("change_pct") is None or s.get("unit") == "%":
        main_txt = change_text(s).lstrip("+-")
        return (f'<span class="badge" style="color:{color}">{arrow} {html.escape(main_txt)}'
                f'<small>{prev}</small></span>')
    return (f'<span class="badge" style="color:{color}">{arrow} {abs(s["change_pct"]):.2f}%'
            f'<small>{html.escape(change_text(s))}</small></span>')


def slide_cover(sl: dict, data: dict) -> str:
    return (f'<div class="cover"><div class="kicker">{rich(sl.get("kicker", ""), data)}</div>'
            f'<h1>{rich(sl["title"], data)}</h1>'
            f'<p class="sub">{rich(sl.get("subtitle", ""), data)}</p></div>')


def slide_stat(sl: dict, data: dict) -> str:
    s = series_of(data, sl["ref"])
    values = [p["close"] for p in s["series"]]
    per = s.get("period", "D")
    chart = line_chart(values, 940, 420, trend_color(s["change"]),
                       labels=(fmt_period(s["series"][0]["date"], per), fmt_period(s["series"][-1]["date"], per)))
    hl = ""
    if s.get("is_52w_high"):
        hl = '<span class="tag up">52주 최고</span>'
    elif s.get("is_52w_low"):
        hl = '<span class="tag down">52주 최저</span>'
    return (f'<div class="stat"><div class="label">{html.escape(s["name"])} {hl}</div>'
            f'<div class="date">{fmt_period(s["date"], per)} 기준</div>'
            f'<div class="big">{html.escape(fmt_value(s["close"], s.get("unit", "")))}</div>'
            f'{change_badge(s)}<div class="chart">{chart}</div>'
            f'<p class="note">{rich(sl.get("note", ""), data)}</p></div>')


def tile_change(s: dict) -> str:
    """금리처럼 % 단위 지표는 %p 변화, 등락률이 없는 지표는 변화량, 나머지는 등락률."""
    if s.get("unit") == "%" or s.get("change_pct") is None:
        return change_text(s)
    return f"{s['change_pct']:+.2f}%"


def slide_grid(sl: dict, data: dict) -> str:
    tiles = []
    for ref in sl["refs"]:
        s = series_of(data, ref)
        color = trend_color(s["change"])
        spark = line_chart([p["close"] for p in s["series"]], 420, 110, color, fill=False, stroke=4)
        tiles.append(f'<div class="tile"><div class="t-name">{html.escape(s["name"])}</div>'
                     f'<div class="t-val">{html.escape(fmt_value(s["close"], s.get("unit", "")))}</div>'
                     f'<div class="t-chg" style="color:{color}">{tile_change(s)}</div>'
                     f'<div class="t-spark">{spark}</div></div>')
    return (f'<div class="grid-wrap"><h2>{rich(sl.get("title", ""), data)}</h2>'
            f'<div class="grid n{len(tiles)}">{"".join(tiles)}</div>'
            f'<p class="note">{rich(sl.get("note", ""), data)}</p></div>')


def slide_flows(sl: dict, data: dict) -> str:
    market = sl["market"]
    inv = lookup(data, f"investor.{market}")
    rows = [(name, inv[k], fmt_krw(inv[k], signed=True)) for k, name in FLOW_NAMES if inv.get(k) is not None]
    bars = flow_bars(rows, 940)
    return (f'<div class="flows"><div class="label">{html.escape(market)} 투자자별 순매수</div>'
            f'<div class="date">{fmt_date(inv["dt"])} · 장 마감 후 잠정치</div>'
            f'<h2>{rich(sl.get("title", ""), data)}</h2>'
            f'<div class="legend"><span>← 순매도</span><span>순매수 →</span></div>'
            f'<div class="bars">{bars}</div>'
            f'<p class="note">{rich(sl.get("note", ""), data)}</p></div>')


def slide_news(sl: dict, data: dict) -> str:
    """어제의 이슈. 제목·요약은 우리 말로 쓰고, 출처 매체 이름은 news.json 에서 가져온다."""
    news = data.get("news") or {}
    srcs = [news[i] for i in sl.get("sources", []) if i in news]
    if not srcs:
        raise BuildError("news 슬라이드: sources 의 id 가 news.json 에 없음")
    outlets = list(dict.fromkeys(x["outlet"] for x in srcs))
    lines = "".join(f"<li>{rich(b, data)}</li>" for b in sl.get("body", []))
    return (f'<div class="news"><div class="kicker">{rich(sl.get("kicker", "{{target_date|date}} 시장 이슈"), data)}</div>'
            f'<h2>{rich(sl["headline"], data)}</h2><ul>{lines}</ul>'
            f'<div class="source">출처: {html.escape(", ".join(outlets[:3]))}</div></div>')


def slide_rates(sl: dict, data: dict) -> str:
    """주요국 기준금리 막대 + 마지막 변경."""
    rates = data.get("policy_rates") or {}
    refs = sl.get("refs") or list(rates)
    rows = [rates[r] for r in refs if r in rates]
    top = max((r["close"] for r in rows), default=1) or 1
    out = []
    for r in rows:
        lc = r.get("last_change")
        if lc and abs(lc["diff"]) >= 0.05:
            word = "인상" if lc["diff"] > 0 else "인하"
            color = trend_color(lc["diff"])
            chg = f'<span style="color:{color}">{fmt_date(lc["date"])} {abs(lc["diff"]):.2f}%p {word}</span>'
        else:
            chg = '<span class="muted">1년간 변동 없음</span>'
        out.append(f'<div class="rate-row"><div class="r-name">{html.escape(r["name"])}</div>'
                   f'<div class="r-bar"><i style="width:{r["close"] / top * 100:.1f}%"></i></div>'
                   f'<div class="r-val">{r["close"]:.2f}%</div><div class="r-chg">{chg}</div></div>')
    return (f'<div class="rates"><div class="label">주요국 기준금리</div>'
            f'<div class="date">{fmt_date(data["target_date"])} 기준</div>'
            f'<h2>{rich(sl.get("title", ""), data)}</h2><div class="rate-list">{"".join(out)}</div>'
            f'<p class="note">{rich(sl.get("note", ""), data)}</p></div>')


def slide_text(sl: dict, data: dict) -> str:
    items = "".join(f"<li>{rich(b, data)}</li>" for b in sl.get("body", []))
    return f'<div class="text"><h2>{rich(sl["title"], data)}</h2><ul>{items}</ul></div>'


def slide_feature(sl: dict, data: dict, shots: dict[str, Path]) -> str:
    items = "".join(f"<li>{rich(b, data)}</li>" for b in sl.get("body", []))
    shot = shots.get(sl["page"])
    phone = f'<div class="phone"><img src="{shot.as_uri()}"/></div>' if shot else ""
    return (f'<div class="feature"><div class="kicker">{rich(sl.get("kicker", "앱 기능 소개"), data)}</div>'
            f'<h2>{rich(sl["title"], data)}</h2><div class="f-body"><ul>{items}</ul>{phone}</div>'
            f'<div class="path">{SITE}{html.escape(sl["page"])}</div></div>')


def slide_cta(sl: dict, data: dict) -> str:
    title = rich(sl.get("title", "매일 업데이트되는 시장 지표,\n*한 화면*에서 무료로"), data)
    return (f'<div class="cta"><h2>{title}</h2>'
            f'<div class="url">{SITE}</div><div class="hint">프로필 링크에서 바로 볼 수 있어요</div>'
            f'<p class="disclaimer">이 콘텐츠는 정보 제공 목적이며 투자 권유가 아닙니다. '
            f'투자 판단과 책임은 본인에게 있습니다.</p></div>')


RENDERERS = {"cover": slide_cover, "news": slide_news, "stat": slide_stat, "grid": slide_grid,
             "flows": slide_flows, "rates": slide_rates, "text": slide_text, "cta": slide_cta}


def page(body: str, idx: int, total: int, kind: str, direction: str = "flat") -> str:
    wt = WINDOW_TITLES.get(kind, "")
    return f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"/>
<style>{CSS.replace("__FONT_DIR__", FONT_DIR)}</style></head>
<body><div class="card k-{kind} dir-{direction}" data-wt="[{idx:04d}] {wt}"><header><span class="brand">{BRAND}</span><span class="pg">{idx}/{total}</span></header>
<main>{body}</main>
<footer><span>{SITE}</span><span>정보 제공용 · 투자 권유 아님</span></footer></div></body></html>"""


# ---------- 실행 ----------

def screenshot_pages(paths: list[str], out_dir: Path) -> dict[str, Path]:
    from playwright.sync_api import sync_playwright

    shots = {}
    out_dir.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 390, "height": 760}, device_scale_factor=2,
                                  color_scheme="dark", locale="ko-KR")
        for path in paths:
            pg = ctx.new_page()
            pg.goto(f"https://www.{SITE}{path}", wait_until="networkidle", timeout=60000)
            pg.wait_for_timeout(1500)
            # 사이트 공지 팝업이 떠 있으면 닫는다 (캡처에 공지가 찍히지 않게)
            for label in ("다시 보지 않기", "닫기"):
                btn = pg.get_by_text(label, exact=True)
                if btn.count():
                    try:
                        btn.first.click(timeout=3000)
                        break
                    except Exception:
                        pass
            pg.wait_for_timeout(2000)
            # 하단 메뉴 같은 화면 고정 요소가 내용을 가리지 않게 숨긴다 (상단 헤더는 남김)
            pg.evaluate("""() => {
                for (const el of document.querySelectorAll('body *')) {
                    const cs = getComputedStyle(el);
                    if ((cs.position === 'fixed' || cs.position === 'sticky')
                        && el.getBoundingClientRect().top > window.innerHeight / 2) {
                        el.style.display = 'none';
                    }
                }
            }""")
            pg.wait_for_timeout(200)
            f = out_dir / (path.strip("/").replace("/", "_") + ".png")
            pg.screenshot(path=str(f))
            shots[path] = f
            pg.close()
        browser.close()
    return shots


def render_png(html_files: list[Path], out_dir: Path) -> list[Path]:
    from playwright.sync_api import sync_playwright

    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("*.png"):
        old.unlink()
    outs = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        pg = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        for f in html_files:
            pg.goto(f.as_uri())
            pg.evaluate("document.fonts.ready")
            pg.wait_for_timeout(150)
            o = out_dir / (f.stem + ".png")
            pg.screenshot(path=str(o), clip={"x": 0, "y": 0, "width": W, "height": H})
            outs.append(o)
        browser.close()
    return outs


def market_direction(data: dict, cards: dict) -> str:
    """세트의 대표 방향 (표지 색). cards.tone 이 있으면 그것, 없으면 코스피 등락."""
    tone = cards.get("tone")
    if tone in ("up", "down", "flat"):
        return tone
    k = (data.get("indices") or {}).get("KOSPI")
    if not k or not k.get("change"):
        return "flat"
    return "up" if k["change"] > 0 else "down"


def build(post_dir: Path, html_only: bool = False) -> None:
    data = json.loads((post_dir / "data.json").read_text(encoding="utf-8"))
    news_file = post_dir / "news.json"
    if news_file.exists():
        data["news"] = {x["id"]: x for x in json.loads(news_file.read_text(encoding="utf-8"))["items"]}
    cards = json.loads((post_dir / "cards.json").read_text(encoding="utf-8"))
    slides = cards["slides"]
    direction = market_direction(data, cards)

    feature_pages = [s["page"] for s in slides if s["type"] == "feature"]
    shots = screenshot_pages(feature_pages, post_dir / "shots") if feature_pages and not html_only else {}

    sdir = post_dir / "slides"
    sdir.mkdir(exist_ok=True)
    for old in sdir.glob("*.html"):
        old.unlink()
    files = []
    for i, sl in enumerate(slides, 1):
        if sl["type"] == "feature":
            body = slide_feature(sl, data, shots)
        elif sl["type"] in RENDERERS:
            body = RENDERERS[sl["type"]](sl, data)
        else:
            raise BuildError(f"모르는 슬라이드 type: {sl['type']}")
        f = sdir / f"{i:02d}-{sl['type']}.html"
        f.write_text(page(body, i, len(slides), sl["type"], direction), encoding="utf-8")
        files.append(f)

    for name in ("caption_instagram", "caption_threads"):
        src = post_dir / f"{name}.tpl.md"
        if src.exists():
            (post_dir / f"{name}.md").write_text(fill(src.read_text(encoding="utf-8"), data), encoding="utf-8")

    if not html_only:
        pngs = render_png(files, post_dir / "png")
        print("\n".join(str(p) for p in pngs))
    print(f"built {len(files)} slides in {post_dir}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("post_dir")
    ap.add_argument("--html-only", action="store_true")
    ap.add_argument("--theme", help="테마 CSS 경로 (기본: templates/card.css)")
    a = ap.parse_args()
    try:
        if a.theme:
            load_theme(Path(a.theme).resolve())
        else:
            load_theme(ROOT / "templates" / "card.css")
        build(Path(a.post_dir).resolve(), a.html_only)
    except BuildError as e:
        print(f"BUILD ERROR: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
