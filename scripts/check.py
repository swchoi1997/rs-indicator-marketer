"""카드뉴스 세트 자동 점검. 실패가 하나라도 있으면 종료 코드 1.

사용법:
    python scripts/check.py posts/2026-12-09

점검 항목:
  - cards.json 구조: 슬라이드 3~7장, 첫 장 cover, 마지막 장 cta, 알려진 type
  - 뉴스: issue.sources 가 news.json 에 있고, 2번째 슬라이드가 news (그 sources 를 인용)
  - 숫자 직접 입력 금지: 자리표시자 밖에 소수·퍼센트·천 단위 숫자가 있으면 실패.
    단, 인용한 뉴스(issue.sources)의 제목·요약에 그대로 있는 숫자는 허용
  - PNG: 슬라이드 수와 같고 각 1080x1350
  - 캡션: Instagram ≤ 2200자·해시태그 ≤ 10개, Threads ≤ 500자, 둘 다 면책 문구 포함
  - 금지 표현: brand/compliance.md 의 "## Banned phrases" 목록이 슬라이드·캡션에 없을 것
"""
from __future__ import annotations

import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TYPES = {"cover", "news", "stat", "grid", "flows", "rates", "text", "feature", "cta"}
PLACEHOLDER = re.compile(r"\{\{[^}]*\}\}")
# 자리표시자 밖에서 금지하는 숫자: 소수, 퍼센트, 천 단위 쉼표, 3자리 이상 (연도 19xx/20xx 제외)
RAW_NUMBER = re.compile(r"\d+\.\d+|\d+\s*%|\d{1,3}(?:,\d{3})+|(?<![\d])(?!(?:19|20)\d\d(?!\d))\d{3,}")
DISCLAIMER = "투자 권유"


def banned_phrases() -> list[str]:
    text = (ROOT / "brand" / "compliance.md").read_text(encoding="utf-8")
    m = re.search(r"^## Banned phrases\s*\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    if not m:
        return []
    return [ln[2:].split("  #")[0].strip().strip("`") for ln in m.group(1).splitlines() if ln.startswith("- ")]


def png_size(p: Path) -> tuple[int, int]:
    with p.open("rb") as f:
        head = f.read(24)
    return struct.unpack(">II", head[16:24])


def strings_in(obj) -> list[str]:
    if isinstance(obj, str):
        return [obj]
    if isinstance(obj, list):
        return [s for x in obj for s in strings_in(x)]
    if isinstance(obj, dict):
        return [s for k, v in obj.items() if k not in ("ref", "refs", "page", "market", "type", "date", "kind", "sources")
                for s in strings_in(v)]
    return []


def visible_text(html: str) -> str:
    html = re.sub(r"<style.*?</style>", " ", html, flags=re.S)
    html = re.sub(r"<svg.*?</svg>", " ", html, flags=re.S)
    return re.sub(r"<[^>]+>", " ", html)


def check(post: Path) -> list[str]:
    errs: list[str] = []
    cards = json.loads((post / "cards.json").read_text(encoding="utf-8"))
    slides = cards.get("slides", [])
    if not 3 <= len(slides) <= 7:
        errs.append(f"슬라이드 수 {len(slides)} (3~7장이어야 함)")
    if slides and slides[0].get("type") != "cover":
        errs.append("첫 장은 cover 여야 함")
    if slides and slides[-1].get("type") != "cta":
        errs.append("마지막 장은 cta 여야 함")
    for i, sl in enumerate(slides, 1):
        if sl.get("type") not in TYPES:
            errs.append(f"{i}번 슬라이드: 모르는 type {sl.get('type')}")

    news_file = post / "news.json"
    news = {x["id"]: x for x in json.loads(news_file.read_text(encoding="utf-8"))["items"]} if news_file.exists() else {}
    issue = cards.get("issue") or {}
    cited = issue.get("sources") or []
    if not cited:
        errs.append("cards.json: issue.sources 없음 (고른 뉴스 id 목록)")
    for nid in cited:
        if nid not in news:
            errs.append(f"cards.json: issue.sources 의 {nid} 가 news.json 에 없음")
    if len(slides) > 1 and slides[1].get("type") != "news":
        errs.append("2번째 슬라이드는 news 여야 함")
    for sl in slides:
        if sl.get("type") == "news" and not set(sl.get("sources", [])) <= set(cited):
            errs.append("news 슬라이드 sources 는 issue.sources 안에서 골라야 함")
    cited_text = " ".join(news[i]["title"] + " " + news[i].get("summary", "") for i in cited if i in news)
    cited_nums = {re.sub(r"\s", "", m.group(0)) for m in RAW_NUMBER.finditer(cited_text)}

    sources = {"cards.json": strings_in(cards)}
    for name in ("caption_instagram.tpl.md", "caption_threads.tpl.md"):
        f = post / name
        if not f.exists():
            errs.append(f"{name} 없음")
            continue
        sources[name] = [f.read_text(encoding="utf-8")]
    for src, texts in sources.items():
        for t in texts:
            for m in RAW_NUMBER.finditer(PLACEHOLDER.sub(" ", t)):
                if re.sub(r"\s", "", m.group(0)) in cited_nums:
                    continue  # 인용한 기사에 있는 숫자
                errs.append(f"{src}: 숫자 '{m.group(0)}' 를 직접 썼음 → {{{{경로|형식}}}} 자리표시자로 바꿀 것")

    pngs = sorted((post / "png").glob("*.png"))
    if len(pngs) != len(slides):
        errs.append(f"PNG {len(pngs)}장 ≠ 슬라이드 {len(slides)}장 (build.py 를 다시 실행)")
    for p in pngs:
        if png_size(p) != (1080, 1350):
            errs.append(f"{p.name}: 크기 {png_size(p)} (1080x1350 이어야 함)")

    final_text = {}
    for name, limit in (("caption_instagram.md", 2200), ("caption_threads.md", 500)):
        f = post / name
        if not f.exists():
            errs.append(f"{name} 없음 (build.py 가 .tpl.md 로 만든다)")
            continue
        t = f.read_text(encoding="utf-8").strip()
        final_text[name] = t
        if len(t) > limit:
            errs.append(f"{name}: {len(t)}자 (최대 {limit}자)")
        if DISCLAIMER not in t:
            errs.append(f"{name}: 면책 문구('{DISCLAIMER}') 없음")
        if "{{" in t:
            errs.append(f"{name}: 채워지지 않은 자리표시자가 남음")
    insta = final_text.get("caption_instagram.md", "")
    tags = re.findall(r"#[^\s#]+", insta)
    if len(tags) > 10:
        errs.append(f"caption_instagram.md: 해시태그 {len(tags)}개 (최대 10개)")

    for f in sorted((post / "slides").glob("*.html")):
        final_text[f.name] = visible_text(f.read_text(encoding="utf-8"))
    for phrase in banned_phrases():
        for name, t in final_text.items():
            if phrase and phrase in t:
                errs.append(f"{name}: 금지 표현 '{phrase}'")
    return errs


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    post = Path(sys.argv[1]).resolve()
    errs = check(post)
    if errs:
        print(f"CHECK FAILED ({len(errs)})")
        for e in errs:
            print(f"  - {e}")
        return 1
    print(f"CHECK OK: {post.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
