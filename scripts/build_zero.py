#!/usr/bin/env python3
"""오더 SIMPLE 판매용 틀(template-simple/) → 오더 ZERO(제로) 판매용 틀(template-zero/)

ZERO = SIMPLE 에서 **상품·사이즈만 뺀** 판 (2026-12-24 혜 요청 「심플버젼에서 상품/사이즈만 제거하고 나머지는 그대로」).
 입력은 **고객명 → 수량 → 단가**. 고객별 구매·입금, 미입금 안내 문구, ₩ 입금액 차액, 고객 정보, 연속 입력, 최근 고객, 검색,
 반품·교환, 현황판, 방송 마감, 현황창, 엑셀, 메모, 휴지통, 설정은 모두 SIMPLE 과 같아요.
 빠지는 것은 상품이 있어야 되는 것뿐: 상품·사이즈 칸, 사이즈 버튼(설정 포함), 상품 코드 단축키, 상품별 수량, 많이 팔린 상품.
 서버·데이터는 SIMPLE 과 똑같아요. ZERO 에서 넣은 주문은 상품·사이즈가 빈칸으로 저장돼요.
 SIMPLE 등에서 ZERO 로 바꾼 업체의 예전 상품·사이즈는 지우지 않아요 (목록에 작은 글씨로, 엑셀에는 칸으로 나오고, 수정해도 그대로).

사용: python3 scripts/build_zero.py [template-simple] [template-zero]
SIMPLE 틀을 다시 뽑으면(build_simple.py) 이것도 다시 돌려요. 바꿀 자리 개수가 다르면 멈추고 어디인지 알려 줘요.
"""
import os, re, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "template-simple")
dst = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "template-zero")
ZERO_VER = "1.4"
NEWS_ID = "z2612244"   # ZERO 전용 소식 번호 (SIMPLE 소식에는 상품·사이즈 이야기가 있어 따로 써요)
NEWS = [["12월 24일 · 버벅임 없이 빠르게", "주문이 많은 날에도 글자 치기·주문 저장·입금 체크·검색·화면 넘기기가 바로 반응해요. 화면에 보이는 주문 줄만 그리도록 바꿨어요. 주문·버튼·쓰는 방법은 그대로이고, 표의 칸 너비만 늘 같은 자리로 고정돼요. 새로고침 한 번이면 적용돼요."],
        ["12월 24일 · 수량에 개·장·세트 단위", "수량 칸 오른쪽에서 「개 · 장 · 세트」를 골라요. 주문 줄·안내 문구·엑셀에 「2장」「1세트」로 나와요. 금액은 늘 수량 × 단가 그대로예요."],
        ["12월 24일 · 고객명과 고객별 기능이 들어왔어요", "이제 SIMPLE과 똑같고 상품·사이즈 칸만 없어요. 고객명 → 수량 → 단가만 쓰고 엔터를 누르면 돼요. 고객별 구매·입금, 미입금 안내 문구 복사, 입금액 차액, 고객 정보, 검색, 연속 입력, 반품·교환을 모두 쓸 수 있어요."],
        ["12월 24일 · 오더 ZERO 가 나왔어요", "상품·사이즈를 쓰지 않는 가장 가벼운 오더예요."]]


def rep(h, old, new, count=1):
    n = h.count(old)
    if n != count: sys.exit(f"[실패] {count}번 있어야 하는데 {n}번: {old[:110]!r}")
    return h.replace(old, new)


def cut(h, start, end, new):
    """start 부터 end 앞까지를 new 로"""
    a = h.find(start)
    if a < 0 or h.count(start) != 1: sys.exit(f"[실패] 시작 자리 {start[:80]!r}")
    b = h.find(end, a)
    if b < 0: sys.exit(f"[실패] 끝 자리 {end[:80]!r}")
    return h[:a] + new + h[b:]


import json
h = open(os.path.join(src, "index.html"), encoding="utf-8").read()

# ── 이름·첫 화면 ──
h = rep(h, '<span class="ed">SIMPLE</span>', '<span class="ed">ZERO</span>', 5)
h = rep(h, 'name="app-edition" content="simple"', 'name="app-edition" content="zero"')
h, n = re.subn(r'const BASICS_VER = "[^"]+"', f'const BASICS_VER = "{ZERO_VER}"', h)
if n != 1: sys.exit("[실패] 버전")
h = rep(h, "`오더 SIMPLE ${BASICS_VER}", "`오더 ZERO ${BASICS_VER}")
h = rep(h, 'title="BASIC·PRO 업그레이드 안내"', 'title="SIMPLE·BASIC·PRO 업그레이드 안내"')
h = rep(h, "</head>", '<style id="zero-cut">/* 오더 ZERO: 상품·사이즈가 있어야 되는 칸 (scripts/build_zero.py) */'
        '#qeSizes,#productPanel,.zx-cut{display:none!important}#qeRow{grid-column:1/-1;margin:0!important}#qeRow:has(#qeRecent:empty){display:none}'
        '.fields .field:has(#fName){grid-column:1/-1}@media(min-width:640px){.fields{grid-template-columns:1.6fr .8fr 1.2fr!important}.fields .field:has(#fName){grid-column:auto}}</style>\n</head>')

# ── 주문 입력: 고객명 → 수량 → 단가 (상품·사이즈 칸은 숨기고 빈칸으로 저장) ──
h = rep(h, '<div class="field"><label>상품/품목</label><input class="inp" id="fProd"', '<div class="field zx-cut"><label>상품/품목</label><input class="inp" id="fProd" tabindex="-1"')
h = rep(h, '<div class="field"><label>사이즈</label><input class="inp" id="fSize"', '<div class="field zx-cut"><label>사이즈</label><input class="inp" id="fSize" tabindex="-1"')
h = rep(h, "고객명이 그대로 남고 상품칸으로 바로 가요", "고객명이 그대로 남고 수량칸으로 바로 가요", 2)
h = rep(h, "켜면 상품명·사이즈·단가가 고정돼요 — 같은 상품을 여러 고객이 살 때 고객명만 쓰고 엔터", "켜면 단가가 고정돼요 — 같은 가격을 여러 고객이 살 때 고객명만 쓰고 엔터")
h = rep(h, "<span>상품·가격 고정</span>", "<span>가격 고정</span>")
h = rep(h, 'productNumber: $("#fProd").value.trim(), size: $("#fSize").value.trim(), quantity: qty', 'productNumber: "", size: "", quantity: qty')
h = rep(h, '$(keepName && $("#fName").value ? ($("#fPin").checked ? "#fSize" : "#fProd") : "#fName").focus();',
        '{ const q = $(keepName && $("#fName").value ? "#fQty" : "#fName"); q.focus(); if (q.id === "fQty") q.select(); }')
h = rep(h, 'const order = ["#fName", "#fProd", "#fSize", "#fQty", "#fPrice"];', 'const order = ["#fName", "#fQty", "#fPrice"];')
h = rep(h, 'if (i === 0 && $("#fPin").checked && $("#fProd").value.trim() && Number', 'if (i === 0 && $("#fPin").checked && Number')
h = rep(h, '$("#fProd").value = pv.p || ""; $("#fSize").value = pv.s || ""; $("#fPrice").value = pv.pr || "";', '$("#fPrice").value = pv.pr || "";')
h = cut(h, '{ const p = $("#fProd").value.trim(); toast(p ? `📌', ' } else toast("상품·가격 고정 끔")', '{ const p = Number($("#fPrice").value); toast(p ? `📌 ${won(p)} 고정 — 고객명만 쓰고 엔터` : "📌 가격 고정 켬 — 단가를 넣으면 다음 주문에도 그대로 남아요"); $(p ? "#fName" : "#fPrice").focus();')
h = rep(h, 'toast("상품·가격 고정 끔")', 'toast("가격 고정 끔")')
h = rep(h, 'if (e.target.checked && $("#fName").value) $("#fProd").focus();', 'if (e.target.checked && $("#fName").value) { $("#fQty").focus(); $("#fQty").select(); }')
h = rep(h, "if (e.altKey && !e.ctrlKey && !e.metaKey && /^Digit[1-9]$/.test(e.code)) {", "if (false) {   // ZERO: 상품 즐겨찾기 단축키 없음\n   ")

# ── ⚡ 빠른 입력: 최근 고객 버튼은 그대로, 사이즈 버튼·상품 코드는 뺌 ──
h = rep(h, '(grid || form.firstElementChild).insertAdjacentElement("afterend", row);', '$("#favBar").insertAdjacentElement("beforebegin", row);')
h = rep(h, 'const pinned = $("#fPin").checked && $("#fProd").value.trim() && pv();\n      (pinned ? $("#fName") : $("#fProd")).focus(); return;',
        'const pinned = $("#fPin").checked && pv();\n      if (pinned) $("#fName").focus(); else { $("#fQty").focus(); $("#fQty").select(); } return;')
# 같은 주문 경고: 상품이 없으니 수량·단가까지 같을 때만 물어봐요
h = rep(h, 'String(o.size || "").trim() === s && !isX(o)', 'String(o.size || "").trim() === s && Number(o.quantity) === Math.max(1, Number($("#fQty").value) || 1) && Number(o.unitPrice) === (Number(pv()) || 0) && !isX(o)')
h = rep(h, '${nm} · ${p || "(상품 없음)"}${s ? " " + s : ""} 주문이', '${nm} · ${zItem(dup)} 주문이')
h = rep(h, ' ["Alt+1~9", "즐겨찾기 1~9번 상품으로 바꾸기"],\n      ["a1 + Enter", "상품 칸에 코드만 쓰면 「a1 …」 상품으로 바뀌고 단가도 들어가요"], ', "\n      ")
h = rep(h, "(고정한 상품·가격은 남아요)", "(고정한 가격은 남아요)")
h = rep(h, "입력칸 아래 「최근 고객」「사이즈」 버튼을 누르면 글자를 안 써도 돼요.", "입력칸 아래 「최근 고객」 버튼을 누르면 이름을 안 써도 돼요.")

# ── 목록·수정·휴지통·안내 문구 (예전 상품이 있으면 상품 이름, 없으면 단가 × 수량) ──
h = rep(h, "function renderProducts(D) {", """// ZERO: 주문 한 줄 글 — 예전에 적은 상품이 있으면 그 이름, 없으면 단가
const zProd = (o) => [o.productNumber, o.size].filter(Boolean).join(" / ");
const zItem = (o) => `${zProd(o) || won(o.unitPrice || 0)} ×${o.quantity}`;
function renderProducts(D) {""")
h = rep(h, "<th>고객명</th><th>상품/품목</th><th>사이즈</th>", "<th>고객명</th>")
h = rep(h, '<td colspan="11" class="empty">', '<td colspan="9" class="empty">')
h = rep(h, '${f("customerName")}${f("productNumber")}${f("size", "text", "width:70px")}', '${f("customerName")}')
h = rep(h, "</button></td><td>${esc(o.productNumber)}</td><td>${esc(o.size)}</td>", '</button>${zProd(o) ? ` <small class="muted" style="font-weight:400">${esc(zProd(o))}</small>` : ""}</td>')
h = rep(h, '<div class="what">${esc(o.productNumber || "상품 없음")}${o.size ? ` · ${esc(o.size)}` : ""}</div>', '<div class="what">${esc(zProd(o))}</div>')
h = rep(h, """    <div class="row" style="gap:10px;margin-top:8px">${f("productNumber", "상품/품목", o.productNumber)}${f("size", "사이즈", o.size || "")}</div>\n""", "")
h = rep(h, 'productNumber: $("#e_productNumber").value.trim(), size: $("#e_size").value.trim(), ', "")   # 예전 상품·사이즈는 건드리지 않아요
h = rep(h, 'message: `${o.customerName} · ${o.productNumber || ""} ${won(amt(o))}', 'message: `${o.customerName} · ${zItem(o)} = ${won(amt(o))}')
h = rep(h, '${esc(t.productNumber || "")}${t.size ? " · " + esc(t.size) : ""} ×${uq(t)} = ', "${esc(zItem(t))} = ")
h = rep(h, '${o.productNumber || "상품"}${o.size ? " / " + o.size : ""} ×${uq(o)} = ${won(amt(o))}`', "${zItem(o)} = ${won(amt(o))}`", 2)
h = rep(h, '· ${esc(o.productNumber || "")}${o.size ? " / " + esc(o.size) : ""} ×${uq(o)}</span>', "· ${esc(zItem(o))}</span>")

# ── 엑셀: 예전 상품·사이즈가 있는 주문이 섞였을 때만 그 칸을 넣어요 ──
h = rep(h, "  const data = list.map((o, i) => ({ 날짜: o.date, 고객명: i &&", "  const px = list.some((o) => o.productNumber || o.size);\n  const data = list.map((o, i) => ({ 날짜: o.date, 고객명: i &&")
h = rep(h, '"상품/품목": o.productNumber, 사이즈: o.size || "", 수량: o.quantity, ...(S.unitOn ? { 단위: o.unit || "" } : {}), 단가: o.unitPrice, 합계: amt(o), ...(fx', '...(px ? { "상품/품목": o.productNumber, 사이즈: o.size || "" } : {}), 수량: o.quantity, ...(S.unitOn ? { 단위: o.unit || "" } : {}), 단가: o.unitPrice, 합계: amt(o), ...(fx')
h = rep(h, '고객명: "", "상품/품목": "", 사이즈: "", 수량', '고객명: "", 수량')
h = rep(h, 'ws["!cols"] = [{ wch: 10 }, { wch: 12 }, { wch: 18 }, { wch: 8 }, ', 'ws["!cols"] = [{ wch: 10 }, { wch: 12 }, ...(px ? [{ wch: 18 }, { wch: 8 }] : []), ')

# ── ↩ 반품·교환·불량: 고객·메모로 적어요 ──
h = rep(h, "(이 고객·상품이 채워져요)", "(이 고객이 채워져요)", 2)
h = rep(h, '<label class="w">상품<input class="inp" id="rxP"', '<label class="w" hidden style="display:none">상품<input class="inp" id="rxP"')
h = rep(h, "{이름} {상품} {종류} {가게} 자리에", "{이름} {종류} {가게} 자리에")
h = rep(h, 'const RX_MSG = "{이름}님, 안녕하세요 {가게}입니다.\\n{상품} {종류} 접수', 'const RX_MSG = "{이름}님, 안녕하세요 {가게}입니다.\\n{종류} 접수')

h = rep(h, '고객: r.n, 상품: r.p || "", 메모', '고객: r.n, ...(L.some((x) => x.p) ? { 상품: r.p || "" } : {}), 메모')

# ── 현황창·방송 마감·설정 ──
h = rep(h, '· ${esc(o.productNumber || "상품")}${o.size ? " " + esc(o.size) : ""}</span>', "· ${won(amt(o))}</span>")
h = rep(h, "prod: [...prod.entries()].sort((a, b) => b[1][0] - a[1][0] || b[1][1] - a[1][1])", "prod: []")
h = rep(h, '    ${sec("주문 입력 사이즈 버튼")}/*qe-sz*/', '    <div hidden>${sec("주문 입력 사이즈 버튼")}')
h = rep(h, "예: 230, 235, 240, 245, 250 / 블랙, 아이보리</div>\n", "예: 230, 235, 240, 245, 250 / 블랙, 아이보리</div></div>\n")

# ── 업그레이드 안내: SIMPLE 부터 ──
h = rep(h, "const UPG_PLANS = [\n", 'const UPG_PLANS = [\n  ["simple", "오더 SIMPLE", "월 4,900원 (하루 163원)", "https://orderhye.github.io/app/?s=demo-simple", ["ZERO 기능 모두", "상품·사이즈 입력", "사이즈 버튼·상품 코드 빠른 입력", "상품/품목별 수량", "상품 이름이 들어간 안내 문구·엑셀"]],\n')
h = rep(h, '"https://orderhye.github.io/app/?s=demo-basics", ["월 판매총액', '"https://orderhye.github.io/app/?s=demo-basics", ["SIMPLE 기능 모두", "월 판매총액')
h = rep(h, ">오더 SIMPLE</b>이에요. 올려도", ">오더 ZERO</b>예요. 올려도")

# ── 사용법: SIMPLE 사용법에서 상품·사이즈 이야기만 바꿔요 ──
h = cut(h, '  { id: "news", tab: "🆕 업데이트", steps: ', '  { id: "before", tab: "라방 전"', '  { id: "news", tab: "🆕 업데이트", steps: ' + json.dumps(NEWS, ensure_ascii=False) + " },\n")
h = rep(h, "고객명 → 상품 → 사이즈 → 수량 → 단가 순서로 쓰고", "고객명 → 수량 → 단가 순서로 쓰고")
h = rep(h, "주문을 넣어도 고객명이 남고 상품칸으로 바로 가요.", "주문을 넣어도 고객명이 남고 수량칸으로 바로 가요.")
h = rep(h, '["📌 상품·가격 고정", "한 상품을 여러 고객이 살 때 「상품·가격 고정」을 켜면 상품·사이즈·단가가 그대로 남아요.', '["📌 가격 고정", "같은 가격을 여러 고객이 살 때 「가격 고정」을 켜면 단가가 그대로 남아요.')
h = rep(h, '    ["상품별 수량", "「상품/품목별 수량」에서 오늘 나간 상품 개수를 봐요. 포장·주문 넣을 때 써요."],\n', "")
h, n = re.subn(r"화면 맨 아래 「오더 SIMPLE [\d.]+ · 빌드", f"화면 맨 아래 「오더 ZERO {ZERO_VER} · 빌드", h)
if n != 1: sys.exit("[실패] 사용법 버전")
h = rep(h, "BASIC·PRO에 더 있는 기능과 데모를 볼 수 있어요.", "SIMPLE(상품·사이즈 입력)·BASIC·PRO에 더 있는 기능과 데모를 볼 수 있어요.")
h, n = re.subn(r'const ID = "[^"]+", K = "ohye-news"', f'const ID = "{NEWS_ID}", K = "ohye-news"', h)
if n != 1: sys.exit("[실패] 소식 번호")
h, n = re.subn(r'b\.firstChild\.textContent = "🆕 업데이트 · [^"]*";', lambda m: 'b.firstChild.textContent = ' + json.dumps("🆕 업데이트 · " + NEWS[0][0], ensure_ascii=False) + ";", h)
if n != 1: sys.exit("[실패] 소식 알림 제목")

# ── 남으면 안 되는 것 ──
for bad in ('"오더 SIMPLE ${', "상품·가격 고정", "<th>상품", '"상품 없음"', "상품칸으로"):
    if bad in h: sys.exit(f"[실패] ZERO 틀에 {bad!r} 가 남았어요")
for k in ("__SHOP_NAME__", "__SUPABASE_REF__", "__SUPABASE_KEY__", "__AUTH_KEY__"):
    if k not in h: sys.exit(f"[실패] 자리표시 {k} 가 없어요")
if not re.search(r"</html>\s*$", h): sys.exit("[실패] 파일 끝")
os.makedirs(dst, exist_ok=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from qty_unit import apply as qtyunit   # 🔢 수량 단위 (사용법 줄까지)
h = qtyunit(h)
from fast_table import apply as fasttable   # ⚡ 주문 표 칸 너비를 이 판의 칸에 맞춰 다시
h = fasttable(h)
open(os.path.join(dst, "index.html"), "w", encoding="utf-8").write(h)
open(os.path.join(dst, "privacy.html"), "w", encoding="utf-8").write(open(os.path.join(src, "privacy.html"), encoding="utf-8").read())
print(f"완료: {dst}/index.html, privacy.html (오더 ZERO 판매용 틀)")
