#!/usr/bin/env python3
"""🔢 수량 단위 「개 | 장 | 세트」 (혜 요청 2026-12-24) — 여러 번 돌려도 같은 결과

  python3 scripts/qty_unit.py ../order/index.html template/index.html     # 혜마켓 오더·PRO 틀은 직접

- 주문 입력 수량 칸 옆에서 단위를 골라요 → 주문 줄·정산서·안내 문구·택배·라벨·엑셀에 「2장」「1세트」로 나와요
- 단위는 구분 표시만이에요. 금액 = 수량 × 단가 그대로 (세트를 골라도 곱하지 않아요)
- 서버 주문 표(orders·trash)에 unit 칸이 있어야 보여요 (sql/qty-unit.sql). 칸이 없는 서버는 예전 화면 그대로, 저장도 예전 그대로
- 단위 없이 넣은 예전 주문은 예전처럼 숫자만 보여요
- basics → SIMPLE → ZERO 는 빌드 스크립트가 자동으로 넣어요 (brand_ohye.py · build_zero.py)
"""
import re, sys

UNITS = '["개", "장", "세트"]'
START, END = "/* 🔢 수량 단위 (scripts/qty_unit.py) */", "/* 🔢 수량 단위 끝 */"
JS = START + r'''
const UNITS = ''' + UNITS + r''';
const uOk = (v) => { const u = String(v == null ? "" : v).trim(); return UNITS.includes(u) ? u : ""; };
const uq = (o) => `${Number(o.quantity) || 0}${o.unit || ""}`;            // 2장 · 예전 주문은 2
const uq1 = (o) => `${Number(o.quantity) || 0}${o.unit || "개"}`;          // 2장 · 예전 주문은 2개
function uAdd(t, o) { t = t || {}; const u = o.unit || "개"; t[u] = (t[u] || 0) + (Number(o.quantity) || 0); return t; }   // 단위별로 따로 더하기
const uKeys = (t) => Object.keys(t || {}).filter((u) => t[u]).sort((a, b) => UNITS.indexOf(a) - UNITS.indexOf(b));
const uSum = (t) => uKeys(t).map((u) => `${t[u].toLocaleString()}${u}`).join(" · ") || "0개";   // 3장 · 2세트
const uCol = (t) => { const k = uKeys(t); return k.length > 1 ? uSum(t) : k[0] || "개"; };        // 엑셀 「단위」 칸
const unitSel = (v, attr) => S.unitOn ? `<select class="inp usel on" ${attr} aria-label="단위">${v ? "" : '<option value="">단위</option>'}${UNITS.map((u) => `<option${u === v ? " selected" : ""}>${u}</option>`).join("")}</select>` : "";
const unitNow = () => (S.unitOn && $("#fUnit") ? uOk($("#fUnit").value) : "");
// 상품을 바꾸면 그 상품에 마지막으로 쓴 단위로, 처음 상품이면 이 기기에서 마지막으로 고른 단위로
let uLastP = "";
function unitAuto() {
  const el = $("#fUnit"), i = $("#fProd"); if (!el || !i || !S.unitOn) return;
  const p = i.value.trim(); if (p === uLastP) return; uLastP = p; if (!p) return;
  let u = "", t = -1; for (const o of S.orders) if (o.unit && (o.createdAt || 0) > t && String(o.productNumber || "").trim() === p) { u = o.unit; t = o.createdAt || 0; }
  el.value = u || uOk(lsGet("ohye-unit", "")) || "개";
}
function unitShow(on) {
  const ch = S.unitOn !== on; S.unitOn = on; document.body.classList.toggle("unit-on", on);
  const el = $("#fUnit"); if (el && !el.dataset.r) { el.dataset.r = "1"; el.value = uOk(lsGet("ohye-unit", "")) || "개"; el.addEventListener("change", () => { try { localStorage.setItem("ohye-unit", JSON.stringify(el.value)); } catch (e) {} }); el.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); $("#fPrice").focus(); } }); const p = $("#fProd"); if (p) p.addEventListener("input", unitAuto); }
  return ch;
}
// 서버 주문 표에 unit 칸이 있는지 (받은 주문이 있으면 그걸로, 없으면 한 번 물어봐요)
async function unitCheck(raw) {
  let on = false;
  if (raw.length) on = "unit" in raw[0]; else { try { await q(sb.from("orders").select("unit").limit(1)); on = true; } catch (e) { on = false; } }
  if (unitShow(on)) render();
}
''' + END + "\n"

CSS_ID = '<style id="unit-css">'
CSS = CSS_ID + '''.usel{flex:none;width:62px;padding:0 4px 0 8px;font-weight:600}#fUnit{display:none}.unit-on #fUnit{display:block}.uqw{display:flex;gap:4px}.uqw #fQty{flex:1;min-width:0}
.qstep #fUnit{border-radius:0 var(--r-md) var(--r-md) 0;border-left:0;background:var(--card2)}.qstep .qb+#fUnit{margin-left:0}
body:not(.unit-on) .qstep .qb:nth-last-child(2){border-radius:0 var(--r-md) var(--r-md) 0;border-left:0}.unit-on .qstep .qb:nth-last-child(2){border-left:0}
@media(max-width:480px){.unit-on .qstep .qb{width:30px}.unit-on .qstep #fUnit{width:56px;padding:0 0 0 6px}}
.fields>#qeRow{grid-column:1/-1;order:1;margin:0}.fields>.favbar,.fields>.bfoot{order:2}
td .usel{display:inline-block;height:auto;width:58px;margin-left:4px;font-size:12.5px}
.unit-on .ofm-grid{grid-template-areas:"ch ch name name name name" "prod prod prod prod size size" "qty qty qty price price price"}
@container (min-width:560px){.unit-on .ofm-grid{grid-template-areas:"ch ch ch name name name name prod prod prod prod prod" "size size size qty qty qty qty price price price price price"}}
@container (min-width:860px){.unit-on .ofm-grid{grid-template-columns:110px minmax(0,1.15fr) minmax(0,1.6fr) minmax(0,.7fr) 186px minmax(0,1fr);grid-template-areas:"ch name prod size qty price"}}
@media(min-width:900px){.unit-on .fields{grid-template-columns:1.2fr 1.6fr .8fr 1fr 1fr}}</style>
'''

HELP = '''    ["수량 단위 (개·장·세트)", "수량 칸 오른쪽에서 「개 · 장 · 세트」를 골라요. 주문 줄·정산서·안내 문구·엑셀에 「2장」「1세트」로 나와요. __PROD__단위는 구분 표시만이라 금액은 늘 수량 × 단가예요(세트 가격은 단가 칸에 한 세트 값으로). 잘못 골랐으면 연필(수정)에서 바꿔요. 단위 없이 넣은 예전 주문은 숫자만 보여요."],
'''
HELP_P = "상품을 쓰면 그 상품에 마지막으로 쓴 단위가 저절로 골라져요. "
HELP_Z = "한 번 고른 단위는 바꿀 때까지 그대로예요. "

# (찾을 글, 바꿀 글, 이미 들어갔는지 보는 글, 꼭 있어야 하는지)
R = [
    # 서버 ↔ 화면
    ("quantity: Number(r.quantity) || 0, unitPrice: Number(r.unit_price)", "quantity: Number(r.quantity) || 0, unit: uOk(r.unit), unitPrice: Number(r.unit_price)", "unit: uOk(r.unit)", True),
    ('  if ("unitPrice" in o) r.unit_price =', '  if (S.unitOn && "unit" in o) r.unit = uOk(o.unit);\n  if ("unitPrice" in o) r.unit_price =', "r.unit = uOk(o.unit)", True),
    ("S.orders = raw.map(fromOrder); syncMark(raw);", "S.orders = raw.map(fromOrder); syncMark(raw); unitCheck(raw);", "unitCheck(raw);\n", True),
    ("c.quantity === n.quantity && c.unitPrice", "c.quantity === n.quantity && c.unit === n.unit && c.unitPrice", "c.unit === n.unit", False),
    # 주문 입력
    ("quantity: qty, unitPrice: price", "quantity: qty, unit: unitNow(), unitPrice: price", "unit: unitNow(), unitPrice: price", True),
    ("function fTotalUpd() { ", "function fTotalUpd() { unitAuto(); ", "unitAuto(); const el", True),
    # 주문 줄 고치기 (표) · 수정 창 (폰)
    ('${f("quantity", "number", "width:64px;text-align:right")}', '${f("quantity", "number", "width:64px;text-align:right").replace("</td>", unitSel(e.unit, \'data-edit="unit"\') + "</td>").replace("<td style=\\"", "<td style=\\"white-space:nowrap;")}', "unitSel(e.unit", True),
    ("quantity: Math.max(1, Number(e.quantity) || 1), ", "quantity: Math.max(1, Number(e.quantity) || 1), unit: uOk(e.unit), ", "unit: uOk(e.unit)", True),
    ("quantity: o.quantity, unitPrice: o.unitPrice }", 'quantity: o.quantity, unit: o.unit || "", unitPrice: o.unitPrice }', 'quantity: o.quantity, unit: o.unit || "", unitPrice', True),
    ('''${f("quantity", "수량", o.quantity, "number", 'min="1" inputmode="numeric"')}''', '''${f("quantity", "수량", o.quantity, "number", 'min="1" inputmode="numeric"')}${S.unitOn ? `<div class="field" style="flex:0 0 78px"><label>단위</label>${unitSel(o.unit, 'id="e_unit" style="width:100%"')}</div>` : ""}''', 'id="e_unit"', True),
    ('quantity: Math.max(1, Number($("#e_quantity").value) || 1), ', 'quantity: Math.max(1, Number($("#e_quantity").value) || 1), unit: $("#e_unit") ? uOk($("#e_unit").value) : o.unit || "", ', "uOk($(\"#e_unit\")", True),
    # 다시 그리기 표시
    ("o.size, o.quantity, o.unitPrice, o.isPaid ? 1 : 0", "o.size, uq(o), o.unitPrice, o.isPaid ? 1 : 0", "o.size, uq(o), o.unitPrice", False),
    ("\\u0001${o.quantity}\\u0001", "\\u0001${uq(o)}\\u0001", "\\u0001${uq(o)}\\u0001", False),
    ('x.recent.map((o) => o.id + ":" + o.quantity)', 'x.recent.map((o) => o.id + ":" + uq(o))', 'o.id + ":" + uq(o)', True),
    ("<i>${Number(o.quantity) || 0}개</i>", "<i>${uq1(o)}</i>", "<i>${uq1(o)}</i>", True),
    ('<td class="r">${esc(o.quantity)}</td>', '<td class="r">${uq(o)}</td>', '<td class="r">${uq(o)}</td>', True),
    # 엑셀 내보내기·불러오기
    ("수량: o.quantity, 단가: o.unitPrice", '수량: o.quantity, ...(S.unitOn ? { 단위: o.unit || "" } : {}), 단가: o.unitPrice', "단위: o.unit", True),
    ('quantity: Math.max(1, Number(pick(r, "수량", "quantity")) || 1), ', 'quantity: Math.max(1, Number(pick(r, "수량", "quantity")) || 1), unit: uOk(pick(r, "단위", "unit")), ', 'uOk(pick(r, "단위"', True),
    # 상품/품목별 수량
    ("m[k] = (m[k] || 0) + (Number(o.quantity) || 0); });\n  S.prodScope", "m[k] = (m[k] || 0) + (Number(o.quantity) || 0); mU[k] = uAdd(mU[k], o); });\n  S.prodScope", None, False),
    ("({ product, quantity }))", "({ product, quantity, u: mU[product] }))", "u: mU[product]", True),
    ("${r.quantity}개</span></div>`", "${uSum(r.u)}</span></div>`", "${uSum(r.u)}</span></div>`", True),
    ('"상품/품목": r.product, 수량: r.quantity }', '"상품/품목": r.product, 수량: r.quantity, ...(S.unitOn ? { 단위: uCol(r.u) } : {}) }', "단위: uCol(r.u)", True),
    ('"상품/품목": k, 수량: v }', '"상품/품목": k, 수량: v, ...(S.unitOn ? { 단위: uCol(mU[k]) } : {}) }', "단위: uCol(mU[k])", True),
    # 방송 마감 「많이 팔린 상품」
    ("p[0] += Number(o.quantity) || 0; p[1] += amt(o);", "p[0] += Number(o.quantity) || 0; p[1] += amt(o); p[2] = uAdd(p[2], o);", "p[2] = uAdd(p[2], o)", True),
    ("${k} ${v[0]}개 ${won(v[1])}", "${k} ${uSum(v[2])} ${won(v[1])}", "${k} ${uSum(v[2])}", True),
    ("`${v[0]}개 · ${won(v[1])}`", "`${uSum(v[2])} · ${won(v[1])}`", "`${uSum(v[2])} ·", True),
    # 킵·공구 안내 문구 (PRO·혜마켓 오더)
    ("items[k] = (items[k] || 0) + (Number(o.quantity) || 0);", "items[k] = uAdd(items[k], o);", None, False),
    ("Object.entries(items).map(([k, q]) => `${k} ${q}개`)", "Object.entries(items).map(([k, q]) => `${k} ${uSum(q)}`)", None, False),
    ("r.q += q; r.c.set(n, (r.c.get(n) || 0) + q); }", "r.q += q; r.u = uAdd(r.u, o); r.c.set(n, uAdd(r.c.get(n), o)); }", None, False),
    ("${r.k} — ${r.q}개\\n  ${[...r.c].map(([n, q]) => `${n}(${q})`)", "${r.k} — ${uSum(r.u)}\\n  ${[...r.c].map(([n, q]) => `${n}(${uSum(q)})`)", None, False),
    ("${r.q}개</span><div class=\"muted\" style=\"flex-basis:100%", "${uSum(r.u)}</span><div class=\"muted\" style=\"flex-basis:100%", None, False),
    ("`${esc(n)} ${q}`).join(\" · \")", "`${esc(n)} ${uSum(q)}`).join(\" · \")", None, False),
    ("r.q += Number(o.quantity) || 0; r.t += amt(o); if (o.isCard) r.c", "r.q += Number(o.quantity) || 0; r.u = uAdd(r.u, o); r.t += amt(o); if (o.isCard) r.c", None, False),
    ("${r.q}개 <small class=\"muted\" style=\"font-weight:400\">${won(r.t)}", "${uSum(r.u)} <small class=\"muted\" style=\"font-weight:400\">${won(r.t)}", None, False),
    # 고객 창 전체 주문 기록
    ('.select("date,product_number,size,quantity,unit_price,', '.select("date,product_number,size,quantity," + (S.unitOn ? "unit," : "") + "unit_price,', '(S.unitOn ? "unit," : "")', False),
    ("size: o.size, quantity: o.quantity, unit_price:", "size: o.size, quantity: o.quantity, unit: o.unit, unit_price:", "unit: o.unit, unit_price", False),
    ("× ${Number(h.quantity) || 0} <b>", "× ${uq({ quantity: h.quantity, unit: uOk(h.unit) })} <b>", "unit: uOk(h.unit)", False),
    # 라벨 스티커·라방 댓글 (혜마켓 오더)
    ("q: Number(o.quantity) || 1, a: amt(o) }", 'q: Number(o.quantity) || 1, u: o.unit || "", a: amt(o) }', 'u: o.unit || "", a: amt(o)', False),
    ("<i>${Number(i.q) || 1}개</i>", '<i>${Number(i.q) || 1}${esc(i.u || "개")}</i>', "esc(i.u", False),
    ("<i>${Number(it0.q) || 1}개</i>", '<i>${Number(it0.q) || 1}${esc(it0.u || "개")}</i>', "esc(it0.u", False),
    ("return { q: q > 0 && q < 100 ? q : 0, s: sz,", 'const um = m && /(세트|셋트|장|개)\\s*$/.exec(m[0]), un = um ? (um[1] === "셋트" ? "세트" : um[1]) : "";\n    return { q: q > 0 && q < 100 ? q : 0, u: un, s: sz,', "u: un, s: sz", False),
    ("quantity: q, unitPrice: pr, isPaid: false", "quantity: q, unit: S.unitOn ? r.u || unitNow() : \"\", unitPrice: pr, isPaid: false", "r.u || unitNow()", False),
    ('r.q ? r.q + "개" : ""', 'r.q ? r.q + (r.u || "개") : ""', '(r.u || "개")', False),
    ('${o.size ? " " + o.size : ""} ${q}개 ${pr ?', '${o.size ? " " + o.size : ""} ${uq1(o)} ${pr ?', '" + o.size : ""} ${uq1(o)} ${pr', False),
    ("s: s.trim(), q, a: pr * q }", 's: s.trim(), q, u: r.u || "", a: pr * q }', 'q, u: r.u || ""', False),
]


def apply(s):
    if 'id="orderForm"' not in s or "async function addOrder(" not in s:
        return s
    # 도우미 (amt 바로 아래)
    if START in s:
        i, j = s.index(START), s.index(END) + len(END) + 1
        s = s[:i] + JS + s[j:]
    else:
        m = re.search(r"^const amt = \(o\) => .*\n", s, re.M)
        if not m: raise SystemExit("qty_unit: 도우미 자리(amt)를 못 찾았어요")
        s = s[:m.end()] + JS + s[m.end():]
    s = re.sub(r'<style id="unit-css">.*?</style>\n', "", s, count=1, flags=re.S)
    k = s.index("</head>"); s = s[:k] + CSS + s[k:]
    # 수량 칸
    if 'id="fUnit"' not in s:
        sel = '<select class="inp usel" id="fUnit" aria-label="수량 단위" title="수량 단위 — 구분 표시만, 금액은 수량 × 단가 그대로"><option>개</option><option>장</option><option>세트</option></select>'
        plus = 'aria-label="수량 더하기">+</button>'
        if s.count(plus) == 1:
            s = s.replace(plus, plus + sel, 1)
        else:
            s, n = re.subn(r'<input class="inp" id="fQty"[^>]*>', lambda m: '<div class="uqw">' + m.group(0) + sel + "</div>", s, count=1)
            if n != 1: raise SystemExit("qty_unit: 수량 칸을 못 찾았어요")
    # 본문
    body0 = s.index(END); head, s = s[:body0], s[body0:]
    for old, new, mark, must in R:
        if old in s and not (old in new and mark and mark in s):
            s = s.replace(old, new)
        elif must and not (mark and mark in s):
            raise SystemExit("qty_unit: 고칠 자리를 못 찾았어요 — " + old[:70])
    # 상품별 합계: 단위별로도 (화면 판·엑셀)
    s = re.sub(r"const m = \{\};( (?:D\.productScope|list)\.forEach\(\(o\) => \{ if \(!o\.productNumber\))", r"const m = {}, mU = {};\1", s)
    s = re.sub(r"const m = \{\};(\n\s*D\.productScope\.forEach)", r"const m = {}, mU = {};\1", s)
    s = re.sub(r"(if \(!o\.productNumber\) return; const k = [^;]*; m\[k\] = \(m\[k\] \|\| 0\) \+ \(Number\(o\.quantity\) \|\| 0\);)(?! mU)", r"\1 mU[k] = uAdd(mU[k], o);", s)
    if s.count("mU[k] = uAdd") != 2 or s.count("mU = {}") != 2: raise SystemExit("qty_unit: 상품별 합계 자리가 2곳이 아니에요")
    # 엑셀 칸 너비 (수량 다음)
    s = re.sub(r"(\{ wch: 8 \}(?:\] : \[\]\))?, \{ wch: 6 \}), (\{ wch: 10 \}, \{ wch: 12 \}, \{ wch: [89] \})", r"\1, ...(S.unitOn ? [{ wch: 6 }] : []), \2", s)
    # 글로 나가는 곳: ×2 → ×2장 (영문 달러 정산서는 그대로), 2개 → 2장
    out = []
    for l in s.split("\n"):
        if '"PAID" : "DUE"' not in l:
            l = re.sub(r"([×x] ?)\$\{(?:esc\(([ot])\.quantity\)|([ot])\.quantity)\}", lambda m: m.group(1) + "${uq(" + (m.group(2) or m.group(3)) + ")}", l)
            l = re.sub(r"\$\{(?:esc\(([ot])\.quantity\)|([ot])\.quantity)\}개", lambda m: "${uq1(" + (m.group(1) or m.group(2)) + ")}", l)
        out.append(l)
    s = head + "\n".join(out)
    # 사용법 「라방 중 → 주문 받기」 바로 아래
    s = re.sub(r'    \["수량 단위 \(개·장·세트\)", .*\n', "", s)
    zero = 'name="app-edition" content="zero"' in s
    s, n = re.subn(r'(    \["주문 받기", .*\n)', lambda m: m.group(1) + HELP.replace("__PROD__", HELP_Z if zero else HELP_P), s, count=1)
    if n != 1: raise SystemExit("qty_unit: 사용법 자리를 못 찾았어요")
    return s


if __name__ == "__main__":
    for f in sys.argv[1:]:
        t = open(f, encoding="utf-8").read()
        n = apply(t)
        if apply(n) != n: raise SystemExit("qty_unit: 두 번 돌리면 달라져요 — " + f)
        if n != t: open(f, "w", encoding="utf-8").write(n)
        print("🔢 수량 단위:" if n != t else "그대로:", f)
