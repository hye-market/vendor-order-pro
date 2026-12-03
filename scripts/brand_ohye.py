#!/usr/bin/env python3
"""오더혜 브랜드 입히기 (여러 번 돌려도 같은 결과)

  python3 scripts/brand_ohye.py <파일> [<파일> ...]

- 상단 로고: 다이아몬드 아이콘 → 「오더혜」 로고 (가게 이름은 그대로)
- 가계부 상단: 「오더혜」 로고 + 가게 가계부
- 서명·문의: by 혜랑이 → by 오더혜, 「혜랑이 문의」 → 「오더혜 문의」
- 문의 주소: 예전 오픈카톡 → 오더혜 카카오톡 채널 (https://pf.kakao.com/_xnwteX)
build_template.py · build_ledger.py · build_basics.py 가 끝날 때 자동으로 불러요 → 틀을 다시 뽑아도 유지
"""
import re, sys

KAKAO = "https://pf.kakao.com/_xnwteX"
LOGO = '<span class="ohlogo" aria-label="오더혜">오더<b>혜</b></span>'
CSS = ('.ohlogo{display:inline-flex;align-items:center;flex:none;font-weight:900;letter-spacing:-.03em;font-size:14px;line-height:1;'
       'padding:5px 8px 5px 9px;border-radius:9px;border:1.5px solid currentColor;margin-right:8px;white-space:nowrap;vertical-align:middle}'
       '.ohlogo b{color:#e9789a;font-weight:900}'
       '#lgForm>.ohlogo,.lgcard>.ohlogo{font-size:17px;padding:7px 12px;margin:0 auto 12px}')
TEXT = [  # (예전, 새) — 순서 중요 (긴 것 먼저)
    ("https://open.kakao.com/o/sGXX5AWi", KAKAO),
    ("혜랑이에게 문의하기 (오픈카톡)", "오더혜 문의하기 (카카오톡 채널)"),
    ("혜랑이 오픈카톡방이 열려요", "오더혜 카카오톡 채널이 열려요"),
    ("혜랑이에게 받은", "오더혜에서 받은"),
    ("혜랑이에게 문의해", "오더혜에 문의해"),
    ("혜랑이가 보내 준", "오더혜가 보내 준"),
    ("혜랑이가 도와드려요", "오더혜가 도와드려요"),
    ("혜랑이가 「?s=", "오더혜가 「?s="),
    ("혜랑이 문의", "오더혜 문의"),
    ("by 혜랑이", "by 오더혜"),
    ("오픈카톡", "카카오톡 채널"),
    ("혜랑이", "오더혜"),
]
DIAMOND = re.compile(r'<svg[^>]*>\s*<path d="M6 3h12l4 6-10 12L2 9z"/>.*?</svg>', re.S)


def brand(s, is_html):
    for a, b in TEXT:
        s = s.replace(a, b)
    if not is_html:
        return s
    s = DIAMOND.sub(LOGO, s)
    s = re.sub(r'(<form id="lgForm"[^>]*>\s*)(<h1 id="lgTitle">)', lambda m: m.group(1) + LOGO + "\n      " + m.group(2), s)   # PRO 로그인 카드 맨 위
    s = s.replace('<h1 id="lgTitle">오더<span class="pro">PRO</span></h1>', '<h1 id="lgTitle">오더혜<span class="pro">PRO</span></h1>')
    s = s.replace('<div class="brand">__SHOP_NAME__ 가계부</div>', f'<div class="brand">{LOGO}__SHOP_NAME__ 가계부</div>')
    s = s.replace('<div class="brand">체험상점 가계부</div>', f'<div class="brand">{LOGO}체험상점 가계부</div>')
    if 'class="ohlogo"' in s and ".ohlogo{" not in s:
        i = s.find("</style>")
        if i > -1:
            s = s[:i] + CSS + "\n" + s[i:]
    return s


if __name__ == "__main__":
    for f in sys.argv[1:]:
        t = open(f, encoding="utf-8").read()
        n = brand(t, f.endswith(".html"))
        if n != t:
            open(f, "w", encoding="utf-8").write(n)
            print("오더혜 적용:", f)
