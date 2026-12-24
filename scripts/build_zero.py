#!/usr/bin/env python3
"""오더 SIMPLE 판매용 틀(template-simple/) → 오더 ZERO(제로) 판매용 틀(template-zero/)

ZERO = SIMPLE 에서 **닉네임(고객명)·상품·사이즈 입력을 뺀** 판 (2026-12-24 혜 요청). **수량·단가만** 넣어요.
 남기는 것: 주문 입력(가격 고정) · 주문 목록(시간 표시)·수정·삭제·휴지통 · 입금/카드 체크 · 전체 입금 · 전체 삭제(엑셀 백업 후)
           당일 숫자 3개 · 현황판(건수·수량) · 엑셀 · 메모 · 방송 마감 · 현황창
 빠지는 것: 닉네임이 있어야 되는 것 — 고객별 구매·입금 · 고객별 미입금 안내 문구 · ₩ 입금액 차액 · 고객 정보 · 연속 입력 · 최근 고객
           상품이 있어야 되는 것 — 상품별 수량 · 검색 · 사이즈 버튼 · 상품 코드 · 반품·교환 · 많이 팔린 상품
 서버·데이터는 SIMPLE 과 똑같아요. ZERO 에서 넣은 주문은 고객명 「(미입력)」, 상품·사이즈는 빈칸으로 저장돼요.
 SIMPLE 등에서 ZERO 로 바꾼 업체의 예전 고객명·상품·사이즈는 지우지 않아요 (화면에만 안 보이고, 수정해도 그대로, 엑셀에는 나와요).

사용: python3 scripts/build_zero.py [template-simple] [template-zero]
SIMPLE 틀을 다시 뽑으면(build_simple.py) 이것도 다시 돌려요. 바꿀 자리 개수가 다르면 멈추고 어디인지 알려 줘요.
"""
import os, re, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "template-simple")
dst = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "template-zero")
ZERO_VER = "1.0"
NEWS_ID = "z2612241"   # ZERO 전용 소식 번호 (SIMPLE 소식은 고객명 이야기가 많아 따로 써요)
NEWS = [["12월 24일 · 오더 ZERO 가 나왔어요", "수량과 단가만 넣는 가장 가벼운 오더예요. 입금·카드 체크, 방송 마감, 엑셀은 그대로 쓸 수 있어요."]]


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
h = rep(h, "주문 받고, 입금 확인하고, 안내 문구 복사까지<br>꼭 필요한 것만 한 화면에 담았어요.", "수량과 단가만 넣으면 끝!<br>가장 가볍게 주문을 세고 입금을 확인해요.")
h = rep(h, "처음이시네요! <b>업체명</b>과 <b>입금 계좌</b>를 먼저 넣어 주세요.", "처음이시네요! <b>업체명</b>을 먼저 넣어 주세요.")
h, n = re.subn(r'const BASICS_VER = "[^"]+"', f'const BASICS_VER = "{ZERO_VER}"', h)
if n != 1: sys.exit("[실패] 버전")
h = rep(h, "`오더 SIMPLE ${BASICS_VER}", "`오더 ZERO ${BASICS_VER}")
h = rep(h, 'title="BASIC·PRO 업그레이드 안내"', 'title="SIMPLE·BASIC·PRO 업그레이드 안내"')
h = rep(h, "</head>", '<style id="zero-cut">/* 오더 ZERO: 닉네임이 있어야 되는 칸 (scripts/build_zero.py) */'
        '#qeRow{grid-column:1/-1;margin:0!important}#panels3,#custHint,#qeRecent,.zx-cut{display:none!important}'
        '@media(min-width:900px){.fields{grid-template-columns:1fr 1.6fr!important}}</style>\n</head>')

# ── 주문 입력: 닉네임 칸은 화면에서 빼고, 커서는 늘 상품칸부터 ──
h = rep(h, '<div class="field"><label>고객명</label><input class="inp" id="fName"', '<div class="field zx-cut"><label>고객명</label><input class="inp" id="fName" tabindex="-1"')
h = rep(h, '<label class="ctog" data-cont="b"', '<label class="ctog zx-cut" data-cont="b"')
h = rep(h, "같은 상품을 여러 고객이 살 때 고객명만 쓰고 엔터", "같은 상품이 계속 팔릴 때 수량만 쓰고 엔터")
h = rep(h, 'keepName = keepName === true || $("#fCont").checked; // 연속 입력: 고객명 남기기', "keepName = false; // ZERO: 닉네임 없음")
h = rep(h, 'customerName: $("#fName").value.trim() || "(미입력)", productNumber: $("#fProd")', 'customerName: "(미입력)", productNumber: $("#fProd")')
h = rep(h, '$(keepName && $("#fName").value ? ($("#fPin").checked ? "#fSize" : "#fProd") : "#fName").focus();',
        '{ const q = $("#fPin").checked && $("#fProd").value.trim() ? $("#fQty") : $("#fProd"); q.focus(); if (q.id === "fQty") q.select(); }')
h = rep(h, 'const order = ["#fName", "#fProd", "#fSize", "#fQty", "#fPrice"];', 'const order = ["#fProd", "#fSize", "#fQty", "#fPrice"];')
h = rep(h, 'if (e.key !== "Enter" || e.isComposing) return;\n    e.preventDefault();\n    if (e.shiftKey && i > 0) { addOrder(true); return; } // Shift+Enter: 고객명 그대로 두고 추가',
        'if (e.key !== "Enter" || e.isComposing) return;\n    e.preventDefault(); if (e.repeat) return;   // 엔터를 꾹 눌러도 한 번만\n    if (e.shiftKey) { addOrder(); return; } // Shift+Enter: 어느 칸에서든 바로 추가')
h = rep(h, 'if (i === 0 && $("#fPin").checked && $("#fProd").value.trim() && Number($("#fPrice").value)) { addOrder(); return; } // 📌 고정: 고객명만 쓰고 엔터',
        'if (sel === "#fQty" && $("#fPin").checked && $("#fProd").value.trim() && Number($("#fPrice").value)) { addOrder(); return; } // 📌 고정: 수량만 쓰고 엔터')
h = rep(h, '고정 — 고객명만 쓰고 엔터` : "📌', '고정 — 수량만 쓰고 엔터` : "📌')
h = rep(h, '$(p ? "#fName" : "#fProd").focus(); } else toast("상품·가격 고정 끔")', '$(p ? "#fQty" : "#fProd").focus(); } else toast("상품·가격 고정 끔")')
h = rep(h, 'render(); $("#fName").focus();', 'render(); $("#fProd").focus();')
h = rep(h, "— 고객명만 쓰고 엔터`, \"ok\", 2200", "— 수량만 쓰고 엔터`, \"ok\", 2200")
h = rep(h, 'fTotalUpd(); renderFavs(); $("#fName").focus();', 'fTotalUpd(); renderFavs(); $("#fProd").focus();')

# 사이즈 버튼 줄: 입력칸 네 개 바로 아래 한 줄로 (첫 칸 옆에 끼지 않게)
h = rep(h, '(grid || form.firstElementChild).insertAdjacentElement("afterend", row);', '$("#favBar").insertAdjacentElement("beforebegin", row);')
# ── ⚡ 빠른 입력: 최근 고객·「이름 비우면 앞 고객」·단축키 표 ──
h = rep(h, 'const prevName = () => (lastNm && lastD === today() ? lastNm : recent()[0] || "");', 'const prevName = () => "";   // ZERO: 닉네임 없음 → 앞 고객 이름을 가져오지 않아요')
h = rep(h, '&& !pv()) { $("#fName").focus(); return; }', '&& !pv()) { $("#fProd").focus(); return; }')
h = rep(h, 'if (!go) { $("#fName").focus(); return; }', 'if (!go) { $("#fProd").focus(); return; }')
h = rep(h, 'renderFavs(); soon(); $("#fName").focus();', 'renderFavs(); soon(); $("#fProd").focus();')
h = rep(h, '["Shift+Enter", "고객명은 그대로 두고 주문 추가 (같은 고객 여러 개)"], ["Alt+1~9", "즐겨찾기 1~9번 상품으로 바꾸기"],', '["Shift+Enter", "어느 칸에서든 바로 주문 추가"],')
h = rep(h, '"입력칸 비우고 고객명으로 (고정한 상품·가격은 남아요)"], ["이름 비우고 Enter", "바로 앞에 넣은 고객의 주문으로 들어가요 (같은 날짜)"]', '"입력칸 비우고 상품칸으로 (고정한 상품·가격은 남아요)"]')
h = rep(h, "입력칸 아래 「최근 고객」「사이즈」 버튼을 누르면 글자를 안 써도 돼요.", "입력칸 아래 「사이즈」 버튼을 누르면 글자를 안 써도 돼요.")

# ── 목록·검색·수정·휴지통 ──
h = rep(h, 'placeholder="고객 검색..."', 'placeholder="상품 검색..."')
h = rep(h, "filtered.filter((x) => String(x.customerName).includes(S.search))", 'filtered.filter((x) => String(x.productNumber || "").toLowerCase().includes(S.search.toLowerCase()))')
h = rep(h, "[...filtered].sort((a, b) => cmp(a.customerName, b.customerName) || cmp(a.date, b.date)", "[...filtered].sort((a, b) => cmp(a.date, b.date)")
h = rep(h, "<th>날짜</th><th>고객명</th><th>상품/품목</th>", "<th>날짜</th><th>상품/품목</th>")
h = rep(h, '<td colspan="11" class="empty">', '<td colspan="10" class="empty">')
h = rep(h, '${f("date", "text", "width:84px")}${f("customerName")}${f("productNumber")}', '${f("date", "text", "width:84px")}${f("productNumber")}')
h = rep(h, '<td style="font-weight:600"><button type="button" class="linkbtn" data-act="cust" data-name="${esc(o.customerName)}">${esc(o.customerName)}</button></td><td>${esc(o.productNumber)}</td>', '<td style="font-weight:600">${esc(o.productNumber || "상품 없음")}</td>')
h = rep(h, 'tw.querySelector("[data-edit=customerName]")', 'tw.querySelector("[data-edit=productNumber]")')
h = rep(h, '<div class="who"><button type="button" class="linkbtn" data-act="cust" data-name="${esc(o.customerName)}">${esc(o.customerName)}</button><small>${esc(o.date)}</small></div>',
        '<div class="who"><span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${esc(o.productNumber || "상품 없음")}</span></div>')
h = rep(h, '<div class="what">${esc(o.productNumber || "상품 없음")}${o.size ? ` · ${esc(o.size)}` : ""}</div>', '<div class="what">${o.size ? `${esc(o.size)} · ` : ""}<span class="muted">${esc(o.date)}</span></div>')
h = rep(h, '${f("date", "날짜 (26-11-19)", o.date)}${f("customerName", "고객명", o.customerName)}', '${f("date", "날짜 (26-11-19)", o.date)}')
h = rep(h, 'customerName: $("#e_customerName").value.trim() || "(미입력)", ', "")   # 예전 고객명은 건드리지 않아요
h = rep(h, 'message: `${o.customerName} · ${o.productNumber || ""} ${won(amt(o))}', 'message: `${o.productNumber || "상품 없음"} ${won(amt(o))}')
h = rep(h, '<b>${esc(t.customerName)}</b> <span class="muted" style="font-size:12px">${esc(t.date)}</span></div><div class="muted" style="font-size:12px">${esc(t.productNumber || "")}${t.size ? " · " + esc(t.size) : ""} ×',
        '<b>${esc(t.productNumber || "상품 없음")}</b> <span class="muted" style="font-size:12px">${esc(t.date)}</span></div><div class="muted" style="font-size:12px">${t.size ? esc(t.size) + " " : ""}×')
h = rep(h, "toast(`${t.customerName}님 주문을 되돌렸어요 ✅`)", "toast(`${t.productNumber || \"상품 없는\"} 주문을 되돌렸어요 ✅`)")
h = rep(h, "\\n고객별 총 누적 합계와 이번 달 매출표는 보관돼요.\\n\\n계속하려면 아래에", "\\n이번 달 매출표는 보관돼요.\\n\\n계속하려면 아래에")

# ── 엑셀: 고객명 칸 빼기 (예전 고객명이 있는 주문이 섞여 있으면 잃지 않게 그대로 넣어요) ──
h = rep(h, "  const data = list.map((o, i) => ({ 날짜: o.date, 고객명: i && list[i - 1].customerName === o.customerName && list[i - 1].date === o.date ? \"\" : o.customerName, ",
        "  const nm = list.some((o) => o.customerName && o.customerName !== \"(미입력)\");   // ZERO: 예전 고객명이 있을 때만\n  const data = list.map((o) => ({ 날짜: o.date, ...(nm ? { 고객명: o.customerName } : {}), ")
h = rep(h, '[{ 날짜: "", 고객명: "", "상품/품목": ""', '[{ 날짜: "", "상품/품목": ""')
h = rep(h, 'ws["!cols"] = [{ wch: 10 }, { wch: 12 }, { wch: 18 }, { wch: 8 }', 'ws["!cols"] = [{ wch: 10 }, ...(nm ? [{ wch: 12 }] : []), { wch: 18 }, { wch: 8 }')

# ── 현황판: 고객 수 → 주문 건수 ──
h = cut(h, "  const cs = new Map(); D.daily.forEach((o) => {", "  const cell = (to, ic, lab", '''  let nU = 0, nP = 0, nC = 0, nQ = 0; D.daily.forEach((o) => { nQ += Number(o.quantity) || 0; if (o.isCard) nC++; else if (o.isPaid) nP++; else nU++; });
''')
h = rep(h, "· 고객 ${cs.size}명</small>", "· 주문 ${D.daily.length}건</small>")
h = rep(h, '${cell("buy", "ic-user", "주문 고객", cs.size, "명")}', '${cell("list", "ic-receipt", "상품 수량", nQ, "개")}')
h = rep(h, '${cell("unpaid", "ic-warn", "미입금", nU, "명", nU ? " red" : "")}${cell("buy", "ic-check", "입금 완료", nP, "명")}${cell("buy", "ic-card", "카드", nC, "명")}',
        '${cell("list", "ic-warn", "미입금", nU, "건", nU ? " red" : "")}${cell("list", "ic-check", "입금 완료", nP, "건")}${cell("list", "ic-card", "카드", nC, "건")}')
h = rep(h, "  refreshCustList();\n  renderPanels(D); renderProducts(D);", "  renderProducts(D);")

# ── ↩ 반품·교환·불량: 상품 기준 ──
h = rep(h, "(이 고객·상품이 채워져요)", "(이 상품이 채워져요)", 2)
h = rep(h, "rxAdd({ n: o.customerName, p: [", "rxAdd({ p: [")
h = rep(h, '<label class="w">고객 이름<input class="inp" id="rxN"', '<label class="w" hidden style="display:none">고객 이름<input class="inp" id="rxN"')
h = rep(h, 'placeholder="상품명·번호 (선택)"', 'placeholder="상품명·번호"')
h = rep(h, 'const f = pre.n ? $("#rxM") : $("#rxN");', 'const f = pre.p ? $("#rxM") : $("#rxP");')
h = rep(h, 'if (!n) { $("#rxN").focus(); return false; }', 'if (!$("#rxP").value.trim()) { $("#rxP").focus(); return false; }')
h = rep(h, "toast(`${v.n}님 ${v.t} 등록`)", "toast(`${v.p} ${v.t} 등록`)")
h = rep(h, '<b class="rx-n">${esc(r.n)}</b>', "")
h = rep(h, 'message: `${r.d} · ${r.n} · ${r.t}', "message: `${r.d} · ${r.t}")
h = rep(h, "종류: r.t, 고객: r.n, 상품:", "종류: r.t, 상품:")
h = rep(h, "[{ wch: 10 }, { wch: 6 }, { wch: 14 }, { wch: 24 }", "[{ wch: 10 }, { wch: 6 }, { wch: 24 }")

# ── ▣ 현황창 ──
h = rep(h, '<div><small>주문</small><b>${x.n}건 · ${x.qty}개</b></div><div><small>고객</small><b>${x.names}명</b></div>', '<div class="w"><small>주문</small><b>${x.n}건 · ${x.qty}개</b></div>')
h = rep(h, "unpaidN: [...unp.values()].filter((v) => v > 0).length, recent }", "unpaidN: L.filter((o) => !o.isPaid && !o.isCard).length, recent }")
h = rep(h, "<small>미입금 ${x.unpaidN}명</small>", "<small>미입금 ${x.unpaidN}건</small>")
h = rep(h, '<span>${esc(o.customerName || "")} · ${esc(o.productNumber || "상품")}', '<span>${esc(o.productNumber || "상품")}')

# ── ⏹ 방송 마감 ──
h = rep(h, "방송 마감 — 결과 한 장 · 미입금 안내 한꺼번에 · 택배센터로 넘기기", "방송 마감 — 결과 한 장")
h = rep(h, "const unpaidN = [...unp.values()].filter((v) => v > 0).length;", "const unpaidN = L.filter((o) => !o.isPaid && !o.isCard).length;")
h = rep(h, "(${st.qty}개) · 고객 ${st.names}명${st.fresh ? ` (새 고객 ${st.fresh}명)` : \"\"}`", "(${st.qty}개)`")
h = rep(h, "미입금 ${won(st.due)} (${st.unpaidN}명)`", "미입금 ${won(st.due)} (${st.unpaidN}건)`")
h = rep(h, '<div><small>고객</small><b>${st.names}명${st.fresh ? ` <small style="display:inline">새 ${st.fresh}</small>` : ""}</b></div>', "<div><small>상품 종류</small><b>${st.prod.length}가지</b></div>")
h = rep(h, "<small>미입금 ${st.unpaidN}명</small>", "<small>미입금 ${st.unpaidN}건</small>")
h, n = re.subn(r'<button type="button" class="btn \$\{st\.unpaidN \? "primary" : ""\}" data-lc="unpaid".*?</button>\n', "", h)
if n != 1: sys.exit("[실패] 마감 화면 미입금 안내 버튼")

# ── ⚙ 설정: 업체명·사이즈 버튼만 (계좌·차액·안내 문구는 닉네임이 있을 때만 써요. 저장된 값은 그대로 둬요) ──
h = rep(h, '    </div>${sec("🏦 입금 계좌', '    ${sec("🏦 입금 계좌')
h, n = re.subn(r'(기본 문구로 되돌리기</span></button></div>\n    </div>\n)(    </div>`;\n  const ok = await modal\(\{\n    title: "⚙ 업체 설정")', r'\1    </div>\n\2', h, count=1)
if n != 1: sys.exit("[실패] 설정 끝 자리")

# ── 업그레이드 안내: SIMPLE 부터 ──
h = rep(h, "const UPG_PLANS = [\n", 'const UPG_PLANS = [\n  ["simple", "오더 SIMPLE", "월 4,900원 (하루 163원)", "https://orderhye.github.io/app/?s=demo-simple", ["닉네임(고객명)·상품·사이즈 입력", "상품/품목별 수량·반품 기록", "고객별 구매·입금", "고객별 미입금 안내 문구 복사", "입금액 차액 확인·안내"]],\n')
h = rep(h, '"월 9,900원 (하루 330원)", "https://orderhye.github.io/app/?s=demo-basics", ["월 판매총액', '"월 9,900원 (하루 330원)", "https://orderhye.github.io/app/?s=demo-basics", ["SIMPLE 기능 모두", "월 판매총액')
h = rep(h, ">오더 SIMPLE</b>이에요. 올려도 업그레이드 비용·설치비는 따로 없어요. 더 필요하면", ">오더 ZERO</b>예요. 닉네임·상품 이름이나 다른 기능이 더 필요하면")

# ── 사용법 ──
HELP = '''const HELP = [
  { id: "news", tab: "🆕 업데이트", steps: ''' + json.dumps(NEWS, ensure_ascii=False) + ''' },
  { id: "before", tab: "라방 전", steps: [
    ["앱 열기", "컴퓨터·태블릿·폰에서 앱을 열고 아이디·비밀번호로 로그인해요. 위쪽에 「● 실시간 동기화」가 보이면 모든 기기가 같은 주문을 봐요."],
    ["처음 한 번: 설정", "위쪽 ⚙ 설정에서 업체명을 넣어요."],
    ["날짜 확인", "「주문 입력」 옆 날짜가 오늘인지 봐요. 달력에서 굵은 날짜는 주문이 있는 날이에요."],
    ["오늘 메모", "「메모」에 오늘 라방 상품·공지를 적어 두면 모든 기기에서 같이 보여요."],
  ] },
  { id: "during", tab: "라방 중", steps: [
    ["주문 받기", "수량을 쓰고 엔터, 단가를 쓰고 엔터를 누르면 주문이 들어가요. 닉네임·상품·사이즈는 쓰지 않아요. 폰에서는 「주문 추가」 버튼을 눌러요."],
    ["📌 가격 고정", "같은 가격이 계속 팔릴 때 켜면 단가가 그대로 남아요. 그다음부터는 수량만 쓰고 엔터를 누르면 돼요."],
    ["입금·카드", "주문할 때 「입금」에 체크하거나, 목록에서 입금 칸을 눌러요. 카드 결제는 「카드」에 체크해요(카드도 입금된 것으로 쳐요)."],
    ["여러 명이 같이 입력", "한 사람은 폰, 한 사람은 컴퓨터로 입력해도 같은 목록에 바로 쌓여요."],
    ["잘못 넣었을 때", "목록에 주문 시간이 같이 나와서 방금 넣은 주문을 찾기 쉬워요. 목록의 연필 버튼으로 고치고, 체크해서 「선택 삭제」로 지워요. 지운 주문은 「휴지통」에 30일 남아서 되돌릴 수 있어요."],
  ] },
  { id: "after", tab: "라방 후", steps: [
    ["숫자 3개", "맨 위는 그날 판매총액 · 입금(초록) · 미입금(빨강)이에요. 현황판에는 미입금·입금 완료·카드가 몇 건인지 나와요."],
    ["방송 마감", "「주문 입력」 옆 「마감」을 누르면 그 방송의 주문·판매·입금·미입금이 한 장으로 보여요."],
    ["엑셀", "위쪽 「엑셀」로 주문을 엑셀 파일로 받아요. 하루 한 번 받아 두면 안심이에요."],
    ["하루 정리", "주문을 다 정리했으면 목록 위 「전체 삭제」를 눌러요. 먼저 엑셀로 저장한 뒤 지워요."],
  ] },
  { id: "device", tab: "기기별 팁", steps: [
    ["컴퓨터", "키보드 엔터로 빠르게 입력할 수 있어 라방 중 메인 입력용으로 좋아요."],
    ["태블릿", "가로로 두면 컴퓨터처럼 표로, 세로로 두면 폰처럼 카드로 보여요."],
    ["휴대폰", "주문이 카드 모양으로 보여요. 「입금 | 카드」 버튼으로 켜고 끄고, 연필 버튼으로 고쳐요. 공유 → 「홈 화면에 추가」 하면 앱처럼 열려요. 비밀번호 변경·로그아웃은 ⋯ 안에 있어요."],
    ["한글 입력", "컴퓨터 자판이 영문이어도 메모 칸에 치면 바로 한글로 들어가요. 영어로 쓰려면 F2 키나 칸 위 「한 | 영」을 눌러요."],
    ["버전 확인", "화면 맨 아래 「오더 ZERO ''' + ZERO_VER + ''' · 빌드 ○○」가 지금 버전이에요. 문의할 때 같이 알려 주면 더 빨리 도와드려요."],
  ] },
  { id: "ask", tab: "문의·업그레이드", steps: [
    ["오더혜 문의", "위쪽 「오더혜 문의」(폰은 「문의」)를 누르면 오더혜 카카오톡 채널이 열려요. 궁금한 점이나 오류가 있으면 편하게 물어봐요."],
    ["업그레이드", "누가 무엇을 샀는지 닉네임·상품까지 적고 싶으면 SIMPLE, 정산서·순이익까지 필요하면 BASIC·PRO예요. 위쪽 「업그레이드」에서 기능과 데모를 볼 수 있어요. 바꿔도 주문·아이디는 그대로예요(ZERO에서 넣은 주문은 고객명이 「(미입력)」, 상품은 빈칸으로 보여요)."],
  ] },
];
'''
h = cut(h, "const HELP = [\n", "const KAKAO_URL = ", HELP)
h, n = re.subn(r'const ID = "[^"]+", K = "ohye-news"', f'const ID = "{NEWS_ID}", K = "ohye-news"', h)
if n != 1: sys.exit("[실패] 소식 번호")
h, n = re.subn(r'b\.firstChild\.textContent = "🆕 업데이트 · [^"]*";', lambda m: 'b.firstChild.textContent = ' + json.dumps("🆕 업데이트 · " + NEWS[0][0], ensure_ascii=False) + ";", h)
if n != 1: sys.exit("[실패] 소식 알림 제목")

# ══ 상품·사이즈도 빼기 (2026-12-24 혜 요청 「상품/사이즈 제거」) — 위에서 닉네임을 뺀 화면을 이어서 고쳐요 ══
h = rep(h, "#panels3,#custHint,#qeRecent,.zx-cut{", "#panels3,#custHint,#qeRow,#productPanel,#ckRx,.rxb,.zx-cut{")
# 입력: 수량 → 단가
h = rep(h, '<div class="field"><label>상품/품목</label><input class="inp" id="fProd"', '<div class="field zx-cut"><label>상품/품목</label><input class="inp" id="fProd" tabindex="-1"')
h = rep(h, '<div class="field"><label>사이즈</label><input class="inp" id="fSize"', '<div class="field zx-cut"><label>사이즈</label><input class="inp" id="fSize" tabindex="-1"')
h = rep(h, 'title="켜면 상품명·사이즈·단가가 고정돼요 — 같은 상품이 계속 팔릴 때 수량만 쓰고 엔터"', 'title="켜면 단가가 고정돼요 — 같은 가격이 계속 팔릴 때 수량만 쓰고 엔터"')
h = rep(h, "<span>상품·가격 고정</span>", "<span>가격 고정</span>")
h = rep(h, 'productNumber: $("#fProd").value.trim(), size: $("#fSize").value.trim(), quantity: qty', 'productNumber: "", size: "", quantity: qty')
h = rep(h, 'const order = ["#fProd", "#fSize", "#fQty", "#fPrice"];', 'const order = ["#fQty", "#fPrice"];')
h = rep(h, '{ const q = $("#fPin").checked && $("#fProd").value.trim() ? $("#fQty") : $("#fProd"); q.focus(); if (q.id === "fQty") q.select(); }', '$("#fQty").focus(); $("#fQty").select();')
h = rep(h, 'if (sel === "#fQty" && $("#fPin").checked && $("#fProd").value.trim() && Number', 'if (sel === "#fQty" && $("#fPin").checked && Number')
h = rep(h, '$("#fProd").value = pv.p || ""; $("#fSize").value = pv.s || ""; $("#fPrice").value = pv.pr || "";', '$("#fPrice").value = pv.pr || "";')
h = cut(h, '{ const p = $("#fProd").value.trim(); toast(p ? `📌', ' } else toast("상품·가격 고정 끔")', '{ const p = Number($("#fPrice").value); toast(p ? `📌 ${won(p)} 고정 — 수량만 쓰고 엔터` : "📌 가격 고정 켬 — 단가를 넣으면 다음 주문에도 그대로 남아요"); $(p ? "#fQty" : "#fPrice").focus(); if (p) $("#fQty").select();')
h = rep(h, 'toast("상품·가격 고정 끔")', 'toast("가격 고정 끔")')
h = rep(h, 'if (!$("#fName").value.trim() && !$("#fProd").value.trim() && !pv()) { $("#fProd").focus(); return; }', 'if (!pv()) { $("#fPrice").focus(); return; }')
h = rep(h, 'renderFavs(); soon(); $("#fProd").focus();', 'renderFavs(); soon(); $("#fQty").focus(); $("#fQty").select();')
h = rep(h, '      ["a1 + Enter", "상품 칸에 코드만 쓰면 「a1 …」 상품으로 바뀌고 단가도 들어가요"], ["Esc", "입력칸 비우고 상품칸으로 (고정한 상품·가격은 남아요)"]', '      ["Esc", "입력칸 비우고 수량칸으로 (고정한 가격은 남아요)"]')
h = rep(h, '<p class="muted" style="font-size:12px;margin:8px 0 0">폰·태블릿: 입력칸 아래 「사이즈」 버튼을 누르면 글자를 안 써도 돼요.</p>', "")
# 검색(상품 기준)은 뺌
h = rep(h, '<div style="position:relative;flex:1;min-width:160px">\n      <input class="inp" id="search"', '<div class="zx-cut">\n      <input class="inp" id="search" tabindex="-1"')
# 목록: 상품이 없으니 주문 시간으로 구분
h = rep(h, "function renderProducts(D) {", 'const zTime = (o) => { const x = new Date(o.createdAt || 0); return o.createdAt ? `${String(x.getHours()).padStart(2, "0")}:${String(x.getMinutes()).padStart(2, "0")}` : ""; };   // ZERO: 주문 시간\nfunction renderProducts(D) {')
h = rep(h, "<th>날짜</th><th>상품/품목</th><th>사이즈</th>", "<th>날짜</th>")
h = rep(h, '<td colspan="10" class="empty">', '<td colspan="8" class="empty">')
h = rep(h, '${f("date", "text", "width:84px")}${f("productNumber")}${f("size", "text", "width:70px")}', '${f("date", "text", "width:84px")}')
h = rep(h, '<td>${esc(o.date)}</td><td style="font-weight:600">${esc(o.productNumber || "상품 없음")}</td><td>${esc(o.size)}</td>', '<td>${esc(o.date)} <span class="muted">${zTime(o)}</span></td>')
h = rep(h, 'tw.querySelector("[data-edit=productNumber]"); f && f.focus();', 'tw.querySelector("[data-edit=quantity]"); f && (f.focus(), f.select());')
h = rep(h, '${esc(o.productNumber || "상품 없음")}</span></div>\n', '${esc(o.quantity)}개</span></div>\n')
h = rep(h, '<div class="what">${o.size ? `${esc(o.size)} · ` : ""}<span class="muted">${esc(o.date)}</span></div>', '<div class="what"><span class="muted">${esc(o.date)} ${zTime(o)}</span></div>')
h = rep(h, """    <div class="row" style="gap:10px;margin-top:8px">${f("productNumber", "상품/품목", o.productNumber)}${f("size", "사이즈", o.size || "")}</div>\n""", "")
h = rep(h, 'productNumber: $("#e_productNumber").value.trim(), size: $("#e_size").value.trim(), ', "")   # 예전 상품·사이즈는 건드리지 않아요
h = rep(h, 'message: `${o.productNumber || "상품 없음"} ${won(amt(o))}', 'message: `${o.date} ${zTime(o)} · ${o.quantity}개 ${won(amt(o))}')
h = rep(h, '<b>${esc(t.productNumber || "상품 없음")}</b> <span class="muted" style="font-size:12px">${esc(t.date)}</span></div><div class="muted" style="font-size:12px">${t.size ? esc(t.size) + " " : ""}×${esc(t.quantity)} = ', '<b>${esc(t.quantity)}개</b> <span class="muted" style="font-size:12px">${esc(t.date)} ${zTime(t)}</span></div><div class="muted" style="font-size:12px">')
h = rep(h, 'toast(`${t.productNumber || "상품 없는"} 주문을 되돌렸어요 ✅`)', 'toast("주문을 되돌렸어요 ✅")')
# 엑셀: 예전 상품·사이즈가 있는 주문이 섞였을 때만 그 칸을 넣어요
h = rep(h, '  const nm = list.some((o) => o.customerName', '  const px = list.some((o) => o.productNumber || o.size);\n  const nm = list.some((o) => o.customerName')
h = rep(h, '"상품/품목": o.productNumber, 사이즈: o.size || "", 수량: o.quantity, 단가: o.unitPrice, 합계: amt(o), ...(fx', '...(px ? { "상품/품목": o.productNumber, 사이즈: o.size || "" } : {}), 수량: o.quantity, 단가: o.unitPrice, 합계: amt(o), ...(fx')
h = rep(h, '[{ 날짜: "", "상품/품목": "", 사이즈: "", 수량', '[{ 날짜: "", 수량')
h = rep(h, "...(nm ? [{ wch: 12 }] : []), { wch: 18 }, { wch: 8 }, ", "...(nm ? [{ wch: 12 }] : []), ...(px ? [{ wch: 18 }, { wch: 8 }] : []), ")
# 현황판·현황창·마감·설정
h = rep(h, '"상품 수량", nQ', '"판매 수량", nQ')
h = rep(h, '<span>${esc(o.productNumber || "상품")}${o.size ? " " + esc(o.size) : ""}</span>', "<span>${won(amt(o))}</span>")
h = rep(h, 'prod: [...prod.entries()].sort((a, b) => b[1][0] - a[1][0] || b[1][1] - a[1][1])', "prod: []")
h = rep(h, "<div><small>상품 종류</small><b>${st.prod.length}가지</b></div>", "")
h = rep(h, '    ${sec("주문 입력 사이즈 버튼")}/*qe-sz*/', '    <div hidden>${sec("주문 입력 사이즈 버튼")}')
h = rep(h, '예: 230, 235, 240, 245, 250 / 블랙, 아이보리</div>\n', '예: 230, 235, 240, 245, 250 / 블랙, 아이보리</div></div>\n')

# ── 남으면 안 되는 것 ──
for bad in ('data-act="cust" data-name="${esc(o.customerName)}"', '"오더 SIMPLE ${', "고객명만 쓰고", "상품·가격 고정", '<th>상품', '"상품 없음"', '$("#fName").focus()); return'):
    if bad in h: sys.exit(f"[실패] ZERO 틀에 {bad!r} 가 남았어요")
for k in ("__SHOP_NAME__", "__SUPABASE_REF__", "__SUPABASE_KEY__", "__AUTH_KEY__"):
    if k not in h: sys.exit(f"[실패] 자리표시 {k} 가 없어요")
if not re.search(r"</html>\s*$", h): sys.exit("[실패] 파일 끝")
os.makedirs(dst, exist_ok=True)
open(os.path.join(dst, "index.html"), "w", encoding="utf-8").write(h)
open(os.path.join(dst, "privacy.html"), "w", encoding="utf-8").write(open(os.path.join(src, "privacy.html"), encoding="utf-8").read())
print(f"완료: {dst}/index.html, privacy.html (오더 ZERO 판매용 틀)")
