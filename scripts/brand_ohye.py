#!/usr/bin/env python3
"""오더혜 브랜드 입히기 (여러 번 돌려도 같은 결과)

  python3 scripts/brand_ohye.py <파일> [<파일> ...]

- 상단 로고: 다이아몬드 아이콘 → 「오더혜」 로고 (가게 이름은 그대로)
- 가계부 상단: 「오더혜」 로고 + 가게 가계부
- 서명·문의: by 혜랑이 → by 오더혜, 「혜랑이 문의」 → 「오더혜 문의」
- 문의 주소: 예전 오픈카톡 → 오더혜 카카오톡 채널 (https://pf.kakao.com/_xnwteX)
- 상단 「오더혜 송금」 버튼(폰은 「송금」): 「오더혜 문의」 바로 옆 → 오더혜 송금링크 (https://orderhye.github.io/pay/) + 사용법 한 줄
- 폰·태블릿 입력칸 누를 때 화면이 저절로 커지는 것 막기 (scripts/no_zoom.py)
- 로그인·첫 화면 빨리: 서버에 한꺼번에 묻기 · 엑셀 도구는 화면 뜬 뒤 받기 (scripts/fast_start.py)
- 🆕 업데이트 소식: 사용법 맨 앞 탭 + 새 업데이트 한 번 알림 (scripts/news.py)
- 깔끔한 화면 + 🧭 현황판 (PRO 틀만, scripts/clean_look.py)
- 로그인 직후 버벅임 줄이기: 그래프 너비 기억 · 첫 2.5초 다시 그리기 모으기 (PRO 틀만, scripts/smooth_start.py)
- ⏱ 속도 확인표: 주소 끝 #속도 → 로그인 10초 뒤 단계별 시간 (scripts/speed_probe.py)
- 가 입력칸 기본 입력 한글: 자판이 영문이어도 한글로 (컴퓨터, scripts/ko_input.py)
- 로그인 화면 「이용료 송금 (오더혜 송금링크)」: basics는 「오더혜 문의」 아래, PRO는 「오더혜 문의」와 함께 개인정보 안내 위
build_template.py · build_ledger.py · build_basics.py 가 끝날 때 자동으로 불러요 → 틀을 다시 뽑아도 유지
"""
import re, sys
from no_zoom import nozoom   # 폰·태블릿 입력칸 저절로 확대 막기
from fast_start import faststart   # 로그인·첫 화면 빨리 (한꺼번에 받기 · 엑셀 도구는 화면 뜬 뒤)
from news import news   # 🆕 업데이트 소식 (사용법 탭 + 한 번 알림)
from clean_look import cleanlook   # 깔끔한 화면 + 현황판 (PRO 틀만)
from pl_manage import apply as plmanage   # 📒 손익관리 (오더 PRO 틀만)
from quick_entry import apply as quickentry   # ⚡ 빠른 입력·사이즈 설정·이름 비우기·엑셀 고객명 첫 줄만 (모든 판)
from live_close import apply as liveclose   # ⏹ 방송 마감 (모든 판, 택배센터는 있는 판만)
from mini_board import apply as miniboard   # ▣ 미니 현황창 (위젯)
from ko_input import apply as koinput   # 가 입력칸 기본 입력 한글 (모든 판·가계부, 컴퓨터)
from fast_table import apply as fasttable   # ⚡ 주문 표: 화면에 보이는 줄만 그리기 (모든 판)
from board_tidy import apply as boardtidy   # 현황판 정리 (0인 칸·겹치는 칸 숨김)
from board_more import more   # 현황판: ↩ 반품·교환·불량 판 + PRO 주문 현황 「오늘 | 최근 30일」
from smooth_start import smooth   # 로그인 직후 버벅임 줄이기 (PRO 틀만)
from speed_probe import probe   # ⏱ 속도 확인표 (#속도)
from qty_unit import apply as qtyunit   # 🔢 수량 단위 개·장·세트 (모든 판)
from premium_look import premium   # Order Hye 고급 톤 (업체 틀만, 맨 마지막 모양)

KAKAO = "https://pf.kakao.com/_xnwteX"
PAY = "https://orderhye.github.io/pay/"
PAY_BTN = ('<a class="btn pay always" id="bPay" href="' + PAY + '" target="_blank" rel="noopener" title="오더혜 송금링크 — 이용료·설치비 송금">'
           '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
           '<rect x="2.5" y="5.5" width="19" height="14" rx="2.5"/><path d="M2.5 10h19M6.5 15h4"/></svg>'
           '<span class="lbl payL">오더혜 송금</span><span class="lbl payS">송금</span></a>')
PAY_CSS = ('.btn.pay{background:#12a36b;border-color:#12a36b;color:#fff;font-weight:700;text-decoration:none}'
           '.btn.pay:hover{background:#12a36b;filter:brightness(1.07)}'
           '.hbtns .btn.pay{width:auto;padding:0 10px}'
           '.btn.pay .payS{display:none}'
           '@media(max-width:639px){.hbtns .btn.pay{padding:0 9px}.btn.pay .payL{display:none}.btn.pay .payS{display:inline}}')
PAY_HELP = ('    ["오더혜 송금", "위쪽 초록 「오더혜 송금」(폰은 「송금」)을 누르면 오더혜 송금링크가 새 창으로 열려요. '
            '베이직·프로 이용료와 설치비 중 낼 것을 체크하면 합계가 바로 나오고, 은행을 고르면 은행 앱이 열리면서 계좌번호가 자동으로 복사돼요. 로그인 화면의 「이용료 송금」 버튼도 같은 곳이 열려요."],\n')
PAY_HELP_OLD = '계좌번호가 자동으로 복사돼요."],'
CARD_SVG = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
            '<rect x="2.5" y="5.5" width="19" height="14" rx="2.5"/><path d="M2.5 10h19M6.5 15h4"/></svg>')
KAKAO_SVG = ('<svg viewBox="0 0 24 24" fill="currentColor"><path d="M12 3C6.5 3 2 6.6 2 11c0 2.8 1.9 5.3 4.7 6.7l-1 3.6c-.1.4.3.7.6.5l4.3-2.8'
             'c.5.1 1 .1 1.4.1 5.5 0 10-3.6 10-8S17.5 3 12 3z"/></svg>')
LG_PAY = ('<a class="btn pay always lgpay" id="lgPay" href="' + PAY + '" target="_blank" rel="noopener" title="오더혜 송금링크 — 이용료·설치비 송금">'
          + CARD_SVG + '<span class="lbl">이용료 송금 (오더혜 송금링크)</span></a>')
LG_ASK = ('<a class="btn ask always lgask" href="' + KAKAO + '" target="_blank" rel="noopener">' + KAKAO_SVG
          + '<span class="lbl">로그인이 안 되나요? 오더혜 문의</span></a>')
LG_CSS = ('.lgask,.lgpay{display:flex;width:100%;height:40px;margin-top:2px;font-size:13.5px;justify-content:center;align-items:center;gap:6px}'
          '.lgpay svg,.lgask svg{width:16px;height:16px}.btn.pay.lgpay{background:transparent;color:#17b679;border-color:#17b679}.btn.pay.lgpay:hover{background:rgba(23,182,121,.1);filter:none}')
LG_ASK_RE = re.compile(r'(<a class="btn ask always lgask"[^>]*>.*?</a>)', re.S)
ASK_HEAD = re.compile(r'(<a class="btn ask[^"]*" id="bAsk"[^>]*>.*?</a>)', re.S)
ASK_HELP = re.compile(r'^ *\["오더혜 문의", "위쪽 노란[^\n]*\n', re.M)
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
    s = nozoom(s)
    s = faststart(s)
    s = smooth(s)
    s = probe(s)
    s = cleanlook(s)   # 현황판이 먼저 있어야 news 의 「현황판」 소식이 들어가요
    s = more(s)
    s = miniboard(s)
    s = boardtidy(s)
    s = plmanage(s)
    s = quickentry(s)
    s = liveclose(s)
    s = qtyunit(s)   # 빠른 입력·마감·현황창 다음에 (그 안의 「○개」도 단위로)
    s = koinput(s)
    s = fasttable(s)
    s = news(s)
    s = DIAMOND.sub(LOGO, s)
    s = re.sub(r'(<form id="lgForm"[^>]*>\s*)(<h1 id="lgTitle">)', lambda m: m.group(1) + LOGO + "\n      " + m.group(2), s)   # PRO 로그인 카드 맨 위
    s = s.replace('<h1 id="lgTitle">오더<span class="pro">PRO</span></h1>', '<h1 id="lgTitle">오더혜<span class="pro">PRO</span></h1>')
    s = s.replace('<div class="brand">__SHOP_NAME__ 가계부</div>', f'<div class="brand">{LOGO}__SHOP_NAME__ 가계부</div>')
    s = s.replace('<div class="brand">체험상점 가계부</div>', f'<div class="brand">{LOGO}체험상점 가계부</div>')
    if 'id="bAsk"' in s and 'id="bPay"' not in s:   # 상단 「오더혜 송금」 (문의 바로 옆)
        s = ASK_HEAD.sub(lambda m: m.group(1) + "\n      " + PAY_BTN, s, count=1)
        s = ASK_HELP.sub(lambda m: m.group(0) + PAY_HELP, s, count=1)
    if 'id="lgForm"' in s and 'id="lgPay"' not in s:   # 로그인 화면에도 「이용료 송금」 (basics: 문의 아래 · PRO: 문의+송금을 개인정보 안내 위에)
        if 'class="btn ask always lgask"' in s:
            s = LG_ASK_RE.sub(lambda m: m.group(1) + "\n    " + LG_PAY, s, count=1)
        else:
            s = re.sub(r'(<form id="lgForm".*?<div id="lgErr"[^>]*></div>\n)(\s*)', lambda m: m.group(1) + m.group(2) + LG_ASK + "\n" + m.group(2) + LG_PAY + "\n" + m.group(2), s, count=1, flags=re.S)
    if 'id="lgPay"' in s and PAY_HELP_OLD in s:   # 예전 사용법 한 줄 → 로그인 화면 안내 덧붙이기
        s = s.replace(PAY_HELP_OLD, "계좌번호가 자동으로 복사돼요. 로그인 화면의 「이용료 송금」 버튼도 같은 곳이 열려요.\"],", 1)
    if 'id="lgPay"' in s and ".lgpay{" not in s and ",.lgpay{" not in s:
        i = s.find("</style>")
        if i > -1:
            s = s[:i] + LG_CSS + "\n" + s[i:]
    if 'id="bPay"' in s and ".btn.pay{" not in s:
        i = s.find("</style>")
        if i > -1:
            s = s[:i] + PAY_CSS + "\n" + s[i:]
    if 'class="ohlogo"' in s and ".ohlogo{" not in s:
        i = s.find("</style>")
        if i > -1:
            s = s[:i] + CSS + "\n" + s[i:]
    s = premium(s)   # 맨 마지막 (다른 모양 위에 덮어써요)
    return s


if __name__ == "__main__":
    for f in sys.argv[1:]:
        t = open(f, encoding="utf-8").read()
        n = brand(t, f.endswith(".html"))
        if n != t:
            open(f, "w", encoding="utf-8").write(n)
            print("오더혜 적용:", f)
