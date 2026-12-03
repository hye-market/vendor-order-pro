/* 오더혜 — 앱 하나
 *
 * ★ 새 업체(셀러헬퍼식): 주소 …/app/ 에서 아이디·비밀번호로 로그인 → 서버(live-order)가 그 아이디의 업체·판(basics/PRO)을 알려 줘요
 *    업체 코드 없음. 업체 추가·PRO 전환·정지는 혜 관리자 화면(app/admin.html). 서버 설정은 sql/hub-setup.sql
 * ★ 기존 업체(업체마다 서버, C안): 주소 …/app/?s=업체코드 — 아래 1)·2) 그대로
 *
 * 주소: …/vendor-order-pro/app/?s=업체코드
 *  1) 업체 코드 → ./s/<코드>.json (업체명·서버 주소·공개 키·basics/pro·정지 여부)
 *  2) 판에 맞는 화면을 ../release/(시험을 통과해 「출시」된 버전)에서 받아 자리표시만 바꿔서 그대로 띄워요
 *  → 틀(template/)을 고쳐도 scripts/release.py 시험을 통과해야 업체에 나가요. 문제가 생기면 --rollback
 *  → 업체 추가·PRO 전환·정지는 json 한 줄
 *
 * 빠르게: 지난번 업체 정보를 기억해 두었다가 업체 정보와 화면을 동시에 받아요.
 * 튼튼하게: 마지막으로 잘 열린 화면을 기기에 보관(Cache API) → 인터넷·GitHub가 느리거나 끊겨도 10초 안에 보관본으로 열어요.
 * 이 파일은 전역 이름을 하나도 만들지 않아요 (틀 안의 변수와 겹치지 않게).
 */
(function () {
  "use strict";
  var ME = document.currentScript;
  var PAGE = (ME && ME.getAttribute("data-page")) || "main";
  // 다른 주소(orderhye.github.io)에서 쓸 때: data-base = 화면·업체 목록이 있는 곳 (관리는 한 곳)
  var BASE = (ME && ME.getAttribute("data-base")) || "";
  function at(rel, local) { return BASE ? BASE + rel : local; }
  var KEY = "hm-shop", DATA = "hm-shop-data:";
  var KAKAO = "https://pf.kakao.com/_xnwteX";
  // 셀러헬퍼식 공용 서버 (live-order). 공개 키만 (sb_publishable_)
  var HUB = { code: "@hub", ref: "pderfthftwkemhyxwrzx", key: "sb_publishable_fhfbUFfz6MUVbF2yGutuIw_mPk9eSlu", authKey: "orderhye-hub-auth" };
  var HUB_URL = "https://" + HUB.ref + ".supabase.co";
  var TPL = {
    pro:    { main: at("release/pro/index.html", "../release/pro/index.html"),       ledger: at("release/pro/ledger.html", "../release/pro/ledger.html"), privacy: at("release/pro/privacy.html", "../release/pro/privacy.html") },
    basics: { main: at("release/basics/index.html", "../release/basics/index.html"), ledger: null,                                                         privacy: at("release/basics/privacy.html", "../release/basics/privacy.html") }
  };

  function lsGet(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function lsSet(k, v) { try { localStorage.setItem(k, v); } catch (e) {} }
  function lsDel(k) { try { localStorage.removeItem(k); } catch (e) {} }
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function all(s, a, b) { return s.split(a).join(b); }   // $ 같은 특수문자도 그대로
  var CODE_RE = /^[a-z0-9][a-z0-9-]{1,29}$/;

  function valid(d) {
    return d && typeof d === "object"
      && typeof d.name === "string" && d.name.length > 0 && d.name.length <= 30 && !/[<>"&`$\\]/.test(d.name)
      && /^[a-z0-9]{20}$/.test(d.ref || "")
      && /^(sb_publishable_[A-Za-z0-9_-]+|eyJ[A-Za-z0-9._-]+)$/.test(d.key || "")
      && (d.edition === "pro" || d.edition === "basics")
      && (d.authKey == null || /^[A-Za-z0-9_-]{3,80}$/.test(d.authKey));
  }

  /* ── 화면: 업체 코드 넣기 · 안내 ── */
  function screen(inner) {
    document.title = "오더혜";
    document.body.innerHTML = '<main class="hm">' + inner + '<p class="hm-foot">by 오더혜 · <a href="' + KAKAO + '" target="_blank" rel="noopener">문의</a> · <a href="https://orderhye.github.io/">안내</a></p></main>';
  }
  function askCode(msg, prefill) {
    screen('<div class="hm-card"><div class="hm-logo">오더<b>혜</b></div>'
      + '<p class="hm-sub">오더혜에서 받은 <b>업체 코드</b>를 넣어 주세요.<br>한 번 넣으면 이 기기가 기억해요.</p>'
      + '<form id="hmForm"><input id="hmCode" class="hm-in" placeholder="업체 코드 (예: tomato)" autocapitalize="none" autocomplete="off" spellcheck="false" inputmode="url" value="' + esc(prefill || "") + '">'
      + '<button class="hm-btn" type="submit">들어가기</button></form>'
      + (msg ? '<p class="hm-err">' + esc(msg) + '</p>' : "")
      + '<a class="hm-ask" href="' + KAKAO + '" target="_blank" rel="noopener">💬 코드를 모르면 오더혜 문의</a></div>');
    var f = document.getElementById("hmForm"), i = document.getElementById("hmCode");
    i.focus();
    f.onsubmit = function (e) {
      e.preventDefault();
      var c = i.value.trim().toLowerCase();
      if (!CODE_RE.test(c)) { askCode("업체 코드는 영문 소문자·숫자로 2~30자예요.", c); return; }
      location.replace(location.pathname + "?s=" + encodeURIComponent(c) + location.hash);
    };
  }
  function note(title, body, withSwitch) {
    screen('<div class="hm-card"><div class="hm-logo">오더<b>혜</b></div><h1 class="hm-h">' + title + '</h1><p class="hm-sub">' + body + '</p>'
      + '<a class="hm-btn" href="' + KAKAO + '" target="_blank" rel="noopener">💬 오더혜 문의</a>'
      + (withSwitch ? '<a class="hm-link" href="./?reset=1&code=1">다른 업체 코드로 들어가기</a>' : "") + '</div>');
  }

  /* ── 셀러헬퍼식 로그인 (업체 코드 없이) ── */
  function hubSession() { try { var x = JSON.parse(lsGet(HUB.authKey) || "null"); return x && x.access_token && x.refresh_token ? x : null; } catch (e) { return null; } }
  function hubFetch(path, opt, ms) {
    var ctl = window.AbortController ? new AbortController() : null;
    var timer = setTimeout(function () { if (ctl) ctl.abort(); }, ms || 10000);
    opt = opt || {}; opt.signal = ctl ? ctl.signal : undefined;
    opt.headers = Object.assign({ apikey: HUB.key, "content-type": "application/json" }, opt.headers || {});
    return fetch(HUB_URL + path, opt).then(function (r) {
      clearTimeout(timer);
      return r.text().then(function (t) { var j = null; try { j = t ? JSON.parse(t) : null; } catch (e) {} if (!r.ok) { var er = new Error((j && (j.msg || j.message || j.error_description)) || ("HTTP " + r.status)); er.status = r.status; throw er; } return j; });
    }, function (e) { clearTimeout(timer); throw e; });
  }
  function hubMe(token, ms) { return hubFetch("/rest/v1/rpc/hub_me", { method: "POST", body: "{}", headers: { authorization: "Bearer " + token } }, ms); }
  function hubShop(me) {   // 서버가 알려 준 업체 → 화면에 넣을 정보
    return { name: me.name || "오더", ref: HUB.ref, key: HUB.key, edition: me.edition, authKey: HUB.authKey, shop: me.shop };
  }
  function hubLogin(msg, prefill) {
    lsDel(DATA + HUB.code);
    screen('<div class="hm-card"><div class="hm-logo">오더<b>혜</b></div>'
      + '<p class="hm-sub">오더혜에서 받은 <b>아이디·비밀번호</b>로 들어가요.<br>한 번 로그인하면 이 기기가 기억해요.</p>'
      + '<form id="hbForm" autocomplete="on"><input id="hbId" class="hm-in" placeholder="아이디" autocapitalize="none" autocomplete="username" spellcheck="false" value="' + esc(prefill || "") + '">'
      + '<input id="hbPw" class="hm-in" type="password" placeholder="비밀번호" autocomplete="current-password" style="margin-top:8px">'
      + '<button class="hm-btn" id="hbBtn" type="submit">로그인</button></form>'
      + '<p class="hm-err" id="hbErr">' + (msg ? esc(msg) : "") + '</p>'
      + '<a class="hm-ask" href="' + KAKAO + '" target="_blank" rel="noopener">💬 아이디를 모르면 오더혜 문의</a>'
      + '<a class="hm-link" href="./?code=1">업체 코드로 들어가기 (기존 업체)</a>'
      + '<details class="hm-help"><summary>사용법</summary><ol>'
      + '<li>오더혜가 카톡으로 보내 준 <b>아이디·비밀번호</b>를 넣고 로그인해요. 우리 가게 화면이 바로 열려요.</li>'
      + '<li>폰은 이 주소를 연 뒤 공유 버튼 → 「홈 화면에 추가」 하면 앱처럼 열려요. 컴퓨터·태블릿도 같은 주소예요.</li>'
      + '<li>한 번 로그인하면 계속 로그인돼 있어요. 주문 입력·입금 체크 등 자세한 사용법은 로그인 후 위쪽 「사용법」에 있어요.</li>'
      + '<li>비밀번호를 잊었거나 아이디가 없으면 「오더혜 문의」(카카오톡)로 알려 주세요.</li>'
      + '<li>예전부터 「?s=업체코드」 주소로 쓰던 업체는 그 주소 그대로 쓰거나 「업체 코드로 들어가기」를 눌러요.</li>'
      + '</ol></details></div>');
    var f = document.getElementById("hbForm"), id = document.getElementById("hbId"), pw = document.getElementById("hbPw"), btn = document.getElementById("hbBtn"), err = document.getElementById("hbErr");
    (prefill ? pw : id).focus();
    f.onsubmit = function (e) {
      e.preventDefault();
      var u = id.value.trim().toLowerCase(), p = pw.value;
      if (!u || !p) { err.textContent = "아이디와 비밀번호를 입력해 주세요."; return; }
      btn.disabled = true; err.textContent = "";
      var email = u.indexOf("@") > -1 ? u : u + "@liveorder.local";
      hubFetch("/auth/v1/token?grant_type=password", { method: "POST", body: JSON.stringify({ email: email, password: p.length < 6 ? "lo-" + p + "-pin" : p }) })
        .then(function (s) {
          if (!s || !s.access_token) throw new Error("로그인 응답이 이상해요");
          if (!s.expires_at) s.expires_at = Math.floor(Date.now() / 1000) + (s.expires_in || 3600);
          lsSet(HUB.authKey, JSON.stringify(s));   // 화면(supabase-js)이 이 로그인을 그대로 이어 써요
          return hubMe(s.access_token);
        })
        .then(function (me) { hubOpen(me, null); })
        .catch(function (e2) {
          btn.disabled = false;
          err.textContent = (e2.status === 400 || /invalid/i.test(e2.message)) ? "아이디 또는 비밀번호가 맞지 않아요."
            : e2.status === 429 ? "로그인을 여러 번 시도했어요. 잠시 뒤 다시 해 주세요." : "인터넷 연결을 확인해 주세요.";
        });
    };
  }
  function hubOut(msg) { lsDel(HUB.authKey); lsDel(KEY); hubLogin(msg); }
  // 서버가 알려 준 업체로 화면 열기 (early = 미리 받아 둔 화면)
  function hubOpen(me, early) {
    if (!me || !me.shop) { hubOut("이 아이디는 아직 업체에 연결되지 않았어요. 오더혜에 문의해 주세요."); return; }
    if (!me.hub) {
      if (me.admin) {
        lsSet(KEY, HUB.code);
        screen('<div class="hm-card"><div class="hm-logo">오더<b>혜</b></div><h1 class="hm-h">관리자 계정이에요</h1>'
          + '<p class="hm-sub">업체 추가·PRO 전환·정지·사용량은 관리자 화면에서 해요.</p>'
          + '<a class="hm-btn" href="./admin.html">관리자 화면 열기</a><a class="hm-link" href="./?reset=1" id="hbOut">로그아웃</a></div>');
        document.getElementById("hbOut").onclick = function (e) { e.preventDefault(); hubOut(""); };
        return;
      }
      hubOut("이 아이디는 앱 로그인용이 아니에요. 업체 코드로 들어가거나 오더혜에 문의해 주세요.");
      return;
    }
    var d = hubShop(me);
    if (!valid(d)) { hubOut("업체 정보가 아직 다 준비되지 않았어요. 오더혜에 문의해 주세요."); return; }
    lsSet(KEY, HUB.code); lsSet(DATA + HUB.code, JSON.stringify(d));
    if (me.paused) { note("잠시 멈춰 있어요", esc(d.name) + " 오더는 지금 이용이 멈춰 있어요.<br>이용료 확인이나 다시 열기는 오더혜에 문의해 주세요. 그동안 넣은 주문·고객 데이터는 그대로 보관돼요.", false); return; }
    var tpl = tplFor(d);
    if (!tpl) { note("PRO 기능이에요", "가계부는 오더 PRO에서 쓸 수 있어요.<br>업그레이드는 오더혜에 문의해 주세요.", false); return; }
    return (early || getText(tpl)).then(function (t) { return t || getText(tpl); })
      .then(function (html) { show(fill(html, d, HUB.code, tpl)); })
      .catch(function (e) { note("연결이 안 돼요", "인터넷 연결을 확인하고 새로고침해 주세요.<br><small>" + esc(e.message || e) + "</small>", false); });
  }
  // 다시 열 때: 지난 업체 화면을 미리 받으면서 서버에 업체를 확인 (2.5초 안에 답이 없으면 지난 정보로)
  function hubStart() {
    var sess = hubSession(), cached = null;
    try { cached = JSON.parse(lsGet(DATA + HUB.code) || "null"); } catch (e) {}
    if (!sess) { if (PAGE === "main") hubLogin(""); else location.replace("./"); return; }
    if (!valid(cached)) cached = null;
    var early = cached && tplFor(cached) ? getText(tplFor(cached)).catch(function () { return null; }) : null;
    var fresh = sess.expires_at * 1000 > Date.now() + 30000;
    var me = fresh ? hubMe(sess.access_token, 2500) : Promise.reject(new Error("expired"));
    me.then(function (m) {
      if (m === null) { hubOut("다시 로그인해 주세요."); return; }
      hubOpen(m, cached && cached.edition === m.edition ? early : null);
    }, function (e) {
      if (e && e.status === 401 && !cached) { hubOut("다시 로그인해 주세요."); return; }
      // 인터넷이 느리거나 로그인이 오래돼도 지난 업체로 열어요 (화면이 로그인을 새로 고쳐요)
      if (cached) hubOpen({ shop: cached.shop, name: cached.name, edition: cached.edition, hub: true, paused: false }, early);
      else hubLogin("인터넷 연결을 확인하고 다시 로그인해 주세요.");
    });
  }

  /* ── 업체 정보 · 틀 받기 ── */
  function getJSON(url) {
    return fetch(url, { cache: "no-cache" }).then(function (r) {
      if (r.status === 404) return null;
      if (!r.ok) throw new Error("HTTP " + r.status);
      return r.json();
    });
  }
  // 화면 받기: 10초 제한 → 성공하면 기기에 보관, 실패하면 보관본으로
  var BOX = "hm-screen-v1";
  function abs(url) { return new URL(url, location.href).href; }
  function boxGet(url) {
    try { return caches.open(BOX).then(function (c) { return c.match(abs(url)); }).then(function (r) { return r ? r.text() : null; }).catch(function () { return null; }); }
    catch (e) { return Promise.resolve(null); }
  }
  function boxPut(url, text) {
    try { caches.open(BOX).then(function (c) { return c.put(abs(url), new Response(text, { headers: { "content-type": "text/html; charset=utf-8" } })); }).catch(function () {}); } catch (e) {}
  }
  function getText(url) {
    var ctl = window.AbortController ? new AbortController() : null;
    var timer = setTimeout(function () { if (ctl) ctl.abort(); }, 10000);
    return fetch(url, { cache: "no-cache", signal: ctl ? ctl.signal : undefined })
      .then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.text(); })
      .then(function (t) {
        clearTimeout(timer);
        if (!/<\/html>\s*$/i.test(t)) throw new Error("화면 파일이 온전하지 않아요");   // 중간에 잘린 파일은 쓰지 않고 보관본으로
        boxPut(url, t); return t;
      })
      .catch(function (e) {
        clearTimeout(timer);
        return boxGet(url).then(function (t) { if (t) return t; throw e; });
      });
  }
  function tplFor(d) { return TPL[d.edition][PAGE]; }

  function fill(html, d, code, tplUrl) {
    var authKey = d.authKey || ("sb-" + d.ref + "-auth-token");   // Supabase 기본값과 같음 → 예전 주소의 로그인 그대로
    html = all(html, "__SHOP_NAME__", d.name);
    html = all(html, "__SUPABASE_REF__", d.ref);
    html = all(html, "__SUPABASE_KEY__", d.key);
    html = all(html, "__AUTH_KEY__", authKey);
    if (/__[A-Z_]+__/.test(html.replace(/__proto__|__esModule/g, ""))) throw new Error("틀에 바꾸지 못한 자리가 있어요");
    if (BASE) {   // 다른 주소에서는 화면 보안 규칙(CSP)에 화면 파일이 있는 곳을 더해요 (새 버전 확인용)
      html = all(html, "connect-src 'self'", "connect-src 'self' " + new URL(BASE).origin);
    }
    if (PAGE === "main") {
      // 가계부도 같은 업체로 (오더 화면 안에서 열려요)
      var hubMode = code === HUB.code;
      if (!hubMode) html = all(html, 'href="./ledger.html"', 'href="./ledger.html?s=' + encodeURIComponent(code) + '"');
      // 🔄 새 버전 확인: 이 앱 주소 대신 실제 화면 틀을 비교 · 새로고침해도 업체 코드 유지
      html = all(html, 'fetch(location.pathname + "?ver=" + Date.now()', 'fetch(' + JSON.stringify(abs(tplUrl)) + ' + "?ver=" + Date.now()');
      if (!hubMode) html = all(html, 'location.replace(location.pathname + "?v=" + m[1] + location.hash)', 'location.replace(location.pathname + "?s=' + code + '&v=" + m[1] + location.hash)');
      // 로그인 화면 아래 「업체 코드 바꾸기」
      var sw = '<script>(function(){function a(){var f=document.getElementById("lgForm");if(!f||document.getElementById("hmSwitch"))return;'
        + 'var l=document.createElement("a");l.id="hmSwitch";l.href=' + JSON.stringify(hubMode ? "./?reset=1" : "./?reset=1&code=1") + ';l.textContent=' + JSON.stringify(hubMode ? "오더혜 로그인 화면으로" : "업체 코드 바꾸기 (지금: " + code + ")") + ';'
        + 'l.style.cssText="display:block;text-align:center;margin-top:12px;font-size:12.5px;color:inherit;opacity:.6;text-decoration:underline";f.appendChild(l);}'
        + 'a();document.addEventListener("DOMContentLoaded",a);})();<\/script>';
      var at = html.lastIndexOf("</body>");
      html = at > -1 ? html.slice(0, at) + sw + html.slice(at) : html + sw;
    }
    return html;
  }

  function show(html) { document.open(); document.write(html); document.close(); }

  /* ── 시작 ── */
  var qs = new URLSearchParams(location.search);
  if (qs.has("reset")) { lsDel(KEY); if (PAGE === "main") { if (qs.has("code")) askCode(""); else hubLogin(""); return; } }
  if (qs.has("code") && PAGE === "main") { askCode(""); return; }                       // 기존 업체: 업체 코드로
  var code = (qs.get("s") || lsGet(KEY) || "").trim().toLowerCase();
  if (code === HUB.code) { hubStart(); return; }                                          // 새 업체: 로그인으로 연결된 업체
  if (!code) { if (PAGE === "main") hubLogin(""); else location.replace("./"); return; }
  if (!CODE_RE.test(code)) { askCode("업체 코드 모양이 맞지 않아요.", code); return; }

  // 주소에 업체 코드를 남겨 둬요 (폰 「홈 화면에 추가」 아이콘도 우리 가게로 바로 열리게)
  if (qs.get("s") !== code && PAGE === "main") {
    try { history.replaceState(null, "", location.pathname + "?s=" + encodeURIComponent(code) + location.hash); } catch (e) {}
  }

  var cached = null;
  try { cached = JSON.parse(lsGet(DATA + code) || "null"); } catch (e) {}
  if (!valid(cached)) cached = null;
  var early = cached && tplFor(cached) ? getText(tplFor(cached)).catch(function () { return null; }) : null;   // 동시에 받기

  getJSON(at("app/s/" + code + ".json", "./s/" + code + ".json")).then(function (d) {
    if (d === null) { lsDel(KEY); lsDel(DATA + code); askCode("「" + code + "」 업체 코드가 없어요. 다시 확인해 주세요.", code); return; }
    if (!valid(d)) throw new Error("업체 정보 형식이 맞지 않아요");
    lsSet(KEY, code); lsSet(DATA + code, JSON.stringify(d));
    if (d.paused) { note("잠시 멈춰 있어요", esc(d.name) + " 오더는 지금 이용이 멈춰 있어요.<br>이용료 확인이나 다시 열기는 오더혜에 문의해 주세요. 그동안 넣은 주문·고객 데이터는 그대로 보관돼요.", true); return; }
    var tpl = tplFor(d);
    if (!tpl) { note("PRO 기능이에요", "가계부는 오더 PRO에서 쓸 수 있어요.<br>업그레이드는 오더혜에 문의해 주세요.", false); return; }
    var p = (early && cached.edition === d.edition) ? early.then(function (t) { return t || getText(tpl); }) : getText(tpl);
    return p.then(function (html) { show(fill(html, d, code, tpl)); });
  }).catch(function (e) {
    // 인터넷이 잠깐 끊겨도 지난번 업체 정보로 열어 봐요
    if (cached && early) {
      early.then(function (t) { if (t) show(fill(t, cached, code, tplFor(cached))); else throw e; })
        .catch(function () { note("연결이 안 돼요", "인터넷 연결을 확인하고 새로고침해 주세요.<br><small>" + esc(e.message || e) + "</small>", true); });
      return;
    }
    note("연결이 안 돼요", "인터넷 연결을 확인하고 새로고침해 주세요.<br><small>" + esc(e.message || e) + "</small>", true);
  });
})();
