#!/usr/bin/env python3
"""폰·태블릿에서 입력칸을 누르면 화면이 커지는 현상 막기 (여러 번 돌려도 같은 결과)

  python3 scripts/no_zoom.py <파일> [<파일> ...]

- 아이폰·아이패드(사파리·크롬 모두 같은 엔진)는 글자 16px 보다 작은 칸을 누르면 화면을 저절로 확대해요.
- 화면 설정(viewport) 맨 끝에 maximum-scale=1 을 붙이면 저절로 확대만 사라지고,
  두 손가락으로 벌려 크게 보기는 아이폰·아이패드에서 그대로 돼요 (iOS 10부터 손가락 확대는 막을 수 없음).
- 아이패드는 「컴퓨터용 사이트」로 자신을 Mac 이라고 알리므로 Mac + 터치 화면이면 아이패드로 봐요 (진짜 Mac 은 터치가 없어 그대로).
- 안드로이드는 입력칸 확대가 원래 없고, 붙이면 손가락 확대가 막히므로 아이폰·아이패드에서만 붙여요.
- 칸 글자 크기·화면 배치는 하나도 안 바뀌어요.
- 속도: 엑셀 도구(xlsx, 약 880KB)는 화면을 다 그린 다음 받아요(defer) → 첫 화면이 그만큼 빨리 떠요.
  주문 화면은 fast_start.py 가 이어서 「주문 화면이 뜬 뒤 받기」로 바꿔요. 엑셀 버튼은 모두 「도구가 아직 없으면 안내」 처리가 되어 있어요.
build_template.py · build_ledger.py · build_basics.py 는 brand_ohye.py 를 거치면서 자동으로 넣어요.
"""
import re, sys

MARK = "data-nozoom"
JS = ('<script ' + MARK + '>(function(n,m){if(m&&/iPhone|iPad|iPod|Macintosh/.test(n.userAgent)&&(n.maxTouchPoints>1||!/Macintosh/.test(n.userAgent)))'
      'm.setAttribute("content",m.getAttribute("content").replace(/,\\s*maximum-scale=[\\d.]+/g,"")+",maximum-scale=1")})'
      '(navigator,document.querySelector(\'meta[name="viewport"]\'))</script>')
VIEWPORT = re.compile(r'<meta name="viewport"[^>]*>')


OLD = re.compile(r'<script ' + MARK + r'>.*?</script>')


XLSX_TAG = re.compile(r'<script src="https://cdnjs\.cloudflare\.com/ajax/libs/xlsx/[^"]+"(?![^>]*\bdefer\b)([^>]*)>')


def nozoom(s):
    s = XLSX_TAG.sub(lambda m: m.group(0)[:-1] + " defer>", s)
    if MARK in s:   # 이미 있으면 최신 내용으로 바꿔 끼우기
        return OLD.sub(lambda m: JS, s, count=1)
    return VIEWPORT.sub(lambda m: m.group(0) + "\n" + JS, s, count=1)


if __name__ == "__main__":
    for f in sys.argv[1:]:
        t = open(f, encoding="utf-8").read()
        n = nozoom(t)
        if n != t:
            open(f, "w", encoding="utf-8").write(n)
            print("입력칸 확대 막기 적용:", f)
