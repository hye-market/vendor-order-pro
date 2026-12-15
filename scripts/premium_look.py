#!/usr/bin/env python3
"""Order Hye 고급 톤 — 업체 앱 전체 (여러 번 돌려도 같은 결과)

  python3 scripts/premium_look.py <파일> [<파일> ...]

혜 요청(2026-12-15): 「유아틱·촌스러움 → 전문적이고 심플하며 고급지게」, 앱 아이콘은 Order Hye 종이 로고.
- 밝은 화면: 회색 종이 톤 바탕 · 먹색(#2a2b28) 큰 버튼·강조 · 왼쪽 메뉴도 먹색 (파랑·초록·분홍 강조색 → 먹색)
  입금(초록)·미입금(빨강) 같은 뜻 있는 색은 채도만 낮춰 그대로 구분돼요.
- 어두운 화면: 남색 → 따뜻한 먹색 계열
- 로고: 「오더혜」 분홍 글자 상자 → Order Hye 로고 그림(app/icons/logo-mark.png, 입구와 같은 주소라 보안 규칙 통과)
  위쪽 줄은 작게, 로그인 카드는 크게
- 로그인 화면: 가운데 종이 카드, 얇은 선, 그림자 없음
- 분홍 「자세히」·「복사」 버튼(업데이트 알림 등) → 먹색
기능·버튼 위치·아이디(id)는 하나도 안 바뀌어요 (모양만). 업체 틀(__SUPABASE_REF__ 가 있는 화면)에만 들어가요 — 혜마켓 오더(order)엔 안 들어가요.
brand_ohye.py 가 틀마다 자동으로 넣어요(clean_look 다음, 맨 마지막 모양).
"""
import sys

MARK = 'id="ohye-premium"'
CSS = r"""<style id="ohye-premium">
/* ══ Order Hye 고급 톤 (scripts/premium_look.py) ══ */
body.light{--bg:#ebebe6;--card:#f8f8f5;--card2:#f1f1ec;--border:#d9d9d2;--line:#e6e6e0;--text:#23241f;--muted:#6b6c65;--success:#2e7a57;--danger:#b4433b;--warn:#93680f;
  --primary:#2a2b28;--primary-ink:#f6f6f2;--ck-acc:#2a2b28;--ck-soft:#e5e5de;--ck-hov:#eeeee8;--ck-nav:#2a2b28;--ck-nav2:#3b3c37;--ck-sub:#a6a79f;--shadow:none}
body:not(.light){--bg:#141512;--card:#1c1d1a;--card2:#23241f;--border:#30312c;--line:#282924;--text:#ecece6;--muted:#9a9b93;
  --primary:#e8e8e1;--primary-ink:#1b1c19;--ck-acc:#dcdcd4;--ck-soft:rgba(255,255,255,.07);--ck-hov:rgba(255,255,255,.05);--ck-nav:#10110e;--ck-nav2:#1c1d1a;--ck-sub:#85867e}
body{font-feature-settings:"tnum" 1}
/* 로고: Order Hye 그림 */
.ohlogo{width:30px;height:33px;padding:0!important;border:0!important;border-radius:0;font-size:0!important;color:transparent!important;background:url(./icons/logo-mark.png) center/contain no-repeat;flex:none}
.ohlogo b{color:transparent!important}
body:not(.light) .ohlogo{filter:invert(1) brightness(1.6)}
#lgForm>.ohlogo,.lgcard>.ohlogo{width:84px;height:93px;margin:0 auto 14px!important}
/* 로그인 화면: 종이 카드 */
body.light #login{background:#dcddd8}
body.light .lgcard,body.light #lgForm{background:#ecece8;border:1px solid #c6c7c1;border-radius:18px;box-shadow:none}
#lgForm h1,.lgcard h1{justify-content:center;letter-spacing:-.02em}
.pro,.ed{border-radius:4px!important;background:var(--primary)!important;color:var(--primary-ink)!important;font-weight:600;letter-spacing:.06em}
/* 로그인: 왼쪽 먹색 판 + 오른쪽 종이 카드 한 장 (이중 테두리 없음) */
.lgwrap{background:#ecece8!important;border-color:#c6c7c1!important;box-shadow:0 18px 48px rgba(40,40,32,.10)!important}
body:not(.light) .lgwrap{background:var(--card)!important;border-color:var(--border)!important}
.lgwrap .lgcard,.lgwrap #lgForm{border:0!important;border-radius:0!important;background:transparent!important}
.lgside{background-color:#2a2b28!important;color:#ecece6!important}
.lgside::before{background:rgba(255,255,255,.14)!important}
.lgside .ohlogo{filter:invert(1) brightness(1.7)}
.lgside .pro,.lgside .ed{background:#ecece6!important;color:#2a2b28!important}
/* 카톡 노랑·송금 초록 → 얇은 선 버튼 (뜻은 글씨로) */
.btn.ask,.btn.pay,.btn.pay.lgpay{background:var(--card)!important;color:var(--text)!important;border:1px solid var(--border)!important;font-weight:600}
.btn.ask:hover,.btn.pay:hover{background:var(--card2)!important;filter:none!important}
@media(min-width:1100px){.hbtns .btn.ask,.hbtns .btn.pay{background:transparent!important;color:rgba(255,255,255,.66)!important;border-color:transparent!important}
  .hbtns .btn.ask:hover,.hbtns .btn.pay:hover{background:rgba(255,255,255,.08)!important;color:#fff!important}}
/* 분홍·원색 버튼 → 먹색 */
[style*="#e9789a"],[style*="#E9789A"]{background:var(--primary)!important;color:var(--primary-ink)!important}
.btn.primary,.btn-primary,button.primary{box-shadow:none}
/* 숫자 카드·표: 그림자 없이 얇은 선 */
.card,.metric,.mcard{box-shadow:none}
</style>"""


def premium(s):
    if "__SUPABASE_REF__" not in s:
        return s
    if MARK in s:  # 이미 있으면 최신 모양으로 바꿔 끼움
        a = s.index('<style id="ohye-premium">')
        b = s.index("</style>", a) + len("</style>")
        return s[:a] + CSS + s[b:]
    i = s.rfind("</head>")
    if i < 0:
        return s
    return s[:i] + CSS + "\n" + s[i:]


if __name__ == "__main__":
    for f in sys.argv[1:]:
        t = open(f, encoding="utf-8").read()
        n = premium(t)
        if n != t:
            open(f, "w", encoding="utf-8").write(n)
            print("고급 톤 적용:", f)
        else:
            print("그대로:", f)
