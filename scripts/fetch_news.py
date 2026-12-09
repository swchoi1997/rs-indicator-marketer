"""경제 뉴스 RSS 를 모아 posts/<run_date>/news.json 으로 저장한다. 표준 라이브러리만 사용.

기간: 기준일(base date) 00:00 KST 부터 실행 시각까지. 월요일 실행이면 기준일은 금요일이라 주말 뉴스도 들어간다.
기사 본문은 가져오지 않는다 (제목·RSS 요약·링크만).

사용법:
    python scripts/fetch_news.py                       # 오늘(KST) 실행 기준, 기준일 = 직전 평일
    python scripts/fetch_news.py --date 20261210       # 실행일 지정
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dates import KST, base_date_for, post_dir_for  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
UA = "Mozilla/5.0 (compatible; rs-indicator-marketer/1.0)"
MAX_ITEMS = 400


def feeds() -> list[tuple[str, str]]:
    text = (ROOT / "brand" / "news_sources.md").read_text(encoding="utf-8")
    sec = text.split("## Feeds", 1)[1]
    out = []
    for ln in sec.splitlines():
        if ln.startswith("- ") and "|" in ln:
            outlet, url = (x.strip() for x in ln[2:].split("|", 1))
            out.append((outlet, url))
    return out


def clean(s: str | None) -> str:
    s = html.unescape(re.sub(r"<[^>]+>", " ", s or ""))
    return re.sub(r"\s+", " ", s).strip()


def parse_date(s: str | None) -> datetime | None:
    if not s:
        return None
    try:
        d = parsedate_to_datetime(s.strip())
    except (TypeError, ValueError):
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=KST)
    return d.astimezone(KST)


def read_feed(outlet: str, url: str) -> list[dict]:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20) as res:
        root = ET.fromstring(res.read())
    items = []
    for it in root.iter("item"):
        title = clean(it.findtext("title"))
        link = (it.findtext("link") or "").strip()
        src = outlet
        source_el = it.find("source")  # Google 뉴스: 실제 매체 이름
        if source_el is not None and source_el.text:
            src = source_el.text.strip()
            title = re.sub(rf"\s+-\s+{re.escape(src)}$", "", title)
        summary = clean(it.findtext("description"))
        if summary.startswith(title[:20]):  # Google 뉴스 description 은 제목 반복이라 버린다
            summary = ""
        items.append({"title": title, "outlet": src, "url": link,
                      "published": parse_date(it.findtext("pubDate")), "summary": summary[:300]})
    return items


def norm(title: str) -> str:
    return re.sub(r"[\W_]+", "", re.sub(r"\[[^\]]*\]", "", title))[:40]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=datetime.now(KST).strftime("%Y%m%d"), help="실행일 YYYYMMDD (KST)")
    args = ap.parse_args()
    run_date = args.date
    base = base_date_for(run_date)
    start = datetime.strptime(base, "%Y%m%d").replace(tzinfo=KST)
    end = min(datetime.now(KST), datetime.strptime(run_date, "%Y%m%d").replace(tzinfo=KST) + timedelta(days=1))

    seen: set[str] = set()
    items: list[dict] = []
    errors: list[str] = []
    for outlet, url in feeds():
        got = None
        for attempt in range(2):
            if "news.google.com" in url:
                time.sleep(2 + attempt * 5)  # 연속 요청 시 429 를 피한다
            try:
                got = read_feed(outlet, url)
                break
            except Exception as e:  # 피드 하나가 실패해도 계속
                err = f"{outlet} {url}: {e}"
        if got is None:
            errors.append(err)
            continue
        for it in got:
            p = it["published"]
            if p is None or not (start <= p <= end) or not it["title"]:
                continue
            key = norm(it["title"])
            if key in seen:
                continue
            seen.add(key)
            items.append(it)
    items.sort(key=lambda x: x["published"], reverse=True)
    items = items[:MAX_ITEMS]
    for it in items:
        it["id"] = "n" + hashlib.sha1(it["url"].encode()).hexdigest()[:8]
        it["published"] = it["published"].isoformat(timespec="minutes")

    out = post_dir_for(run_date) / "news.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"run_date": run_date, "base_date": base,
                               "window": [start.isoformat(timespec="minutes"), end.isoformat(timespec="minutes")],
                               "errors": errors, "items": items}, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    print(f"saved {out}: {len(items)} items, base_date={base}, errors={len(errors)}")
    for e in errors:
        print(f"  feed error: {e}")
    return 0 if items else 1


if __name__ == "__main__":
    sys.exit(main())
