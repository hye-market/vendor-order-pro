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
 *         로그인 버튼을 누르면 비밀번호 확인과 동시에 지난번 판(PRO/basics) 화면을 받고, 서버 연결도 미리 열어 둬요(preconnect).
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
  var KEY = "hm-shop", DATA = "hm-shop-data:", LAST_ED = "hm-last-ed";
  var KAKAO = "https://pf.kakao.com/_xnwteX";
  var KAKAO_CHAT = KAKAO + "/chat";   // 오더혜 카카오톡 채널 1:1 대화창 바로 열기
  // 셀러헬퍼식 공용 서버 (live-order). 공개 키만 (sb_publishable_)
  var HUB = { code: "@hub", ref: "pderfthftwkemhyxwrzx", key: "sb_publishable_fhfbUFfz6MUVbF2yGutuIw_mPk9eSlu", authKey: "orderhye-hub-auth" };
  var HUB_URL = "https://" + HUB.ref + ".supabase.co";
  var TPL = {
    pro:    { main: at("release/pro/index.html", "../release/pro/index.html"),       ledger: at("release/pro/ledger.html", "../release/pro/ledger.html"), privacy: at("release/pro/privacy.html", "../release/pro/privacy.html") },
    basics: { main: at("release/basics/index.html", "../release/basics/index.html"), ledger: null,                                                         privacy: at("release/basics/privacy.html", "../release/basics/privacy.html") },
    simple: { main: at("release/simple/index.html", "../release/simple/index.html"), ledger: null,                                                         privacy: at("release/simple/privacy.html", "../release/simple/privacy.html") },
    zero:   { main: at("release/zero/index.html", "../release/zero/index.html"),     ledger: null,                                                         privacy: at("release/zero/privacy.html", "../release/zero/privacy.html") }   // SIMPLE 에서 닉네임·상품·사이즈 입력을 뺀 판 (2026-12-24)
  };
  // 판 이름 (화면 글자) · 신청서 종류
  function edName(e) { return e === "pro" ? "PRO" : e === "simple" ? "SIMPLE" : e === "zero" ? "ZERO" : "BASIC"; }
  function edPlan(e) { return e === "pro" ? "pro" : e === "simple" ? "simple" : e === "zero" ? "zero" : "basics"; }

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
      && (d.edition === "pro" || d.edition === "basics" || d.edition === "simple" || d.edition === "zero")
      && (d.authKey == null || /^[A-Za-z0-9_-]{3,80}$/.test(d.authKey));
  }

  /* ── 화면: 업체 코드 넣기 · 안내 ── */
  function screen(inner) {
    document.title = "오더혜";
    document.body.innerHTML = '<a class="hm-sales" href="https://orderhye.github.io/" title="오더혜 판매 안내 보기">판매 안내<svg viewBox="0 0 16 16" width="13" height="13" aria-hidden="true"><path d="M5 11 11 5M6 5h5v5" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg></a><main class="hm">' + inner + (PAGE === "main" && !APPED() ? '<button type="button" class="hm-inst" id="hmInst"><img src="./icons/icon-192.png" alt="" width="20" height="20">앱으로 설치</button>' : "")
      + '<p class="hm-foot">by 오더혜 · <a href="' + KAKAO + '" target="_blank" rel="noopener">문의</a></p></main>';
    var b = document.getElementById("hmInst");
    if (b) b.onclick = function () { install(b.parentNode, b); };
  }

  /* ── 📲 앱으로 설치 (홈 화면 아이콘) ──
   * 갤럭시·안드로이드(크롬·삼성 인터넷): 「설치」 창을 바로 띄워요 · 아이폰·아이패드: 공유 → 홈 화면에 추가 안내
   * 이미 앱으로 열었으면 버튼을 숨겨요. 받는 곳 안내 한 주소 = orderhye.github.io/download/ */
  var DL = "https://orderhye.github.io/download/";
  var IOS = /iPhone|iPad|iPod/.test(navigator.userAgent) || (/Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints > 1);
  var askInstall = null;
  function APPED() { try { return navigator.standalone === true || matchMedia("(display-mode: standalone)").matches; } catch (e) { return false; } }
  window.addEventListener("beforeinstallprompt", function (e) { e.preventDefault(); askInstall = e; });
  function install(box, btn) {
    var old = document.getElementById("hmInstTip"); if (old) old.remove();
    if (askInstall) {
      var ev = askInstall; askInstall = null;
      ev.prompt();
      (ev.userChoice || Promise.resolve({})).then(function (c) { if (c && c.outcome === "accepted" && btn) btn.textContent = "설치했어요 · 홈 화면의 Order Hye 아이콘으로 열어요"; });
      return;
    }
    var tip = document.createElement("div"); tip.id = "hmInstTip"; tip.className = "hm-tip";
    tip.innerHTML = IOS
      ? '<b>아이폰·아이패드</b><ol><li><b>사파리</b>로 이 주소를 열어요 (카톡 안에서 열었으면 오른쪽 아래 「⋯ → 다른 브라우저로 열기」)</li><li>아래 가운데 <b>공유 버튼(□↑)</b>을 눌러요</li><li><b>「홈 화면에 추가」</b> → 오른쪽 위 <b>「추가」</b></li></ol>'
      : '<b>갤럭시·안드로이드</b><ol><li><b>크롬</b>이나 <b>삼성 인터넷</b>으로 이 주소를 열어요 (카톡 안이면 「⋮ → 다른 브라우저로 열기」)</li><li>오른쪽 위 <b>⋮(또는 ≡) 메뉴 → 「앱 설치」 또는 「홈 화면에 추가」</b></li></ol><b>컴퓨터</b><ol><li>크롬 주소창 오른쪽 <b>설치(🖥↓) 아이콘</b> → 「설치」</li></ol>';
    tip.innerHTML += '<a href="' + DL + '" target="_blank" rel="noopener">그림으로 보는 설치 안내</a>';
    box.insertBefore(tip, btn ? btn.nextSibling : null);
  }
  /* ── 처음 열 때 첫 화면 · 요금 안내 (혜 2026-12-15 「다운 후 첫 화면·로그인 유도(카톡)·월정액 소개」) ──
   * 첫 화면: 이 기기에서 로그인한 적이 없고 첫 방문이면 한 번 (로그인 · 3일 무료체험 · 데모 둘러보기)
   * 요금 안내(?plans=1): ZERO·SIMPLE·BASIC·PRO·송금링크 카드 (2026-12-16 혜: 월 4,900 · 9,900 · 14,900원, 오픈 특가 없음 · 2026-12-24 혜: ZERO 월 1,900원) + 3일 무료체험 신청서(오더혜 관리 고객 목록으로 자동)
   * ★ 아이폰 스토어 앱(사용자 에이전트에 OrderHye-iOS 표시)에서는 애플 규칙상 가격·송금 안내를 숨기고 무료체험 신청만 보여요 */
  var WELCOMED = "hm-welcomed";
  function storeIOS() { return /OrderHye-iOS/.test(navigator.userAgent); }
  var PLANS = [
    { id: "zero", name: "ZERO", who: "수량과 금액만 빠르게 세면 되는 셀러", price: "1,900", day: "하루 63원",
      pts: ["수량·단가만 넣는 가장 빠른 입력 · 가격 고정", "입금·카드 체크 · 오늘 판매·입금·미입금 숫자", "방송 마감 결과 · 엑셀 · 휴지통"] },
    { id: "simple", name: "SIMPLE", who: "주문 받고 입금만 확인하면 되는 셀러", price: "4,900", day: "하루 163원",
      pts: ["라방 중 실시간 주문 입력 · 상품·가격 고정", "입금·카드 체크 · 미입금 고객 모아 보기", "입금 안내 문구 카톡 복붙 · 엑셀"] },
    { id: "basics", name: "BASIC", who: "라방 주문 정리를 처음 시작하는 셀러", price: "9,900", day: "하루 330원",
      pts: ["SIMPLE 기능 전부", "고객별 누적·VIP · 순이익 계산", "상품 즐겨찾기·방송별 세트 · 달러 정산서"] },
    { id: "pro", name: "PRO", who: "택배·장부까지 한 번에 끝내는 셀러", price: "14,900", day: "하루 497원", best: true,
      pts: ["BASIC 기능 전부", "플랫폼별 수익 · 손익관리 · 가계부", "택배센터(송장·주소록)", "킵·주의 고객 · 쿠폰 · 채널별 매출 그래프"] },
    // 송금링크 = 판과 따로 파는 실시간 이체 상품 (혜 2026-12-16: 설치비 5,000원 한 번, 월 이용료 없음)
    { id: "pay", name: "송금링크", tag: "실시간 이체", who: "방송 중에 손님이 QR로 바로 입금하게 하고 싶은 셀러", priceTxt: "설치비 5,000원", day: "한 번만 · 월 이용료 없음", demo: "../pay/",
      pts: ["우리 가게 계좌 전용 송금 페이지 + QR", "손님이 찍으면 은행 앱이 바로 열리고 계좌번호 자동 복사", "이체 수수료 없음 · 어느 판과도 함께"] }
  ];
  function welcomeScreen() {
    lsSet(WELCOMED, "1");
    // 이 화면 주소를 ?home=1 로 남겨요 → 데모에서 뒤로가기 하면 이 첫 화면이 다시 보여요 (혜 2026-12-15)
    if (!qs.has("home")) { try { history.replaceState(null, "", location.pathname + "?home=1"); } catch (e) {} }
    screen('<div class="hm-card"><img class="hm-mark" src="./icons/logo-mark.png" alt="Order Hye" width="104" height="115"><p class="hm-eye">Live Commerce Order</p>'
      + '<h1 class="hm-h">라방 주문을 한 화면에서</h1>'
      + '<ul class="hm-feat"><li><b>주문 입력</b><span>방송 중 엔터 한 번으로</span></li><li><b>입금 확인</b><span>미입금·차액 고객 모아 보기</span></li><li><b>택배·정산</b><span>송장·손익까지 자동으로</span></li></ul>'
      + '<a class="hm-btn" href="./?login=1" id="wcLogin">로그인</a>'
      + '<a class="hm-btn hm-line" href="./?plans=1">3일 무료체험 · 요금 안내</a>'
      + DEMO_BOX + '</div>');
  }
  // 데모 둘러보기 (첫 화면·데모 고르기 공통): ZERO·SIMPLE 은 로그인 없이 바로, PRO·basics 는 데모 아이디로 (혜 2026-12-15)
  var DEMO_BOX = '<div class="hm-demos" id="wcDemos"><p class="hm-demos-h">데모 둘러보기 <span>기기마다 1시간</span></p>'
    + '<a class="hm-demo-go" href="./?s=demo-zero"><b>ZERO</b><span>로그인 없이 바로</span></a>'
    + '<a class="hm-demo-go" href="./?s=demo-simple"><b>SIMPLE</b><span>로그인 없이 바로</span></a>'
    + '<a class="hm-demo-go" href="./?s=demo-basics"><b>BASIC</b><span>데모 아이디로</span></a>'
    + '<a class="hm-demo-go" href="./?s=demo"><b>PRO</b><span>데모 아이디로</span></a></div>';
  function demoPick() {
    screen('<div class="hm-card"><img class="hm-mark" src="./icons/logo-mark.png" alt="Order Hye" width="88" height="98"><p class="hm-eye">Demo</p><h1 class="hm-h">데모 둘러보기</h1>'
      + '<p class="hm-sub">예시 가게로 실제 화면을 써 봐요. 기기마다 <b>1시간</b> 열려요.</p>'
      + DEMO_BOX
      + '<a class="hm-link" href="./?login=1">로그인 화면으로</a></div>');
  }
  function plansScreen() {
    var ios = storeIOS();
    var cards = PLANS.map(function (p) {
      return '<div class="hm-plan' + (p.best ? " best" : "") + '"><div class="hm-plan-h"><b>' + p.name + '</b>' + (p.best ? '<i>추천</i>' : p.tag ? '<i>' + p.tag + '</i>' : "") + '</div><p class="hm-plan-w">' + p.who + '</p>'
        + (ios ? "" : '<p class="hm-plan-p"><b>' + (p.priceTxt || '월 ' + p.price + '원') + '</b><span>' + p.day + '</span></p>')
        + '<ul>' + p.pts.map(function (x) { return "<li>" + x + "</li>"; }).join("") + '</ul>'
        + (p.demo && !ios ? '<a class="hm-link" href="' + p.demo + '" target="_blank" rel="noopener">예시 보기 ↗</a>' : "") + '</div>';
    }).join("");
    document.title = "오더혜 · 요금 안내";
    screen('<div class="hm-card hm-wide"><img class="hm-mark" src="./icons/logo-mark.png" alt="Order Hye" width="80" height="89"><p class="hm-eye">Plans</p>'
      + '<h1 class="hm-h">' + (ios ? "판 고르기" : "월정액 요금") + '</h1>'
      + '<p class="hm-sub"><b>3일 무료체험</b> 후 결정해요. 자동 결제는 없어요.' + (ios ? "" : '<br>처음 설치비 5,000원(한 번만) · 판을 올려도 추가 비용 없이 데이터 그대로.<br>업체전용(독립 데이터·전용 계정·별도 환경) · 맞춤개발은 상담 후 견적.') + '</p>'
      + '<div class="hm-plans">' + cards + '</div>'
      + '<div class="hm-apply" id="hmApply"></div>'
      + '<a class="hm-btn hm-line" href="' + KAKAO_CHAT + '" target="_blank" rel="noopener">카카오톡으로 상담하기</a>'
      + (ios ? "" : '<a class="hm-btn hm-line" id="hmPay" href="../pay/" target="_blank" rel="noopener">이용료 송금 (오더혜 송금링크)</a>')
      + '<a class="hm-link" href="./?login=1">이미 아이디가 있어요 · 로그인</a></div>');
    ohApplyForm({ box: document.getElementById("hmApply"), plan: "pro", plans: [["pro", "PRO"], ["basics", "BASIC"], ["simple", "SIMPLE"], ["zero", "ZERO"]],
      title: "3일 무료체험 신청", sub: "체험 아이디·비밀번호를 카카오톡(또는 문자)으로 보내 드려요.", msg: "앱 요금 안내에서 3일 무료체험 신청", page: "app-plans" + (ios ? "-ios" : ""),
      kakao: KAKAO, rpc: CRM.rpc, key: CRM.key, accent: "#2a2b28" });
  }
  // 「앱으로 설치」 안내 화면 (다운로드 페이지 → …/app/?install=1)
  function installScreen() {
    var on = APPED();
    screen('<div class="hm-card"><img class="hm-mark" src="./icons/logo-mark.png" alt="Order Hye" width="120" height="133"><p class="hm-eye">App</p>'
      + '<h1 class="hm-h">' + (on ? "앱으로 열려 있어요" : "오더혜 앱 설치") + '</h1>'
      + '<p class="hm-sub">' + (on ? "홈 화면의 <b>Order Hye</b> 아이콘으로 열면 돼요." : "홈 화면에 <b>Order Hye</b> 아이콘이 생겨요.<br>기능이 바뀌어도 다시 받을 필요 없이 늘 최신으로 열려요.") + '</p>'
      + (on ? "" : '<button type="button" class="hm-btn" id="hmInstBig">지금 설치하기</button>')
      + '<a class="hm-btn hm-line" href="./">오더혜 열기 (로그인)</a></div>');
    var b = document.getElementById("hmInstBig"), s = document.getElementById("hmInst");
    if (s) s.remove();
    if (b) b.onclick = function () { install(b.parentNode, b); };
  }
  // 빠른 시작·끊김 대비 (app/sw.js) — 입구·loader 만 보관, 데이터·화면 파일은 그대로
  try { if ("serviceWorker" in navigator && window.isSecureContext) navigator.serviceWorker.register("./sw.js").catch(function () {}); } catch (e) {}
  function askCode(msg, prefill) {
    screen('<div class="hm-card"><img class="hm-mark" src="./icons/logo-mark.png" alt="Order Hye" width="96" height="107">'
      + '<p class="hm-sub">오더혜에서 받은 <b>업체 코드</b>를 넣어 주세요.<br>한 번 넣으면 이 기기가 기억해요.</p>'
      + '<form id="hmForm"><input id="hmCode" class="hm-in" placeholder="업체 코드 (예: tomato)" autocapitalize="none" autocomplete="off" spellcheck="false" inputmode="url" value="' + esc(prefill || "") + '">'
      + '<button class="hm-btn" type="submit">들어가기</button></form>'
      + (msg ? '<p class="hm-err">' + esc(msg) + '</p>' : "")
      + '<a class="hm-ask" href="' + KAKAO + '" target="_blank" rel="noopener">코드를 모르면 오더혜 문의</a></div>');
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
    screen('<div class="hm-card"><img class="hm-mark" src="./icons/logo-mark.png" alt="Order Hye" width="96" height="107"><h1 class="hm-h">' + title + '</h1><p class="hm-sub">' + body + '</p>'
      + '<a class="hm-btn" href="' + KAKAO + '" target="_blank" rel="noopener">오더혜 문의</a>'
      + (withSwitch ? '<a class="hm-link" href="./?reset=1&code=1">다른 업체 코드로 들어가기</a>' : "") + '</div>');
  }

  // 체험용 기간이 끝났을 때: 데이터는 그대로, 정식 신청서 바로
  function trialOver(d, me) {
    var ed = edName(d.edition), u = String(me.trial_until || "").split("-");
    screen('<div class="hm-card"><img class="hm-mark" src="./icons/logo-mark.png" alt="Order Hye" width="96" height="107"><h1 class="hm-h">체험 기간이 끝났어요</h1>'
      + '<p class="hm-sub">' + (u.length === 3 ? (+u[1]) + "월 " + (+u[2]) + "일로 " : "") + '오더 ' + ed + ' <b>체험용</b> 기간이 끝났어요.<br>정식으로 이어 쓰시면 <b>넣어 둔 주문·고객 데이터가 그대로</b>예요.</p>'
      + '<div id="hmApply"></div><a class="hm-btn hm-line" href="' + KAKAO + '" target="_blank" rel="noopener">오더혜 문의 (카카오톡)</a>'
      + '<a class="hm-link" href="./?reset=1" id="hbOut2">다른 아이디로 로그인</a></div>');
    ohApplyForm({ box: document.getElementById("hmApply"), plan: edPlan(d.edition), plans: [[edPlan(d.edition), "정식 " + ed], [d.edition === "pro" ? "basics" : "pro", d.edition === "pro" ? "BASIC로" : "PRO로"]],
      title: "정식 이용 신청", sub: "체험 계정(" + (me.shop || "") + ")의 데이터를 그대로 이어서 쓰게 해 드려요.", msg: "체험용 " + (me.shop || "") + " 기간 끝 → 정식 신청", page: "app-trial-end:" + (me.shop || ""), kakao: KAKAO, rpc: CRM.rpc, key: CRM.key });
    document.getElementById("hbOut2").onclick = function (e) { e.preventDefault(); hubOut(""); };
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
    return { name: me.name || "오더", ref: HUB.ref, key: HUB.key, edition: me.edition, authKey: HUB.authKey, shop: me.shop, trial: /^demo-[bpsz][0-9]{2}$/.test(me.shop || ""), trialUntil: me.trial_until || null };
  }
  function hubLogin(msg, prefill) {
    lsDel(DATA + HUB.code); warm(HUB_URL);
    var tq = new URLSearchParams(location.search), tk = tq.get("trial");
    tk = tk === "pro" ? "PRO" : tk === "basics" ? "BASIC" : tk === "simple" ? "SIMPLE" : tk === "zero" ? "ZERO" : "";
    if (prefill == null || prefill === "") { var qid = (tq.get("id") || "").trim().toLowerCase(); if (/^[a-z0-9._-]{2,30}$/.test(qid)) prefill = qid; }
    screen('<div class="hm-card"><img class="hm-mark" src="./icons/logo-mark.png" alt="Order Hye" width="96" height="107">'
      + (tk ? '<h1 class="hm-h"><b class="hm-tag t" style="vertical-align:2px">체험용</b>오더 ' + tk + ' 체험 로그인</h1>' : '')
      + '<p class="hm-sub">오더혜에서 받은 <b>아이디·비밀번호</b>로 들어가요.<br>한 번 로그인하면 이 기기가 기억해요.</p>'
      + '<form id="hbForm" autocomplete="on"><input id="hbId" class="hm-in" placeholder="아이디" autocapitalize="none" autocomplete="username" spellcheck="false" value="' + esc(prefill || "") + '">'
      + '<input id="hbPw" class="hm-in" type="password" placeholder="비밀번호" autocomplete="current-password" style="margin-top:8px">'
      + '<button class="hm-btn" id="hbBtn" type="submit">로그인</button></form>'
      + '<p class="hm-err" id="hbErr">' + (msg ? esc(msg) : "") + '</p>'
      + '<a class="hm-btn hm-line" href="' + KAKAO_CHAT + '" target="_blank" rel="noopener">카카오톡으로 아이디 받기</a>'
      + '<p class="hm-note">아이디·비밀번호는 오더혜 카카오톡으로 보내 드려요. 받은 링크를 누르면 아이디가 채워져 있어요.</p>'
      + '<a class="hm-link" href="./?code=1">업체 코드로 들어가기 (기존 업체)</a>'
      + '<a class="hm-link" href="./?plans=1">요금 안내 · 3일 무료체험</a>'
      + '<div class="hm-kind"><p><b class="hm-tag t">체험용</b>오더혜가 보내 준 <b>내 가게 전용 체험 아이디</b>(zero01·simple01·basic01·pro01…)는 위에서 로그인해요. 체험 기간 뒤 정식으로 이어 쓰면 데이터 그대로예요.</p>'
      + '<p><b class="hm-tag d">데모용</b>누구나 둘러보는 <b>홍보용 체험판</b> · 기기마다 1시간</p><div class="hm-demo"><a href="./?s=demo">오더 PRO 데모</a><a href="./?s=demo-basics">오더 BASIC 데모</a><a href="./?s=demo-simple">오더 SIMPLE 데모</a><a href="./?s=demo-zero">오더 ZERO 데모</a></div></div>'
      + '<details class="hm-help"><summary>사용법</summary><ol>'
      + '<li>오더혜가 카톡으로 보내 준 <b>아이디·비밀번호</b>를 넣고 로그인해요. 우리 가게 화면이 바로 열려요.</li>'
      + '<li><b>앱으로 설치</b>: 아래 「앱으로 설치」를 누르면 홈 화면에 오더혜 아이콘이 생겨요(갤럭시 「설치」 · 아이폰은 사파리 공유 → 「홈 화면에 추가」 · 컴퓨터는 크롬 설치). 기능이 바뀌어도 다시 받을 필요 없이 저절로 새 버전이에요. 다른 기기는 orderhye.github.io/download (QR).</li>'
      + '<li>한 번 로그인하면 계속 로그인돼 있어요. 주문 입력·입금 체크 등 자세한 사용법은 로그인 후 위쪽 「사용법」에 있어요.</li>'
      + '<li>비밀번호를 잊었거나 아이디가 없으면 「오더혜 문의」(카카오톡)로 알려 주세요.</li>'
      + '<li>예전부터 「?s=업체코드」 주소로 쓰던 업체는 그 주소 그대로 쓰거나 「업체 코드로 들어가기」를 눌러요.</li>'
      + '<li><b>체험용</b>(내 가게 전용 체험 아이디)은 시간 제한 없이 체험 기간 동안 써요. <b>데모용</b>(홍보용 체험판)은 기기마다 처음 연 때부터 1시간 뒤 닫혀요 — 다시 로그인해도 다시 열리지 않아요.</li>'
      + '</ol></details></div>');
    var f = document.getElementById("hbForm"), id = document.getElementById("hbId"), pw = document.getElementById("hbPw"), btn = document.getElementById("hbBtn"), err = document.getElementById("hbErr");
    (prefill ? pw : id).focus();
    f.onsubmit = function (e) {
      e.preventDefault();
      var u = id.value.trim().toLowerCase(), p = pw.value;
      if (!u || !p) { err.textContent = "아이디와 비밀번호를 입력해 주세요."; return; }
      btn.disabled = true; btn.textContent = "로그인 중…"; err.textContent = "";
      // 빠르게: 비밀번호 확인과 동시에 지난번에 쓴 판(PRO/basics) 화면을 미리 받아요 (판이 다르면 그때 받기)
      var lastEd = lsGet(LAST_ED), pre = lastEd && TPL[lastEd] && TPL[lastEd][PAGE] ? getText(TPL[lastEd][PAGE]).catch(function () { return null; }) : null;
      var email = u.indexOf("@") > -1 ? u : u + "@liveorder.local";
      hubFetch("/auth/v1/token?grant_type=password", { method: "POST", body: JSON.stringify({ email: email, password: p.length < 6 ? "lo-" + p + "-pin" : p }) })
        .then(function (s) {
          if (!s || !s.access_token) throw new Error("로그인 응답이 이상해요");
          if (!s.expires_at) s.expires_at = Math.floor(Date.now() / 1000) + (s.expires_in || 3600);
          lsSet(HUB.authKey, JSON.stringify(s));   // 화면(supabase-js)이 이 로그인을 그대로 이어 써요
          return hubMe(s.access_token);
        })
        .then(function (me) { hubOpen(me, me && me.edition === lastEd ? pre : null); })
        .catch(function (e2) {
          btn.disabled = false; btn.textContent = "로그인";
          err.textContent = (e2.status === 400 || /invalid/i.test(e2.message)) ? "아이디 또는 비밀번호가 맞지 않아요."
            : e2.status === 429 ? "로그인을 여러 번 시도했어요. 잠시 뒤 다시 해 주세요." : "인터넷 연결을 확인해 주세요.";
        });
    };
  }
  function hubOut(msg) { lsDel(HUB.authKey); lsDel(KEY); hubLogin(msg); }
  // 서버가 알려 준 업체로 화면 열기 (early = 미리 받아 둔 화면)
  function hubOpen(me, early) {
    if (/[?&](login|home)=/.test(location.search)) { try { history.replaceState(null, "", location.pathname + location.hash); } catch (e) {} }   // 로그인 뒤 주소는 깔끔하게
    if (!me || !me.shop) { hubOut("이 아이디는 아직 업체에 연결되지 않았어요. 오더혜에 문의해 주세요."); return; }
    if (!me.hub) {
      if (me.admin) {
        lsSet(KEY, HUB.code);
        screen('<div class="hm-card"><img class="hm-mark" src="./icons/logo-mark.png" alt="Order Hye" width="96" height="107"><h1 class="hm-h">관리자 계정이에요</h1>'
          + '<p class="hm-sub">업체 추가·PRO 전환·정지·사용량은 관리자 화면에서 해요.<br>혜마켓 오더(내 가게)는 아래 버튼으로 열어요.</p>'
          + '<a class="hm-btn" href="./admin.html">관리자 화면 열기</a><a class="hm-btn hm-line" href="https://hye-market.github.io/order/" id="hbMine">혜마켓 오더 열기</a><a class="hm-link" href="./?reset=1" id="hbOut">로그아웃</a></div>');
        document.getElementById("hbOut").onclick = function (e) { e.preventDefault(); hubOut(""); };
        return;
      }
      hubOut("이 아이디는 앱 로그인용이 아니에요. 업체 코드로 들어가거나 오더혜에 문의해 주세요.");
      return;
    }
    var d = hubShop(me);
    if (!valid(d)) { hubOut("업체 정보가 아직 다 준비되지 않았어요. 오더혜에 문의해 주세요."); return; }
    lsSet(KEY, HUB.code); lsSet(DATA + HUB.code, JSON.stringify(d)); lsSet(LAST_ED, d.edition);
    if (me.paused) { note("잠시 멈춰 있어요", esc(d.name) + " 오더는 지금 이용이 멈춰 있어요.<br>이용료 확인이나 다시 열기는 오더혜에 문의해 주세요. 그동안 넣은 주문·고객 데이터는 그대로 보관돼요.", false); return; }
    if (me.trial_over) { trialOver(d, me); return; }
    var tpl = tplFor(d);
    if (!tpl) { note("PRO 기능이에요", "가계부는 오더 PRO에서 쓸 수 있어요.<br>업그레이드는 오더혜에 문의해 주세요.", false); return; }
    return (early || getText(tpl)).then(function (t) { return t || getText(tpl); })
      .then(function (html) { show(fill(html, d, HUB.code, tpl)); })
      .catch(function (e) { note("연결이 안 돼요", "인터넷 연결을 확인하고 새로고침해 주세요.<br><small>" + esc(e.message || e) + "</small>", false); });
  }
  // 다시 열 때: 지난 업체 화면을 미리 받으면서 서버에 업체를 확인 (2.5초 안에 답이 없으면 지난 정보로)
  function hubStart() {
    var sess = hubSession(), cached = null;
    warm(HUB_URL);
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
    if (d.kind === "demo") {   // 데모(홍보용): 기기마다 1시간 + 끝나면 그 자리에서 체험 신청 (신청서 서버만 더 허용)
      html = headInject(html, demoScript(d, PAGE === "main"));
      if (PAGE === "main" && d.open && /^[a-z0-9-]{2,30}$/.test(d.open.id || "") && typeof d.open.pw === "string") html = headInject(html, openDemoScript({ id: d.open.id, pw: d.open.pw, key: d.authKey }));   // SIMPLE·ZERO 데모: 로그인 없이 바로 (데모마다 한 번)
      html = all(html, "connect-src 'self'", "connect-src 'self' https://qiftxoamhjptmxrhnqnd.supabase.co");
    }          // 데모(홍보용): 기기마다 1시간
    else if (d.trial && PAGE === "main") html = headInject(html, trialScript(d));           // 체험용(지정 계정)
    if (BASE) {   // 다른 주소에서는 화면 보안 규칙(CSP)에 화면 파일이 있는 곳을 더해요 (새 버전 확인용)
      html = all(html, "connect-src 'self'", "connect-src 'self' " + new URL(BASE).origin);
    }
    if (PAGE === "main") {
      // 📲 앱 정보(이름·아이콘): 화면이 문서를 통째로 바꾸므로 화면에도 넣어요 → 업체 화면에서도 「앱 설치」·「홈 화면에 추가」가 오더혜 아이콘으로
      html = headInject(html, '<link rel="manifest" href="./manifest.webmanifest"><link rel="apple-touch-icon" href="./icons/apple-180.png">');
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

  /* ── 데모(홍보용)·체험용 ──
   * 데모 = 누구나 같은 아이디로 보는 체험상점(?s=demo · ?s=demo-basics, 업체 정보 "kind":"demo")
   *        → 기기마다 처음 들어온 때부터 1시간. 서버(demo_enter·my_shop)가 막아서 다시 로그인·시크릿 창으로도 새로 시작 못 해요.
   *          이 기기 번호를 서버 요청마다 같이 보내요(x-ohye-device). 끝나면 「데모 시간이 끝났어요」 화면.
   * 체험용 = 앱주문관리에서 고객에게 지정한 zero01~ · simple01~ · basic01~ · pro01~ (서버 업체 demo-z01~ · demo-s01~ · demo-b01~ · demo-p01~) → 1시간 제한 없음, 「체험용」 표시만 */
  var APPLY = "https://orderhye.github.io/#apply";
  var CRM = { rpc: "https://qiftxoamhjptmxrhnqnd.supabase.co/rest/v1/rpc/crm_apply", key: "sb_publishable_eKlArOsIwfV7x49EjAV19A_KlU4blFi" };   // 판매 페이지 신청서와 같은 곳(앱주문관리로 자동 등록)
  /* 체험·정식 신청서 (짧게) — 데모 끝 화면·체험 끝 화면·데모 띠에서 바로 열려요.
   * 이 함수는 화면 틀 안에도 글자 그대로 넣어 써요(바깥 이름을 쓰지 않아요). o = {box, plan, plans, page, msg, title, sub, kakao, rpc, key} */
  function ohApplyForm(o) {
    function e(s) { return String(s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
    var I = "width:100%;box-sizing:border-box;height:44px;border:1px solid #c6c7c1;border-radius:10px;padding:0 12px;font-size:16px;margin-top:6px;color:#1d2026;background:#fff";
    var plans = o.plans || [[o.plan, ""]];
    o.box.innerHTML = '<form style="text-align:left;margin-top:4px">'
      + '<div style="font-weight:800;font-size:15px;margin-bottom:2px">' + e(o.title) + '</div>'
      + (o.sub ? '<div style="font-size:12.5px;color:#667;line-height:1.5">' + e(o.sub) + '</div>' : '')
      + (plans.length > 1 ? '<div style="display:flex;' + (plans.length > 3 ? "flex-wrap:wrap;" : "") + 'gap:6px;margin-top:8px">' + plans.map(function (p, i) { return '<label style="flex:1' + (plans.length > 3 ? " 1 40%" : "") + ';display:flex;align-items:center;justify-content:center;gap:5px;height:40px;border:1px solid #c6c7c1;border-radius:10px;font-weight:700;font-size:13px;cursor:pointer"><input type="radio" name="ohPl" value="' + e(p[0]) + '"' + (i === 0 ? " checked" : "") + '>' + e(p[1]) + '</label>'; }).join("") + '</div>' : '')
      + '<input name="shop" maxlength="40" placeholder="가게 이름" autocomplete="organization" style="' + I + '">'
      + '<input name="name" maxlength="20" placeholder="성함" autocomplete="name" style="' + I + '">'
      + '<input name="phone" maxlength="13" inputmode="numeric" placeholder="연락처 010-0000-0000" autocomplete="tel" style="' + I + '">'
      + '<input name="hp" tabindex="-1" autocomplete="off" aria-hidden="true" style="position:absolute;left:-9999px;width:1px;height:1px;opacity:0">'
      + '<label style="display:flex;gap:7px;align-items:flex-start;margin-top:9px;font-size:12px;color:#556;line-height:1.45"><input type="checkbox" name="ok" style="margin-top:2px">개인정보(가게 이름·성함·연락처) 수집·이용에 동의해요. 신청 확인·안내 연락에만 쓰고 상담이 끝난 뒤 1년 보관해요.</label>'
      + '<p data-err style="color:#d33;font-size:13px;margin:8px 0 0;min-height:1px"></p>'
      + '<button type="submit" style="width:100%;height:48px;margin-top:8px;border:0;border-radius:12px;background:' + (o.accent || "#2a2b28") + ';color:#fff;font-weight:800;font-size:15px;cursor:pointer">신청서 보내기</button></form>';
    var f = o.box.querySelector("form"), er = f.querySelector("[data-err]"), ph = f.phone;
    ph.addEventListener("input", function () { var d = ph.value.replace(/[^0-9]/g, "").slice(0, 11); ph.value = d.length < 4 ? d : d.length < 8 ? d.slice(0, 3) + "-" + d.slice(3) : d.slice(0, 3) + "-" + d.slice(3, d.length - 4) + "-" + d.slice(-4); });
    f.onsubmit = function (ev) {
      ev.preventDefault(); er.textContent = "";
      var shop = f.shop.value.trim(), nm = f.name.value.trim(), tel = ph.value.replace(/[^0-9]/g, ""), pr = f.querySelector('input[name="ohPl"]:checked');
      var plan = pr ? pr.value : o.plan;
      if (!shop) { er.textContent = "가게 이름을 넣어 주세요"; f.shop.focus(); return; }
      if (!nm) { er.textContent = "성함을 넣어 주세요"; f.name.focus(); return; }
      if (!/^0[0-9]{8,10}$/.test(tel)) { er.textContent = "연락처를 다시 확인해 주세요 (010으로 시작)"; ph.focus(); return; }
      if (!f.ok.checked) { er.textContent = "개인정보 수집·이용에 동의해 주세요"; return; }
      var bt = f.querySelector("button"); bt.disabled = true; bt.textContent = "보내는 중…";
      var ff = window.__ohFetch || window.fetch;
      ff(o.rpc, { method: "POST", headers: { apikey: o.key, "content-type": "application/json" },
        body: JSON.stringify({ p_shop: shop, p_name: nm, p_phone: tel, p_plan: plan, p_source: "오더혜 앱", p_message: o.msg || "", p_page: o.page || "", p_hp: f.hp.value, p_platforms: "", p_orders: "" }) })
        .then(function (r) { return r.json().catch(function () { return {}; }).then(function (d) { if (!r.ok || !d.ok) throw new Error(d.error || "x"); }); })
        .then(function () {
          o.box.innerHTML = '<div style="text-align:center;padding:10px 0"><b style="font-size:16px">신청서가 접수됐어요</b><p style="font-size:13.5px;color:#556;line-height:1.6;margin:8px 0 12px"></p>'
            + '<a href="' + e(o.kakao) + '" target="_blank" rel="noopener" style="display:flex;align-items:center;justify-content:center;height:44px;border-radius:12px;background:transparent;border:1px solid #a9aaa3;box-sizing:border-box;color:#2a2b28;font-weight:700;text-decoration:none">오더혜 카카오톡 채널 추가</a></div>';
          o.box.querySelector("p").textContent = "오더혜가 확인하는 대로 " + ph.value + "(으)로 연락드릴게요.";
        })
        .catch(function (x) { bt.disabled = false; bt.textContent = "신청서 보내기"; er.textContent = x && x.message === "busy" ? "지금 신청이 많아요. 잠시 뒤 다시 보내거나 카카오톡으로 문의해 주세요" : x && /^(shop|name|phone)$/.test(x.message) ? "입력한 내용을 다시 확인해 주세요" : "보내지 못했어요. 인터넷을 확인하거나 카카오톡으로 문의해 주세요"; });
    };
  }
  /* 로그인 없이 바로 여는 데모 (업체 정보 "open": {id, pw} — 지금은 SIMPLE·ZERO 데모만, 혜 2026-12-15)
   * 로그인 화면이 뜨면 데모 아이디를 대신 넣고 눌러요. 실패하면 한 번만 하고 그대로 로그인 화면(이 창에서 다시 시도 안 함) */
  function openDemoScript(o) {
    return '<script>(function(){var O=' + JSON.stringify({ id: o.id, pw: o.pw }) + ',K=' + JSON.stringify("ohye-open-try:" + (o.key || o.id)) + ',n=0;'
      + 'try{if(sessionStorage.getItem(K))return;}catch(e){}'
      + 'var t=setInterval(function(){if(++n>80){clearInterval(t);return}var f=document.getElementById("lgForm"),i=document.getElementById("lgId"),p=document.getElementById("lgPw");'
      + 'if(!f||!i||!p)return;var l=document.getElementById("login");if(!l||l.classList.contains("hide")||!f.offsetParent)return;'
      + 'clearInterval(t);try{sessionStorage.setItem(K,"1")}catch(e){}i.value=O.id;p.value=O.pw;'
      + 'if(f.requestSubmit)f.requestSubmit();else{var b=document.getElementById("lgBtn");if(b)b.click()}},150);})();<\/script>';
  }
  function demoScript(d, main) {
    var host = "https://" + d.ref + ".supabase.co";
    var ed = edName(d.edition);
    var cfg = { H: host, K: d.key, KA: KAKAO, ED: ed, AK: d.authKey || "", RPC: CRM.rpc, RK: CRM.key, MAIN: !!main };
    return '<script>(function(){"use strict";var C=' + JSON.stringify(cfg) + ',H=C.H,K=C.K,KA=C.KA,ED=C.ED,AK=C.AK;'
      + 'var ohApplyForm=' + ohApplyForm.toString() + ';'
      // 기기 번호: 기기에 두 군데 보관 (하나가 지워져도 이어지게) — 관리자 화면(같은 주소)도 같은 번호를 써요
      + 'function rnd(){try{return crypto.randomUUID().replace(/-/g,"")}catch(e){return (Date.now().toString(36)+Math.random().toString(36).slice(2)+Math.random().toString(36).slice(2)).slice(0,32)}}'
      + 'var DV=null;try{DV=localStorage.getItem("ohye-dv")}catch(e){}'
      + 'if(!DV){var m=document.cookie.match(/(?:^|; )ohye-dv=([A-Za-z0-9-]{16,64})/);if(m)DV=m[1]}'
      + 'if(!/^[A-Za-z0-9-]{16,64}$/.test(DV||""))DV="dv-"+rnd();'
      + 'try{localStorage.setItem("ohye-dv",DV)}catch(e){}try{document.cookie="ohye-dv="+DV+"; max-age=31536000; path=/; samesite=lax; secure"}catch(e){}'
      + 'var of=window.fetch.bind(window);window.__ohFetch=of;var st={p:null,j:null,dead:false};'
      + 'function enter(a){return of(H+"/rest/v1/rpc/demo_enter",{method:"POST",headers:{apikey:K,authorization:a,"content-type":"application/json","x-ohye-device":DV},body:"{}"}).then(function(r){return r.ok?r.json():null}).catch(function(){return null})}'
      + 'function fmt(n){var h=Math.floor(n/60),mm=n%60;return h?h+"시간 "+(mm?mm+"분":""):mm+"분"}'
      + 'function card(inner){var o=document.createElement("div");o.style.cssText="position:fixed;inset:0;z-index:2147483646;background:rgba(40,40,36,.72);display:flex;align-items:center;justify-content:center;padding:16px;overflow:auto;font-family:Pretendard,system-ui,sans-serif";'
      + 'o.innerHTML="<div style=\\"max-width:390px;width:100%;max-height:96vh;overflow:auto;box-sizing:border-box;background:#ecece8;border:1px solid #c6c7c1;color:#2a2b28;border-radius:18px;padding:26px 22px;text-align:center\\"><img src=\\"./icons/logo-mark.png\\" alt=\\"Order Hye\\" width=\\"64\\" height=\\"71\\" style=\\"display:block;margin:0 auto 4px\\">"+inner+"</div>";(document.body||document.documentElement).appendChild(o);return o}'
      + 'function form(box,end){ohApplyForm({box:box,plan:"trial",plans:[["trial","무료체험 (내 가게 전용)"]].concat([[ED==="PRO"?"pro":ED==="SIMPLE"?"simple":ED==="ZERO"?"zero":"basics","바로 정식 "+ED]]),title:"무료체험 신청",sub:"내 가게 전용 체험용 계정을 보내 드려요. 체험 뒤 정식으로 이어 쓰면 데이터 그대로예요.",msg:"오더 "+ED+" 데모"+(end?" 1시간 사용 끝":" 사용 중")+" → 신청",page:"app-demo-"+(end?"end":"pill")+":"+ED.toLowerCase(),kakao:KA,rpc:C.RPC,key:C.RK})}'
      + 'function pill(j){var b=document.getElementById("ohDemo");if(!document.body||!C.MAIN)return;if(!b){b=document.createElement("div");b.id="ohDemo";b.style.cssText="position:fixed;left:50%;bottom:10px;transform:translateX(-50%);z-index:2147483000;background:#2a2b28;color:#f4f4f0;border-radius:999px;padding:7px 14px;font:600 12.5px/1.3 Pretendard,system-ui,sans-serif;box-shadow:0 6px 18px rgba(0,0,0,.25);white-space:nowrap;max-width:94vw;overflow:hidden;text-overflow:ellipsis";document.body.appendChild(b)}'
      + 'b.innerHTML="<b>데모용</b> · "+(j.exempt?"관리자 기기 · 시간 제한 없음":"이 기기에서 "+fmt(j.left_min)+" 남았어요")+" · <a href=\\"#\\" id=\\"ohPillApply\\" style=\\"color:#e6e1c8\\">무료체험 신청</a>";'
      + 'document.getElementById("ohPillApply").onclick=function(ev){ev.preventDefault();var o=card("<div id=\\"ohPf\\"></div><button id=\\"ohPfX\\" style=\\"margin-top:10px;background:none;border:0;color:#889;font-size:13px;text-decoration:underline;cursor:pointer\\">닫기</button>");form(o.querySelector("#ohPf"),false);o.querySelector("#ohPfX").onclick=function(){o.remove()}}}'
      + 'function over(){if(document.getElementById("ohEnd"))return;'
      + 'var o=card("<h2 style=\\"font-size:19px;margin:12px 0 6px\\">데모 시간이 끝났어요</h2><p style=\\"color:#556;font-size:13.5px;line-height:1.65;margin:0 0 12px\\">오더 "+ED+" <b>데모(홍보용)</b>는 기기마다 <b>1시간</b> 둘러볼 수 있어요.<br>아래 신청서를 보내 주시면 <b>내 가게 전용 체험용 계정</b>을 보내 드려요.</p><div id=\\"ohEf\\"></div><a href=\\""+KA+"\\" target=\\"_blank\\" rel=\\"noopener\\" style=\\"display:flex;align-items:center;justify-content:center;height:44px;margin-top:10px;border-radius:12px;background:transparent;border:1px solid #a9aaa3;box-sizing:border-box;color:#2a2b28;font-weight:700;text-decoration:none\\">오더혜 문의</a><button id=\\"ohOut\\" style=\\"margin-top:10px;background:none;border:0;color:#889;font-size:13px;text-decoration:underline;cursor:pointer\\">로그아웃</button>");'
      + 'o.id="ohEnd";form(o.querySelector("#ohEf"),true);var p=document.getElementById("ohDemo");if(p)p.remove();document.getElementById("ohOut").onclick=function(){try{if(AK)localStorage.removeItem(AK)}catch(e){}location.reload()}}'
      + 'function got(j){st.j=j;if(!j||!j.demo)return;if(!j.ok){st.dead=true;if(document.body)over();else document.addEventListener("DOMContentLoaded",over);return}if(document.body)pill(j);else document.addEventListener("DOMContentLoaded",function(){pill(j)})}'
      + 'function hdr(h){var x=new Headers(h||{});x.set("x-ohye-device",DV);return x}'
      // 빠르게: 로그인이 살아 있으면 데모 시간 확인을 화면 도구가 뜨기 전에 미리 시작 (주문 받기가 이 확인을 기다리지 않게)
      + 'try{var s0=JSON.parse(localStorage.getItem(AK)||"null");if(s0&&s0.access_token&&s0.expires_at*1000>Date.now()+60000)st.p=enter("Bearer "+s0.access_token).then(function(j){if(j)got(j);else st.p=null})}catch(e){}'
      + 'window.fetch=function(i,n){var u=typeof i==="string"?i:(i&&i.url)||"";if(u.indexOf(H)!==0)return of(i,n);'
      + 'n=n||{};var hh=hdr(n.headers||(typeof i!=="string"&&i.headers));var n2=Object.assign({},n,{headers:hh});'
      + 'var a=hh.get("authorization")||"";if(u.indexOf("/rest/v1/")<0||!a||a==="Bearer "+K||/demo_enter/.test(u))return of(i,n2);'
      + 'if(!st.p)st.p=enter(a).then(got);'
      + 'return st.p.then(function(){if(st.dead){over();var g=!n2.method||/^(GET|HEAD)$/i.test(n2.method);return new Response(g?"[]":JSON.stringify({message:"데모 시간이 끝났어요"}),{status:g?200:403,headers:{"content-type":"application/json"}})}return of(i,n2)})};'
      // 켜 둔 동안에도 2분마다 남은 시간 확인 (1시간이 지나면 바로 막힘)
      + 'setInterval(function(){var s=null;try{s=JSON.parse(localStorage.getItem(AK)||"null")}catch(e){}if(s&&s.access_token)enter("Bearer "+s.access_token).then(got)},120000);'
      // 로그인 화면: 「데모용」 표시
      + 'function lg(){var f=document.getElementById("lgForm");if(!f||document.getElementById("ohLgDemo"))return;var c=document.createElement("div");c.id="ohLgDemo";c.style.cssText="margin:0 0 14px;padding:10px 12px;border-radius:12px;background:#e6e7e2;color:#3a3b36;font-size:12.5px;line-height:1.55;border:1px solid #c6c7c1";'
      + 'c.innerHTML="<b style=\\"display:inline-block;background:#2a2b28;color:#f4f4f0;border-radius:4px;padding:1px 7px;margin-right:6px\\">데모용 "+ED+"</b><b>홍보용 체험판</b>이에요. 기기마다 <b>1시간</b> 둘러볼 수 있어요.<br>내 가게 전용 <b>체험용 계정(zero01·simple01·basic01·pro01…)</b>은 <a href=\\"./?trial="+(ED==="PRO"?"pro":ED==="SIMPLE"?"simple":ED==="ZERO"?"zero":"basics")+"\\" style=\\"color:inherit\\">체험용 로그인</a>에서 들어가요.";f.insertBefore(c,f.firstChild)}'
      + 'document.addEventListener("DOMContentLoaded",lg);var t=0,iv=setInterval(function(){lg();if(++t>40)clearInterval(iv)},250);'
      + '})();<\/script>';
  }
  // 체험용(지정 계정): 로그인 뒤 아래쪽에 「체험용 · ○월 ○일까지」 띠
  function trialScript(d) {
    var until = d.trialUntil || "", txt = "내 가게 전용 체험 계정이에요";
    if (until) {
      var p = until.split("-"), dd = Math.round((new Date(+p[0], +p[1] - 1, +p[2]) - new Date(new Date().getFullYear(), new Date().getMonth(), new Date().getDate())) / 86400000);
      txt = (+p[1]) + "월 " + (+p[2]) + "일까지 체험 (" + (dd > 0 ? "D-" + dd : "오늘까지") + ")";
    }
    return '<script>(function(){var T=' + JSON.stringify(txt) + ',KA=' + JSON.stringify(KAKAO) + ';function a(){if(!document.body||document.getElementById("ohTrial"))return;var b=document.createElement("div");b.id="ohTrial";'
      + 'b.style.cssText="position:fixed;left:50%;bottom:10px;transform:translateX(-50%);z-index:2147483000;background:#0f6e5f;color:#fff;border-radius:999px;padding:7px 14px;font:600 12.5px/1.3 Pretendard,system-ui,sans-serif;box-shadow:0 6px 18px rgba(0,0,0,.22);white-space:nowrap;max-width:94vw;overflow:hidden;text-overflow:ellipsis";'
      + 'b.innerHTML="🧪 <b>체험용</b> · "+T+" · 계속 쓰시려면 <a href=\\""+KA+"\\" target=_blank rel=noopener style=\\"color:#bff3e6\\">오더혜 문의</a>";document.body.appendChild(b)}'
      + 'document.addEventListener("DOMContentLoaded",a);setTimeout(a,1500);})();<\/script>';
  }
  function headInject(html, js) {
    var i = html.search(/<meta charset="utf-8">\s*/i);
    if (i < 0) return js + html;
    var j = html.indexOf(">", i) + 1;
    return html.slice(0, j) + "\n" + js + html.slice(j);
  }

  /* 화면 도구(supabase.js) 미리 받기
   * 화면은 document.write 로 띄우는데, 크롬은 「인터넷이 약할 때(2G급) document.write 로 넣은 다른 사이트 도구」를 막을 수 있어요
   * → 라방 중 폰 신호가 약하면 「서버 연결 도구를 불러오지 못했어요」·로그인 지연이 생길 수 있었어요.
   * 화면을 띄우기 전에 그 도구를 먼저 받아 기기에 넣어 두면(캐시) 크롬이 막지 않고 바로 써요.
   * 지난번 도구 주소를 기억해 두었다가 화면 파일을 받는 동안 동시에 받아요. 최대 8초만 기다려요. */
  var JSK = "hm-js";
  function scriptsOf(html) {
    var out = [], re = /<script src="(https:\/\/(?:cdn\.jsdelivr\.net|cdnjs\.cloudflare\.com)\/[^"]+)"([^>]*)><\/script>/g, m, head = html.slice(0, 30000);
    while ((m = re.exec(head))) { if (/\b(async|defer)\b/.test(m[2])) continue; var i = /integrity="([^"]+)"/.exec(m[2]); out.push({ src: m[1], integrity: i ? i[1] : "" }); }
    return out;
  }
  function jsWarm(list) {
    return Promise.all((list || []).slice(0, 3).map(function (u) {
      if (!u || typeof u.src !== "string" || !/^https:\/\/(cdn\.jsdelivr\.net|cdnjs\.cloudflare\.com)\//.test(u.src)) return null;
      try { return fetch(u.src, { mode: "cors", credentials: "omit", integrity: u.integrity || undefined }).then(function (r) { return r.blob(); }).catch(function () {}); } catch (e) { return null; }
    }));
  }
  try { jsWarm(JSON.parse(lsGet(JSK) || "null")); } catch (e) {}   // 지난번 도구를 화면 파일과 동시에
  function show(html) {
    var w = scriptsOf(html); lsSet(JSK, JSON.stringify(w));
    var done = false, go = function () { if (done) return; done = true; document.open(); document.write(html); document.close(); };
    setTimeout(go, 8000);
    jsWarm(w).then(go, go);
  }

  /* ── 미리 연결 ──
   * 화면 파일(약 0.5MB)을 받는 동안 서버 도구(jsdelivr)·업체 서버(supabase)와의 연결을 미리 열어 둬요
   * → 화면이 뜨자마자 로그인 확인·주문 받기가 바로 시작돼요 (연결 준비 시간 아낌) */
  function warm(origin) {
    try { var l = document.createElement("link"); l.rel = "preconnect"; l.href = origin; l.crossOrigin = "anonymous"; document.head.appendChild(l); } catch (e) {}
  }
  function warmShop(d) { if (d && /^[a-z0-9]{20}$/.test(d.ref || "")) warm("https://" + d.ref + ".supabase.co"); }
  warm("https://cdn.jsdelivr.net");

  /* ── 시작 ── */
  var qs = new URLSearchParams(location.search);
  if (qs.has("home") && PAGE === "main") { if (hubSession()) hubStart(); else welcomeScreen(); return; }   // 첫 화면 (뒤로가기로 돌아올 때)
  if (qs.has("install") && PAGE === "main") { installScreen(); return; }               // 📲 다운로드 페이지에서 왔을 때
  if (qs.has("plans") && PAGE === "main") { plansScreen(); return; }                   // 요금 안내 · 3일 무료체험
  if (qs.has("demo") && PAGE === "main") { demoPick(); return; }                       // 데모 고르기
  if (qs.has("login") && PAGE === "main") { lsSet(WELCOMED, "1"); if (hubSession()) hubStart(); else hubLogin(""); return; }
  if (qs.has("reset")) { lsDel(KEY); if (PAGE === "main") { if (qs.has("code")) askCode(""); else hubLogin(""); return; } }
  if (qs.has("code") && PAGE === "main") { askCode(""); return; }                       // 기존 업체: 업체 코드로
  if (qs.has("trial") && PAGE === "main" && !qs.get("s")) { if (hubSession()) hubStart(); else hubLogin(""); return; }   // 체험용 링크 (?trial=pro|basics)
  // 데모는 첫 화면에서 다시 고르게: 주소에 업체 코드 없이 열면(앱 아이콘 등) 기억한 데모로 바로 가지 않아요 (가계부 새 창은 그대로 이어짐)
  var saved = lsGet(KEY) || "";
  if (PAGE === "main" && /^demo(-|$)/.test(saved)) saved = "";
  var code = (qs.get("s") || saved || "").trim().toLowerCase();
  if (code === HUB.code) { hubStart(); return; }                                          // 새 업체: 로그인으로 연결된 업체
  if (!code) { if (PAGE === "main") { if (!qs.has("id") && !hubSession()) welcomeScreen(); /* 폰·PC 모두 로그인 전엔 첫 화면 (혜 2026-12-15) */ else if (hubSession()) hubStart(); else hubLogin(""); } else location.replace("./"); return; }
  if (!CODE_RE.test(code)) { askCode("업체 코드 모양이 맞지 않아요.", code); return; }

  // 주소에 업체 코드를 남겨 둬요 (폰 「홈 화면에 추가」 아이콘도 우리 가게로 바로 열리게)
  if (qs.get("s") !== code && PAGE === "main") {
    try { history.replaceState(null, "", location.pathname + "?s=" + encodeURIComponent(code) + location.hash); } catch (e) {}
  }

  var cached = null;
  try { cached = JSON.parse(lsGet(DATA + code) || "null"); } catch (e) {}
  if (!valid(cached)) cached = null;
  warmShop(cached);
  var early = cached && tplFor(cached) ? getText(tplFor(cached)).catch(function () { return null; }) : null;   // 동시에 받기

  getJSON(at("app/s/" + code + ".json", "./s/" + code + ".json")).then(function (d) {
    if (d === null) { lsDel(KEY); lsDel(DATA + code); askCode("「" + code + "」 업체 코드가 없어요. 다시 확인해 주세요.", code); return; }
    if (!valid(d)) throw new Error("업체 정보 형식이 맞지 않아요");
    if (!cached || cached.ref !== d.ref) warmShop(d);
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
