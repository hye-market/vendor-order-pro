#!/usr/bin/env python3
"""⚡ 주문 표 버벅임 없애기: 화면에 보이는 줄만 그리기 (모든 판, 여러 번 돌려도 같은 결과)

  python3 scripts/fast_table.py <파일> [<파일> ...]

왜: 「화면 밖 줄은 그리지 않기」(content-visibility)는 브라우저 규칙상 표의 줄(tr)에는 듣지 않아요.
    그래서 컴퓨터 화면은 글자 하나·입금 체크 하나에도 하루 주문 수백 줄을 전부 다시 배치하고 칠했어요.
어떻게:
1) 표의 줄을 격자(grid)로 바꿔요 → 화면 밖 줄은 건너뛰어요. 칸 너비는 글자 길이에 따라 흔들리지 않게 정해 둔 비율(COL).
   칸 이름은 그 파일의 표 제목줄에서 읽어요 (ZERO 처럼 칸이 적은 판도 자동). 표에 칸을 더하면 COL 에 너비를 한 줄 넣어요.
2) 폰·태블릿 카드 화면의 고객 묶음 줄(.ogrp)도 화면 밖이면 건너뛰어요.
3) 그래프 칸 너비가 바뀔 때 그래프만 다시 맞춰요 (예전: 주문 표까지 전부 새로 만듦).
오래된 브라우저(content-visibility 없음)는 예전 표 그대로예요. 화면·버튼·기능은 그대로.
"""
import re, sys

# 칸 이름: (보통 너비, 좁은 화면 920px 이하 너비)
COL = {"": ("38px", "38px"),
       "날짜": ("minmax(76px,1fr)", "minmax(72px,.9fr)"),
       "고객명": ("minmax(104px,1.4fr)", "minmax(86px,1.4fr)"),
       "상품/품목": ("minmax(110px,2.2fr)", "minmax(86px,2fr)"),
       "사이즈": ("minmax(54px,.8fr)", "minmax(50px,.7fr)"),
       "수량": ("minmax(66px,.6fr)", "minmax(66px,.55fr)"),
       "단가": ("minmax(92px,1.05fr)", "minmax(80px,1fr)"),
       "합계": ("minmax(96px,1.1fr)", "minmax(82px,1.05fr)"),
       "입금": ("minmax(42px,.55fr)", "minmax(40px,.5fr)"),
       "카드": ("minmax(42px,.55fr)", "minmax(40px,.5fr)"),
       "수정": ("minmax(126px,1.3fr)", "minmax(116px,1.1fr)")}
HEAD = re.compile(r'<tr>(<th class="c" style="width:38px">.*?)</tr>')
BLOCK = re.compile(r'<style id="ohye-fast-table">.*?</style>\n', re.S)
W_OLD = "if (ch) { invalidateHTML(); render(); } });"
W_NEW = "if (ch) render(); });   // 너비가 바뀐 그래프만 (주문 표는 그대로)"


def apply(s):
    s = s.replace(W_OLD, W_NEW)
    m = HEAD.search(s)
    if not m or 'id="tableWrap"' not in s: return s   # 주문 표가 없는 화면
    names = [re.sub(r"<[^>]*>", "", re.sub(r"\$\{[^}]*\}", "", t)).strip() for t in re.findall(r"<th[^>]*>(.*?)</th>", m.group(1))]
    new = [n for n in names if n not in COL]
    if new: sys.exit(f"[실패] 주문 표에 처음 보는 칸 {new} — scripts/fast_table.py 의 COL 에 너비를 넣어 주세요")
    T = "#tableWrap>table"
    css = f"""<style id="ohye-fast-table">/* 주문 표: 화면에 보이는 줄만 그려요 (scripts/fast_table.py) */
@supports (content-visibility:auto){{
{T},{T}>thead,{T}>tbody{{display:block}}
{T}>*>tr{{display:grid;grid-template-columns:{' '.join(COL[n][0] for n in names)}}}
{T}>*>tr>*{{display:block;min-width:0;overflow-wrap:anywhere;align-content:center}}
{T}>*>tr>[colspan]{{grid-column:1/-1}}
{T}>*>tr>td>[data-edit]{{max-width:100%}}{T}>*>tr>td>select[data-edit]{{display:block;width:100%;height:26px;margin:4px 0 0;padding:0 0 0 5px}}
{T}>tbody>tr{{content-visibility:auto;contain-intrinsic-size:auto 48px}}
{T}>tbody>tr.grp{{contain-intrinsic-size:auto 42px}}
.ogrp{{content-visibility:auto;contain-intrinsic-size:auto 190px}}
@media(max-width:920px){{{T}>*>tr{{grid-template-columns:{' '.join(COL[n][1] for n in names)}}}{T}>*>tr>td>[data-edit=date]{{padding:0 3px}}}}
}}</style>
"""
    if BLOCK.search(s): return BLOCK.sub(lambda _: css, s, count=1)
    i = s.index("</head>")   # 첫 </head> (뒤쪽 것은 인쇄용 글자 안)
    return s[:i] + css + s[i:]


if __name__ == "__main__":
    for p in sys.argv[1:]:
        s = open(p, encoding="utf-8").read(); t = apply(s)
        if t != s: open(p, "w", encoding="utf-8").write(t); print("✅", p)
        else: print("·", p, "(이미 적용됐거나 해당 없음)")
