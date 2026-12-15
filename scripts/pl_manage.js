/* 📒 손익관리 (scripts/pl_manage.py) — 혜 요청 2026-12-15 「오더프로그램 손익관리 기능 개발 명세서」
   저장: 업체 설정 shop_config.data.pl (업체마다 따로 · 새 표 없음)
   · sup  {업체: [[적용 시각, 마진%, "m"(판매가 기준) | "u"(매입가 기준 가산)], …]}   ← 바꿀 때마다 줄이 더해져요(지난 주문은 그때 값)
   · prod {상품: {s: 업체, h: [[시각, %, m|u], …]}}                                   ← 상품 개별 마진이 업체 기본보다 먼저
   · costH {상품: [[시각, 매입가|null], …]}  원가표가 바뀐 이력 (지난 주문 매입가 보존)
   · base [[시각, 카드%, 택배비, 포장비], …]  기본 비용 이력
   · ch [{id, ch, rate, fix, pay: all|card|bank, from, to}]  채널 수수료 (기간·결제 조건)
   · exp [{id, d, k: 광고비|배송비|포장비|기타, ch, amt, m}]  직접 넣는 비용
   · fix {주문id: {c: 매입가, f: 수수료, at, by}}  자동 계산을 실제 값으로 고친 것
   · st [{id, ch, a, b, gross, fee, ref, net, src, at, by, exp: {…예상 손익 스냅샷}}]  정산 확정 (기간 겹치면 막음)
   · seen [줄 지문]  엑셀 정산에서 이미 넣은 줄 (같은 줄 두 번 정산 막기)
   · log [[시각, 누가, 무엇을]]  수정 이력 */
const PL = { on: false, tab: "dash", per: "m0", a: "", b: "", ch: "", by: "d", sort: "op", q: "", noSup: false, page: 0, oq: "", more: false };
const PL_K = ["광고비", "배송비", "포장비", "기타"], PL_OPX = new Set(["광고비", "배송비", "포장비"]);
function plCfg() { const p = S.config.pl && typeof S.config.pl === "object" ? S.config.pl : {}; return { sup: p.sup || {}, prod: p.prod || {}, ch: Array.isArray(p.ch) ? p.ch : [], costH: p.costH || {}, base: Array.isArray(p.base) ? p.base : [], exp: Array.isArray(p.exp) ? p.exp : [], fix: p.fix || {}, st: Array.isArray(p.st) ? p.st : [], seen: Array.isArray(p.seen) ? p.seen : [], log: Array.isArray(p.log) ? p.log : [] }; }
const plId = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
const plN = (v) => { const n = Number(String(v ?? "").replace(/[^0-9.\-]/g, "")); return isFinite(n) ? n : 0; };
const plW = (v) => won(Math.round(v || 0));
const plPct = (a, b) => (b ? Math.round((a / b) * 1000) / 10 : 0);
const plT = (o) => { if (o.createdAt) return Number(o.createdAt); const f = shortToFull(o.date); return f ? new Date(f + "T23:59:59").getTime() : 0; };
function plAt(h, t) { if (!Array.isArray(h) || !h.length) return null; let r = h[0]; for (const e of h) { if (e[0] <= t) r = e; else break; } return r; }
// 상품의 업체(매입처)도 바꾼 때를 기억해요: sh [[시각, 업체], …] (지난 주문은 그때 업체로)
function plSupAt(pr, t) { if (!pr) return ""; const e = plAt(pr.sh, t); return e ? e[1] || "" : pr.s || ""; }
function plSetSup(cur, s, now) { const sh = Array.isArray(cur.sh) ? cur.sh : cur.s ? [[0, cur.s]] : []; if ((cur.s || "") === s) return cur; return { ...cur, s, sh: [...sh, [sh.length ? now : 0, s]] }; }
const plToday = () => toShort(new Date());
const plShift = (s, n) => { const d = new Date(shortToFull(s) + "T00:00:00"); d.setDate(d.getDate() + n); return toShort(d); };
const plSign = (v, cls) => `<span class="${v < 0 ? "pl-dn" : cls ? "pl-up" : ""}">${plW(v)}</span>`;
async function plSave(p, msg) {
  if (!S.isOwner) { toast("사장님 계정에서만 바꿀 수 있어요", "warn"); return false; }
  const cur = plCfg(), n = { ...cur, ...p };
  if (msg) n.log = [[Date.now(), S.loginId || "", msg], ...cur.log].slice(0, 500);
  await patchConfig({ pl: n }); plSoon(); return true;
}
// 원가표·기본 비용(설정 화면)이 바뀌면 이력에 한 줄 — 지난 주문은 그때 값 그대로
const plBaseNow = () => [Number(S.config.cardFee) || 0, Number(S.config.shipFee) || 0, Number(S.config.packFee) || 0];
function plBaseAt(P, t) { const e = plAt(P.base, t), b = e ? e.slice(1) : plBaseNow(); return { card: Number(b[0]) || 0, ship: Number(b[1]) || 0, pack: Number(b[2]) || 0 }; }
let plSyncing = false;
async function plSync() {
  if (!S.isOwner || !S.configLoaded || plSyncing || !S.config.pl) return;
  const P = plCfg(), now = Date.now(), costs = S.costs || {}, costH = { ...P.costH }, msg = [];
  Object.keys(costs).forEach((k) => { const h = costH[k], c = Math.round(Number(costs[k]) || 0); if (!h || !h.length) costH[k] = [[0, c]]; else if (h[h.length - 1][1] !== c) { costH[k] = [...h, [now, c]]; msg.push(`${k} ${h[h.length - 1][1] == null ? "없음" : won(h[h.length - 1][1])}→${won(c)}`); } });
  if (Object.keys(costs).length) Object.keys(costH).forEach((k) => { const h = costH[k]; if (!(k in costs) && h.length && h[h.length - 1][1] != null) { costH[k] = [...h, [now, null]]; msg.push(`${k} 매입가 지움`); } });
  let base = P.base; const b = plBaseNow();
  if (!base.length) base = [[0, ...b]]; else { const l = base[base.length - 1]; if (l[1] !== b[0] || l[2] !== b[1] || l[3] !== b[2]) { base = [...base, [now, ...b]]; msg.push(`기본 비용 카드 ${b[0]}% · 택배 ${won(b[1])} · 포장 ${won(b[2])}`); } }
  if (JSON.stringify(costH) === JSON.stringify(P.costH) && base === P.base) return;
  plSyncing = true; try { await plSave({ costH, base }, msg.length ? `원가표·기본 비용 바뀜 (새 주문부터): ${msg.slice(0, 6).join(", ")}${msg.length > 6 ? ` 외 ${msg.length - 6}` : ""}` : ""); } finally { plSyncing = false; }
}
(function plHook() {
  const s0 = api.setCosts, d0 = api.deleteCost;
  api.setCosts = async function () { const r = await s0.apply(this, arguments); plSync(); return r; };
  api.deleteCost = async function () { const r = await d0.apply(this, arguments); plSync(); return r; };
})();
// ---------- 계산: 주문 한 줄씩 (그 주문이 들어온 때의 마진·매입가·수수료) ----------
function plRule(P, o, card) {
  const ch = chOf(o); let best = null;
  for (const r of P.ch) { if (r.ch !== ch) continue; if (r.from && o.date < r.from) continue; if (r.to && o.date > r.to) continue; if (r.pay === "card" && !card) continue; if (r.pay === "bank" && card) continue; if (!best || String(r.from || "") >= String(best.from || "")) best = r; }
  return best;
}
function plCostOf(P, k, up, t, fx) {
  const costs = S.costs || {}, rate = isNaN(Number(S.config.profitRate)) ? 20 : Number(S.config.profitRate), pr = P.prod[k] || null, sup = plSupAt(pr, t);
  if (fx && fx.c != null) return { uc: Number(fx.c), how: `직접 고친 매입가 ${plW(fx.c)}`, src: "fix", sup };
  const ce = plAt(P.costH[k], t);
  if (ce && ce[1] != null) return { uc: Number(ce[1]), how: `원가표 매입가 ${plW(ce[1])}`, src: "cost", sup };
  if (!P.costH[k] && k in costs) return { uc: Number(costs[k]) || 0, how: `원가표 매입가 ${plW(costs[k])}`, src: "cost", sup };
  let r = pr ? plAt(pr.h, t) : null, lab = "상품 마진", src = "prod"; if (r && r[1] == null) r = null;
  if (!r && sup && P.sup[sup]) { r = plAt(P.sup[sup], t); lab = `업체 ${sup} 마진`; src = "sup"; if (r && r[1] == null) r = null; }
  if (r) { const rr = Number(r[1]) || 0; return { uc: r[2] === "u" ? up / (1 + rr / 100) : up * (1 - rr / 100), how: `${lab} ${rr}% (${r[2] === "u" ? "매입가 기준 가산" : "판매가 기준"})`, src, sup }; }
  return { uc: up * (1 - rate / 100), how: `기본 순이익 비율 ${rate}% (추정)`, src: "est", sup };
}
function plCalc(a, b, chF) {
  const P = plCfg(), grp = new Map(), lines = [];
  S.orders.forEach((o) => {
    if (o.date < a || o.date > b) return; const ch = chOf(o); if (chF && ch !== chF) return;
    const g = o.date + "|" + o.customerName + "|" + ch; let v = grp.get(g); if (!v) grp.set(g, (v = { it: [], ex: 0, d: o.date, ch, t: Infinity, c: o.customerName }));
    if (isExtra(o)) v.ex += amt(o); else v.it.push(o); v.t = Math.min(v.t, plT(o));
  });
  grp.forEach((v) => {
    const B = plBaseAt(P, v.t), shipC = v.it.length ? B.ship + B.pack : 0, gs = v.it.reduce((s, o) => s + Math.max(0, amt(o)), 0);
    const shipIn = v.ex > 0 ? v.ex : 0, disc = v.ex < 0 ? -v.ex : 0; let fixG = 0;
    if (!v.it.length) { lines.push({ only: true, d: v.d, ch: v.ch, c: v.c, rv: 0, cogs: 0, fee: 0, fixFee: 0, ship: 0, shipIn, disc, gp: 0, op: shipIn - disc, q: 0 }); return; }
    const rows = v.it.map((o) => {
      const k = String(o.productNumber || "").trim() || "(상품명 없음)", q = Number(o.quantity) || 0, rv = amt(o), up = Number(o.unitPrice) || 0, t = plT(o), fx = P.fix[o.id] || null, card = !!o.isCard;
      const C = plCostOf(P, k, up, t, fx), rule = plRule(P, o, card); let fee, feeHow;
      if (fx && fx.f != null) { fee = Number(fx.f); feeHow = `직접 고친 수수료 ${plW(fee)}`; }
      else if (rule) { fee = (rv * (Number(rule.rate) || 0)) / 100; feeHow = `${rule.ch} 수수료 ${rule.rate}%${rule.fix ? ` + 건당 ${plW(rule.fix)}` : ""}`; if (rule.fix) fixG = Math.max(fixG, Number(rule.fix) || 0); }
      else if (card) { fee = (rv * B.card) / 100; feeHow = `카드 수수료 ${B.card}%`; }
      else { fee = 0; feeHow = "수수료 없음 (계좌 입금)"; }
      return { o, k, q, rv, up, uc: C.uc, cogs: C.uc * q, how: C.how, src: C.src, sup: C.sup, fee, feeHow, fx: !!fx, ch: v.ch, d: v.d, c: v.c, w: gs > 0 ? Math.max(0, rv) / gs : 1 / v.it.length };
    });
    rows.forEach((r) => { r.ship = shipC * r.w; r.shipIn = shipIn * r.w; r.disc = disc * r.w; r.fixFee = fixG * r.w; r.gp = r.rv - r.cogs; r.op = r.gp - r.fee - r.fixFee - r.ship + r.shipIn - r.disc; lines.push(r); });
  });
  return lines;
}
const plZero = (k) => ({ k, rv: 0, cogs: 0, fee: 0, ship: 0, shipIn: 0, disc: 0, gp: 0, op: 0, q: 0, n: 0, est: 0, opx: 0, etc: 0, ref: 0 });
function plAdd(x, r) { x.rv += r.rv; x.cogs += r.cogs; x.fee += r.fee + r.fixFee; x.ship += r.ship; x.shipIn += r.shipIn; x.disc += r.disc; x.gp += r.gp; x.op += r.op; x.q += r.q || 0; if (!r.only) x.n++; if (r.src === "est") x.est += r.rv; return x; }
function plAgg(lines, keyF) { const m = new Map(); lines.forEach((r) => { const k = keyF(r); if (k == null) return; plAdd(m.get(k) || (m.set(k, plZero(k)), m.get(k)), r); }); return m; }
const plExpE = (x) => x.rv + x.shipIn - x.disc - x.fee;   // 예상 정산금액 (들어와야 할 돈)
function plFin(x) { x.op2 = x.op - x.opx; x.net = x.op2 - x.etc - x.ref; x.m = plPct(x.gp, x.rv); x.nm = plPct(x.net, x.rv); return x; }
function plRefunds(a, b) { return (Array.isArray(S.config.rx) ? S.config.rx : []).filter((r) => (r.st || 0) === 2 && Number(r.amt) > 0 && String(r.d || "") >= a && String(r.d || "") <= b); }
function plRange() {
  const v = PL.per, now = new Date(), t = plToday();
  if (v === "d0") return [t, t, "오늘"];
  if (v === "7" || v === "30" || v === "90") return [plShift(t, -(Number(v) - 1)), t, `최근 ${v}일`];
  if (v === "m1") return [toShort(new Date(now.getFullYear(), now.getMonth() - 1, 1)), toShort(new Date(now.getFullYear(), now.getMonth(), 0)), "지난달"];
  if (v === "y0") return [toShort(new Date(now.getFullYear(), 0, 1)), t, "올해"];
  if (v === "c" && PL.a && PL.b) return PL.a <= PL.b ? [PL.a, PL.b, `${PL.a} ~ ${PL.b}`] : [PL.b, PL.a, `${PL.b} ~ ${PL.a}`];
  return [toShort(new Date(now.getFullYear(), now.getMonth(), 1)), t, "이번 달"];
}
function plBucket(d) {
  if (PL.by === "m") return "20" + d.slice(0, 5);
  if (PL.by === "w") { const x = new Date(shortToFull(d) + "T00:00:00"); x.setDate(x.getDate() - ((x.getDay() + 6) % 7)); return toShort(x) + "주"; }
  return d;
}
// 기간 전체 계산 + 직접 비용 + 환불
function plPeriod(a, b, chF) {
  const P = plCfg(), lines = plCalc(a, b, chF), T = plFin(Object.assign(plAgg(lines, () => "T").get("T") || plZero("T")));
  const ex = P.exp.filter((e) => e.d >= a && e.d <= b && (!chF || e.ch === chF)), refs = chF ? [] : plRefunds(a, b);
  ex.forEach((e) => { if (PL_OPX.has(e.k)) T.opx += Number(e.amt) || 0; else T.etc += Number(e.amt) || 0; });
  refs.forEach((r) => { T.ref += Number(r.amt) || 0; }); plFin(T);
  return { P, lines, T, ex, refs };
}
function plSnap(a, b, ch) { const L = plCalc(a, b, ch), x = plAgg(L, () => "T").get("T") || plZero("T"); return { rv: Math.round(x.rv), cogs: Math.round(x.cogs), fee: Math.round(x.fee), ship: Math.round(x.ship), shipIn: Math.round(x.shipIn), disc: Math.round(x.disc), gp: Math.round(x.gp), op: Math.round(x.op), E: Math.round(plExpE(x)), n: x.n }; }
const plOver = (s, ch, a, b) => s.ch === ch && !(s.b < a || s.a > b);
const plCov = (P, ch, d) => P.st.some((s) => s.ch === ch && d >= s.a && d <= s.b);
// ---------- 화면 ----------
function plOpen(tab) {
  if (!S.isOwner) { toast("📒 손익은 사장님 계정에서만 볼 수 있어요 (마진·매입가가 담겨 있어요)", "warn"); return; }
  if (tab) PL.tab = tab;
  let root = $("#plRoot");
  if (!root) {
    root = document.createElement("div"); root.id = "plRoot"; root.className = "fv hide";
    root.innerHTML = `<div class="fv-bar"><b class="fv-ttl">📒 손익관리</b><span class="muted fv-sub">주문이 들어오면 손익이 자동으로 계산돼요</span><span style="flex:1"></span>
      <button class="btn sm" data-pl="help" title="손익관리 사용법"><i class="ic ic-help"></i><span class="lbl">사용법</span></button>
      <button class="btn sm" data-pl="xlsx" title="보고 있는 기간 손익을 엑셀로">📥<span class="lbl">엑셀</span></button>
      <button class="btn sm primary" data-pl="close" title="주문 화면으로 (Esc)">✕ 닫기</button></div>
      <div class="fv-tabs" role="tablist"><button data-plt="dash">📊 손익 대시보드</button><button data-plt="margin">🏷 업체·상품 마진</button><button data-plt="cost">💳 비용·수수료</button><button data-plt="settle">✅ 정산·확정 손익</button><button data-plt="orders">🔎 주문별 근거</button><button data-plt="log">🕘 수정 이력</button></div>
      <div class="fv-body"><div class="fv-in" id="plBody"></div></div>`;
    document.body.appendChild(root);
    root.addEventListener("click", plClick); root.addEventListener("change", plChange);
    root.addEventListener("input", (e) => { if (e.target.id === "plQ") { PL.q = e.target.value; clearTimeout(PL.tq); PL.tq = setTimeout(plPaint, 250); } if (e.target.id === "plOQ") { PL.oq = e.target.value; PL.page = 0; clearTimeout(PL.tq); PL.tq = setTimeout(plPaint, 250); } });
  }
  root.classList.remove("hide"); document.body.style.overflow = "hidden"; PL.on = true;
  if (!S.config.pl) plSave({}, "손익관리 시작").then(plSync); else plSync();
  plPaint();
}
function plClose() { const r = $("#plRoot"); if (r) r.classList.add("hide"); PL.on = false; document.body.style.overflow = ""; if (/^#(손익|pl)$/.test(decodeURIComponent(location.hash))) history.replaceState(null, "", location.pathname + location.search); }
let plTm = 0; function plSoon() { if (!PL.on) return; clearTimeout(plTm); plTm = setTimeout(() => {
  const root = $("#plRoot"), ae = document.activeElement; if (!root) return;
  if (root.querySelector("tr.pl-dirty")) return;   // 저장 안 한 마진 입력은 지우지 않아요
  if (ae && root.contains(ae) && /^(INPUT|SELECT|TEXTAREA)$/.test(ae.tagName) && !["plQ", "plOQ"].includes(ae.id)) return;   // 입력 중엔 그대로
  plPaint(); }, 150); }
function plPaint() {
  const root = $("#plRoot"); if (!root || root.classList.contains("hide")) return;
  root.querySelectorAll("[data-plt]").forEach((b) => b.classList.toggle("on", b.dataset.plt === PL.tab));
  const ae = document.activeElement, keep = ae && root.contains(ae) && ae.id ? [ae.id, ae.selectionStart] : null;
  const f = { dash: plDashHTML, margin: plMarginHTML, cost: plCostHTML, settle: plSettleHTML, orders: plOrdersHTML, log: plLogHTML }[PL.tab] || plDashHTML;
  setHTML($("#plBody"), f());
  if (keep) { const el = document.getElementById(keep[0]); if (el && el !== document.activeElement) { el.focus(); try { el.setSelectionRange(keep[1], keep[1]); } catch (e) {} } }
}
const PL_PER = [["d0", "오늘"], ["7", "7일"], ["30", "30일"], ["m0", "이번 달"], ["m1", "지난달"], ["90", "90일"], ["y0", "올해"], ["c", "직접"]];
function plBarHTML(withCh) {
  const [a, b] = plRange(), cut = S.cutoff && !S.allLoaded && a < S.cutoff;
  return `<div class="pl-per">${PL_PER.map(([v, l]) => `<button type="button" class="pl-chip${PL.per === v ? " on" : ""}" data-pl="per" data-v="${v}">${l}</button>`).join("")}`
    + (PL.per === "c" ? `<input type="date" class="inp pl-d" id="plA" value="${shortToFull(PL.a || a)}"><span class="muted">~</span><input type="date" class="inp pl-d" id="plB" value="${shortToFull(PL.b || b)}">` : `<span class="muted pl-rg">${shortToFull(a)} ~ ${shortToFull(b)}</span>`)
    + (withCh ? `<select class="inp pl-sel" id="plCh"><option value="">모든 채널</option>${chList().map((c) => `<option ${PL.ch === c ? "selected" : ""}>${esc(c)}</option>`).join("")}</select>` : "") + `</div>`
    + (cut ? `<div class="pl-warn">⚠ ${shortToFull(S.cutoff)} 이전 주문은 아직 안 불러왔어요 — 주문 화면 아래 「이전 주문 불러오기」 후 다시 보면 정확해요.</div>` : "");
}
const plTile = (lab, val, sub) => `<div class="pl-tile"><div class="lab">${lab}</div><div class="val">${val}</div>${sub ? `<div class="sub">${sub}</div>` : ""}</div>`;
function plDashHTML() {
  const [a, b, lab] = plRange(), R = plPeriod(a, b, PL.ch), T = R.T, P = R.P;
  const sts = P.st.filter((s) => s.a >= a && s.b <= b && (!PL.ch || s.ch === PL.ch)), cRv = sts.reduce((s, x) => s + x.exp.rv, 0), cOpE = sts.reduce((s, x) => s + x.exp.op, 0), cOp = sts.reduce((s, x) => s + x.exp.op + (x.net - x.exp.E), 0);
  const sell = T.fee + T.ship - T.shipIn + T.disc, estP = plPct(T.est, T.rv);
  const tiles = plTile("매출", plW(T.rv), `${T.n}건 · ${T.q}개`) + plTile("매출총이익", plW(T.gp), `마진 ${T.m}% · 매입원가 −${plW(T.cogs)}`)
    + plTile("판매비", plW(sell + T.opx), `수수료 ${plW(T.fee)} · 택배·포장 ${plW(T.ship - T.shipIn)}${T.disc ? ` · 할인 ${plW(T.disc)}` : ""}${T.opx ? ` · 광고 등 ${plW(T.opx)}` : ""}`)
    + plTile("예상 영업이익", plSign(T.op2, "up"), `영업이익률 ${plPct(T.op2, T.rv)}%`)
    + plTile("예상 순이익", plSign(T.net, "up"), `수익률 ${T.nm}%${T.etc ? ` · 기타 −${plW(T.etc)}` : ""}${T.ref ? ` · 환불 −${plW(T.ref)}` : ""}`)
    + plTile("확정 영업이익", sts.length ? plSign(cOp, "up") : `<span class="muted">정산 전</span>`, sts.length ? `정산 끝난 매출 ${plW(cRv)} · 예상보다 ${cOp - cOpE >= 0 ? "+" : ""}${plW(cOp - cOpE)}` : `「✅ 정산·확정」에서 정산금액을 넣으면 보여요`);
  const bk = plAgg(R.lines, (r) => plBucket(r.d)); R.ex.forEach((e) => { const k = plBucket(e.d), x = bk.get(k) || (bk.set(k, plZero(k)), bk.get(k)); if (PL_OPX.has(e.k)) x.opx += Number(e.amt) || 0; else x.etc += Number(e.amt) || 0; }); R.refs.forEach((r) => { const k = plBucket(r.d), x = bk.get(k) || (bk.set(k, plZero(k)), bk.get(k)); x.ref += Number(r.amt) || 0; });
  const B = [...bk.values()].map(plFin).sort((x, y) => (x.k < y.k ? -1 : 1)), mx = Math.max(1, ...B.map((x) => Math.max(x.rv, Math.abs(x.net))));
  const bars = B.length ? `<div class="pl-bars">${B.slice(-40).map((x) => `<div class="pl-bc" title="${esc(x.k)}\n매출 ${plW(x.rv)}\n영업이익 ${plW(x.op2)}\n순이익 ${plW(x.net)}"><div class="pl-bw"><i class="pl-b1" style="height:${Math.max(2, Math.round((x.rv / mx) * 100))}%"></i><i class="pl-b2${x.net < 0 ? " neg" : ""}" style="height:${Math.max(2, Math.round((Math.abs(x.net) / mx) * 100))}%"></i></div><small>${esc(PL.by === "m" ? x.k.slice(5) + "월" : x.k.slice(3).replace("주", "") + (PL.by === "w" ? "주" : ""))}</small></div>`).join("")}</div><div class="pl-leg"><span><i class="pl-b1"></i>매출</span><span><i class="pl-b2"></i>순이익</span></div>` : "";
  const by = `<div class="pl-seg">${[["d", "일별"], ["w", "주별"], ["m", "월별"]].map(([v, l]) => `<button type="button" class="${PL.by === v ? "on" : ""}" data-pl="by" data-v="${v}">${l}</button>`).join("")}</div>`;
  const rowsT = (L, first) => `<div class="pl-tw"><table class="pl-t"><thead><tr><th>${first}</th><th>매출</th><th>매출총이익</th><th>마진</th><th>수수료</th><th>택배·포장</th><th>영업이익</th><th>순이익</th><th>수익률</th></tr></thead><tbody>${L.map((x) => `<tr><td class="pl-k">${esc(x.lab || x.k)}</td><td>${plW(x.rv)}</td><td>${plW(x.gp)}</td><td>${x.m}%</td><td>${plW(x.fee)}</td><td>${plW(x.ship - x.shipIn + x.disc)}</td><td>${plSign(x.op2)}</td><td>${plSign(x.net)}</td><td>${x.nm}%</td></tr>`).join("") || `<tr><td colspan="9" class="muted">이 기간 주문이 없어요</td></tr>`}</tbody></table></div>`;
  // 업체별 · 채널별 · 상품별
  const sup = [...plAgg(R.lines.filter((r) => !r.only), (r) => r.sup || "(업체 안 정함)").values()].map(plFin).sort((x, y) => y.gp - x.gp);
  const chM = plAgg(R.lines, (r) => r.ch); R.ex.forEach((e) => { if (!e.ch) return; const x = chM.get(e.ch) || (chM.set(e.ch, plZero(e.ch)), chM.get(e.ch)); if (PL_OPX.has(e.k)) x.opx += Number(e.amt) || 0; else x.etc += Number(e.amt) || 0; });
  const chs = [...chM.values()].map(plFin).sort((x, y) => y.rv - x.rv);
  const prs = [...plAgg(R.lines.filter((r) => !r.only), (r) => r.k).values()].map(plFin);
  const sk = { op: (x) => x.op, rv: (x) => x.rv, m: (x) => x.m, q: (x) => x.q, low: (x) => -x.op }[PL.sort] || ((x) => x.op); prs.sort((x, y) => sk(y) - sk(x));
  const supT = `<div class="pl-tw"><table class="pl-t"><thead><tr><th>업체</th><th>매출</th><th>매입원가</th><th>매출총이익</th><th>마진</th><th>영업이익</th></tr></thead><tbody>${sup.map((x) => `<tr><td class="pl-k">${esc(x.k)}</td><td>${plW(x.rv)}</td><td>${plW(x.cogs)}</td><td>${plSign(x.gp)}</td><td>${x.m}%</td><td>${plSign(x.op)}</td></tr>`).join("") || `<tr><td colspan="6" class="muted">없어요</td></tr>`}</tbody></table></div>`;
  const chT = `<div class="pl-tw"><table class="pl-t"><thead><tr><th>채널</th><th>매출</th><th>매출총이익</th><th>수수료</th><th>광고 등</th><th>예상 영업이익</th><th>예상 정산금액</th><th>정산</th></tr></thead><tbody>${chs.map((x) => { const L = R.lines.filter((r) => r.ch === x.k), cov = L.length ? L.filter((r) => plCov(P, x.k, r.d)).length / L.length : 0; return `<tr><td class="pl-k">${esc(x.k)}</td><td>${plW(x.rv)}</td><td>${plW(x.gp)}</td><td>${plW(x.fee)}</td><td>${plW(x.opx)}</td><td>${plSign(x.op2)}</td><td>${plW(plExpE(x))}</td><td>${cov >= 0.999 ? `<span class="pl-ok">확정</span>` : cov > 0 ? `<span class="pl-part">일부 ${Math.round(cov * 100)}%</span>` : `<span class="pl-wait">정산 전</span>`}</td></tr>`; }).join("") || `<tr><td colspan="8" class="muted">없어요</td></tr>`}</tbody></table></div>`;
  const pN = PL.more ? 300 : 15;
  const prT = `<div class="pl-tw"><table class="pl-t"><thead><tr><th>상품</th><th>업체</th><th>수량</th><th>매출</th><th>매출총이익</th><th>마진</th><th>영업이익</th></tr></thead><tbody>${prs.slice(0, pN).map((x) => { const pr = P.prod[x.k]; return `<tr><td class="pl-k">${esc(x.k)}${x.est ? ` <small class="muted" title="매입가·마진이 없어 기본 비율로 추정">추정</small>` : ""}</td><td>${esc((pr && pr.s) || "-")}</td><td>${x.q}</td><td>${plW(x.rv)}</td><td>${plSign(x.gp)}</td><td>${x.m}%</td><td>${plSign(x.op)}</td></tr>`; }).join("") || `<tr><td colspan="7" class="muted">없어요</td></tr>`}</tbody></table></div>${prs.length > 15 ? `<button type="button" class="linkbtn" data-pl="more">${PL.more ? "줄여 보기" : `전체 ${prs.length}개 보기`}</button>` : ""}`;
  const sortB = `<div class="pl-seg">${[["op", "이익 큰 순"], ["low", "손해 큰 순"], ["rv", "매출 순"], ["m", "마진 순"], ["q", "수량 순"]].map(([v, l]) => `<button type="button" class="${PL.sort === v ? "on" : ""}" data-pl="sort" data-v="${v}">${l}</button>`).join("")}</div>`;
  return plBarHTML(true) + `<div class="pl-tiles">${tiles}</div>`
    + (estP > 0 ? `<div class="pl-note">ℹ 매출의 <b>${estP}%</b>는 매입가·마진이 없어 「기본 순이익 비율 ${isNaN(Number(S.config.profitRate)) ? 20 : Number(S.config.profitRate)}%」로 추정했어요. <button type="button" class="linkbtn" data-plt="margin">🏷 업체·상품 마진 넣기 →</button></div>` : "")
    + `<div class="card pad"><div class="pl-h"><h3 class="ttl">📈 ${esc(lab)} 손익 흐름</h3>${by}</div>${bars}${rowsT(B.map((x) => ({ ...x, lab: PL.by === "m" ? x.k.replace("-", "년 ") + "월" : x.k })).reverse(), PL.by === "m" ? "월" : PL.by === "w" ? "주(월요일)" : "날짜")}</div>`
    + `<div class="pl-2"><div class="card pad"><h3 class="ttl">🏢 업체별 수익</h3>${supT}</div><div class="card pad"><h3 class="ttl">🛒 판매 채널별 수익</h3>${chT}</div></div>`
    + `<div class="card pad"><div class="pl-h"><h3 class="ttl">📦 상품별 수익</h3>${sortB}</div>${prT}</div>`
    + `<div class="pl-foot muted">계산: 매출총이익 = 매출 − 매입원가 · 영업이익 = 매출총이익 − 수수료 − 택배·포장비(받은 택배비는 더하고 할인은 빼요) − 광고비·배송비·포장비(직접 넣은 것) · 순이익 = 영업이익 − 기타 비용 − 환불(↩ 반품 완료 금액). 주문마다 그 주문이 들어온 때의 마진·매입가·수수료로 계산해서, 나중에 마진을 바꿔도 지난 주문 손익은 그대로예요.</div>`;
}
// 🏷 업체·상품 마진
function plProducts() {
  const P = plCfg(), m = new Map(), from = plShift(plToday(), -89);
  S.orders.forEach((o) => { if (isExtra(o) || o.date < from) return; const k = String(o.productNumber || "").trim(); if (!k) return; const v = m.get(k) || { k, q: 0, rv: 0, last: "" }; v.q += Number(o.quantity) || 0; v.rv += amt(o); if (o.date > v.last) v.last = o.date; m.set(k, v); });
  [...Object.keys(P.prod), ...Object.keys(S.costs || {})].forEach((k) => { if (!m.has(k)) m.set(k, { k, q: 0, rv: 0, last: "" }); });
  return [...m.values()].sort((a, b) => b.q - a.q || (a.k < b.k ? -1 : 1));
}
const plModeTxt = (md) => (md === "u" ? "매입가 기준 가산" : "판매가 기준 마진");
function plMarginHTML() {
  const P = plCfg(), sups = Object.keys(P.sup).sort(), now = Date.now(), all = plProducts(), q = PL.q.trim().toLowerCase();
  const cnt = (s) => Object.values(P.prod).filter((p) => p && p.s === s).length;
  const supRows = sups.map((s) => { const e = plAt(P.sup[s], now) || [0, 0, "m"]; return `<tr><td class="pl-k">${esc(s)}</td><td>${plModeTxt(e[2])}</td><td><b>${e[1]}%</b></td><td>${cnt(s)}개</td><td class="muted">${P.sup[s].length > 1 ? `${P.sup[s].length - 1}번 바뀜` : "-"}</td><td><button type="button" class="btn sm" data-pl="supEdit" data-s="${esc(s)}">✏ 바꾸기</button>${cnt(s) ? "" : `<button type="button" class="btn sm" data-pl="supDel" data-s="${esc(s)}">🗑</button>`}</td></tr>`; }).join("");
  const L = all.filter((p) => (!q || p.k.toLowerCase().includes(q)) && (!PL.noSup || !(P.prod[p.k] && P.prod[p.k].s))), shown = L.slice(0, 200);
  const supOpt = (cur) => `<option value="">-</option>${sups.map((s) => `<option ${cur === s ? "selected" : ""}>${esc(s)}</option>`).join("")}`;
  const rows = shown.map((p) => { const pr = P.prod[p.k] || {}, e = plAt(pr.h, now), avg = p.q ? p.rv / p.q : 0, cost = (S.costs || {})[p.k], C = plCostOf(P, p.k, avg || 10000, now, null);
    return `<tr data-k="${esc(p.k)}"><td><input type="checkbox" class="pl-ck"></td><td class="pl-k">${esc(p.k)}</td><td>${p.q || "-"}</td><td>${avg ? plW(avg) : "-"}</td><td><select class="inp pl-in" data-f="s">${supOpt(pr.s || "")}</select></td><td><input class="inp pl-in pl-num" data-f="r" inputmode="decimal" placeholder="업체 기본" value="${e && e[1] !== "" && e[1] != null ? e[1] : ""}"></td><td><select class="inp pl-in" data-f="m"><option value="m" ${!e || e[2] !== "u" ? "selected" : ""}>판매가 기준</option><option value="u" ${e && e[2] === "u" ? "selected" : ""}>매입가 기준 가산</option></select></td><td><input class="inp pl-in pl-num" data-f="c" inputmode="numeric" placeholder="없음" value="${cost != null ? Math.round(cost) : ""}"></td><td class="muted pl-how">${esc(C.how)}${avg ? ` → 이익 ${plW(avg - C.uc)}/개` : ""}</td></tr>`; }).join("");
  return `<div class="card pad"><div class="pl-h"><h3 class="ttl">🏢 업체(매입처) 기본 마진</h3><button type="button" class="btn sm primary" data-pl="supAdd">+ 업체 추가</button></div>
    <div class="muted pl-desc">상품마다 매입처(업체)를 정하면 그 업체 기본 마진으로 매입가를 계산해요. <b>판매가 기준 마진</b> 30% = 10,000원에 팔면 매입가 7,000원 · <b>매입가 기준 가산</b> 30% = 매입가에 30%를 붙여 판 것 (10,000원 ÷ 1.3 = 7,692원).</div>
    <div class="pl-tw"><table class="pl-t"><thead><tr><th>업체</th><th>기준</th><th>마진율</th><th>상품</th><th>이력</th><th></th></tr></thead><tbody>${supRows || `<tr><td colspan="6" class="muted">아직 없어요 · 「+ 업체 추가」로 넣어요</td></tr>`}</tbody></table></div></div>
    <div class="card pad"><div class="pl-h"><h3 class="ttl">📦 상품별 마진·매입가</h3><input class="inp pl-q" id="plQ" placeholder="상품 찾기" value="${esc(PL.q)}"><label class="pl-lb"><input type="checkbox" id="plNoSup" ${PL.noSup ? "checked" : ""}> 업체 안 정한 상품만</label></div>
    <div class="muted pl-desc">계산 순서: <b>직접 고친 값 → 원가표 매입가 → 상품 개별 마진 → 업체 기본 마진 → 기본 순이익 비율(추정)</b>. 저장하면 <b>지금부터 들어오는 주문</b>에 적용되고, 지난 주문은 그때 값 그대로 남아요.</div>
    <div class="pl-bulk"><span>선택한 상품 업체 →</span><select class="inp pl-sel" id="plBulkS">${supOpt("")}</select><button type="button" class="btn sm" data-pl="bulk">한 번에 정하기</button></div>
    <div class="pl-tw"><table class="pl-t pl-edit"><thead><tr><th><input type="checkbox" id="plCkAll"></th><th>상품</th><th>90일 수량</th><th>평균 판매가</th><th>업체</th><th>개별 마진 %</th><th>기준</th><th>매입가(원가표)</th><th>지금 계산 근거</th></tr></thead><tbody>${rows || `<tr><td colspan="9" class="muted">상품이 없어요</td></tr>`}</tbody></table></div>
    ${L.length > 200 ? `<div class="muted">${L.length}개 중 200개만 보여요 — 위 「상품 찾기」로 좁혀요</div>` : ""}
    <div class="pl-save"><button type="button" class="btn primary" data-pl="saveProd">💾 바꾼 것 저장 · 지금부터 들어오는 주문에 적용</button></div></div>`;
}
// 💳 비용·수수료
function plCostHTML() {
  const P = plCfg(), b = plBaseNow(), t = plToday(), [a, bb, lab] = plRange();
  const st = (r) => (r.to && r.to < t ? `<span class="muted">끝남</span>` : r.from && r.from > t ? `<span class="pl-part">예정</span>` : `<span class="pl-ok">적용 중</span>`);
  const payT = { all: "전체", card: "카드 결제만", bank: "계좌 입금만" };
  const rules = P.ch.slice().sort((x, y) => (x.ch === y.ch ? String(y.from || "").localeCompare(String(x.from || "")) : x.ch.localeCompare(y.ch))).map((r) => `<tr><td class="pl-k">${esc(r.ch)}</td><td><b>${r.rate}%</b>${r.fix ? ` + ${plW(r.fix)}/건` : ""}</td><td>${payT[r.pay || "all"]}</td><td>${r.from ? shortToFull(r.from) : "처음부터"} ~ ${r.to ? shortToFull(r.to) : "계속"}</td><td>${st(r)}</td><td>${r.to && r.to < t ? "" : `<button type="button" class="btn sm" data-pl="ruleEdit" data-id="${r.id}">✏ 바꾸기</button><button type="button" class="btn sm" data-pl="ruleEnd" data-id="${r.id}">끝내기</button>`}</td></tr>`).join("");
  const ex = P.exp.filter((e) => e.d >= a && e.d <= bb).sort((x, y) => (x.d < y.d ? 1 : -1)), sumK = (k) => ex.filter((e) => e.k === k).reduce((s, e) => s + (Number(e.amt) || 0), 0);
  const hist = P.base.slice(-6).reverse().map((h) => `<li>${h[0] ? new Date(h[0]).toLocaleString("ko-KR", { dateStyle: "short", timeStyle: "short" }) : "처음"} — 카드 ${h[1]}% · 택배 ${plW(h[2])} · 포장 ${plW(h[3])}</li>`).join("");
  return `<div class="card pad"><h3 class="ttl">📦 기본 비용 (주문 묶음마다 자동)</h3><div class="muted pl-desc">같은 날 같은 고객·같은 채널 주문 = 택배 1건으로 보고 택배비·포장비를 빼요. 카드 수수료는 채널 수수료가 없는 주문(라방 등)의 카드 결제에만 붙어요.</div>
    <div class="pl-form"><label>카드 수수료 %<input class="inp pl-num" id="plCard" inputmode="decimal" value="${b[0]}"></label><label>택배비 (1건)<input class="inp pl-num" id="plShip" inputmode="numeric" value="${b[1]}"></label><label>포장비 (1건)<input class="inp pl-num" id="plPack" inputmode="numeric" value="${b[2]}"></label><button type="button" class="btn primary" data-pl="saveBase">저장 · 새 주문부터</button></div>
    ${hist ? `<details class="pl-det"><summary>바뀐 이력</summary><ul>${hist}</ul></details>` : ""}</div>
    <div class="card pad"><div class="pl-h"><h3 class="ttl">🛒 판매 채널별 수수료 (기간·조건)</h3><button type="button" class="btn sm primary" data-pl="ruleAdd">+ 수수료 추가</button></div>
    <div class="muted pl-desc">채널마다 수수료율·건당 고정 수수료·결제 조건(전체/카드만/계좌만)·적용 기간을 넣어요. 이미 쓰던 수수료를 바꾸면 <b>어제까지는 예전 비율, 오늘부터 새 비율</b>로 자동으로 나눠 저장돼요.</div>
    <div class="pl-tw"><table class="pl-t"><thead><tr><th>채널</th><th>수수료</th><th>결제 조건</th><th>기간</th><th>상태</th><th></th></tr></thead><tbody>${rules || `<tr><td colspan="6" class="muted">아직 없어요 · 오픈마켓·스마트스토어 등 수수료가 있는 채널을 넣어요</td></tr>`}</tbody></table></div></div>
    <div class="card pad"><div class="pl-h"><h3 class="ttl">🧾 직접 넣는 비용 — ${esc(lab)}</h3><button type="button" class="btn sm primary" data-pl="expAdd">+ 비용 넣기</button></div>${plBarHTML(false)}
    <div class="pl-kpis">${PL_K.map((k) => `<span>${k} <b>${plW(sumK(k))}</b></span>`).join("")}</div>
    <div class="muted pl-desc">광고비·배송비·포장비(추가분)는 영업이익에서, 기타 비용은 순이익에서 빠져요. 채널을 고르면 그 채널 이익에서 빠져요.</div>
    <div class="pl-tw"><table class="pl-t"><thead><tr><th>날짜</th><th>종류</th><th>채널</th><th>금액</th><th>메모</th><th></th></tr></thead><tbody>${ex.map((e) => `<tr><td>${shortToFull(e.d)}</td><td>${esc(e.k)}</td><td>${esc(e.ch || "전체")}</td><td>${plW(e.amt)}</td><td class="muted">${esc(e.m || "")}</td><td><button type="button" class="btn sm" data-pl="expDel" data-id="${e.id}">🗑</button></td></tr>`).join("") || `<tr><td colspan="6" class="muted">이 기간 비용이 없어요</td></tr>`}</tbody></table></div></div>`;
}
// ✅ 정산·확정 손익
function plSettleHTML() {
  const P = plCfg(), [a, b, lab] = plRange(), chs = [...new Set([...chList(), ...S.orders.filter((o) => o.date >= a && o.date <= b).map(chOf)])];
  const rows = chs.map((ch) => { const L = plCalc(a, b, ch), x = plAgg(L, () => "T").get("T"); if (!x) return ""; const sts = P.st.filter((s) => plOver(s, ch, a, b)), cov = L.length ? L.filter((r) => plCov(P, ch, r.d)).length / L.length : 0, E = plExpE(x), net = sts.reduce((s, t) => s + t.net, 0), eS = sts.reduce((s, t) => s + t.exp.E, 0);
    return `<tr><td class="pl-k">${esc(ch)}</td><td>${plW(x.rv)}</td><td>${plW(x.fee)}</td><td>${plW(E)}</td><td>${sts.length ? plW(net) : "-"}</td><td>${sts.length ? plSign(net - eS) : "-"}</td><td>${cov >= 0.999 ? `<span class="pl-ok">확정</span>` : cov > 0 ? `<span class="pl-part">일부 ${Math.round(cov * 100)}%</span>` : `<span class="pl-wait">정산 전</span>`}</td><td><button type="button" class="btn sm" data-pl="stAdd" data-ch="${esc(ch)}">정산 입력</button></td></tr>`; }).join("");
  const list = P.st.slice().sort((x, y) => (x.b < y.b ? 1 : -1)).slice(0, 60).map((s) => { const now = plSnap(s.a, s.b, s.ch), chg = now.rv !== s.exp.rv || now.cogs !== s.exp.cogs || now.n !== s.exp.n, diff = s.net - s.exp.E;
    return `<tr><td class="pl-k">${esc(s.ch)}</td><td>${shortToFull(s.a)} ~ ${shortToFull(s.b)}</td><td>${plW(s.exp.E)}</td><td><b>${plW(s.net)}</b></td><td>${plSign(diff)}</td><td>${plW(s.exp.fee)} → ${plW(s.fee)}</td><td>${s.ref ? plW(s.ref) : "-"}</td><td>${plW(s.exp.op)} → <b>${plSign(s.exp.op + diff)}</b></td><td class="muted">${esc(s.src || "직접")}${chg ? `<br><span class="pl-chg" title="확정한 뒤 이 기간 주문이 바뀌었어요 (지금 계산 매출 ${plW(now.rv)}). 확정 손익은 확정할 때 값 그대로예요.">⚠ 확정 뒤 주문 바뀜</span>` : ""}</td><td><button type="button" class="btn sm" data-pl="stDel" data-id="${s.id}">확정 취소</button></td></tr>`; }).join("");
  return plBarHTML(false) + `<div class="card pad"><div class="pl-h"><h3 class="ttl">🛒 채널별 정산 상태 — ${esc(lab)}</h3><button type="button" class="btn sm primary" data-pl="stAdd">+ 정산 입력</button><button type="button" class="btn sm" data-pl="stXlsx">📤 정산 엑셀 올리기</button></div>
    <div class="muted pl-desc">예상 정산금액 = 매출 + 받은 택배비 − 할인 − 예상 수수료. 실제로 들어온 정산금액을 넣으면 <b>차액</b>과 <b>확정 영업이익</b>(예상 영업이익 + 차액)이 계산되고, 그 기간 손익이 그대로 잠겨요. 같은 채널·같은 기간은 두 번 정산할 수 없어요.</div>
    <div class="pl-tw"><table class="pl-t"><thead><tr><th>채널</th><th>예상 매출</th><th>예상 수수료</th><th>예상 정산금액</th><th>실제 정산</th><th>차액</th><th>상태</th><th></th></tr></thead><tbody>${rows || `<tr><td colspan="8" class="muted">이 기간 주문이 없어요</td></tr>`}</tbody></table></div></div>
    <div class="card pad"><h3 class="ttl">📋 확정한 정산 (예상 → 실제)</h3><div class="pl-tw"><table class="pl-t"><thead><tr><th>채널</th><th>기간</th><th>예상 정산</th><th>실제 정산</th><th>차액</th><th>수수료 예상→실제</th><th>환불·취소</th><th>영업이익 예상→확정</th><th>방법</th><th></th></tr></thead><tbody>${list || `<tr><td colspan="10" class="muted">아직 확정한 정산이 없어요</td></tr>`}</tbody></table></div></div>`;
}
// 🔎 주문별 근거
function plOrdersHTML() {
  const P = plCfg(), [a, b] = plRange(), q = PL.oq.trim().toLowerCase();
  const L = plCalc(a, b, PL.ch).filter((r) => !r.only && (!q || r.k.toLowerCase().includes(q) || String(r.c || "").toLowerCase().includes(q))).sort((x, y) => (x.d === y.d ? (plT(y.o) - plT(x.o)) : x.d < y.d ? 1 : -1));
  const per = 100, pg = Math.min(PL.page, Math.max(0, Math.ceil(L.length / per) - 1)), shown = L.slice(pg * per, pg * per + per);
  const rows = shown.map((r) => { const lock = plCov(P, r.ch, r.d); return `<tr><td>${esc(r.d.slice(3))}</td><td>${esc(r.c || "")}</td><td>${esc(r.ch)}</td><td class="pl-k">${esc(r.k)} × ${r.q}</td><td>${plW(r.rv)}</td><td>${plW(r.cogs)}<br><small class="muted">${esc(r.how)}</small></td><td>${plW(r.fee + r.fixFee)}<br><small class="muted">${esc(r.feeHow)}</small></td><td>${plW(r.ship - r.shipIn + r.disc)}</td><td><b>${plSign(r.op)}</b></td><td>${lock ? `<span class="pl-ok" title="정산 확정된 기간이라 바꿀 수 없어요">🔒 확정</span>` : `<button type="button" class="btn sm" data-pl="fix" data-id="${esc(r.o.id)}">✏${r.fx ? " 고침" : ""}</button>`}</td></tr>`; }).join("");
  return plBarHTML(true) + `<div class="card pad"><div class="pl-h"><h3 class="ttl">🔎 주문별 계산 근거</h3><input class="inp pl-q" id="plOQ" placeholder="상품·고객 찾기" value="${esc(PL.oq)}"></div>
    <div class="muted pl-desc">주문 한 줄마다 매입원가·수수료를 <b>무엇으로 계산했는지</b> 보여 줘요. 실제 매입가·수수료가 다르면 ✏로 고쳐요(고친 기록은 🕘 수정 이력에 남아요). 정산 확정된 주문은 🔒 잠겨요. 택배·포장 = 묶음 택배·포장비 − 받은 택배비 + 할인을 상품 금액 비율로 나눈 몫.</div>
    <div class="pl-tw"><table class="pl-t"><thead><tr><th>날짜</th><th>고객</th><th>채널</th><th>상품</th><th>매출</th><th>매입원가</th><th>수수료</th><th>택배·포장</th><th>예상 이익</th><th></th></tr></thead><tbody>${rows || `<tr><td colspan="10" class="muted">이 기간 주문이 없어요</td></tr>`}</tbody></table></div>
    ${L.length > per ? `<div class="pl-pg"><button type="button" class="btn sm" data-pl="pg" data-v="${pg - 1}" ${pg ? "" : "disabled"}>‹ 이전</button><span class="muted">${pg + 1} / ${Math.ceil(L.length / per)} (${L.length}줄)</span><button type="button" class="btn sm" data-pl="pg" data-v="${pg + 1}" ${(pg + 1) * per < L.length ? "" : "disabled"}>다음 ›</button></div>` : ""}</div>`;
}
function plLogHTML() {
  const P = plCfg();
  return `<div class="card pad"><h3 class="ttl">🕘 수정 이력 (최근 500개)</h3><div class="muted pl-desc">마진·매입가·수수료·비용·정산을 바꾼 때와 사람이 모두 남아요. 지난 주문은 바꾼 시각 전 값으로 계산돼요.</div>
    <div class="pl-log">${P.log.map((l) => `<div><span class="muted">${new Date(l[0]).toLocaleString("ko-KR", { dateStyle: "short", timeStyle: "short" })}</span> <b>${esc(l[1] || "")}</b> ${esc(l[2])}</div>`).join("") || `<div class="muted">아직 없어요</div>`}</div></div>`;
}
// ---------- 눌렀을 때 ----------
function plChange(e) {
  const t = e.target;
  if (t.id === "plCh") { PL.ch = t.value; PL.page = 0; plPaint(); }
  else if (t.id === "plA" || t.id === "plB") { const [a, b] = plRange(); PL.a = fullToShort($("#plA").value) || a; PL.b = fullToShort($("#plB").value) || b; PL.page = 0; plPaint(); }
  else if (t.id === "plNoSup") { PL.noSup = t.checked; plPaint(); }
  else if (t.id === "plCkAll") { $("#plRoot").querySelectorAll(".pl-ck").forEach((c) => { c.checked = t.checked; }); }
  else if (t.classList.contains("pl-in")) { const tr = t.closest("tr"); if (tr) tr.classList.add("pl-dirty"); }
}
async function plClick(e) {
  const tb = e.target.closest("[data-plt]"); if (tb) { PL.tab = tb.dataset.plt; PL.page = 0; plPaint(); $("#plRoot .fv-body").scrollTop = 0; return; }
  const b = e.target.closest("[data-pl]"); if (!b) return; const k = b.dataset.pl;
  if (k === "close") return plClose();
  if (k === "help") { plClose(); openHelp("pl"); return; }
  if (k === "per") { PL.per = b.dataset.v; if (PL.per === "c" && !PL.a) { const t = plToday(); PL.a = plShift(t, -29); PL.b = t; } PL.page = 0; return plPaint(); }
  if (k === "by") { PL.by = b.dataset.v; return plPaint(); }
  if (k === "sort") { PL.sort = b.dataset.v; return plPaint(); }
  if (k === "more") { PL.more = !PL.more; return plPaint(); }
  if (k === "pg") { PL.page = Math.max(0, Number(b.dataset.v) || 0); plPaint(); $("#plRoot .fv-body").scrollTop = 0; return; }
  if (k === "xlsx") return plXlsx();
  if (k === "supAdd" || k === "supEdit") return plSupEdit(b.dataset.s || "");
  if (k === "supDel") { const s = b.dataset.s, P = plCfg(); if (Object.values(P.prod).some((p) => p && (p.s === s || (p.sh || []).some((e) => e[1] === s)))) { toast("이 업체로 정한(정했던) 상품이 있어 지울 수 없어요 — 지난 주문 손익 보존", "warn"); return; } if (!(await modal({ title: `${s} 업체를 지울까요?`, okText: "지우기", danger: true }))) return; const sup = { ...P.sup }; delete sup[s]; return plSave({ sup }, `업체 지움: ${s}`); }
  if (k === "bulk") { const s = $("#plBulkS").value, ks = [...$("#plRoot").querySelectorAll(".pl-ck:checked")].map((c) => c.closest("tr").dataset.k); if (!ks.length) { toast("상품을 먼저 체크해 주세요", "warn"); return; } const P = plCfg(), prod = { ...P.prod }, now = Date.now(); ks.forEach((kk) => { prod[kk] = plSetSup(prod[kk] || {}, s, now); }); await plSave({ prod }, `상품 ${ks.length}개 업체 → ${s || "없음"} (${ks.slice(0, 5).join(", ")}${ks.length > 5 ? " 외" : ""})`); toast(`상품 ${ks.length}개의 업체를 정했어요`); return; }
  if (k === "saveProd") return plSaveProd();
  if (k === "saveBase") { const c = plN($("#plCard").value), s = Math.round(plN($("#plShip").value)), p = Math.round(plN($("#plPack").value)); if (c < 0 || c > 30) { toast("카드 수수료는 0~30% 사이로 넣어 주세요", "warn"); return; } await patchConfig({ cardFee: c, shipFee: s, packFee: p }); await plSync(); toast("기본 비용을 저장했어요 · 지금부터 들어오는 주문에 적용돼요"); return; }
  if (k === "ruleAdd" || k === "ruleEdit") return plRuleEdit(b.dataset.id || "");
  if (k === "ruleEnd") { const P = plCfg(), r = P.ch.find((x) => x.id === b.dataset.id); if (!r) return; const t = plToday(), y = plShift(t, -1); if (!(await modal({ title: `${r.ch} 수수료 ${r.rate}%를 끝낼까요?`, message: r.from && r.from >= t ? "아직 시작 전이라 지워져요." : `${shortToFull(y)}까지만 적용되고, 오늘 주문부터는 이 수수료가 빠져요.`, okText: "끝내기", danger: true }))) return; const ch = r.from && r.from >= t ? P.ch.filter((x) => x.id !== r.id) : P.ch.map((x) => (x.id === r.id ? { ...x, to: y } : x)); return plSave({ ch }, `${r.ch} 수수료 ${r.rate}% 끝냄`); }
  if (k === "expAdd") return plExpAdd();
  if (k === "expDel") { const P = plCfg(), x = P.exp.find((v) => v.id === b.dataset.id); if (!x) return; if (!(await modal({ title: "이 비용을 지울까요?", message: `${shortToFull(x.d)} · ${x.k} · ${won(x.amt)}`, okText: "지우기", danger: true }))) return; return plSave({ exp: P.exp.filter((v) => v.id !== x.id) }, `비용 지움: ${shortToFull(x.d)} ${x.k} ${won(x.amt)} ${x.m || ""}`); }
  if (k === "stAdd") return plStAdd(b.dataset.ch || "");
  if (k === "stXlsx") return plStXlsx();
  if (k === "stDel") { const P = plCfg(), s = P.st.find((x) => x.id === b.dataset.id); if (!s) return; if (!(await modal({ title: "이 정산 확정을 취소할까요?", message: `${s.ch} · ${shortToFull(s.a)} ~ ${shortToFull(s.b)} · 정산 ${won(s.net)}\n취소하면 그 기간이 다시 「예상」으로 돌아가요. (엑셀로 넣은 줄은 다시 올릴 수 있어요)`, okText: "확정 취소", danger: true }))) return; const rm = new Set(s.rows || []); return plSave({ st: P.st.filter((x) => x.id !== s.id), seen: P.seen.filter((h) => !rm.has(h)) }, `정산 확정 취소: ${s.ch} ${s.a}~${s.b} ${won(s.net)}`); }
  if (k === "fix") return plFix(b.dataset.id);
}
async function plSupEdit(name) {
  const P = plCfg(), e = name ? plAt(P.sup[name], Date.now()) : null;
  const v = await modal({ title: name ? `${name} 마진 바꾸기` : "업체(매입처) 추가", okText: "저장",
    bodyHTML: `<div class="pl-form col">${name ? "" : `<label>업체 이름<input class="inp" id="plSN" placeholder="예) 동대문 ○○상회"></label>`}<label>기준<select class="inp" id="plSM"><option value="m" ${!e || e[2] !== "u" ? "selected" : ""}>판매가 기준 마진 (판매가의 몇 %가 이익)</option><option value="u" ${e && e[2] === "u" ? "selected" : ""}>매입가 기준 가산 (매입가에 몇 % 붙여 팜)</option></select></label><label>마진율 %<input class="inp" id="plSR" inputmode="decimal" value="${e ? e[1] : ""}" placeholder="예) 30"></label><div class="muted" style="font-size:12px">${name ? "저장하면 지금부터 들어오는 주문에 적용돼요. 지난 주문은 예전 마진 그대로예요." : "처음 넣는 마진은 지난 주문에도 적용돼요(그 전엔 정보가 없었으니까요)."}</div></div>`,
    onMount: () => setTimeout(() => { const i = $("#plSN") || $("#plSR"); if (i) i.focus(); }, 40),
    validate: () => { const n = name || ($("#plSN").value || "").trim(), r = plN($("#plSR").value); if (!n) { $("#plSN").focus(); return false; } if (!name && P.sup[n]) { toast("같은 이름의 업체가 있어요", "warn"); return false; } if (!(r >= 0 && r < (($("#plSM").value === "u") ? 1000 : 100))) { $("#plSR").focus(); return false; } return { n, r, m: $("#plSM").value }; } });
  if (!v) return;
  const sup = { ...P.sup }, h = sup[v.n] || []; if (h.length) { const l = h[h.length - 1]; if (l[1] === v.r && l[2] === v.m) return; }
  sup[v.n] = [...h, [h.length ? Date.now() : 0, v.r, v.m]];
  await plSave({ sup }, `업체 ${v.n} ${plModeTxt(v.m)} ${v.r}%${h.length ? ` (예전 ${h[h.length - 1][1]}%, 새 주문부터)` : " 추가"}`); toast(`${v.n} 업체 마진을 저장했어요`);
}
async function plSaveProd() {
  const P = plCfg(), prod = { ...P.prod }, now = Date.now(), costs = [], msg = []; let n = 0;
  for (const tr of $("#plRoot").querySelectorAll("tr.pl-dirty")) {
    const k = tr.dataset.k, s = tr.querySelector('[data-f="s"]').value, rs = tr.querySelector('[data-f="r"]').value.trim(), m = tr.querySelector('[data-f="m"]').value, cs = tr.querySelector('[data-f="c"]').value.trim();
    const cur = prod[k] || {}, h = Array.isArray(cur.h) ? cur.h : [], last = h.length ? h[h.length - 1] : null, nx = plSetSup(cur, s, now);
    if (rs === "") { if (last && last[1] != null) { nx.h = [...h, [now, null, m]]; msg.push(`${k} 개별 마진 없앰`); } }
    else { const r = plN(rs); if (!(r >= 0 && r < (m === "u" ? 1000 : 100))) { toast(`${k}: 마진율을 확인해 주세요`, "warn"); return; } if (!last || last[1] !== r || last[2] !== m) { nx.h = [...h, [h.length ? now : 0, r, m]]; msg.push(`${k} ${r}%${m === "u" ? "(가산)" : ""}`); } }
    if ((cur.s || "") !== s) msg.push(`${k} 업체→${s || "없음"}`);
    prod[k] = nx; n++;
    const oc = (S.costs || {})[k]; if (cs !== "" && Math.round(plN(cs)) !== Math.round(oc ?? -1)) { costs.push([k, Math.round(plN(cs))]); msg.push(`${k} 매입가 ${won(Math.round(plN(cs)))}`); }
  }
  if (!n) { toast("바꾼 것이 없어요"); return; }
  if (costs.length) await api.setCosts(costs);
  await plSave({ prod }, msg.length ? `상품 마진 저장 (새 주문부터): ${msg.slice(0, 8).join(", ")}${msg.length > 8 ? ` 외 ${msg.length - 8}` : ""}` : "");
  $("#plRoot").querySelectorAll("tr.pl-dirty").forEach((tr) => tr.classList.remove("pl-dirty")); $("#plBody").__html = ""; plPaint();
  toast(`상품 ${n}개를 저장했어요 · 지금부터 들어오는 주문에 적용돼요`);
}
async function plRuleEdit(id) {
  const P = plCfg(), r = id ? P.ch.find((x) => x.id === id) : null, t = plToday();
  const v = await modal({ title: r ? `${r.ch} 수수료 바꾸기` : "채널 수수료 추가", okText: "저장",
    bodyHTML: `<div class="pl-form col"><label>판매 채널<input class="inp" id="plRC" list="plRCL" value="${esc(r ? r.ch : "")}" ${r ? "disabled" : ""} placeholder="예) 스마트스토어"><datalist id="plRCL">${chList().map((c) => `<option>${esc(c)}</option>`).join("")}</datalist></label>
      <label>수수료율 %<input class="inp" id="plRR" inputmode="decimal" value="${r ? r.rate : ""}" placeholder="예) 5.5"></label><label>건당 고정 수수료 (원, 없으면 0)<input class="inp" id="plRF" inputmode="numeric" value="${r ? r.fix || 0 : 0}"></label>
      <label>결제 조건<select class="inp" id="plRP"><option value="all">전체</option><option value="card" ${r && r.pay === "card" ? "selected" : ""}>카드 결제만</option><option value="bank" ${r && r.pay === "bank" ? "selected" : ""}>계좌 입금만</option></select></label>
      <label>시작일 (비우면 처음부터)<input type="date" class="inp" id="plRA" value="${r ? (r.from && r.from > t ? shortToFull(r.from) : shortToFull(t)) : ""}"></label><label>종료일 (비우면 계속)<input type="date" class="inp" id="plRB" value="${r && r.to ? shortToFull(r.to) : ""}"></label>
      <div class="muted" style="font-size:12px">채널 이름은 주문의 「판매채널」과 똑같이 써요 (지금 채널: ${chList().map(esc).join(", ")}).${r ? " 바꾸면 어제까지는 예전 수수료, 시작일부터 새 수수료로 나눠 저장돼요." : ""}</div></div>`,
    validate: () => { const ch = (r ? r.ch : $("#plRC").value || "").trim(), rate = plN($("#plRR").value), fix = Math.round(plN($("#plRF").value)); if (!ch) { $("#plRC").focus(); return false; } if (!(rate >= 0 && rate <= 50)) { $("#plRR").focus(); return false; } const from = fullToShort($("#plRA").value), to = fullToShort($("#plRB").value); if (from && to && to < from) { toast("종료일이 시작일보다 빨라요", "warn"); return false; } return { ch, rate, fix, pay: $("#plRP").value, from, to }; } });
  if (!v) return;
  let ch = P.ch.slice(), msg;
  if (r && (!r.from || r.from < (v.from || t))) { const cut = v.from || t; ch = ch.map((x) => (x.id === r.id ? { ...x, to: plShift(cut, -1) } : x)); ch.push({ id: plId(), ch: v.ch, rate: v.rate, fix: v.fix, pay: v.pay, from: cut, to: v.to }); msg = `${v.ch} 수수료 ${r.rate}% → ${v.rate}% (${shortToFull(cut)}부터)`; }
  else if (r) { ch = ch.map((x) => (x.id === r.id ? { ...x, ...v } : x)); msg = `${v.ch} 수수료 바꿈(시작 전) ${v.rate}%`; }
  else { ch.push({ id: plId(), ...v }); msg = `${v.ch} 수수료 ${v.rate}%${v.fix ? ` + ${v.fix}원/건` : ""} 추가 (${v.from ? shortToFull(v.from) : "처음"} ~ ${v.to ? shortToFull(v.to) : "계속"})`; }
  await plSave({ ch }, msg); toast("채널 수수료를 저장했어요");
}
async function plExpAdd() {
  const v = await modal({ title: "비용 넣기", okText: "저장",
    bodyHTML: `<div class="pl-form col"><label>날짜<input type="date" class="inp" id="plED" value="${shortToFull(plToday())}"></label><label>종류<select class="inp" id="plEK">${PL_K.map((k) => `<option>${k}</option>`).join("")}</select></label><label>채널<select class="inp" id="plEC"><option value="">전체 (채널 구분 없음)</option>${chList().map((c) => `<option>${esc(c)}</option>`).join("")}</select></label><label>금액 (원)<input class="inp" id="plEA" inputmode="numeric" placeholder="예) 50000"></label><label>메모<input class="inp" id="plEM" placeholder="예) 인스타 광고 12월"></label></div>`,
    onMount: () => setTimeout(() => $("#plEA") && $("#plEA").focus(), 40),
    validate: () => { const a = Math.round(plN($("#plEA").value)), d = fullToShort($("#plED").value); if (!(a > 0)) { $("#plEA").focus(); return false; } if (!d) return false; return { id: plId(), d, k: $("#plEK").value, ch: $("#plEC").value, amt: a, m: $("#plEM").value.trim() }; } });
  if (!v) return; const P = plCfg();
  await plSave({ exp: [...P.exp, v] }, `비용 추가: ${shortToFull(v.d)} ${v.k} ${v.ch || "전체"} ${won(v.amt)} ${v.m}`); toast(`${v.k} ${won(v.amt)}을 넣었어요`);
}
async function plFix(id) {
  const o = S.orders.find((x) => x.id === id); if (!o) return; const P = plCfg(), fx = P.fix[id] || {}, [a, b] = plRange();
  const r = plCalc(o.date, o.date, chOf(o)).find((x) => x.o && x.o.id === id); if (!r) return;
  if (plCov(P, r.ch, r.d)) { toast("정산 확정된 기간이라 바꿀 수 없어요", "warn"); return; }
  const autoC = plCostOf(P, r.k, r.up, plT(o), null);
  const v = await modal({ title: `${o.customerName} · ${r.k} × ${r.q}`, okText: "저장",
    bodyHTML: `<div class="pl-form col"><label>매입가 (1개, 비우면 자동: ${plW(autoC.uc)} · ${esc(autoC.how)})<input class="inp" id="plFC" inputmode="numeric" value="${fx.c != null ? fx.c : ""}"></label><label>수수료 (이 주문 전체, 비우면 자동)<input class="inp" id="plFF" inputmode="numeric" value="${fx.f != null ? fx.f : ""}"></label><div class="muted" style="font-size:12px">고친 값은 이 주문에만 적용되고 🕘 수정 이력에 남아요.</div></div>`,
    validate: () => ({ c: $("#plFC").value.trim(), f: $("#plFF").value.trim() }) });
  if (!v) return; const fix = { ...P.fix };
  if (v.c === "" && v.f === "") delete fix[id]; else fix[id] = { ...(v.c !== "" ? { c: Math.round(plN(v.c)) } : {}), ...(v.f !== "" ? { f: Math.round(plN(v.f)) } : {}), at: Date.now(), by: S.loginId || "" };
  await plSave({ fix }, `주문 손익 고침: ${o.date} ${o.customerName} ${r.k} — 매입가 ${v.c === "" ? "자동" : won(Math.round(plN(v.c)))}, 수수료 ${v.f === "" ? "자동" : won(Math.round(plN(v.f)))}`);
}
// 정산 입력 (직접)
async function plStAdd(ch0) {
  const P = plCfg(), [a0, b0] = plRange(), ch1 = ch0 || chList()[0];
  const calc = (ch, a, b) => plSnap(a, b, ch);
  const v = await modal({ title: "정산 입력 · 확정", okText: "확정",
    bodyHTML: `<div class="pl-form col"><label>판매 채널<select class="inp" id="plTC">${[...new Set([...chList(), ch1])].map((c) => `<option ${c === ch1 ? "selected" : ""}>${esc(c)}</option>`).join("")}</select></label><div class="row" style="gap:6px"><label style="flex:1">시작일<input type="date" class="inp" id="plTA" value="${shortToFull(a0)}"></label><label style="flex:1">종료일<input type="date" class="inp" id="plTB" value="${shortToFull(b0)}"></label></div>
      <div class="pl-expbox" id="plTX"></div>
      <label>판매금액 (정산서의 총 판매·결제 금액)<input class="inp" id="plTG" inputmode="numeric"></label><label>실제 수수료<input class="inp" id="plTF" inputmode="numeric" value="0"></label><label>환불·취소 금액 (부분 환불 포함)<input class="inp" id="plTR" inputmode="numeric" value="0"></label><label>실제 정산금액 (통장에 들어온 돈)<input class="inp" id="plTN" inputmode="numeric"></label><label>메모<input class="inp" id="plTM" placeholder="예) 12월 1차 정산"></label></div>`,
    onMount: (root) => { const g = () => fullToShort($("#plTA").value), h = () => fullToShort($("#plTB").value);
      const upd = (fill) => { const s = calc($("#plTC").value, g(), h()), ov = P.st.filter((x) => plOver(x, $("#plTC").value, g(), h()));
        $("#plTX").innerHTML = `예상: 매출 <b>${plW(s.rv)}</b> · 수수료 ${plW(s.fee)} · 정산 예상 <b>${plW(s.E)}</b> · 주문 ${s.n}줄${ov.length ? `<div class="pl-warn">⚠ 이 기간과 겹치는 정산이 이미 있어요 (${ov.map((x) => `${shortToFull(x.a)}~${shortToFull(x.b)}`).join(", ")}) — 겹치지 않게 기간을 바꿔요</div>` : ""}`;
        if (fill) { $("#plTG").value = Math.round(s.rv + s.shipIn - s.disc); $("#plTF").value = Math.round(s.fee); $("#plTN").value = Math.round(s.E); } };
      const net = () => { $("#plTN").value = Math.round(plN($("#plTG").value) - plN($("#plTF").value) - plN($("#plTR").value)); };
      ["plTC", "plTA", "plTB"].forEach((i) => root.querySelector("#" + i).addEventListener("change", () => upd(true))); ["plTG", "plTF", "plTR"].forEach((i) => root.querySelector("#" + i).addEventListener("input", net)); upd(true); },
    validate: () => { const ch = $("#plTC").value, a = fullToShort($("#plTA").value), b = fullToShort($("#plTB").value); if (!a || !b || b < a) { toast("기간을 확인해 주세요", "warn"); return false; } if (plCfg().st.some((x) => plOver(x, ch, a, b))) { toast("이 채널은 이 기간에 이미 정산했어요 (중복 정산 막기)", "warn"); return false; } const net = Math.round(plN($("#plTN").value)); if (!$("#plTN").value.trim()) { $("#plTN").focus(); return false; } return { ch, a, b, gross: Math.round(plN($("#plTG").value)), fee: Math.round(plN($("#plTF").value)), ref: Math.round(plN($("#plTR").value)), net, m: $("#plTM").value.trim() }; } });
  if (!v) return; await plStSave(v, "직접 입력", []);
}
async function plStSave(v, src, rows) {
  const P = plCfg(); if (P.st.some((x) => plOver(x, v.ch, v.a, v.b))) { toast("이 채널은 이 기간에 이미 정산했어요 (중복 정산 막기)", "warn"); return; }
  const exp = plSnap(v.a, v.b, v.ch), s = { id: plId(), ...v, src, rows, at: Date.now(), by: S.loginId || "", exp };
  await plSave({ st: [...P.st, s], seen: [...P.seen, ...rows] }, `정산 확정: ${v.ch} ${v.a}~${v.b} 정산 ${won(v.net)} (예상 ${won(exp.E)}, 차액 ${won(v.net - exp.E)}) · ${src}`);
  toast(`✅ ${v.ch} 정산을 확정했어요 · 차액 ${won(v.net - exp.E)}`);
}
// 정산 엑셀 올리기 — 오픈마켓 정산서 (열 이름을 알아서 찾아요)
const PL_COL = { d: /정산일|지급일|구매확정일|주문일|결제일|날짜|일자|date/i, o: /주문번호|order/i, p: /상품명|품명|상품/i, g: /판매금액|결제금액|주문금액|상품금액|판매가|매출|총액|금액/i, f: /수수료|fee/i, n: /정산금액|정산예정|정산액|지급액|입금액|지급금액|settle/i, r: /환불|취소|반품/i };
function plDateOf(v) {
  if (typeof v === "number" && v > 30000 && v < 80000) { const d = new Date(Math.round((v - 25569) * 864e5)); return toShort(new Date(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate())); }
  const s = String(v || "").trim(), m = s.match(/(20\d{2})[.\-/년\s]*(\d{1,2})[.\-/월\s]*(\d{1,2})/) || s.match(/^(20\d{2})(\d{2})(\d{2})/); if (!m) return "";
  return `${m[1].slice(2)}-${String(m[2]).padStart(2, "0")}-${String(m[3]).padStart(2, "0")}`;
}
function plHash(s) { let h = 2166136261; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return (h >>> 0).toString(36); }
function plParse(rows, ch) {
  let hi = -1, map = null;
  for (let i = 0; i < Math.min(rows.length, 20); i++) { const r = rows[i].map((x) => String(x || "").replace(/\s/g, "")), m = {};
    r.forEach((h, j) => { if (!h) return; if (PL_COL.n.test(h)) { if (m.n == null) m.n = j; return; } if (PL_COL.f.test(h)) { (m.f = m.f || []).push(j); return; } if (PL_COL.r.test(h) && /금액|액/.test(h)) { (m.r = m.r || []).push(j); return; } if (PL_COL.d.test(h) && m.d == null) { m.d = j; return; } if (PL_COL.o.test(h) && m.o == null) { m.o = j; return; } if (PL_COL.g.test(h) && m.g == null) { m.g = j; return; } if (PL_COL.p.test(h) && m.p == null) m.p = j; });
    if ((m.n != null || m.g != null) && (m.d != null || m.o != null || m.f)) { hi = i; map = m; break; } }
  if (!map) return null;
  const out = [];
  rows.slice(hi + 1).forEach((r) => { const num = (j) => (j == null ? 0 : plN(r[j])), sum = (L) => (L || []).reduce((s, j) => s + Math.abs(plN(r[j])), 0);
    const d = map.d != null ? plDateOf(r[map.d]) : "", o = map.o != null ? String(r[map.o] || "").trim() : "", p = map.p != null ? String(r[map.p] || "").trim() : "";
    let g = num(map.g), f = sum(map.f), rf = sum(map.r), n = map.n != null ? num(map.n) : null;
    if (!g && !n && !f) return; if (/합계|총계|소계|total/i.test(r.join(" ")) && !o) return;
    if (n == null) n = g - f - rf; if (!g) g = n + f + rf;
    out.push({ d, o, p, g, f, r: rf, n, h: plHash([ch, o, d, p, g, n, f].join("|")) }); });
  return { rows: out, map };
}
async function plStXlsx() {
  if (!window.XLSX) { if (window.ohXLSX) ohXLSX(); toast("엑셀 도구를 준비하고 있어요. 2~3초 뒤 다시 눌러 주세요", "warn"); return; }
  const ch = await modal({ title: "📤 정산 엑셀 올리기", okText: "파일 고르기",
    bodyHTML: `<div class="pl-form col"><label>어느 채널 정산서인가요?<input class="inp" id="plXC" list="plXCL" value="${esc(PL.ch || chList()[0])}"><datalist id="plXCL">${chList().map((c) => `<option>${esc(c)}</option>`).join("")}</datalist></label><div class="muted" style="font-size:12px">오픈마켓·스마트스토어 정산 엑셀(xlsx·csv)을 그대로 올려요. 「정산일/주문일 · 주문번호 · 상품명 · 판매금액 · 수수료 · 정산금액 · 환불」 열을 알아서 찾아요. 이미 정산한 줄은 자동으로 빠져요(중복 정산 막기).</div></div>`,
    validate: () => { const v = ($("#plXC").value || "").trim(); if (!v) { $("#plXC").focus(); return false; } return v; } });
  if (!ch) return;
  const inp = document.createElement("input"); inp.type = "file"; inp.accept = ".xlsx,.xls,.csv";
  inp.onchange = async () => { const file = inp.files && inp.files[0]; if (!file) return;
    try { const buf = await file.arrayBuffer(); let wb;
      if (/\.csv$/i.test(file.name)) { let txt = new TextDecoder("utf-8").decode(buf); if (txt.includes("\ufffd")) { try { txt = new TextDecoder("euc-kr").decode(buf); } catch (e2) {} } wb = XLSX.read(txt.replace(/^\ufeff/, ""), { type: "string" }); }   // 한글 csv (UTF-8 · EUC-KR)
      else wb = XLSX.read(buf, { type: "array" });
      const rows = XLSX.utils.sheet_to_json(wb.Sheets[wb.SheetNames[0]], { header: 1, defval: "" }), R = plParse(rows, ch);
      if (!R || !R.rows.length) { toast("정산 열(정산금액·판매금액 등)을 찾지 못했어요. 열 이름을 확인해 주세요", "err", 5000); return; }
      const P = plCfg(), seen = new Set(P.seen), fresh = R.rows.filter((x) => !seen.has(x.h)), dup = R.rows.length - fresh.length, uniq = []; const hs = new Set(); fresh.forEach((x) => { if (!hs.has(x.h)) { hs.add(x.h); uniq.push(x); } });
      if (!uniq.length) { toast(`이 파일의 ${R.rows.length}줄은 모두 이미 정산했어요 (중복 정산 막기)`, "warn", 5000); return; }
      const ds = uniq.map((x) => x.d).filter(Boolean).sort(), [a0, b0] = plRange(), a = ds[0] || a0, b = ds[ds.length - 1] || b0, sum = (f) => uniq.reduce((s, x) => s + x[f], 0);
      const ov = P.st.filter((x) => plOver(x, ch, a, b)), exp = plSnap(a, b, ch), net = Math.round(sum("n"));
      const ok = await modal({ title: `${ch} 정산 엑셀 확인`, okText: ov.length ? "닫기" : "확정", bodyHTML: `<div class="pl-expbox">파일 <b>${esc(file.name)}</b> · ${uniq.length}줄${dup ? ` <span class="muted">(이미 정산한 ${dup}줄 뺌)</span>` : ""}<br>기간 <b>${shortToFull(a)} ~ ${shortToFull(b)}</b><br>판매금액 ${plW(sum("g"))} · 수수료 ${plW(sum("f"))} · 환불·취소 ${plW(sum("r"))}<br>실제 정산금액 <b>${plW(net)}</b><br><span class="muted">예상 정산 ${plW(exp.E)} · 예상 수수료 ${plW(exp.fee)}</span> → 차액 <b>${plSign(net - exp.E)}</b>${ov.length ? `<div class="pl-warn">⚠ 이 기간과 겹치는 정산이 이미 있어요 (${ov.map((x) => `${shortToFull(x.a)}~${shortToFull(x.b)}`).join(", ")}). 겹치는 정산을 먼저 「확정 취소」하거나 기간이 겹치지 않는 파일을 올려 주세요.</div>` : ""}</div>` });
      if (!ok || ov.length) return;
      await plStSave({ ch, a, b, gross: Math.round(sum("g")), fee: Math.round(sum("f")), ref: Math.round(sum("r")), net, m: "" }, `엑셀: ${file.name.slice(0, 40)}`, uniq.map((x) => x.h));
    } catch (err) { console.error(err); toast("엑셀을 읽지 못했어요: " + (err.message || err), "err"); } };
  inp.click();
}
// 📥 손익 엑셀
function plXlsx() {
  if (!window.XLSX) { if (window.ohXLSX) ohXLSX(); toast("엑셀 도구를 준비하고 있어요. 2~3초 뒤 다시 눌러 주세요", "warn"); return; }
  const [a, b, lab] = plRange(), R = plPeriod(a, b, PL.ch), r0 = (v) => Math.round(v || 0), row = (x, k) => ({ [k]: x.k, 매출: r0(x.rv), 매입원가: r0(x.cogs), 매출총이익: r0(x.gp), "마진%": x.m, 수수료: r0(x.fee), "택배·포장": r0(x.ship - x.shipIn + x.disc), 영업이익: r0(x.op2 ?? x.op), 순이익: r0(x.net ?? x.op) });
  const wb = XLSX.utils.book_new(), add = (n, L) => XLSX.utils.book_append_sheet(wb, XLSX.utils.json_to_sheet(L.length ? L : [{ 내용: "없음" }]), n);
  add("요약", [{ 기간: `${shortToFull(a)} ~ ${shortToFull(b)}`, 채널: PL.ch || "전체", 매출: r0(R.T.rv), 매입원가: r0(R.T.cogs), 매출총이익: r0(R.T.gp), 수수료: r0(R.T.fee), "택배·포장": r0(R.T.ship - R.T.shipIn + R.T.disc), "광고비 등": r0(R.T.opx), 예상영업이익: r0(R.T.op2), 기타비용: r0(R.T.etc), 환불: r0(R.T.ref), 예상순이익: r0(R.T.net), "수익률%": R.T.nm }]);
  add("일별", [...plAgg(R.lines, (r) => r.d).values()].sort((x, y) => (x.k < y.k ? -1 : 1)).map((x) => row(plFin(x), "날짜")));
  add("업체별", [...plAgg(R.lines.filter((r) => !r.only), (r) => r.sup || "(업체 안 정함)").values()].map((x) => row(plFin(x), "업체")));
  add("채널별", [...plAgg(R.lines, (r) => r.ch).values()].map((x) => row(plFin(x), "채널")));
  add("상품별", [...plAgg(R.lines.filter((r) => !r.only), (r) => r.k).values()].map((x) => row(plFin(x), "상품")));
  add("주문별 근거", R.lines.filter((r) => !r.only).map((r) => ({ 날짜: shortToFull(r.d), 고객: r.c, 채널: r.ch, 상품: r.k, 수량: r.q, 매출: r0(r.rv), 매입원가: r0(r.cogs), 매입가근거: r.how, 수수료: r0(r.fee + r.fixFee), 수수료근거: r.feeHow, "택배·포장": r0(r.ship - r.shipIn + r.disc), 예상이익: r0(r.op), 확정: plCov(R.P, r.ch, r.d) ? "확정" : "" })));
  add("정산", R.P.st.map((s) => ({ 채널: s.ch, 시작: shortToFull(s.a), 끝: shortToFull(s.b), 예상정산: s.exp.E, 실제정산: s.net, 차액: s.net - s.exp.E, 예상수수료: s.exp.fee, 실제수수료: s.fee, 환불: s.ref, 예상영업이익: s.exp.op, 확정영업이익: s.exp.op + s.net - s.exp.E, 방법: s.src })));
  XLSX.writeFile(wb, `손익_${lab.replace(/[^0-9가-힣~ -]/g, "")}_${shortToFull(a)}_${shortToFull(b)}.xlsx`);
}
// 화면 스타일 (이 기능만)
(function plCss() {
  const s = document.createElement("style"); s.id = "plCss";
  s.textContent = `#plRoot.fv{position:fixed;inset:0;z-index:80;background:var(--bg);display:flex;flex-direction:column}#plRoot.fv.hide{display:none}
#plRoot .fv-bar{display:flex;align-items:center;gap:6px;flex-wrap:wrap;padding:9px 14px;background:var(--card);border-bottom:1px solid var(--border)}#plRoot .fv-ttl{font-size:16px}#plRoot .fv-sub{font-size:12px}
#plRoot .fv-tabs{display:flex;gap:4px;padding:8px 14px 0;background:var(--card);border-bottom:1px solid var(--border);overflow-x:auto}#plRoot .fv-tabs button{font:inherit;font-size:13.5px;font-weight:600;padding:8px 14px;border:0;border-bottom:3px solid transparent;background:transparent;color:var(--muted);cursor:pointer;white-space:nowrap}#plRoot .fv-tabs button.on{color:var(--text);border-bottom-color:var(--primary)}
#plRoot .fv-body{flex:1;overflow:auto;padding:0 0 60px;-webkit-overflow-scrolling:touch}#plRoot .linkbtn{background:none;border:none;padding:0;color:inherit;font:inherit;cursor:pointer;text-decoration:underline dotted;text-underline-offset:3px}
.pl-up{color:var(--success,#1f9d6b);font-weight:700}.pl-dn{color:var(--danger,#d63031);font-weight:700}
#plRoot .fv-in{max-width:1280px;margin:0 auto;padding:12px;display:flex;flex-direction:column;gap:12px}
#plRoot .card.pad{padding:14px}#plRoot .ttl{font-size:15px;margin:0}
.pl-per{display:flex;flex-wrap:wrap;gap:6px;align-items:center}.pl-chip{font:inherit;font-size:13px;padding:6px 11px;border-radius:999px;border:1px solid var(--border);background:var(--card);color:var(--text);cursor:pointer}.pl-chip.on{background:var(--primary);border-color:var(--primary);color:#fff;font-weight:700}
.pl-d{width:auto;min-width:130px}.pl-sel{width:auto;min-width:120px}.pl-rg{font-size:12px}
.pl-tiles{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));grid-auto-rows:1fr;gap:10px;align-items:stretch}@media(max-width:1100px){.pl-tiles{grid-template-columns:repeat(3,minmax(0,1fr))}}
.pl-tile{background:var(--card);border:1px solid var(--border);border-radius:12px;box-shadow:var(--shadow);padding:14px 16px;min-width:0;min-height:118px;box-sizing:border-box;display:flex;flex-direction:column}
.pl-tile .lab{font-size:12.5px;font-weight:600;color:var(--muted)}.pl-tile .val{font-size:21px;font-weight:800;letter-spacing:-.02em;margin-top:6px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.pl-tile .sub{font-size:11.5px;color:var(--muted);margin-top:auto;padding-top:6px;line-height:1.45}
.pl-h{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:8px}.pl-h .ttl{margin-right:auto}
.pl-seg{display:inline-flex;border:1px solid var(--border);border-radius:8px;overflow:hidden}.pl-seg button{font:inherit;font-size:12.5px;padding:5px 10px;border:0;background:var(--card);color:var(--muted);cursor:pointer}.pl-seg button.on{background:var(--primary);color:#fff;font-weight:700}
.pl-tw{overflow-x:auto;-webkit-overflow-scrolling:touch}.pl-t{width:100%;border-collapse:collapse;font-size:13px;font-variant-numeric:tabular-nums}.pl-t th{text-align:right;font-weight:600;color:var(--muted);font-size:12px;padding:6px 8px;border-bottom:1px solid var(--border);white-space:nowrap}.pl-t td{text-align:right;padding:6px 8px;border-bottom:1px solid var(--border);white-space:nowrap;vertical-align:top}.pl-t th:first-child,.pl-t td:first-child,.pl-t .pl-k{text-align:left}.pl-t td small{font-size:11px}.pl-t tr:hover td{background:var(--ck-hov,rgba(0,0,0,.03))}
.pl-k{max-width:240px;overflow:hidden;text-overflow:ellipsis}.pl-how{white-space:normal!important;min-width:160px;font-size:11.5px;text-align:left!important}
.pl-edit .inp{padding:5px 7px;font-size:13px;min-width:0}.pl-edit .pl-num{width:86px;text-align:right}.pl-edit select.inp{width:auto}.pl-edit tr.pl-dirty td{background:rgba(47,91,234,.07)}
.pl-2{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:12px}.pl-2>*{min-width:0}@media(max-width:1000px){.pl-2{grid-template-columns:minmax(0,1fr)}}
#plRoot .fv-in>*{min-width:0;width:100%;box-sizing:border-box;margin:0}#plRoot .card{max-width:none}
.pl-bars{display:flex;align-items:flex-end;gap:3px;height:150px;padding:6px 0;overflow-x:auto}.pl-bc{flex:1 0 18px;display:flex;flex-direction:column;align-items:center;height:100%}.pl-bw{flex:1;width:100%;display:flex;align-items:flex-end;justify-content:center;gap:2px}.pl-bc small{font-size:10px;color:var(--muted);white-space:nowrap}
i.pl-b1,i.pl-b2{display:inline-block;width:42%;max-width:16px;border-radius:3px 3px 0 0}i.pl-b1{background:#c7d4fb}i.pl-b2{background:#2f5bea}i.pl-b2.neg{background:#e5484d}
.pl-leg{display:flex;gap:12px;font-size:12px;color:var(--muted);margin:2px 0 8px}.pl-leg i{width:10px;height:10px;margin-right:4px;vertical-align:-1px;border-radius:2px}
.pl-note,.pl-warn{font-size:13px;padding:9px 12px;border-radius:10px;background:var(--ck-soft,#edf2ff);line-height:1.5}.pl-warn{background:#fff4e5;color:#8a4b00;margin-top:6px}
.pl-desc{font-size:12.5px;line-height:1.55;margin:0 0 8px}.pl-foot{font-size:12px;line-height:1.6}
.pl-ok,.pl-part,.pl-wait,.pl-chg{font-size:11.5px;font-weight:700;padding:2px 7px;border-radius:999px;background:#e6f6ec;color:#1a7f3c}.pl-part{background:#fff4e5;color:#8a4b00}.pl-wait{background:var(--ck-hov,#f2f4f7);color:var(--muted)}.pl-chg{background:#fdecec;color:#b42318;display:inline-block;margin-top:3px}
.pl-q{width:auto;min-width:160px}.pl-lb{font-size:12.5px;display:flex;align-items:center;gap:4px}.pl-bulk{display:flex;align-items:center;gap:6px;flex-wrap:wrap;font-size:12.5px;margin-bottom:8px}
.pl-save{position:sticky;bottom:0;padding:10px 0 2px;background:var(--card);display:flex;justify-content:flex-end}
.pl-form{display:flex;gap:10px;flex-wrap:wrap;align-items:flex-end}.pl-form label{display:flex;flex-direction:column;gap:4px;font-size:12px;color:var(--muted)}.pl-form.col{flex-direction:column;align-items:stretch}.pl-form .pl-num{width:120px}
.pl-kpis{display:flex;gap:14px;flex-wrap:wrap;font-size:13px;margin:8px 0}.pl-det{font-size:12.5px;margin-top:8px}.pl-det ul{margin:6px 0 0;padding-left:18px;line-height:1.6}
.pl-expbox{font-size:13px;line-height:1.7;padding:8px 10px;border-radius:8px;background:var(--ck-soft,#edf2ff)}.pl-log{display:flex;flex-direction:column;gap:6px;font-size:13px;line-height:1.5}.pl-pg{display:flex;align-items:center;justify-content:center;gap:10px;margin-top:10px}
@media(max-width:640px){#plRoot .fv-in{padding:8px}.pl-tiles{grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}.pl-tile{padding:11px 12px;min-height:104px}.pl-tile .val{font-size:17px}.pl-t{font-size:12px}.pl-q{min-width:0;flex:1}}`;
  document.head.appendChild(s);
})();
// 버튼 · 주소(#손익) · Esc
(function plBind() {
  const bp = document.getElementById("bPl"); if (bp) bp.addEventListener("click", () => plOpen());
  const byHash = () => { const h = decodeURIComponent(location.hash); if (h === "#손익" || h === "#pl") plOpen(); };
  window.addEventListener("hashchange", byHash); let n = 0; const iv = setInterval(() => { const app = document.getElementById("app"); if (app && !app.classList.contains("hide") && S.configLoaded) { clearInterval(iv); byHash(); } else if (++n > 120) clearInterval(iv); }, 500);
  document.addEventListener("keydown", (e) => { if (e.key !== "Escape" || document.querySelector(".overlay") || !PL.on) return; plClose(); });
  const r0 = render; render = function () { const x = r0.apply(this, arguments); if (PL.on) plSoon(); return x; };
})();
/* 📒 손익관리 끝 */
