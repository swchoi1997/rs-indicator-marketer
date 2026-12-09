#!/usr/bin/env bash
# Claude Code 클라우드 환경 준비 스크립트 (환경 설정의 setup script 에 붙여 넣는다)
set -euo pipefail
python3 -m pip install -q -r requirements.txt
python3 -m playwright install --with-deps chromium
# 기능 소개 카드의 사이트 캡처에 한글이 깨지지 않도록 CJK 글꼴 설치 (apt 가 있으면)
if command -v apt-get >/dev/null 2>&1; then
  (sudo -n apt-get install -y -q fonts-noto-cjk 2>/dev/null || apt-get install -y -q fonts-noto-cjk 2>/dev/null) || echo "fonts-noto-cjk 설치 생략"
fi
