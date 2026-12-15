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
const RX_T = ["반품", "교환", "불량", "취소"], RX_S = ["접수", "회수 중", "완료"], RX_RET = __RET__, RX_PLUS = __PLUS__;   // RX_PLUS: 환불 금액·안내 문구·고객 창 기록 (혜마켓 오더만, 혜 요청 12-15)
const rxLateN = () => Math.max(1, Number(S.config.rxLate) || 3);   // 「회수 중」 이 날 수를 넘으면 ⏰ (판 아래에서 바꿈)
function rxLateDays(r) { if (!RX_PLUS || (r.st || 0) !== 1) return 0; const d = Math.floor((Date.now() - (r.s1 || r.at || Date.now())) / 864e5); return d > rxLateN() ? d : 0; }
function rxRefund() { if (!RX_PLUS) return 0; const ym = toShort(new Date()).slice(0, 5); return rxList().reduce((a, r) => a + (String(r.d || "").slice(0, 5) === ym ? Number(r.amt) || 0 : 0), 0); }
function rxList() { return Array.isArray(S.config.rx) ? S.config.rx : []; }
function rxSave(list, extra) { const p = { rx: list, ...(extra || {}) }; return (typeof patchConfig === "function" ? patchConfig : saveConfig)(p); }
function rxBoard() {
  const el = $("#ckRx"); if (!el) return;
  const L = rxList(), ym = toShort(new Date()).slice(0, 5), all = el.dataset.all === "1";
  const mon = L.filter((r) => String(r.d || "").slice(0, 5) === ym), nS = (s) => L.filter((r) => (r.st || 0) === s).length;
  const tc = RX_T.map((t, i) => `<span class="rx-tc t${i}">${t} <b>${mon.filter((r) => r.t === t).length}</b></span>`).join("");
  const nLate = L.filter((r) => rxLateDays(r)).length;
  const bad = new Map(); L.forEach((r) => { if (r.t === "불량" && r.p) bad.set(r.p, (bad.get(r.p) || 0) + 1); });
  const badTop = [...bad].sort((a, b) => b[1] - a[1]).slice(0, 6);
  const rows = L.filter((r) => (el.dataset.bp ? r.p === el.dataset.bp : all || (r.st || 0) < 2)).sort((a, b) => String(b.d).localeCompare(String(a.d)) || (b.at || 0) - (a.at || 0)).slice(0, all ? 80 : 30);
  const row = (r) => `<div class="rx-row${(r.st || 0) === 2 ? " done" : ""}${rxLateDays(r) ? " late" : ""}"${r.m ? ` title="${esc(r.m)}"` : ""}><span class="rx-d">${esc(String(r.d || "").slice(3))}</span><span class="rx-t t${Math.max(0, RX_T.indexOf(r.t))}">${esc(r.t)}</span><b class="rx-n">${esc(r.n)}</b><span class="rx-p">${esc(r.p || "")}${r.m ? ` <small>· ${esc(r.m)}</small>` : ""}</span>${RX_PLUS && r.amt ? `<span class="rx-amt">환불 ${won(r.amt)}</span>` : ""}${rxLateDays(r) ? `<span class="rx-late" title="회수 중으로 ${rxLateDays(r)}일째 — 고객에게 다시 확인해 보세요">⏰ ${rxLateDays(r)}일째</span>` : ""}`
    + (RX_PLUS ? `<button type="button" class="rx-x rx-cp" data-rx="msg" data-id="${esc(r.id)}" title="고객에게 보낼 안내 문구 복사 (카톡에 붙여 넣기)">📋</button>` : "")
    + `<button type="button" class="rx-st s${r.st || 0}" data-rx="next" data-id="${esc(r.id)}" title="누르면 다음 단계 (접수 → 회수 중 → 완료)">${RX_S[r.st || 0]} ›</button><button type="button" class="rx-x" data-rx="del" data-id="${esc(r.id)}" aria-label="지우기" title="지우기">✕</button></div>`;
  setHTML(el, `<div class="card rx-card"><div class="ck-h"><span class="ck-t">↩ 반품·교환·불량</span><small>${ym.replace("-", "년 ")}월 ${tc}</small><button type="button" class="btn sm primary rx-add" data-rx="add">+ 등록</button></div>`
    + `<div class="rx-sum${RX_PLUS ? " rx4" : ""}"><div class="rx-k${nS(0) ? " hot" : ""}"><span>접수</span><b>${nS(0)}</b></div><div class="rx-k${nLate ? " late" : ""}"><span>회수 중</span><b>${nS(1)}</b>${nLate ? `<small class="rx-late">⏰ ${rxLateN()}일 넘음 ${nLate}</small>` : ""}</div><div class="rx-k"><span>이번 달 완료</span><b>${mon.filter((r) => r.st === 2).length}</b></div>${RX_PLUS ? `<div class="rx-k"><span>이번 달 환불</span><b class="rx-won">${won(mon.reduce((a, r) => a + (Number(r.amt) || 0), 0))}</b></div>` : ""}</div>`
    + (badTop.length ? `<div class="rx-bad"><span>🔧 불량 많은 상품</span>${badTop.map(([k, n]) => `<button type="button" class="rx-bp" data-rx="bp" data-p="${esc(k)}" title="누르면 이 상품 기록만 보기">${esc(k)} <b>${n}</b></button>`).join("")}${el.dataset.bp ? `<button type="button" class="linkbtn" data-rx="bp" data-p="">전체 보기</button>` : ""}</div>` : "")
    + (RX_PLUS ? rxWarnHTML(L) + (el.dataset.tr ? rxTrendHTML(L) : "") : "")
    + (rows.length ? `<div class="rx-list">${rows.map(row).join("")}</div>` : `<div class="muted rx-empty">${all ? "기록이 없어요" : "처리할 반품·교환이 없어요"} · 「+ 등록」으로 적어 두면 접수 → 회수 중 → 완료로 챙겨 줘요</div>`)
    + `<div class="rx-foot">${L.length ? `<button type="button" class="linkbtn" data-rx="xlsx" title="반품·교환·불량 기록 전체를 엑셀 파일로">📥 엑셀로 받기</button> · ` : ""}${RX_PLUS ? `<button type="button" class="linkbtn" data-rx="trend">${el.dataset.tr ? "📈 월별 닫기" : "📈 월별 보기"}</button> · <button type="button" class="linkbtn" data-rx="late" title="「회수 중」으로 이 날 수가 넘으면 ⏰">⏰ ${rxLateN()}일 기준</button> · <button type="button" class="linkbtn" data-rx="msgset">안내 문구 바꾸기</button> · ` : ""}<button type="button" class="linkbtn" data-rx="all">${all ? "처리할 것만 보기" : "완료까지 모두 보기"}</button></div></div>`);
  if (!el.__rx) { el.__rx = 1; el.addEventListener("click", rxClick); }
}
async function rxClick(e) {
  const b = e.target.closest("[data-rx]"); if (!b) return;
  const el = $("#ckRx"), k = b.dataset.rx, L = rxList();
  if (k === "all") { el.dataset.all = el.dataset.all === "1" ? "" : "1"; rxBoard(); return; }
  if (k === "add") { rxAdd(); return; }
  if (k === "bp") { el.dataset.bp = el.dataset.bp === b.dataset.p ? "" : b.dataset.p; rxBoard(); return; }
  if (k === "xlsx") { rxXlsx(); return; }
  if (k === "trend") { el.dataset.tr = el.dataset.tr ? "" : "1"; rxBoard(); return; }
  if (k === "late") { const v = await modal({ title: "⏰ 회수 알림 기준", okText: "저장", bodyHTML: `<label style="display:flex;flex-direction:column;gap:4px;font-size:12px;color:var(--muted)">「회수 중」으로 며칠이 넘으면 ⏰ 표시할까요?<input class="inp" id="rxLateIn" inputmode="numeric" value="${rxLateN()}"></label>`,
      onMount: () => setTimeout(() => $("#rxLateIn") && $("#rxLateIn").select(), 40), validate: () => { const n = Math.round(Number($("#rxLateIn").value)); if (!(n >= 1 && n <= 60)) { $("#rxLateIn").focus(); return false; } return { n }; } });
    if (v) await (typeof patchConfig === "function" ? patchConfig : saveConfig)({ rxLate: v.n }); return; }
  if (k === "warnadd") { await setNameFlag("cautionNames", b.dataset.n, true); toast(`${b.dataset.n}님을 주의 고객에 넣었어요`); return; }
  if (k === "warnno") { const x = new Set(S.config.rxNoWarn || []); x.add(b.dataset.n); await (typeof patchConfig === "function" ? patchConfig : saveConfig)({ rxNoWarn: [...x] }); return; }
  if (k === "msgset") { const v = await modal({ title: "📋 안내 문구 바꾸기", okText: "저장", bodyHTML: `<div class="muted" style="font-size:12px;margin-bottom:6px">{이름} {상품} {종류} {가게} 자리에 그 기록의 내용이 들어가요.</div><textarea class="inp" id="rxMsgT" rows="6" style="width:100%">${esc(S.config.rxMsg || RX_MSG)}</textarea><button type="button" class="linkbtn" id="rxMsgR" style="margin-top:6px;font-size:12px">처음 문구로</button>`,
      onMount: (r) => { r.querySelector("#rxMsgR").addEventListener("click", () => { r.querySelector("#rxMsgT").value = RX_MSG; }); }, validate: () => ({ t: $("#rxMsgT").value.trim() }) });
    if (v) await (typeof patchConfig === "function" ? patchConfig : saveConfig)({ rxMsg: v.t && v.t !== RX_MSG ? v.t : "" }); return; }
  const i = L.findIndex((r) => r.id === b.dataset.id); if (i < 0) return;
  if (k === "msg") { rxCopy(rxMsgOf(L[i])); return; }
  if (k === "next") { const n = L.slice(), r0 = n[i], st = ((r0.st || 0) + 1) % 3; let amt = r0.amt;
    if (RX_PLUS && st === 2 && r0.t !== "교환" && !amt) { const v = await modal({ title: `${r0.n}님 ${r0.t} 완료`, okText: "완료", bodyHTML: `<label style="display:flex;flex-direction:column;gap:4px;font-size:12px;color:var(--muted)">환불 금액 (없으면 비워 두세요)<input class="inp" id="rxAmt" inputmode="numeric" autocomplete="off" placeholder="예: 15000"></label>`,
      onMount: () => setTimeout(() => $("#rxAmt") && $("#rxAmt").focus(), 40), validate: () => ({ a: Number(String($("#rxAmt").value).replace(/[^0-9]/g, "")) || 0 }) });
      if (!v) return; amt = v.a || undefined; }
    n[i] = { ...r0, st, ...(amt ? { amt } : {}), ...(st === 1 ? { s1: Date.now() } : {}) }; await rxSave(n); return; }
  if (k === "del") { const r = L[i]; if (!(await modal({ title: "이 기록을 지울까요?", message: `${r.d} · ${r.n} · ${r.t}${r.p ? " · " + r.p : ""}`, okText: "지우기", danger: true }))) return; await rxSave(L.filter((x) => x.id !== r.id)); }
}
const RX_MSG = "{이름}님, 안녕하세요 {가게}입니다.\n{상품} {종류} 접수되었어요.\n상품을 보내 주시면 확인 후 바로 처리해 드릴게요. 감사합니다 🙏";
function rxMsgOf(r) { return String(S.config.rxMsg || RX_MSG).replace(/\{이름\}/g, r.n || "").replace(/\{상품\}/g, r.p || "상품").replace(/\{종류\}/g, r.t || "").replace(/\{가게\}/g, S.config.storeName || "").replace(/ +\n/g, "\n"); }
function rxCopy(t) { const ok = () => toast("안내 문구를 복사했어요 · 카톡에 붙여 넣으세요");
  const old = () => { const a = document.createElement("textarea"); a.value = t; a.style.position = "fixed"; a.style.opacity = "0"; document.body.appendChild(a); a.select(); try { document.execCommand("copy"); ok(); } catch (e) { toast("복사하지 못했어요", "err"); } a.remove(); };
  if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(t).then(ok, old); else old(); }
function rxWarnHTML(L) {   // ⚠ 최근 90일 반품·불량 2번 이상 → 주의 고객 추천 (혜마켓 오더)
  const from = (() => { const d = new Date(); d.setDate(d.getDate() - 90); return toShort(d); })(), no = new Set(S.config.rxNoWarn || []), m = new Map();
  L.forEach((r) => { if ((r.t === "반품" || r.t === "불량") && String(r.d) >= from && r.n && !no.has(r.n) && !isCaution(r.n)) m.set(r.n, (m.get(r.n) || 0) + 1); });
  const W = [...m].filter((x) => x[1] >= 2).sort((a, b) => b[1] - a[1]).slice(0, 5); if (!W.length) return "";
  return `<div class="rx-warn"><span>⚠ 주의 고객 추천 <small>(최근 90일 반품·불량 2번 이상)</small></span>${W.map(([n, c]) => `<span class="rx-wn"><b>${esc(n)}</b> ${c}번 <button type="button" class="btn sm" data-rx="warnadd" data-n="${esc(n)}">주의에 넣기</button><button type="button" class="rx-x" data-rx="warnno" data-n="${esc(n)}" title="이 고객은 추천하지 않기" aria-label="추천 안 하기">✕</button></span>`).join("")}</div>`;
}
function rxTrendHTML(L) {   // 📈 최근 6개월 종류별 건수 (혜마켓 오더)
  const now = new Date(), M = []; for (let i = 5; i >= 0; i--) { const d = new Date(now.getFullYear(), now.getMonth() - i, 1); M.push(toShort(d).slice(0, 5)); }
  const C = ["#e8590c", "#1c7ed6", "#c2255c", "#868e96"], cnt = M.map((ym) => RX_T.map((t) => L.filter((r) => r.t === t && String(r.d).slice(0, 5) === ym).length));
  const amt = M.map((ym) => L.reduce((a, r) => a + (String(r.d).slice(0, 5) === ym ? Number(r.amt) || 0 : 0), 0));
  const mx = Math.max(1, ...cnt.map((c) => c.reduce((a, b) => a + b, 0))), W = 56, H = 110;
  const bars = cnt.map((c, i) => { let y = H; return c.map((n, j) => { if (!n) return ""; const h = (n / mx) * (H - 18); y -= h; return `<rect x="${i * W + 14}" y="${y.toFixed(1)}" width="${W - 28}" height="${h.toFixed(1)}" rx="3" fill="${C[j]}"><title>${M[i]} ${RX_T[j]} ${n}건</title></rect>`; }).join("")
    + `<text x="${i * W + W / 2}" y="${H + 14}" text-anchor="middle" font-size="11" fill="currentColor" opacity=".6">${Number(M[i].slice(3))}월</text>`
    + `<text x="${i * W + W / 2}" y="${(H - (c.reduce((a, b) => a + b, 0) / mx) * (H - 18) - 4).toFixed(1)}" text-anchor="middle" font-size="11" font-weight="700" fill="currentColor">${c.reduce((a, b) => a + b, 0) || ""}</text>`; }).join("");
  return `<div class="rx-trend"><svg viewBox="0 0 ${W * 6} ${H + 20}" role="img" aria-label="최근 6개월 반품·교환·불량 건수">${bars}</svg><div class="rx-leg">${RX_T.map((t, j) => `<span><i style="background:${C[j]}"></i>${t}</span>`).join("")}<span class="muted">환불 ${M.map((ym, i) => `${Number(ym.slice(3))}월 ${amt[i] ? won(amt[i]) : "0"}`).join(" · ")}</span></div></div>`;
}
function rxCustHTML(name) {   // 👤 고객 창: 그 고객의 반품·교환·불량 기록
  if (!RX_PLUS) return ""; const L = rxList().filter((r) => r.n === name).sort((a, b) => String(b.d).localeCompare(String(a.d))); if (!L.length) return "";
  const sum = L.reduce((a, r) => a + (Number(r.amt) || 0), 0), cnt = RX_T.map((t) => [t, L.filter((r) => r.t === t).length]).filter((x) => x[1]).map((x) => `${x[0]} ${x[1]}`).join(" · ");
  return `<div class="rx-cu"><div class="muted" style="margin-bottom:4px">↩ 반품·교환·불량 ${L.length}건 (${cnt})${sum ? ` · 환불 ${won(sum)}` : ""}</div>${L.slice(0, 8).map((r) => `<div class="rx-cur"><span>${esc(r.d)} · <b class="rx-t t${Math.max(0, RX_T.indexOf(r.t))}">${esc(r.t)}</b> ${esc(r.p || "")}${r.m ? ` <small class="muted">· ${esc(r.m)}</small>` : ""}</span><span class="muted">${RX_S[r.st || 0]}${r.amt ? " · " + won(r.amt) : ""}</span></div>`).join("")}</div>`;
}
async function rxXlsx() {
  if (!window.XLSX && window.ohXLSX) { window.ohXLSX(); for (let i = 0; i < 30 && !window.XLSX; i++) await new Promise((r) => setTimeout(r, 200)); }
  if (!window.XLSX) { toast("엑셀 기능을 불러오는 중이에요. 잠시 뒤 다시 눌러 주세요", "err"); return; }
  const L = rxList().slice().sort((a, b) => String(b.d).localeCompare(String(a.d)));
  const ws = XLSX.utils.json_to_sheet(L.map((r) => ({ 날짜: r.d, 종류: r.t, 고객: r.n, 상품: r.p || "", 메모: r.m || "", 단계: RX_S[r.st || 0], ...(RX_PLUS ? { 환불: Number(r.amt) || 0 } : {}) })));
  ws["!cols"] = [{ wch: 10 }, { wch: 6 }, { wch: 14 }, { wch: 24 }, { wch: 30 }, { wch: 8 }, { wch: 10 }];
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
      + (RX_PLUS ? `<label class="w">환불 금액 (선택 · 완료 때 적어도 돼요)<input class="inp" id="rxA" inputmode="numeric" autocomplete="off" placeholder="예: 15000"></label>` : "")
      + (RX_RET ? `<label class="w ck"><input type="checkbox" id="rxR" checked> 반품이면 고객 「↩ 반품 횟수」도 +1</label>` : "") + `</div>`,
    onMount: () => setTimeout(() => { const f = pre.n ? $("#rxM") : $("#rxN"); if (f) f.focus(); }, 40),
    validate: () => { const n = $("#rxN").value.trim(), d = $("#rxD").value.trim(); if (!n) { $("#rxN").focus(); return false; } if (!/^\d\d-\d\d-\d\d$/.test(d)) { $("#rxD").focus(); return false; }
      return { id: Date.now().toString(36) + Math.random().toString(36).slice(2, 6), d, n, p: $("#rxP").value.trim(), t: $("#rxT").value, m: $("#rxM").value.trim(), st: 0, at: Date.now(), r: !!($("#rxR") && $("#rxR").checked), ...(($("#rxA") && Number(String($("#rxA").value).replace(/[^0-9]/g, ""))) ? { amt: Number(String($("#rxA").value).replace(/[^0-9]/g, "")) } : {}) }; } });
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
.rx-sum.rx4{grid-template-columns:repeat(4,minmax(0,1fr))}.rx-won{font-size:17px!important;color:var(--danger)}
.rx-late{flex:none;font-size:11.5px;font-weight:700;color:#e8590c}.rx-k .rx-late{margin-top:2px}.rx-k.late{border-color:#ffc078;background:#fff9db}.rx-row.late{background:#fff9db}
.rx-warn{display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px;margin-top:10px;padding:8px 10px;border:1px solid #ffd8a8;background:#fff4e6;border-radius:10px;font-size:12.5px}.rx-warn>span:first-child{font-weight:700;color:#d9480f}.rx-warn small{font-weight:500;color:var(--muted)}
.rx-wn{display:inline-flex;align-items:center;gap:5px}.rx-wn .btn{height:26px;padding:0 8px;font-size:12px}
.rx-trend{margin-top:10px;border:1px solid var(--border);border-radius:12px;padding:10px 12px}.rx-trend svg{width:100%;max-width:420px;height:auto;display:block;margin:0 auto;color:var(--text)}
.rx-leg{display:flex;flex-wrap:wrap;gap:6px 12px;font-size:11.5px;margin-top:6px;justify-content:center}.rx-leg i{display:inline-block;width:9px;height:9px;border-radius:2px;margin-right:4px;vertical-align:-1px}
.rx-amt{flex:none;font-size:12px;font-weight:700;color:var(--danger);font-variant-numeric:tabular-nums}
.rx-cu{margin-top:12px;font-size:12.5px}.rx-cur{display:flex;justify-content:space-between;gap:8px;padding:5px 0;border-bottom:1px solid var(--border)}.rx-cur .rx-t{font-size:11px}
@media(max-width:520px){.rx-sum.rx4{grid-template-columns:repeat(2,minmax(0,1fr))}}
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
    plus = ret   # 환불 금액·안내 문구·고객 창 기록은 혜마켓 오더(반품 횟수 있는 판)에만 (혜 요청 12-15)
    js = RX_JS.replace("__RET__", ret).replace("__PLUS__", plus)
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


RX_HELP = ('    ["↩ 환불·안내 문구", "「↩ 반품·교환·불량」 기록을 「완료」로 넘길 때 환불 금액을 적을 수 있어요(교환은 묻지 않아요, 등록 창에서 미리 적어도 돼요). 현황판에 「이번 달 환불」 합계가 보이고, 이번 달 「순이익(추정)」에서도 자동으로 빠져요(엑셀에도 들어가요). 「회수 중」으로 정한 날(처음 3일, 판 아래 「⏰ 3일 기준」에서 바꿈)이 넘은 기록은 ⏰ 표시가 떠요. 최근 90일 반품·불량이 2번 이상인 고객은 「⚠ 주의 고객 추천」에 떠서 「주의에 넣기」로 바로 넣고(✕는 다시 추천 안 함), 「📈 월별 보기」로 최근 6개월 종류별 건수·환불을 봐요. '
           '줄의 📋 버튼은 고객에게 보낼 안내 문구를 복사해요(판 아래 「안내 문구 바꾸기」에서 {이름} {상품} {종류} {가게} 넣어 고쳐요). 고객 이름을 눌러 여는 👤 고객 창에도 그 고객의 반품·교환·불량 기록·환불 합계가 보여요."],\n')
CUST = '    ${S.customers[name] ? `<button type="button" class="btn sm" id="cuDel"'


PROFIT = 'stat("순이익(추정)", m.mProfit, "c-primary", pSub, pTip)'


def rxprofit(s):   # 💸 이번 달 환불을 순이익(추정)에서 빼기 (혜마켓 오더, 혜 요청 12-15)
    if "RX_PLUS = true" in s and PROFIT in s:
        s = s.replace(PROFIT, 'stat("순이익(추정)", m.mProfit - rxRefund(), "c-primary", rxRefund() ? `${pSub} · 환불 −${won(rxRefund())}` : pSub, rxRefund() ? `${pTip}\n이번 달 반품·교환·불량 환불 ${won(rxRefund())}을 뺐어요` : pTip)', 1)
    return s


def rxrow(s):
    if MARK in s and "rxCustHTML(name) :" not in s and "RX_PLUS = true" in s and s.count(CUST) == 1:   # 👤 고객 창에 그 고객 기록
        s = s.replace(CUST, '    ${typeof rxCustHTML === "function" ? rxCustHTML(name) : ""}\n' + CUST, 1)
    if '    ["↩ 환불·안내 문구", ' in s:   # 사용법 한 줄 새 설명으로
        s = re.sub(r'    \["↩ 환불·안내 문구", .*?"\],\n', lambda m: RX_HELP, s, count=1)
    if "RX_PLUS = true" in s and '["↩ 환불·안내 문구"' not in s and '    ["🧭 현황판", ' in s:   # 사용법 한 줄 (혜마켓 오더)
        s = s.replace('    ["🧭 현황판", ', RX_HELP + '    ["🧭 현황판", ', 1)
    if MARK not in s or 'data-rxo="${id}"' in s:
        return s
    if s.count(MEDIT) != 1 or s.count(EDIT) != 1:
        raise SystemExit("board_more: 주문 줄 버튼 자리를 못 찾았어요")
    return s.replace(MEDIT, MEDIT + RXB, 1).replace(EDIT, RXB + EDIT, 1)


def more(s):
    return rxprofit(rxrow(rx(b30(s))))


if __name__ == "__main__":
    for f in sys.argv[1:]:
        t = open(f, encoding="utf-8").read()
        n = more(t)
        if n != t:
            open(f, "w", encoding="utf-8").write(n)
            print("현황판 더하기 적용:", f)
