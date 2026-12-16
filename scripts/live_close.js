/* ⏹ 방송 마감 (scripts/live_close.py) — 혜 요청 2026-12-16 「방송 끝 마감 버튼 하나」
   한 화면: 방송 결과 한 장 + 미입금 안내 한꺼번에 + 택배센터로 넘기기 + 마감 기록
   마감 기록은 업체 설정 shop_config.data.liveClose {"26-12-16": [마감시각ms, ...]} — 같은 날 다시 방송하면 마감 뒤 주문 = 2회차
   표·칸 추가 없음 */
(function () {
  const form = $("#orderForm"); if (!form || form.dataset.lc) return; form.dataset.lc = "1";
  // 판마다 없는 도우미는 여기서 채워요 (basics·SIMPLE: saveConfig·택배센터 없음)
  const isX = typeof isExtra === "function" ? isExtra : () => false;
  const chs = typeof chList === "function" ? chList : () => ["라방"];
  const save = typeof patchConfig === "function" ? patchConfig : saveConfig;
  const HAS_PC = true; /*lc-pc*/
  const css = document.createElement("style"); css.id = "lc-css";
  css.textContent = `.lc-sum{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin:2px 0 12px}
.lc-sum>div{border:1px solid var(--line,#e2e2dd);border-radius:10px;padding:9px 10px;min-width:0}
.lc-sum small{display:block;color:var(--muted,#888);font-size:11.5px}
.lc-sum b{display:block;font-size:17px;margin-top:2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.lc-sum .bad b{color:var(--danger,#c0392b)}
.lc-sec{font-size:12.5px;margin:0 0 10px}
.lc-sec h4{margin:0 0 5px;font-size:12.5px;color:var(--muted,#888);font-weight:600}
.lc-li{display:flex;justify-content:space-between;gap:10px;padding:3px 0;border-bottom:1px dashed var(--line,#e6e6e1)}
.lc-li span:first-child{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.lc-acts{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:12px 0 4px}
.lc-acts .btn{justify-content:center}
.lc-seg{display:inline-flex;border:1px solid var(--line,#ddd);border-radius:999px;overflow:hidden;margin-bottom:10px}
.lc-seg button{border:0;background:transparent;padding:4px 12px;font:inherit;font-size:12px;cursor:pointer;color:inherit}
.lc-seg button.on{background:var(--ink,#2a2b28);color:#fff}
@media (max-width:520px){.lc-sum{grid-template-columns:repeat(2,minmax(0,1fr))}.lc-acts{grid-template-columns:1fr}}`;
  document.head.appendChild(css);
  const anchor = $("#qeKeys") || ($("#fPin") && $("#fPin").closest("label"));
  if (anchor && !$("#lcBtn")) anchor.insertAdjacentHTML("afterend", '<button type="button" class="btn sm" id="lcBtn" title="방송 마감 — 결과 한 장 · 미입금 안내 한꺼번에 · 택배센터로 넘기기">마감</button>');

  const closes = (d) => { const m = S.config.liveClose || {}; return Array.isArray(m[d]) ? m[d].slice().sort((a, b) => a - b) : []; };
  const hm = (t) => { const x = new Date(t); return String(x.getHours()).padStart(2, "0") + ":" + String(x.getMinutes()).padStart(2, "0"); };
  // 이번 회차 = 그날 마지막 마감 뒤에 들어온 주문 (마감한 적 없으면 그날 전체)
  function scope(d, whole) {
    const cl = closes(d), from = whole ? 0 : (cl.length ? cl[cl.length - 1] : 0);
    const L = S.orders.filter((o) => o.date === d && (o.createdAt || 0) > from);
    return { L, from, round: whole ? 0 : cl.length + 1, cl };
  }
  function stats(d, L) {
    const goods = L.filter((o) => !isX(o)), names = [...new Set(L.map((o) => o.customerName).filter((n) => n && n !== "(미입력)"))];
    const sales = L.reduce((s, o) => s + amt(o), 0), paid = L.filter((o) => o.isPaid || o.isCard).reduce((s, o) => s + amt(o), 0);
    const unp = new Map(); L.forEach((o) => { if (!o.isPaid && !o.isCard) unp.set(o.customerName, (unp.get(o.customerName) || 0) + amt(o)); });
    const unpaidN = [...unp.values()].filter((v) => v > 0).length;
    const before = new Set(S.orders.filter((o) => o.date < d).map((o) => o.customerName)); (S.custArchive || []).forEach((c) => before.add(c.customerName));
    const fresh = names.filter((n) => !before.has(n)).length;
    const prod = new Map(); goods.forEach((o) => { const k = (o.productNumber || "상품") + (o.size ? " " + o.size : ""); const p = prod.get(k) || [0, 0]; p[0] += Number(o.quantity) || 0; p[1] += amt(o); prod.set(k, p); });
    const ch = new Map(); L.forEach((o) => { const k = o.channel || chs()[0]; ch.set(k, (ch.get(k) || 0) + amt(o)); });
    const ts = goods.map((o) => o.createdAt || 0).filter(Boolean); const t1 = ts.length ? Math.min(...ts) : 0, t2 = ts.length ? Math.max(...ts) : 0;
    const qty = goods.reduce((s, o) => s + (Number(o.quantity) || 0), 0);
    return { n: goods.length, qty, names: names.length, fresh, sales, paid, due: sales - paid, unpaidN, prod: [...prod.entries()].sort((a, b) => b[1][0] - a[1][0] || b[1][1] - a[1][1]), ch: [...ch.entries()].sort((a, b) => b[1] - a[1]), t1, t2 };
  }
  const dayLabel = (d) => { try { const x = new Date(shortToFull(d) + "T00:00:00"); if (isNaN(x)) return d; return `${x.getMonth() + 1}월 ${x.getDate()}일 (${"일월화수목금토"[x.getDay()]})`; } catch (e) { return d; } };
  function text(d, st, round) {
    const g = S.config.storeName || (typeof CFG !== "undefined" && CFG.title) || "";
    return [`[${g ? g + " " : ""}방송 결과] ${dayLabel(d)}${round > 1 ? ` ${round}회차` : ""}${st.t1 ? ` ${hm(st.t1)}~${hm(st.t2)}` : ""}`,
      `주문 ${st.n}건 (${st.qty}개) · 고객 ${st.names}명${st.fresh ? ` (새 고객 ${st.fresh}명)` : ""}`,
      `판매 ${won(st.sales)} · 입금 ${won(st.paid)} · 미입금 ${won(st.due)} (${st.unpaidN}명)`,
      st.ch.length > 1 ? "채널: " + st.ch.map(([k, v]) => `${k} ${won(v)}`).join(" · ") : "",
      st.prod.length ? "많이 팔린 상품\n" + st.prod.slice(0, 10).map(([k, v], i) => `${i + 1}. ${k} ${v[0]}개 ${won(v[1])}`).join("\n") : ""].filter(Boolean).join("\n");
  }
  function body(d, sc, st) {
    const segs = sc.cl.length ? `<div class="lc-seg"><button type="button" data-lcw="0" class="${sc.round ? "on" : ""}">이번 회차 (${sc.cl.length + 1}회차${sc.from ? " · " + hm(sc.from) + " 뒤" : ""})</button><button type="button" data-lcw="1" class="${sc.round ? "" : "on"}">오늘 전체</button></div>` : "";
    const li = (a, b) => `<div class="lc-li"><span>${esc(a)}</span><span>${b}</span></div>`;
    return `${segs}<div class="lc-sum">
<div><small>주문</small><b>${st.n}건 · ${st.qty}개</b></div><div><small>고객</small><b>${st.names}명${st.fresh ? ` <small style="display:inline">새 ${st.fresh}</small>` : ""}</b></div><div><small>방송 시간</small><b>${st.t1 ? hm(st.t1) + "~" + hm(st.t2) : "-"}</b></div>
<div><small>판매</small><b>${won(st.sales)}</b></div><div><small>입금·카드</small><b>${won(st.paid)}</b></div><div class="${st.due > 0 ? "bad" : ""}"><small>미입금 ${st.unpaidN}명</small><b>${won(st.due)}</b></div></div>
${st.prod.length ? `<div class="lc-sec"><h4>많이 팔린 상품</h4>${st.prod.slice(0, 6).map(([k, v]) => li(k, `${v[0]}개 · ${won(v[1])}`)).join("")}</div>` : ""}
${st.ch.length > 1 ? `<div class="lc-sec"><h4>채널</h4>${st.ch.map(([k, v]) => li(k, won(v))).join("")}</div>` : ""}
<div class="lc-acts">
<button type="button" class="btn ${st.unpaidN ? "primary" : ""}" data-lc="unpaid"${st.unpaidN ? "" : " disabled"}>미입금 안내 한꺼번에${st.unpaidN ? ` (${st.unpaidN}명)` : ""}</button>
${HAS_PC ? '<button type="button" class="btn" data-lc="parcel" data-pc-open="1">택배센터로 넘기기</button>' : ""}
<button type="button" class="btn" data-lc="copy">결과 복사 (카톡·기록)</button>
<button type="button" class="btn" data-lc="day">이 날짜 주문 보기</button></div>
<p class="muted" style="font-size:11.5px;margin:6px 0 0">「마감하기」를 누르면 지금 시각이 기록돼요. 같은 날 다시 방송하면 그 뒤 주문은 다음 회차로 따로 보여요. 주문은 막히지 않아요.</p>`;
  }
  function openClose() {
    if (document.querySelector(".overlay")) return;
    const d = fullToShort(S.formDate); let whole = false;
    const draw = (r) => { const sc = scope(d, whole), st = stats(d, sc.L); r.querySelector(".lc-body").innerHTML = body(d, sc, st); r.querySelector("h3").textContent = `방송 마감 · ${dayLabel(d)}${sc.round > 1 ? ` ${sc.round}회차` : ""}`; return { sc, st }; };
    modal({ title: "방송 마감", bodyHTML: '<div class="lc-body"></div>', okText: "마감하기", cancelText: "닫기",
      onMount: (r) => {
        r.querySelector(".modal").style.maxWidth = "560px"; let cur = draw(r);
        r.querySelector(".lc-body").addEventListener("click", async (e) => {
          const b = e.target.closest("button"); if (!b) return;
          if (b.dataset.lcw != null) { whole = b.dataset.lcw === "1"; cur = draw(r); return; }
          const a = b.dataset.lc; if (!a) return;
          if (a === "copy") { copyText(text(d, cur.st, cur.sc.round), "방송 결과를 복사했어요"); return; }
          const no = r.querySelector("#mNo"); if (no) no.click();   // 닫고 다음 화면으로
          S.dateFilter = d; S.showAll = false; S.search = ""; if ($("#search")) $("#search").value = ""; render();
          if (a === "unpaid") setTimeout(() => openUnpaidAll("day"), 30);
          // parcel: 버튼의 data-pc-open 을 택배센터가 받아 S.dateFilter(=이 날짜) 방송 주문으로 열어요
          else if (a === "day") { const w = document.querySelector("#ckTabs [data-ckv=work]"); if (w) w.click(); const t = $("#tableCard"); if (t) t.scrollIntoView({ behavior: "smooth", block: "start" }); }
        });
      } }).then(async (ok) => {
      if (!ok) return;
      const m = { ...(S.config.liveClose || {}) }; const L = (m[d] || []).slice(); L.push(Date.now()); m[d] = L.slice(-10);
      const keys = Object.keys(m).sort(); while (keys.length > 60) delete m[keys.shift()];
      try { await save({ liveClose: m }); toast(`${dayLabel(d)} ${L.length}회차 마감했어요 · 이 뒤 주문은 ${L.length + 1}회차로 봐요`, "ok", 4500); }
      catch (e) { console.error(e); toast(errMsg(e), "err"); }
    });
  }
  window.__lc = { open: openClose };
  const b = $("#lcBtn"); if (b) b.addEventListener("click", openClose);
})();
/* ⏹ 방송 마감 끝 */
