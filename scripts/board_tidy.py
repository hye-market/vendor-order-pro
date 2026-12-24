#!/usr/bin/env python3
"""현황판 정리 (혜 요청 2026-12-24 「현황판을 좀 더 깔끔하고 꼭 있어야 하는 것들로만」) — 여러 번 돌려도 같은 결과

  python3 scripts/board_tidy.py ../order/index.html      # 혜마켓 오더
  업체 틀(PRO·BASIC·SIMPLE·ZERO)은 brand_ohye.py 가 자동으로 불러요 (이미 만든 틀에 바로 돌려도 돼요)

현황판(첫 화면)에서만 바뀌어요 — 「주문 작업」 화면·기능·데이터는 그대로 (모양만, 표·칸 추가 없음)
- 0인 「그때만 쓰는 칸」은 숨김: 카드 · 위탁 · 바로출고 · 보관 · 킵 고객 · 공구 고객 (1명이라도 생기면 다시 보여요)
- 「오늘의 할 일」에서 「오늘 들어온 주문」은 뺌 (위 「오늘의 집계」·「주문 현황」과 같은 숫자) → 출고 지연 · 주문 재확인 두 칸만
- 반품·교환·불량 판: 처리할 것(접수·회수 중)이 없으면 제목 한 줄로 접힘 (「+ 등록」은 그대로), 생기면 숫자 판이 다시 펼쳐짐
"""
import sys

START, END = '<style id="ohye-tidy">', "</style><!--/ohye-tidy-->"
CSS = START + """/* 현황판 정리 (scripts/board_tidy.py) — 현황판(body.ck-home)에서만 */
body.ck-home .ck-st.zero:is([data-v=card],[data-v=consign],[data-v=direct],[data-v=hold]),
body.ck-home .ck-st.zero:has(> .ic-card),
body.ck-home .pb-it.zero:is([data-v=b_consign],[data-v=b_direct],[data-v=b_hold],[data-v=b_keep],[data-v=b_group]){display:none!important}
body.ck-home .ck-g:not(:has(.ck-st:not(.zero))):has(.ck-st[data-v=card]) .ck-gl{opacity:.9}
body.ck-home .pb-big[data-v=b_today]{display:none!important}
body.ck-home .pb-bigs:has(.pb-big[data-v=b_today]){grid-template-columns:repeat(2,minmax(0,1fr))!important}
body.ck-home #ckRx .rx-card:has(.rx-empty) :is(.rx-sum,.rx-empty,.rx-foot){display:none!important}
body.ck-home #ckRx .rx-card:has(.rx-empty) .ck-h{margin-bottom:0}
body.ck-home #ckRx .rx-card:has(.rx-empty) .ck-h small::after{content:" · 처리할 것 없음";color:var(--muted,#888)}
@media (min-width:1100px){body.ck-home .ck-flow .ck-steps:has(.ck-st[data-v]){display:flex;gap:10px;align-items:stretch}
body.ck-home .ck-flow .ck-steps:has(.ck-st[data-v])>.ck-g{--a:0;--b:0;--c:0;--d:0;flex:calc(var(--n,1) + var(--a) + var(--b) + var(--c) + var(--d)) 1 0;display:flex;flex-direction:column}
body.ck-home .ck-flow .ck-g:has([data-v=unpaid]){--n:2}
body.ck-home .ck-flow .ck-g:has([data-v=card]:not(.zero)){--a:1}
body.ck-home .ck-flow .ck-g:has([data-v=consign]:not(.zero)){--b:1}
body.ck-home .ck-flow .ck-g:has([data-v=direct]:not(.zero)){--c:1}
body.ck-home .ck-flow .ck-g:has([data-v=hold]:not(.zero)){--d:1}
body.ck-home .ck-flow .ck-steps:has(.ck-st[data-v]) .ck-gi{display:flex;gap:8px;flex:1}
body.ck-home .ck-flow .ck-steps:has(.ck-st[data-v]) .ck-gi>.ck-st{flex:1 1 0;min-width:0}}
""" + END


def apply(s):
    if 'id="ckTabs"' not in s and "ckTabs" not in s:
        return s
    if START in s:
        i, j = s.index(START), s.index(END) + len(END)
        return s[:i] + CSS + s[j:]
    k = s.find("</head>")
    if k < 0:
        return s
    return s[:k] + CSS + "\n" + s[k:]


if __name__ == "__main__":
    for f in sys.argv[1:]:
        t = open(f, encoding="utf-8").read()
        n = apply(t)
        if n != t:
            open(f, "w", encoding="utf-8").write(n); print("현황판 정리:", f)
        else:
            print("그대로:", f)
