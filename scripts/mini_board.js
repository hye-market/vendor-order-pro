/* ▣ 미니 현황창 (scripts/mini_board.py) — 혜 요청 2026-12-16 「혜마켓오더/오더혜 위젯」
   위쪽 「현황창」 버튼 → 오늘(주문 입력 날짜) 주문·고객·판매·입금·미입금·최근 주문을 작은 창으로
   - 컴퓨터(크롬·엣지): 다른 프로그램(방송 화면 등) 위에 늘 떠 있는 작은 창 (Document Picture-in-Picture)
   - 폰·태블릿·그 밖의 브라우저: 앱 화면 위에 떠 있는 작은 카드 (끌어서 옮기기, 위치·열림 기억)
   - 앱 아이콘 길게 누르기(설치한 앱) → 「현황창」「주문 작업」 바로 열기 (manifest shortcuts → #mini · #work)
   읽기만 해요 (표·칸 추가 없음). 1.5초마다 바뀐 것만 다시 그려요. */
(function () {
  if (window.__mb) return;
  const LS = "ohye-mini", POS = "ohye-mini-pos";
  const lsGet = (k) => { try { return localStorage.getItem(k); } catch (e) { return null; } };
  const lsSet = (k, v) => { try { if (v == null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch (e) {} };
  const pad = (n) => String(n).padStart(2, "0");
  const hm = (t) => { const x = new Date(t); return pad(x.getHours()) + ":" + pad(x.getMinutes()); };
  const todayShort = () => { const d = new Date(); return String(d.getFullYear()).slice(2) + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate()); };
  const extra = (o) => (typeof isExtra === "function" ? isExtra(o) : false);
  const DOW = "일월화수목금토";
  const dayLabel = (d) => { const p = String(d).split("-"); if (p.length !== 3) return d; const x = new Date(2000 + +p[0], +p[1] - 1, +p[2]); return `${+p[1]}월 ${+p[2]}일 (${DOW[x.getDay()]})`; };

  const CSS = `.mb-card{font:13px/1.45 Pretendard,-apple-system,"Apple SD Gothic Neo","Malgun Gothic",sans-serif;color:var(--text,#23241f);background:var(--card,#f8f8f5);box-sizing:border-box}
.mb-card *{box-sizing:border-box}
.mb-h{display:flex;align-items:center;gap:6px;padding:8px 10px;border-bottom:1px solid var(--line,#e6e6e0);user-select:none}
.mb-t{font-weight:700;font-size:12.5px;flex:1;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.mb-live{width:7px;height:7px;border-radius:50%;background:var(--success,#2e7a57);flex:none}
.mb-live.off{background:var(--muted,#999)}
.mb-x{border:0;background:transparent;color:var(--muted,#6b6c65);font:inherit;font-size:16px;line-height:1;padding:2px 4px;cursor:pointer}
.mb-b{padding:8px 10px 9px}
.mb-g{display:grid;grid-template-columns:1fr 1fr;gap:6px}
.mb-g>div{border:1px solid var(--line,#e6e6e0);border-radius:8px;padding:6px 8px;min-width:0}
.mb-g small{display:block;color:var(--muted,#6b6c65);font-size:11px}
.mb-g b{display:block;font-size:16px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-variant-numeric:tabular-nums}
.mb-g .w{grid-column:1/-1}
.mb-g .bad b{color:var(--danger,#b4402f)}
.mb-l{margin:8px 0 0;font-size:11.5px}
.mb-l h4{margin:0 0 3px;font-size:11px;color:var(--muted,#6b6c65);font-weight:600}
.mb-l div{display:flex;gap:6px;padding:2px 0;border-bottom:1px dashed var(--line,#e6e6e0)}
.mb-l div span:nth-child(2){flex:1;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.mb-l i{font-style:normal;color:var(--muted,#6b6c65);font-variant-numeric:tabular-nums}
.mb-f{margin-top:6px;font-size:10.5px;color:var(--muted,#6b6c65);display:flex;justify-content:space-between;gap:6px}
#mbFloat{position:fixed;z-index:9000;width:250px;border:1px solid var(--border,#d9d9d2);border-radius:12px;box-shadow:0 8px 28px rgba(0,0,0,.16);overflow:hidden}
#mbFloat .mb-h{cursor:move;touch-action:none}
#mbFloat.min .mb-b{display:none}
@media print{#mbFloat{display:none!important}}
.ck-tabs button.mb-open{flex:0 0 auto;min-width:0;padding:0 14px;margin-left:auto;font-weight:600;font-size:13px}
@media(min-width:1100px){.ck-tabs .ck-start~button.mb-open{margin-left:12px}}
.ck-tabs button.mb-open.mbon{background:var(--text,#2a2b28);border-color:var(--text,#2a2b28);color:var(--card,#fff)}
/* 고급·심플 (바탕화면 위젯과 같은 흰색 + 샴페인 골드, 다크: 차콜 + 연한 골드) — 혜 요청 2026-12-17 */
.mb-card{--mb-bg:#fff;--mb-ink:#222;--mb-soft:#6b6b6b;--mb-line:#eee9e3;--mb-gold:#8A6A3F;--mb-tile:#f8f5f1;color:var(--mb-ink);background:var(--mb-bg)}
@media(prefers-color-scheme:dark){.mb-card{--mb-bg:#1a1a1a;--mb-ink:#f2f0ec;--mb-soft:#b9b7b3;--mb-line:#2e2c2a;--mb-gold:#d9b98c;--mb-tile:#242220}}
.mb-card .mb-h{border-bottom:1px solid var(--mb-line);padding:10px 12px}
.mb-card .mb-t{font-weight:600;color:var(--mb-soft)}
.mb-card .mb-live{background:#c9a27e}.mb-card .mb-live.off{background:var(--mb-line)}
.mb-card .mb-x{color:var(--mb-soft)}
.mb-card .mb-b{padding:10px 12px 12px}
.mb-card .mb-g{gap:8px}
.mb-card .mb-g>div{border:0;background:var(--mb-tile);border-radius:12px;padding:8px 10px}
.mb-card .mb-g small{color:var(--mb-soft)}
.mb-card .mb-g b{font-size:18px;font-weight:700;color:var(--mb-ink)}
.mb-card .mb-g .bad b{color:var(--mb-gold)}
.mb-card .mb-l h4,.mb-card .mb-l i,.mb-card .mb-f{color:var(--mb-soft)}
.mb-card .mb-l div{border-bottom:1px solid var(--mb-line)}
#mbFloat.mb-card{border:1px solid var(--mb-line);border-radius:16px;box-shadow:0 10px 30px rgba(0,0,0,.12)}`;
  const st = document.createElement("style"); st.id = "mb-css"; st.textContent = CSS; document.head.appendChild(st);

  function stats() {
    const d = (typeof S !== "undefined" && S.formDate && typeof fullToShort === "function") ? fullToShort(S.formDate) : todayShort();
    const L = (typeof S !== "undefined" && Array.isArray(S.orders)) ? S.orders.filter((o) => o.date === d) : [];
    const goods = L.filter((o) => !extra(o));
    const names = new Set(L.map((o) => o.customerName).filter((n) => n && n !== "(미입력)"));
    const sales = L.reduce((s, o) => s + amt(o), 0), paid = L.filter((o) => o.isPaid || o.isCard).reduce((s, o) => s + amt(o), 0);
    const unp = new Map(); L.forEach((o) => { if (!o.isPaid && !o.isCard) unp.set(o.customerName, (unp.get(o.customerName) || 0) + amt(o)); });
    const recent = goods.filter((o) => o.createdAt).sort((a, b) => b.createdAt - a.createdAt).slice(0, 4);
    let late = null, recheck = null;   // 📋 현황판(최근 30일)이 있는 판(혜마켓 PRO)만: 출고 지연 · 주문 재확인
    try { if (typeof boardGroups === "function" && typeof BOARD_TEST === "object") { const G = [...boardGroups().values()]; late = G.filter(BOARD_TEST.b_late).length; recheck = G.filter(BOARD_TEST.b_recheck).length; } } catch (e) {}
    return { late, recheck, d, n: goods.length, qty: goods.reduce((s, o) => s + (Number(o.quantity) || 0), 0), names: names.size, sales, paid, due: sales - paid, unpaidN: [...unp.values()].filter((v) => v > 0).length, recent };
  }
  function body() {
    const loading = typeof S === "undefined" || S.mode === "loading" || !Array.isArray(S.orders);
    const live = typeof S !== "undefined" && S.live === "on";
    const x = stats();
    const g = loading ? `<div class="mb-b" style="color:var(--muted,#888)">불러오는 중…</div>` : `<div class="mb-b"><div class="mb-g">
<div><small>주문</small><b>${x.n}건 · ${x.qty}개</b></div><div><small>고객</small><b>${x.names}명</b></div>
<div class="w"><small>판매</small><b>${won(x.sales)}</b></div>
${x.late != null ? `<div class="${x.late > 0 ? "bad" : ""}"><small>출고 지연</small><b>${x.late}건</b></div><div class="${x.recheck > 0 ? "bad" : ""}"><small>주문 재확인</small><b>${x.recheck}건</b></div>` : ""}
<div><small>입금·카드</small><b>${won(x.paid)}</b></div><div class="${x.due > 0 ? "bad" : ""}"><small>미입금 ${x.unpaidN}명</small><b>${won(x.due)}</b></div></div>
${x.recent.length ? `<div class="mb-l"><h4>최근 주문</h4>${x.recent.map((o) => `<div><i>${hm(o.createdAt)}</i><span>${esc(o.customerName || "")} · ${esc(o.productNumber || "상품")}${o.size ? " " + esc(o.size) : ""}</span><i>${Number(o.quantity) || 0}개</i></div>`).join("")}</div>` : ""}
<div class="mb-f"><span>${live ? "실시간 반영 중" : "연결 확인 중"}</span><span>${hm(Date.now())} 기준</span></div></div>`;
    return { live, html: `<div class="mb-h"><span class="mb-live${live ? "" : " off"}"></span><span class="mb-t">현황 · ${esc(dayLabel(x.d))}</span><button type="button" class="mb-x" data-mb="min" title="접기/펴기">–</button><button type="button" class="mb-x" data-mb="close" title="닫기">×</button></div>${g}`, key: JSON.stringify([loading, live, x.d, x.n, x.qty, x.names, x.sales, x.paid, x.unpaidN, x.recent.map((o) => o.id + ":" + o.quantity)]) };
  }

  let pip = null, flo = null, timer = 0, lastKey = "", lastMin = "";
  function paint(force) {
    const r = body(), k = r.key + "|" + hm(Date.now());
    if (!force && k === lastKey) return; lastKey = k;
    if (pip) { const c = pip.document.getElementById("mbCard"); if (c) c.innerHTML = r.html; }
    if (flo) { flo.innerHTML = r.html; }
    syncBtn();
  }
  function tick() { if (!pip && !flo) { clearInterval(timer); timer = 0; return; } if (!pip && document.hidden) return; paint(false); }
  function startTimer() { if (!timer) timer = setInterval(tick, 1500); paint(true); }
  function syncBtn() { const b = document.getElementById("mbOpen"); if (b) b.classList.toggle("mbon", !!(pip || flo)); }

  function onAct(e) {
    const b = e.target.closest("[data-mb]"); if (!b) return;
    if (b.dataset.mb === "close") close();
    else if (b.dataset.mb === "min" && flo) { flo.classList.toggle("min"); lsSet(LS, flo.classList.contains("min") ? "min" : "1"); }
    else if (b.dataset.mb === "min" && pip) { try { pip.resizeTo(pip.outerWidth, pip.outerHeight > 120 ? 70 : 330); } catch (e2) {} }
  }
  function themeVars() {
    const cs = getComputedStyle(document.body), out = [];
    ["--text", "--card", "--line", "--border", "--muted", "--danger", "--success"].forEach((v) => { const x = cs.getPropertyValue(v).trim(); if (x) out.push(v + ":" + x); });
    return out.join(";");
  }
  async function openPip() {
    const w = await window.documentPictureInPicture.requestWindow({ width: 270, height: 330 });
    w.document.title = "현황";
    const s2 = w.document.createElement("style"); s2.textContent = CSS + `html,body{margin:0;height:100%}body{background:var(--card,#f8f8f5);${themeVars()}}body{background:#fff}@media(prefers-color-scheme:dark){body{background:#1a1a1a}}#mbCard{min-height:100%}.mb-card .mb-g b{font-size:clamp(15px,7vw,30px)}.mb-h .mb-x[data-mb=min]{display:none}`;
    w.document.head.appendChild(s2);
    w.document.body.innerHTML = '<div id="mbCard" class="mb-card"></div>';
    w.document.body.addEventListener("click", onAct);
    w.addEventListener("pagehide", () => { if (pip === w) { pip = null; lastKey = ""; syncBtn(); } });
    pip = w; startTimer();
  }
  function openFloat(min) {
    if (flo) return;
    flo = document.createElement("div"); flo.id = "mbFloat"; flo.className = "mb-card" + (min ? " min" : "");
    let p = null; try { p = JSON.parse(lsGet(POS) || "null"); } catch (e) {}
    const place = (x, y) => { const W = innerWidth, H = innerHeight, fw = flo.offsetWidth || 250, fh = flo.offsetHeight || 40; x = Math.max(4, Math.min(W - fw - 4, x)); y = Math.max(4, Math.min(H - Math.min(fh, 60) - 4, y)); flo.style.left = x + "px"; flo.style.top = y + "px"; return [x, y]; };
    document.body.appendChild(flo); paint(true);
    place(p ? p[0] : innerWidth - 262, p ? p[1] : innerHeight - (flo.offsetHeight || 300) - 16);
    flo.addEventListener("click", onAct);
    let drag = null;
    flo.addEventListener("pointerdown", (e) => { if (!e.target.closest(".mb-h") || e.target.closest("[data-mb]")) return; const r = flo.getBoundingClientRect(); drag = [e.clientX - r.left, e.clientY - r.top, e.pointerId]; try { flo.setPointerCapture(e.pointerId); } catch (e2) {} e.preventDefault(); });
    flo.addEventListener("pointermove", (e) => { if (drag && e.pointerId === drag[2]) place(e.clientX - drag[0], e.clientY - drag[1]); });
    const up = (e) => { if (!drag || e.pointerId !== drag[2]) return; drag = null; const r = flo.getBoundingClientRect(); lsSet(POS, JSON.stringify([Math.round(r.left), Math.round(r.top)])); };
    flo.addEventListener("pointerup", up); flo.addEventListener("pointercancel", up);
    addEventListener("resize", () => { if (flo) { const r = flo.getBoundingClientRect(); place(r.left, r.top); } });
    lsSet(LS, min ? "min" : "1"); startTimer();
  }
  function close() {
    if (pip) { try { pip.close(); } catch (e) {} pip = null; }
    if (flo) { flo.remove(); flo = null; }
    lsSet(LS, null); lastKey = ""; syncBtn();
  }
  const bigScreen = () => window.matchMedia("(min-width:1100px) and (hover:hover)").matches;
  async function open() {
    if (pip || flo) { close(); return; }
    if (window.documentPictureInPicture && bigScreen()) {
      try { await openPip(); if (typeof toast === "function") toast("현황창을 띄웠어요 · 다른 프로그램 위에 늘 보여요 (창 모서리를 끌면 크기 조절)", "ok", 3500); return; }
      catch (e) { console.warn("현황창(떠 있는 창) 실패 → 화면 안 카드로", e); }
    }
    openFloat(false);
  }

  function addBtn() {
    if (document.getElementById("mbOpen")) return true;
    const t = document.getElementById("ckTabs"); if (!t) return false;
    const b = document.createElement("button"); b.type = "button"; b.id = "mbOpen"; b.className = "mb-open";
    b.title = "오늘 주문·입금·미입금을 작은 창으로 (컴퓨터는 방송 화면 위에도 떠 있어요)"; b.textContent = "현황창";
    t.appendChild(b);
    b.addEventListener("click", open); syncBtn(); return true;
  }
  function hash() {
    const h = location.hash; if (h !== "#mini" && h !== "#work") return;
    try { history.replaceState(null, "", location.pathname + location.search); } catch (e) {}
    if (h === "#work" && window.ckGo) window.ckGo("work", false);
    if (h === "#mini" && !flo && !pip) openFloat(false);
  }
  function init() {
    if (!addBtn()) setTimeout(addBtn, 400);
    const v = lsGet(LS); if ((v === "1" || v === "min") && !flo) openFloat(v === "min");
    hash();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
  addEventListener("hashchange", hash);
  window.__mb = { open, close, stats };
})();
/* ▣ 미니 현황창 끝 */
