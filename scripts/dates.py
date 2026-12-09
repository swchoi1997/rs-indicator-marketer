"""실행일 → 기준일(직전 평일), 게시물 폴더 경로."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

KST = timezone(timedelta(hours=9))
ROOT = Path(__file__).resolve().parent.parent


def base_date_for(run_date: str) -> str:
    """07:30 KST 실행 기준 '어제'. 월요일이면 금요일 (주말은 장이 없음)."""
    d = datetime.strptime(run_date, "%Y%m%d") - timedelta(days=1)
    while d.weekday() >= 5:
        d -= timedelta(days=1)
    return d.strftime("%Y%m%d")


def post_dir_for(run_date: str) -> Path:
    return ROOT / "posts" / f"{run_date[:4]}-{run_date[4:6]}-{run_date[6:]}"
