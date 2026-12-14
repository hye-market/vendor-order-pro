#!/usr/bin/env python3
"""로그인 직후 버벅임 줄이기 (PRO 틀 · 혜마켓 오더 원본, 여러 번 돌려도 같은 결과)

  python3 scripts/smooth_start.py <파일> [<파일> ...]

화면·기능·데이터는 그대로예요. 바뀌는 건 화면을 그리는 순서뿐이에요.

1) 그래프 칸 너비를 「그리는 도중에」 재지 않아요.
   예전: 화면을 그릴 때마다 일별 매출·방송별 그래프 3곳이 칸 너비(clientWidth)를 물어봐서,
         브라우저가 그때까지 바뀐 화면 전체를 한 번 더 배치(레이아웃)해야 했어요 → 첫 화면 그리기의 약 80%.
   지금: 칸 너비는 브라우저가 화면을 다 놓은 뒤 알려 주는 값(ResizeObserver)을 기억해 두고 써요.
         너비가 바뀌면(창 크기·접기·회전) 그래프만 다시 맞춰요.
2) 로그인 직후 2.5초 동안은 서버 답(미입금 합계·상품 순위·방송 합계·용량…)이 따로따로 올 때마다
   화면 전체를 다시 그리던 것을 0.25초씩 모아서 한 번에 그려요 (폰·태블릿에서 첫 화면 뒤 「툭툭」 끊기던 것).
   손님 주문 입력처럼 사람이 누른 건 원래대로 바로 그려요 (모으는 건 첫 2.5초 + 누르지 않았을 때만).

3) 엑셀 도구(약 880KB)는 로그인 1.5초 뒤 「파일만 미리 받아 두고」, 실행은 8초 뒤 손님 입력이 3초 이상 없을 때(브라우저가 한가할 때) 해요.
   예전: 로그인 1.5초 뒤 바로 실행 → 태블릿에서 첫 화면 직후 0.1~0.2초 멈칫 (시험 환경 측정: 멈칫 합계의 약 45%).
   엑셀 버튼을 그 전에 누르면 원래대로 바로 받기 시작하고 「준비하고 있어요」 안내.

build_template.py 는 brand_ohye.py 를 거치면서 자동으로 넣어요. 혜마켓 오더 원본(hye-market/order)에는 직접 돌려요.
"""
import re, sys

MARK = "/*ohye-smooth-start*/"

# 1) 그래프 칸 너비 — 그리는 도중 측정 → 기억해 둔 값
CH_OLD = '($("#chPanel") && $("#chPanel").clientWidth) || 640'
CH_NEW = 'panelW($("#chPanel")) || 640'
DAY_OLD = 'const pw = el.clientWidth || 640, W = Math.round('
DAY_NEW = 'const pw = panelW(el) || 640, W = Math.round('

# 2) 로그인 직후 화면 다시 그리기 모으기
RENDER_OLD = """function render() {
  if (RENDER_PENDING) return; RENDER_PENDING = true;
  requestAnimationFrame(() => { if (RENDER_PENDING) renderNow(); });
}"""
RENDER_NEW = """function render() {   """ + MARK + """
  if (RENDER_PENDING) return; RENDER_PENDING = true;
  // 로그인 직후 2.5초는 서버 답이 올 때마다 그리지 않고 0.25초씩 모아서 (사람이 누르면 바로)
  if (SETTLE.until && performance.now() < SETTLE.until && performance.now() - SETTLE.input > 600) { setTimeout(() => requestAnimationFrame(() => { if (RENDER_PENDING) renderNow(); }), 250); return; }
  requestAnimationFrame(() => { if (RENDER_PENDING) renderNow(); });
}
const SETTLE = { until: 0, input: 0 };
["pointerdown", "keydown"].forEach((t) => addEventListener(t, () => { SETTLE.input = performance.now(); }, { capture: true, passive: true }));
// 그래프 칸 너비: 화면을 다 놓은 뒤 브라우저가 알려 주는 값을 기억 (그리는 도중에 재면 화면 전체를 한 번 더 배치해요)
const PANEL_W = new Map(); let PANEL_RO = null;
function panelW(el) {
  if (!el) return 0;
  if (!PANEL_RO) {
    if (!window.ResizeObserver) return el.clientWidth;
    PANEL_RO = new ResizeObserver((es) => { let ch = false; es.forEach((e) => { const w = e.target.clientWidth; if (w > 0 && Math.abs(w - (PANEL_W.get(e.target) || 0)) >= 4) { ch = ch || PANEL_W.has(e.target); PANEL_W.set(e.target, w); } }); if (ch) { invalidateHTML(); render(); } });
  }
  if (!PANEL_W.has(el)) { PANEL_W.set(el, 0); PANEL_RO.observe(el); }
  return PANEL_W.get(el) || 0;
}"""

START_OLD = '  S.mode = "db"; afterFirstOrders(); render();\n'
START_NEW = '  S.mode = "db"; afterFirstOrders(); SETTLE.until = performance.now() + 2500; render();\n'


XL_MARK = "/*ohye-xlsx-idle*/"
XL_OLD = 'setTimeout(() => { if (window.ohXLSX) ohXLSX(); }, 1500);   // 엑셀 도구는 주문 화면이 뜬 뒤'
XL_NEW = ('setTimeout(() => { try { const l = document.createElement("link"); l.rel = "prefetch"; l.href = "https://cdnjs.cloudflare.com/ajax/libs/xlsx/0.18.5/xlsx.full.min.js"; document.head.appendChild(l); } catch (e) {} }, 1500);   ' + XL_MARK + ' // 엑셀 도구: 파일만 미리 받고\n'
          '    setTimeout(function idleX() { if (!window.ohXLSX || window.XLSX) return; if (performance.now() - SETTLE.input < 3000) { setTimeout(idleX, 3000); return; } (window.requestIdleCallback || setTimeout)(() => ohXLSX(), { timeout: 4000 }); }, 8000);   // 실행은 손님 입력이 없고 한가할 때')
XL_LOAD_OLD = 'setTimeout(window.ohXLSX,10000)'
XL_LOAD_NEW = 'setTimeout(window.ohXLSX,30000)'


def xlsx_idle(s):
    if XL_MARK in s or s.count(XL_OLD) != 1 or "const SETTLE = " not in s: return s
    return s.replace(XL_OLD, XL_NEW, 1).replace(XL_LOAD_OLD, XL_LOAD_NEW, 1)


def smooth(s):
    if MARK in s: return xlsx_idle(s)
    if RENDER_OLD not in s or START_OLD not in s or s.count(CH_OLD) != 2 or s.count(DAY_OLD) != 1:
        return s   # PRO 화면이 아니거나 모양이 달라요 (basics·SIMPLE 은 해당 없음)
    s = s.replace(RENDER_OLD, RENDER_NEW, 1).replace(START_OLD, START_NEW, 1)
    s = s.replace(CH_OLD, CH_NEW).replace(DAY_OLD, DAY_NEW, 1)
    return xlsx_idle(s)


if __name__ == "__main__":
    for p in sys.argv[1:]:
        s = open(p, encoding="utf-8").read(); t = smooth(s)
        if t != s: open(p, "w", encoding="utf-8").write(t); print("✅", p)
        else: print("·", p, "(이미 적용됐거나 해당 없음)")
