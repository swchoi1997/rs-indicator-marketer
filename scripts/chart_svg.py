"""데이터 → 인라인 SVG 차트. JS 없이 그려서 렌더링 결과가 항상 같다."""
from __future__ import annotations

# 차트 색. 테마 CSS 의 /* chart {...} */ 주석으로 build.py 가 덮어쓴다 (set_theme).
UP = "#ff5a5f"    # 상승: 빨강 (국내 관례)
DOWN = "#4c8dff"  # 하락: 파랑
FLAT = "#9aa3b5"
GRID = "rgba(255,255,255,0.08)"
LABEL = "#8b93a7"
INK = "#e8ebf2"
AXIS = "rgba(255,255,255,0.25)"
FILL = True  # 선 아래 그라데이션 채우기


def set_theme(cfg: dict) -> None:
    g = globals()
    for k, v in cfg.items():
        if k.upper() in ("UP", "DOWN", "FLAT", "GRID", "LABEL", "INK", "AXIS", "FILL"):
            g[k.upper()] = v


def trend_color(change: float | None) -> str:
    if change is None or change == 0:
        return FLAT
    return UP if change > 0 else DOWN


def line_chart(values: list[float], width: int, height: int, color: str,
               labels: tuple[str, str] | None = None, fill: bool = True, stroke: int = 6) -> str:
    """최근 시계열 선 차트. labels=(첫 날짜, 마지막 날짜)를 주면 아래에 표시한다."""
    if len(values) < 2:
        return ""
    pad_x, pad_top = 8, 16
    pad_bottom = 44 if labels else 16
    lo, hi = min(values), max(values)
    span = (hi - lo) or 1.0
    w, h = width - pad_x * 2, height - pad_top - pad_bottom

    def pt(i: int, v: float) -> tuple[float, float]:
        return pad_x + w * i / (len(values) - 1), pad_top + h * (1 - (v - lo) / span)

    pts = [pt(i, v) for i, v in enumerate(values)]
    path = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">']
    for k in range(4):
        y = pad_top + h * k / 3
        parts.append(f'<line x1="{pad_x}" x2="{width - pad_x}" y1="{y:.1f}" y2="{y:.1f}" stroke="{GRID}" stroke-width="2"/>')
    if fill and FILL:
        gid = f"g{abs(hash((tuple(values), color))) % 10**8}"
        parts.append(f'<defs><linearGradient id="{gid}" x1="0" x2="0" y1="0" y2="1">'
                     f'<stop offset="0" stop-color="{color}" stop-opacity="0.35"/>'
                     f'<stop offset="1" stop-color="{color}" stop-opacity="0"/></linearGradient></defs>')
        base = pad_top + h
        parts.append(f'<path d="{path} L{pts[-1][0]:.1f},{base:.1f} L{pts[0][0]:.1f},{base:.1f} Z" fill="url(#{gid})"/>')
    parts.append(f'<path d="{path}" fill="none" stroke="{color}" stroke-width="{stroke}" '
                 f'stroke-linejoin="round" stroke-linecap="round"/>')
    lx, ly = pts[-1]
    parts.append(f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="{stroke * 1.6:.1f}" fill="{color}"/>')
    if labels:
        ty = height - 8
        parts.append(f'<text x="{pad_x}" y="{ty}" fill="{LABEL}" font-size="26" font-weight="500">{labels[0]}</text>')
        parts.append(f'<text x="{width - pad_x}" y="{ty}" fill="{LABEL}" font-size="26" font-weight="500" '
                     f'text-anchor="end">{labels[1]}</text>')
    parts.append("</svg>")
    return "".join(parts)


def flow_bars(rows: list[tuple[str, float, str]], width: int, row_height: int = 150) -> str:
    """투자자별 순매수 가로 막대. rows = [(이름, 값, 표시 문자열)].
    왼쪽 열에 이름과 금액, 오른쪽 막대 영역은 가운데 0선 기준 좌(순매도)·우(순매수)."""
    label_w = 300
    height = row_height * len(rows)
    area_x, area_w = label_w, width - label_w
    mid = area_x + area_w / 2
    max_abs = max((abs(v) for _, v, _ in rows), default=1) or 1
    bar_max = area_w / 2 - 8
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
             f'<line x1="{mid}" x2="{mid}" y1="0" y2="{height}" stroke="{AXIS}" stroke-width="3"/>']
    for i, (name, v, text) in enumerate(rows):
        cy = i * row_height + row_height / 2
        bw = max(bar_max * abs(v) / max_abs, 4)
        color = trend_color(v)
        x = mid if v >= 0 else mid - bw
        parts.append(f'<text x="0" y="{cy - 8:.1f}" fill="{INK}" font-size="36" font-weight="800">{name}</text>')
        parts.append(f'<text x="0" y="{cy + 36:.1f}" fill="{color}" font-size="32" font-weight="800">{text}</text>')
        parts.append(f'<rect x="{x:.1f}" y="{cy - 30:.1f}" width="{bw:.1f}" height="60" rx="12" fill="{color}"/>')
    parts.append("</svg>")
    return "".join(parts)
