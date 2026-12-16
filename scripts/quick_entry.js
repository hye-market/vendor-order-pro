/* ⚡ 빠른 입력 (scripts/quick_entry.py) — 혜 결정 2026-12-16 「빠른 입력 A~F」
   A 최근 고객 버튼 · B 상품 칸 코드(a1) + Enter · C 사이즈 버튼 · D 30초 안 같은 주문 경고 · E 단축키 표·Esc 비우기 · F 입력 시간 재기(이 기기만)
   서버·표는 건드리지 않아요. 입력 시간은 이 기기 localStorage(ohye-qe-times)에만 남아요. */
(function () {
  const form = $("#orderForm"); if (!form || form.dataset.qe) return; form.dataset.qe = "1";
  const QE = (window.__qe = {});
  // 판마다 없는 도우미는 여기서 채워요 (basics·SIMPLE 은 단가 칸이 숫자 칸이고 배송비 줄이 없어요)
  const isX = typeof isExtra === "function" ? isExtra : () => false;
  const pv = typeof priceVal === "function" ? priceVal : () => Number(String(($("#fPrice") || {}).value || "").replace(/[^\d.-]/g, "")) || 0;
  const sp = typeof setPrice === "function" ? setPrice : (v) => { const e = $("#fPrice"); if (e) e.value = v; if (typeof fTotalUpd === "function") fTotalUpd(); };
  const TK = "ohye-qe-times", DUP_MS = 30000, DEF_SIZES = ["FREE", "S", "M", "L", "XL"];
  const css = document.createElement("style"); css.id = "qe-css";
  css.textContent = `#qeRow{display:flex;flex-wrap:wrap;gap:6px 14px;margin:8px 0 2px;align-items:center;font-size:12.5px}
#qeRow .qe-g{display:flex;flex-wrap:wrap;gap:5px;align-items:center;min-width:0}
#qeRow .qe-l{color:var(--muted,#888);font-size:11.5px;margin-right:2px;white-space:nowrap}
#qeRow .qe-c{border:1px solid var(--line,#d4d4cf);background:transparent;color:inherit;border-radius:999px;padding:4px 11px;font:inherit;font-size:12.5px;cursor:pointer;line-height:1.3;max-width:11em;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#qeRow .qe-c:hover{border-color:currentColor}
#qeRow .qe-c.on{background:var(--ink,#2a2b28);color:#fff;border-color:var(--ink,#2a2b28)}
#qeRow .qe-c small{opacity:.6;margin-left:3px}
#qeRow:empty,#qeRow .qe-g:empty{display:none}
.qe-keys{display:grid;grid-template-columns:134px minmax(0,1fr);font-size:13px;margin:4px 0 10px}
.qe-keys>div:nth-child(odd){white-space:nowrap}
.qe-keys>div{padding:6px 4px;border-bottom:1px solid var(--line,#e4e4df);line-height:1.5;word-break:keep-all;overflow-wrap:anywhere}
.qe-keys kbd{display:inline-block;border:1px solid var(--line,#ccc);border-bottom-width:2px;border-radius:5px;padding:1px 6px;font:12px/1.4 inherit;background:var(--card,#fff)}
.qe-time{font-size:12.5px;line-height:1.6;padding:8px 10px;border:1px solid var(--line,#e4e4df);border-radius:8px}
@media (hover:none) and (pointer:coarse){#qeRow .qe-c{padding:7px 13px;font-size:13.5px}}`;
  document.head.appendChild(css);

  // 줄 하나: 입력칸 바로 아래(즐겨찾기 줄 위)
  const row = document.createElement("div"); row.id = "qeRow"; row.className = "qe-row";
  row.innerHTML = '<div class="qe-g" id="qeRecent"></div><div class="qe-g" id="qeSizes"></div>';
  const grid = form.querySelector(".ofm-grid"); (grid || form.firstElementChild).insertAdjacentElement("afterend", row);
  // 「단축키」 버튼: 주문 입력 제목 옆
  const pin = $("#fPin"), pinL = pin && pin.closest("label");
  if (pinL && !$("#qeKeys")) pinL.insertAdjacentHTML("afterend", '<button type="button" class="btn sm ghost desk-only" id="qeKeys" title="단축키·입력 시간 (? 키)">단축키</button>');

  const code = (p) => { const m = String(p || "").trim().match(/^([A-Za-z]{1,2}\d{1,3})(?![A-Za-z0-9])/); return m ? m[1].toLowerCase() : ""; };
  const today = () => fullToShort(S.formDate);
  const real = (o) => o && !isX(o) && o.customerName && o.customerName !== "(미입력)";

  // ── A 최근 고객 (지금 보고 있는 날짜 = 이 방송) ──
  function recent() {
    const d = today(), seen = new Map();
    for (const o of S.orders) { if (o.date !== d || !real(o)) continue; const t = o.createdAt || 0, p = seen.get(o.customerName); if (p == null || t > p) seen.set(o.customerName, t); }
    return [...seen.entries()].sort((a, b) => b[1] - a[1]).slice(0, 5).map((x) => x[0]);
  }
  function paintRecent() {
    const el = $("#qeRecent"); if (!el) return; const L = recent(), cur = $("#fName").value.trim();
    const h = L.length ? '<span class="qe-l">최근 고객</span>' + L.map((n) => `<button type="button" class="qe-c${n === cur ? " on" : ""}" data-qen="${esc(n)}" title="${esc(n)} 님 추가 주문">${esc(n)}</button>`).join("") : "";
    if (el.__h !== h) { el.innerHTML = h; el.__h = h; }
  }
  // ── C 사이즈 버튼 (그 상품에 쓴 사이즈 많은 순, 처음 상품이면 기본) ──
  function sizesOf(p) {
    const base = (Array.isArray(S.config.qeSizes) ? S.config.qeSizes : []).map((x) => String(x).trim()).filter(Boolean);   // 설정 「주문 입력 사이즈 버튼」
    if (!p && !base.length) return [];
    const c = new Map(); if (p) for (const o of S.orders) { if (o.productNumber !== p || isX(o)) continue; const s = String(o.size || "").trim(); if (s) c.set(s, (c.get(s) || 0) + 1); }
    const used = [...c.entries()].sort((a, b) => b[1] - a[1]).map((x) => x[0]);
    if (base.length) return [...base, ...used.filter((x) => !base.includes(x)).slice(0, 3)];
    return used.length ? used.slice(0, 8) : DEF_SIZES;
  }
  function paintSizes() {
    const el = $("#qeSizes"); if (!el) return; const p = $("#fProd").value.trim(), cur = $("#fSize").value.trim(), L = sizesOf(p);
    const h = L.length ? '<span class="qe-l">사이즈</span>' + L.map((s) => `<button type="button" class="qe-c${s === cur ? " on" : ""}" data-qes="${esc(s)}">${esc(s)}</button>`).join("") : "";
    if (el.__h !== h) { el.innerHTML = h; el.__h = h; }
  }
  let soonT = 0; const soon = () => { clearTimeout(soonT); soonT = setTimeout(() => { paintRecent(); paintSizes(); if (typeof namePh === "function") namePh(); }, 120); };
  QE.paint = () => { paintRecent(); paintSizes(); };

  // ── F 입력 시간: 첫 글자 ~ 주문 추가 ──
  let t0 = 0; const start = () => { if (!t0) t0 = Date.now(); };
  const times = () => { try { const a = JSON.parse(localStorage.getItem(TK) || "[]"); return Array.isArray(a) ? a : []; } catch (e) { return []; } };
  function record() {
    if (!t0) return; const dt = Date.now() - t0; t0 = 0; if (dt < 300 || dt > 120000) return;
    const a = times(); a.push(dt); if (a.length > 300) a.splice(0, a.length - 300); try { localStorage.setItem(TK, JSON.stringify(a)); } catch (e) {}
  }
  QE.times = times;
  ["#fName", "#fProd", "#fSize", "#fQty", "#fPrice"].forEach((s) => { const i = $(s); if (i) i.addEventListener("input", start); });

  row.addEventListener("click", (e) => {
    const b = e.target.closest("button"); if (!b) return; start();
    if (b.dataset.qen != null) {
      $("#fName").value = b.dataset.qen; renderCustHint(); if (typeof markWatch === "function") markWatch(); paintRecent();
      const pinned = $("#fPin").checked && $("#fProd").value.trim() && pv();
      (pinned ? $("#fName") : $("#fProd")).focus(); return;
    }
    if (b.dataset.qes != null) { $("#fSize").value = b.dataset.qes; paintSizes(); renderFavs(); const q = $("#fQty"); q.focus(); q.select && q.select(); }
  });
  $("#fName").addEventListener("input", soon);
  $("#fProd").addEventListener("input", soon); $("#fSize").addEventListener("input", soon); $("#fProd").addEventListener("focus", soon);

  // ── B 상품 칸 코드: 「a1」 + Enter/Tab → 「a1 꽈배기 니트」 (즐겨찾기 먼저, 없으면 최근 상품) ──
  function byCode(cd) {
    const f = favList().find((x) => x && x.p && code(x.p) === cd); if (f) return { p: f.p, s: f.s || "", pr: Number(f.pr) || 0, fav: true };
    let best = null, bt = -1; for (const o of S.orders) { if (isX(o) || !o.productNumber) continue; const p = String(o.productNumber).trim(); if (code(p) !== cd || p.toLowerCase() === cd) continue; const t = o.createdAt || 0; if (t >= bt) { bt = t; best = { p, s: "", pr: Number(o.unitPrice) || 0 }; } }
    return best;
  }
  $("#fProd").addEventListener("keydown", (e) => {
    if ((e.key !== "Enter" && e.key !== "Tab") || e.isComposing || e.shiftKey) return;
    const v = e.target.value.trim(); if (!/^[A-Za-z]{1,2}\d{1,3}$/.test(v)) return;
    const x = byCode(v.toLowerCase()); if (!x) { toast(`「${v}」 코드로 시작하는 상품이 아직 없어요 — 상품 이름 앞에 「${v.toLowerCase()} 」를 붙여 두면 다음부터 코드로 불러와요`, "warn", 3500); return; }
    e.target.value = x.p; if (x.s && !$("#fSize").value.trim()) $("#fSize").value = x.s;
    if (x.pr && (x.fav || !pv())) sp(x.pr);
    fTotalUpd(); renderFavs(); soon(); start();
  }, true);   // 원래 Enter(다음 칸) 처리보다 먼저

  // ── D 같은 주문 경고 + F 기록: addOrder 감싸기 ──
  const add0 = addOrder;
  // 이름 칸을 비우고 넣으면 = 바로 앞에 넣은 고객 (같은 날짜일 때만, 혜 요청 2026-12-16)
  let lastNm = "", lastD = "";
  const prevName = () => (lastNm && lastD === today() ? lastNm : recent()[0] || "");
  function namePh() { const n = prevName(), i = $("#fName"); if (i) i.placeholder = n ? `비우면 ${n}` : "이름"; }
  QE.prevName = prevName;
  addOrder = async function (keepName) {
    if (!$("#fName").value.trim() && !$("#fProd").value.trim() && !pv()) { $("#fName").focus(); return; }   // 빈 칸에서 Enter 만 누르면 아무것도 안 넣어요
    if (!$("#fName").value.trim()) { const pn = prevName(); if (pn) { $("#fName").value = pn; renderCustHint(); toast(`이름을 비워서 바로 앞 고객 ${pn}님 주문으로 넣었어요`, "ok", 1800); } }
    const nm = $("#fName").value.trim() || "(미입력)", p = $("#fProd").value.trim(), s = $("#fSize").value.trim(), d = today(), now = Date.now();
    const dup = nm !== "(미입력)" && S.orders.find((o) => o.date === d && o.customerName === nm && String(o.productNumber || "").trim() === p && String(o.size || "").trim() === s && !isX(o) && now - (o.createdAt || 0) < DUP_MS);
    if (dup && S.canWrite) {
      await new Promise((r) => setTimeout(r, 0));   // 누른 Enter 가 확인창을 바로 누르지 않게
      const sec = Math.max(1, Math.round((now - (dup.createdAt || now)) / 1000));
      const go = await modal({ title: "방금 같은 주문이 있어요", message: `${nm} · ${p || "(상품 없음)"}${s ? " " + s : ""} 주문이 ${sec}초 전에 들어갔어요. 한 번 더 넣을까요?`, okText: "그래도 넣기 (Enter)", cancelText: "취소 (Esc)" });
      await new Promise((r) => setTimeout(r, 0));   // 확인창을 누른 Enter 가 비워진 입력칸에서 또 주문을 넣지 않게
      if (!go) { $("#fName").focus(); return; }
    }
    record();
    if (nm !== "(미입력)") { lastNm = nm; lastD = today(); }
    const r = await add0.apply(this, arguments); soon(); namePh(); return r;
  };

  // ── E 단축키 표 (+ 입력 시간) ──
  const avg = (a) => (a.length ? a.reduce((x, y) => x + y, 0) / a.length / 1000 : 0);
  function keysHTML() {
    const k = (s) => s.split("+").map((x) => `<kbd>${esc(x)}</kbd>`).join("+");
    const rows = [["Enter", "다음 칸으로 · 단가 칸에서 누르면 주문 추가"], ["Shift+Enter", "고객명은 그대로 두고 주문 추가 (같은 고객 여러 개)"], ["Alt+1~9", "즐겨찾기 1~9번 상품으로 바꾸기"],
      ["a1 + Enter", "상품 칸에 코드만 쓰면 「a1 …」 상품으로 바뀌고 단가도 들어가요"], ["Esc", "입력칸 비우고 고객명으로 (고정한 상품·가격은 남아요)"], ["이름 비우고 Enter", "바로 앞에 넣은 고객의 주문으로 들어가요 (같은 날짜)"], ["?", "이 표 열기"]];
    const a = times(), n = a.length, first = a.slice(0, 20), last = a.slice(-20);
    let t = "아직 기록이 없어요. 주문을 넣으면 첫 글자부터 「주문 추가」까지 걸린 시간을 이 기기에 모아요.";
    if (n) {
      t = `이 기기 최근 ${last.length}건 평균 <b>${avg(last).toFixed(1)}초</b> · 가장 빠름 ${(Math.min(...a) / 1000).toFixed(1)}초 · 모두 ${n}건`;
      if (n >= 40) { const f = avg(first), l = avg(last), cut = f ? Math.round((1 - l / f) * 100) : 0; t += `<br>처음 20건 평균 ${f.toFixed(1)}초 → 최근 20건 ${l.toFixed(1)}초 (<b>${cut >= 0 ? cut + "% 빨라짐" : -cut + "% 느려짐"}</b>)`; }
      else t += `<br>40건이 모이면 처음 20건과 최근 20건을 비교해 얼마나 빨라졌는지 보여 드려요.`;
    }
    return `<div class="qe-keys">${rows.map((r) => `<div>${k(r[0])}</div><div>${esc(r[1])}</div>`).join("")}</div>
<div class="qe-time"><b>입력 시간</b><br>${t}${n ? ' <button type="button" class="linkbtn" id="qeReset">기록 지우기</button>' : ""}</div>
<p class="muted" style="font-size:12px;margin:8px 0 0">폰·태블릿: 입력칸 아래 「최근 고객」「사이즈」 버튼을 누르면 글자를 안 써도 돼요.</p>`;
  }
  function openKeys() {
    if (document.querySelector(".overlay")) return;
    modal({ title: "빠른 입력 단축키", bodyHTML: keysHTML(), okText: "닫기", cancelText: "", onMount: (r) => { const b = r.querySelector("#qeReset"); if (b) b.onclick = () => { try { localStorage.removeItem(TK); } catch (e) {} const t = r.querySelector(".qe-time"); if (t) t.innerHTML = "<b>입력 시간</b><br>기록을 지웠어요."; }; } });
  }
  QE.openKeys = openKeys;
  const kb = $("#qeKeys"); if (kb) kb.addEventListener("click", openKeys);
  document.addEventListener("keydown", (e) => {
    if (e.key !== "?" || e.ctrlKey || e.metaKey || e.altKey || e.isComposing) return;
    const t = e.target, tag = (t && t.tagName) || ""; if (/^(INPUT|TEXTAREA|SELECT)$/.test(tag) || (t && t.isContentEditable)) return;
    if (!$("#orderForm") || !$("#orderForm").offsetParent) return;
    e.preventDefault(); openKeys();
  });
  form.addEventListener("keydown", (e) => {
    if (e.key !== "Escape" || e.isComposing || document.querySelector(".overlay")) return;
    e.preventDefault(); e.stopPropagation();
    const pinned = $("#fPin").checked; $("#fName").value = ""; $("#fQty").value = 1;
    if (!pinned) { $("#fProd").value = ""; $("#fSize").value = ""; $("#fPrice").value = ""; if ($("#fUsd")) $("#fUsd").value = ""; }
    t0 = 0; renderCustHint(); fTotalUpd(); renderFavs(); soon(); $("#fName").focus();
  });

  // 주문이 바뀌면(다른 기기 포함) 버튼 줄도 다시
  const r0 = render; render = function () { const v = r0.apply(this, arguments); soon(); return v; };
  soon();
})();
/* ⚡ 빠른 입력 끝 */
