#!/usr/bin/env python3
"""현황판 더하기 (혜 요청 2026-12-15)

1) ↩ 반품·교환·불량 판 — 모든 판(PRO·basics·SIMPLE·혜마켓 오더)의 📊 현황판 화면에
   · 「+ 등록」으로 고객·상품·종류(반품/교환/불량/취소)·메모를 적으면 접수 → 회수 중 → 완료 순서로 관리
   · 저장은 업체 설정(shop_config.data.rx) — 표를 새로 만들지 않아요
   · 혜마켓 오더처럼 고객 「↩ 반품 횟수」가 있는 판은 반품 등록 때 횟수도 +1 (고를 수 있음)
2) 주문 현황 「오늘 | 최근 30일」 — 혜마켓 오더에 있던 것을 업체 PRO 틀에도 (PRO 틀만)

brand_ohye.py 가 clean_look 다음에 자동으로 불러요. 혜마켓 오더(order/index.html)는 직접:
    python3 scripts/board_more.py ../order/index.html
"""
import re, sys

MARK = "/* ↩ 반품·교환 판 (scripts/board_more.py) */"

RX_JS = r"""/* ↩ 반품·교환 판 (scripts/board_more.py) */
const RX_T = ["반품", "교환", "불량", "취소"], RX_S = ["접수", "회수 중", "완료"], RX_RET = __RET__;
function rxList() { return Array.isArray(S.config.rx) ? S.config.rx : []; }
function rxSave(list, extra) { const p = { rx: list, ...(extra || {}) }; return (typeof patchConfig === "function" ? patchConfig : saveConfig)(p); }
function rxBoard() {
  const el = $("#ckRx"); if (!el) return;
  const L = rxList(), ym = toShort(new Date()).slice(0, 5), all = el.dataset.all === "1";
  const mon = L.filter((r) => String(r.d || "").slice(0, 5) === ym), nS = (s) => L.filter((r) => (r.st || 0) === s).length;
  const tc = RX_T.map((t, i) => `<span class="rx-tc t${i}">${t} <b>${mon.filter((r) => r.t === t).length}</b></span>`).join("");
  const bad = new Map(); L.forEach((r) => { if (r.t === "불량" && r.p) bad.set(r.p, (bad.get(r.p) || 0) + 1); });
  const badTop = [...bad].sort((a, b) => b[1] - a[1]).slice(0, 6);
  const rows = L.filter((r) => (el.dataset.bp ? r.p === el.dataset.bp : all || (r.st || 0) < 2)).sort((a, b) => String(b.d).localeCompare(String(a.d)) || (b.at || 0) - (a.at || 0)).slice(0, all ? 80 : 30);
  const row = (r) => `<div class="rx-row${(r.st || 0) === 2 ? " done" : ""}"${r.m ? ` title="${esc(r.m)}"` : ""}><span class="rx-d">${esc(String(r.d || "").slice(3))}</span><span class="rx-t t${Math.max(0, RX_T.indexOf(r.t))}">${esc(r.t)}</span><b class="rx-n">${esc(r.n)}</b><span class="rx-p">${esc(r.p || "")}${r.m ? ` <small>· ${esc(r.m)}</small>` : ""}</span>`
    + `<button type="button" class="rx-st s${r.st || 0}" data-rx="next" data-id="${esc(r.id)}" title="누르면 다음 단계 (접수 → 회수 중 → 완료)">${RX_S[r.st || 0]} ›</button><button type="button" class="rx-x" data-rx="del" data-id="${esc(r.id)}" aria-label="지우기" title="지우기">✕</button></div>`;
  setHTML(el, `<div class="card rx-card"><div class="ck-h"><span class="ck-t">↩ 반품·교환·불량</span><small>${ym.replace("-", "년 ")}월 ${tc}</small><button type="button" class="btn sm primary rx-add" data-rx="add">+ 등록</button></div>`
    + `<div class="rx-sum"><div class="rx-k${nS(0) ? " hot" : ""}"><span>접수</span><b>${nS(0)}</b></div><div class="rx-k"><span>회수 중</span><b>${nS(1)}</b></div><div class="rx-k"><span>이번 달 완료</span><b>${mon.filter((r) => r.st === 2).length}</b></div></div>`
    + (badTop.length ? `<div class="rx-bad"><span>🔧 불량 많은 상품</span>${badTop.map(([k, n]) => `<button type="button" class="rx-bp" data-rx="bp" data-p="${esc(k)}" title="누르면 이 상품 기록만 보기">${esc(k)} <b>${n}</b></button>`).join("")}${el.dataset.bp ? `<button type="button" class="linkbtn" data-rx="bp" data-p="">전체 보기</button>` : ""}</div>` : "")
    + (rows.length ? `<div class="rx-list">${rows.map(row).join("")}</div>` : `<div class="muted rx-empty">${all ? "기록이 없어요" : "처리할 반품·교환이 없어요"} · 「+ 등록」으로 적어 두면 접수 → 회수 중 → 완료로 챙겨 줘요</div>`)
    + `<div class="rx-foot">${L.length ? `<button type="button" class="linkbtn" data-rx="xlsx" title="반품·교환·불량 기록 전체를 엑셀 파일로">📥 엑셀로 받기</button> · ` : ""}<button type="button" class="linkbtn" data-rx="all">${all ? "처리할 것만 보기" : "완료까지 모두 보기"}</button></div></div>`);
  if (!el.__rx) { el.__rx = 1; el.addEventListener("click", rxClick); }
}
async function rxClick(e) {
  const b = e.target.closest("[data-rx]"); if (!b) return;
  const el = $("#ckRx"), k = b.dataset.rx, L = rxList();
  if (k === "all") { el.dataset.all = el.dataset.all === "1" ? "" : "1"; rxBoard(); return; }
  if (k === "add") { rxAdd(); return; }
  if (k === "bp") { el.dataset.bp = el.dataset.bp === b.dataset.p ? "" : b.dataset.p; rxBoard(); return; }
  if (k === "xlsx") { rxXlsx(); return; }
  const i = L.findIndex((r) => r.id === b.dataset.id); if (i < 0) return;
  if (k === "next") { const n = L.slice(); n[i] = { ...n[i], st: ((n[i].st || 0) + 1) % 3 }; await rxSave(n); return; }
  if (k === "del") { const r = L[i]; if (!(await modal({ title: "이 기록을 지울까요?", message: `${r.d} · ${r.n} · ${r.t}${r.p ? " · " + r.p : ""}`, okText: "지우기", danger: true }))) return; await rxSave(L.filter((x) => x.id !== r.id)); }
}
async function rxXlsx() {
  if (!window.XLSX && window.ohXLSX) { window.ohXLSX(); for (let i = 0; i < 30 && !window.XLSX; i++) await new Promise((r) => setTimeout(r, 200)); }
  if (!window.XLSX) { toast("엑셀 기능을 불러오는 중이에요. 잠시 뒤 다시 눌러 주세요", "err"); return; }
  const L = rxList().slice().sort((a, b) => String(b.d).localeCompare(String(a.d)));
  const ws = XLSX.utils.json_to_sheet(L.map((r) => ({ 날짜: r.d, 종류: r.t, 고객: r.n, 상품: r.p || "", 메모: r.m || "", 단계: RX_S[r.st || 0] })));
  ws["!cols"] = [{ wch: 10 }, { wch: 6 }, { wch: 14 }, { wch: 24 }, { wch: 30 }, { wch: 8 }];
  const wb = XLSX.utils.book_new(); XLSX.utils.book_append_sheet(wb, ws, "반품교환불량");
  const name = `${typeof fileTag === "function" ? fileTag() : "오더혜"}_반품교환불량_${toShort(new Date())}.xlsx`;
  if (typeof saveWorkbook === "function") saveWorkbook(wb, name); else XLSX.writeFile(wb, name);
}
// 10: 주문 리스트 줄의 ↩ 버튼 → 그 고객·상품이 채워진 등록 창
document.addEventListener("click", (e) => { const b = e.target.closest("[data-rxo]"); if (!b) return; e.preventDefault(); e.stopPropagation();
  const o = S.orders.find((x) => String(x.id) === b.dataset.rxo); if (!o) return;
  rxAdd({ n: o.customerName, p: [o.productNumber, o.size && o.size !== "FREE" ? o.size : ""].filter(Boolean).join(" ") }); }, true);
async function rxAdd(pre) {
  pre = pre || {};
  const sel = (id, arr) => `<select class="inp" id="${id}">${arr.map((t) => `<option>${t}</option>`).join("")}</select>`;
  const v = await modal({ title: "↩ 반품·교환·불량 등록", okText: "등록",
    bodyHTML: `<div class="rx-form"><label>종류${sel("rxT", RX_T)}</label><label>날짜<input class="inp" id="rxD" value="${toShort(new Date())}" maxlength="8" placeholder="26-12-15"></label>`
      + `<label class="w">고객 이름<input class="inp" id="rxN" maxlength="30" autocomplete="off" placeholder="이름" value="${esc(pre.n || "")}"></label><label class="w">상품<input class="inp" id="rxP" maxlength="40" autocomplete="off" placeholder="상품명·번호 (선택)" value="${esc(pre.p || "")}"></label>`
      + `<label class="w">메모<input class="inp" id="rxM" maxlength="60" autocomplete="off" placeholder="예: 사이즈 교환 M→L, 박음질 불량 (선택)"></label>`
      + (RX_RET ? `<label class="w ck"><input type="checkbox" id="rxR" checked> 반품이면 고객 「↩ 반품 횟수」도 +1</label>` : "") + `</div>`,
    onMount: () => setTimeout(() => { const f = pre.n ? $("#rxM") : $("#rxN"); if (f) f.focus(); }, 40),
    validate: () => { const n = $("#rxN").value.trim(), d = $("#rxD").value.trim(); if (!n) { $("#rxN").focus(); return false; } if (!/^\d\d-\d\d-\d\d$/.test(d)) { $("#rxD").focus(); return false; }
      return { id: Date.now().toString(36) + Math.random().toString(36).slice(2, 6), d, n, p: $("#rxP").value.trim(), t: $("#rxT").value, m: $("#rxM").value.trim(), st: 0, at: Date.now(), r: !!($("#rxR") && $("#rxR").checked) }; } });
  if (!v) return;
  const r = v.r; delete v.r; let extra = null;
  if (RX_RET && r && v.t === "반품") { const m = { ...(S.config.returns || {}) }; m[v.n] = (Number(m[v.n]) || 0) + 1; extra = { returns: m }; }
  await rxSave([v, ...rxList()].slice(0, 500), extra); toast(`${v.n}님 ${v.t} 등록`);
}
"""

RX_CSS = """<style data-rx>
.rx-card{padding:16px 18px;margin-top:12px}
.rx-card .ck-h{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.rx-card .ck-h small{display:inline-flex;gap:8px;flex-wrap:wrap;align-items:center}
.rx-add{margin-left:auto}
.rx-tc{font-size:12px;color:var(--muted)}.rx-tc b{color:var(--text);font-variant-numeric:tabular-nums}
.rx-sum{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin-top:10px}
.rx-k{display:flex;flex-direction:column;align-items:center;gap:4px;border:1px solid var(--border);border-radius:12px;padding:10px 6px;background:var(--card)}
.rx-k span{font-size:12px;color:var(--muted)}.rx-k b{font-size:22px;font-weight:800;font-variant-numeric:tabular-nums;line-height:1}
.rx-k.hot b{color:var(--danger)}
.rx-list{display:flex;flex-direction:column;margin-top:10px;border-top:1px solid var(--border)}
.rx-row{display:flex;align-items:center;gap:8px;padding:8px 2px;border-bottom:1px solid var(--border);font-size:13px;min-width:0}
.rx-row.done{opacity:.55}
.rx-d{color:var(--muted);font-variant-numeric:tabular-nums;flex:none;font-size:12px}
.rx-n{flex:none;max-width:9em;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.rx-p{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;color:var(--muted)}
.rx-t{flex:none;font-size:11px;font-weight:700;padding:2px 7px;border-radius:999px;background:var(--card2)}
.rx-t.t0,.rx-tc.t0 b{color:#d9480f}.rx-t.t0{background:#fff4e6}
.rx-t.t1,.rx-tc.t1 b{color:#1c7ed6}.rx-t.t1{background:#e7f5ff}
.rx-t.t2,.rx-tc.t2 b{color:#c2255c}.rx-t.t2{background:#fff0f6}
.rx-t.t3,.rx-tc.t3 b{color:#495057}.rx-t.t3{background:#f1f3f5}
.rx-st{flex:none;font:inherit;font-size:12px;font-weight:700;border:1px solid var(--border);border-radius:9px;padding:5px 9px;background:var(--card);color:var(--text);cursor:pointer}
.rx-st.s0{border-color:var(--danger);color:var(--danger)}.rx-st.s1{border-color:var(--ck-acc,var(--primary));color:var(--ck-acc,var(--primary))}.rx-st.s2{color:var(--muted)}
.rx-x{flex:none;font:inherit;border:0;background:transparent;color:var(--muted);cursor:pointer;padding:4px 6px;border-radius:7px}.rx-x:hover{background:var(--card2)}
.rx-bad{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin-top:10px;font-size:12px}.rx-bad>span{color:var(--muted);font-weight:700}
.rx-bp{font:inherit;font-size:12px;border:1px solid #fcc2d7;background:#fff0f6;color:#c2255c;border-radius:999px;padding:3px 9px;cursor:pointer}.rx-bp b{font-variant-numeric:tabular-nums}
.rxb{font-weight:800;color:#d9480f!important}.xrow .rxb{display:none}
.rx-empty{font-size:12px;margin-top:10px}
.rx-foot{margin-top:8px;text-align:right;font-size:12px}
.rx-form{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:6px 0 4px}.rx-form label{display:flex;flex-direction:column;gap:4px;font-size:12px;color:var(--muted)}
.rx-form label.w{grid-column:1/-1}.rx-form label.ck{flex-direction:row;align-items:center;gap:6px;color:var(--text)}.rx-form .inp{width:100%}
@media(max-width:520px){.rx-row{flex-wrap:wrap}.rx-p{flex-basis:100%;order:9;padding-left:2px}.rx-n{max-width:none}.rx-st{margin-left:auto}}
</style>"""

# ── 2) PRO 틀: 주문 현황 「오늘 | 최근 30일」 (혜마켓 오더와 같은 칸) ──
B30_JS = r"""// 📋 주문 현황(최근 1개월) — 고객·날짜 묶음(주문서) 단위로 단계별 건수 (scripts/board_more.py, 혜마켓 오더와 같은 칸)
const BOARD_DAYS = 30, LATE_DAYS = 3;
function boardGroups() {
  const pr = !!(PCL.ready && PCL.ready()), sa = typeof PCL.shippedAfter === "function";
  const td = toShort(new Date()), from = (() => { const d = new Date(); d.setDate(d.getDate() - BOARD_DAYS + 1); return toShort(d); })(), lateD = (() => { const d = new Date(); d.setDate(d.getDate() - LATE_DAYS); return toShort(d); })();
  const key = S.orders.length + "|" + td + "|" + (pr ? 1 : 0) + "|" + S.orders.reduce((a, o) => a + (o.isPaid ? 1 : 0) + (o.isCard ? 2 : 0), 0);
  if (boardGroups.k === key && boardGroups.v) return boardGroups.v;
  const G = new Map();
  for (const o of S.orders) {
    if (!o.date || o.date < from || !o.customerName) continue;
    const k = o.date + "|" + o.customerName; let g = G.get(k);
    if (!g) { g = { d: o.date, n: o.customerName, unpaid: false, items: 0, sm: [0, 0, 0, 0], today: o.date === td, fresh: 0 }; G.set(k, g); }
    if (!o.isPaid && !o.isCard && amt(o) > 0) g.unpaid = true;
    if (!isExtra(o)) { g.items++; g.sm[shipOf(o)]++; if (o.date === td) g.fresh++; }
  }
  G.forEach((g) => {
    g.parcel = g.sm[0] > 0; g.paid = !g.unpaid && g.items > 0;
    g.shipped = g.parcel && (sa ? pr && PCL.shippedAfter(g.n, g.d) : g.today && PCL.shipped(g.n));
    g.pwait = g.paid && g.parcel && !g.shipped; g.pdone = g.parcel && g.shipped;
    g.late = sa && pr && g.pwait && g.d <= lateD;
    g.recheck = isCaution(g.n) || isAvoid(g.n);
    g.keep = isKeep(g.n);
  });
  boardGroups.k = key; boardGroups.v = G; return G;
}
const BOARD_TEST = { b_unpaid: (g) => g.unpaid, b_paid: (g) => g.paid, b_pwait: (g) => g.pwait, b_pdone: (g) => g.pdone, b_consign: (g) => g.sm[1] > 0, b_direct: (g) => g.sm[2] > 0, b_hold: (g) => g.sm[3] > 0, b_late: (g) => g.late, b_recheck: (g) => g.recheck, b_keep: (g) => g.keep, b_today: (g) => g.today };
function boardHTML() {
  const G = [...boardGroups().values()], c = (k) => G.filter(BOARD_TEST[k]).length, pv = S.payFilter;
  const it = (k, ic, lab, cls = "", tip = "") => { const n = c(k); return `<button type="button" class="pb-it${pv === k ? " on" : ""}${n ? "" : " zero"}" data-act="shipfilter" data-v="${k}" title="${esc(tip || lab)} — 누르면 최근 ${BOARD_DAYS}일 주문 리스트에서 그 주문만 (한 번 더 누르면 전체)"><i class="ic ${ic}"></i><span>${lab}</span><b class="${cls}">${n}<small>건</small></b></button>`; };
  return `<div class="pb-grid">${it("b_today", "ic-receipt", "오늘 들어온 주문")}${it("b_unpaid", "ic-receipt", "미입금", c("b_unpaid") ? "c-danger" : "")}${it("b_paid", "ic-check", "입금 완료")}${it("b_pwait", "ic-truck", "택배 출고대기", "", "입금 완료 · 택배 · 아직 송장 없음")}${it("b_pdone", "ic-checksq", "송장 입력", "", "택배센터에서 송장이 들어간 주문")}${it("b_consign", "ic-consign", "위탁")}${it("b_direct", "ic-direct", "바로출고")}${it("b_hold", "ic-box", "보관")}${it("b_keep", "ic-keep", "킵 고객")}${typeof PCL.shippedAfter === "function" ? it("b_late", "ic-warn", "출고 지연", c("b_late") ? "c-danger" : "") : ""}${it("b_recheck", "ic-warn", "주문 재확인", c("b_recheck") ? "c-warn" : "", "주의·거파 고객 주문")}</div>`;
}
"""
B30_FILTER = '  if (S.payFilter && BOARD_TEST[S.payFilter]) { const G = boardGroups(), t = BOARD_TEST[S.payFilter]; let base = o; if (S.search) { const q2 = S.search.toLowerCase(); base = base.filter((x) => String(x.customerName).toLowerCase().includes(q2) || String(x.productNumber || "").toLowerCase().includes(q2)); } if (S.chFilter) base = base.filter((x) => chOf(x) === S.chFilter); filtered = base.filter((x) => { const g = G.get(x.date + "|" + x.customerName); return g && t(g); }); } // 📋 주문 현황(최근 30일) 칸: 날짜 상관없이\n'
B30_CSS = """<style data-b30>
.pb-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:4px 14px;margin-top:8px}@media(min-width:900px){.pb-grid{grid-template-columns:repeat(4,minmax(0,1fr))}}
.pb-it{display:flex;align-items:center;gap:9px;font:inherit;font-size:13px;color:var(--text);border:1px solid var(--border);border-radius:10px;background:var(--card);padding:9px 10px;cursor:pointer;text-align:left}
.pb-it:hover{background:var(--card2)}.pb-it .ic{color:var(--muted);flex:none}.pb-it span{flex:1;min-width:0}
.pb-it b{font-variant-numeric:tabular-nums;color:var(--primary);font-size:15px}.pb-it b small{font-size:11px;font-weight:600;margin-left:1px;color:var(--muted)}
.pb-it.zero b{color:var(--muted);opacity:.6}.pb-it.on{border-color:var(--primary);background:color-mix(in srgb,var(--primary) 9%,var(--card))}
.ck-rng{display:inline-flex;gap:2px;padding:2px;border-radius:9px;background:var(--card2);border:1px solid var(--border)}
.ck-rng button{font:inherit;font-size:12px;font-weight:650;border:0;border-radius:7px;padding:4px 10px;background:transparent;color:var(--muted);cursor:pointer}
.ck-rng button.on{background:var(--card);color:var(--ck-acc);box-shadow:0 1px 3px rgba(0,0,0,.08)}
</style>"""


def b30(s):
    if "🧭 오더혜 현황판" not in s or "const BOARD_DAYS" in s:
        return s
    pairs = [
        ("    const chips = gChip + kChip + dChip, ym = new Date();\n",
         '    const chips = gChip + kChip + dChip, ym = new Date(), r30 = lsGet("ck-range", "today") === "30";   // 주문 현황: 오늘 ↔ 최근 30일 (혜 요청 12-15)\n'
         '    const rng = `<span class="ck-rng" role="tablist"><button type="button" data-act="ckrange" data-v="today" class="${r30 ? "" : "on"}">오늘</button><button type="button" data-act="ckrange" data-v="30" class="${r30 ? "on" : ""}">최근 ${BOARD_DAYS}일</button></span>`;\n'),
        ('<span class="ck-t">주문 현황</span><small>${esc(S.dateFilter)} · 고객 ${cs.size}명</small>${chips ? `<span class="ck-chips">${chips}</span>` : ""}</div><div class="ck-steps">`\n',
         '<span class="ck-t">주문 현황</span>${rng}<small>${r30 ? `최근 ${BOARD_DAYS}일 · 주문서 ${boardGroups().size}건` : `${esc(S.dateFilter)} · 고객 ${cs.size}명`}</small>${chips ? `<span class="ck-chips">${chips}</span>` : ""}</div>${r30 ? boardHTML() : `<div class="ck-steps">`\n'),
        ("      + `</div></div>`);\n  }\n", "      + `</div>`}</div>`);\n  }\n"),
        ("} else if (act === \"shipfilter\") {",
         "} else if (act === \"ckrange\") {   // 현황판 「주문 현황」 오늘 ↔ 최근 30일\n      lsSet(\"ck-range\", b.dataset.v); if (S.payFilter) { S.payFilter = \"\"; $(\"#payFilter\").value = \"\"; } render();\n    } else if (act === \"shipfilter\") {"),
    ]
    for a, b in pairs:
        if s.count(a) != 1:
            raise SystemExit("board_more: 최근 30일 넣을 자리를 못 찾았어요: " + a[:60])
        s = s.replace(a, b)
    m = re.search(r'  else if \(S\.payFilter === "ready"\) \{.*\n', s)
    if not m:
        raise SystemExit("board_more: 주문 리스트 필터 자리를 못 찾았어요")
    s = s[:m.end()] + B30_FILTER + s[m.end():]
    s = s.replace("function renderFormMeta() {", B30_JS + "function renderFormMeta() {", 1)
    i = s.find("</head>")
    return s[:i] + B30_CSS + "\n" + s[i:]


def rx(s):
    if 'id="ckTabs"' not in s and "ckTabs" not in s:   # 현황판 탭이 있는 판만
        return s
    ret = "true" if "retLine" in s and "returns: m" in s else "false"
    js = RX_JS.replace("__RET__", ret)
    if MARK in s:   # 다시 돌리면 새 코드로
        s = re.sub(re.escape(MARK) + r".*?\n(?=function renderMetrics\(D\) \{)", lambda m: js, s, count=1, flags=re.S)
    else:
        anchor = '<section id="ckBoard"></section>' if '<section id="ckBoard"></section>' in s else '<section id="metrics"></section>'
        if anchor not in s or "function renderMetrics(D) {" not in s or "renderMetrics(D);" not in s:
            raise SystemExit("board_more: 반품·교환 판 넣을 자리를 못 찾았어요")
        s = s.replace(anchor, anchor + '\n  <section id="ckRx"></section>', 1)
        s = s.replace("renderMetrics(D);", "renderMetrics(D); rxBoard();", 1)
        s = s.replace("function renderMetrics(D) {", js + "function renderMetrics(D) {", 1)
    s = re.sub(r'<style data-rx>.*?</style>\n?', '', s, flags=re.S)
    i = s.find("</head>")
    return s[:i] + RX_CSS + "\n" + s[i:]


RXB = '<button type="button" class="ib w rxb" data-rxo="${id}" title="↩ 반품·교환·불량 등록 (이 고객·상품이 채워져요)" aria-label="반품·교환·불량 등록">↩</button>'
MEDIT = 'data-act="medit" data-id="${id}" title="수정" style="margin-left:auto"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 20h4L19 9l-4-4L4 16z"/></svg></button>'
EDIT = '<button class="ib w" data-act="edit" data-id="${id}"'


def rxrow(s):
    if MARK not in s or 'data-rxo="${id}"' in s:
        return s
    if s.count(MEDIT) != 1 or s.count(EDIT) != 1:
        raise SystemExit("board_more: 주문 줄 버튼 자리를 못 찾았어요")
    return s.replace(MEDIT, MEDIT + RXB, 1).replace(EDIT, RXB + EDIT, 1)


def more(s):
    return rxrow(rx(b30(s)))


if __name__ == "__main__":
    for f in sys.argv[1:]:
        t = open(f, encoding="utf-8").read()
        n = more(t)
        if n != t:
            open(f, "w", encoding="utf-8").write(n)
            print("현황판 더하기 적용:", f)
