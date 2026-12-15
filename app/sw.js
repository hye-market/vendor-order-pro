/* 오더혜 앱 — 빠른 시작·끊김 대비 (service worker)
 *
 * 하는 일은 딱 두 가지예요. 주문·입금 같은 데이터(서버)와 화면 파일(release/)은 건드리지 않아요
 *  1) 앱 입구(app/ 의 페이지)를 열 때: 늘 인터넷에서 새로 받고(새 버전이 바로 보여요), 4초 안에 안 오면 마지막으로 받은 입구로 열어요
 *     입구·loader.js 는 브라우저 10분 보관(GitHub)도 건너뛰고 늘 「바뀌었나?」 확인해요(no-cache, 안 바뀌면 아주 짧은 응답) → 출시하면 바로 반영
 *  2) loader.js 도 같은 방식 → 인터넷이 끊겨도 앱 아이콘을 누르면 열려요 (화면은 loader.js 가 기기에 보관해 둔 것으로)
 * 이 파일을 고치면 VER 을 올려요. 예전 보관함은 저절로 지워져요.
 */
var VER = "ohye-app-v4";
self.addEventListener("install", function () { self.skipWaiting(); });
self.addEventListener("activate", function (e) {
  e.waitUntil(caches.keys().then(function (ks) {
    return Promise.all(ks.filter(function (k) { return k.indexOf("ohye-app-") === 0 && k !== VER; }).map(function (k) { return caches.delete(k); }));
  }).then(function () { return self.registration.navigationPreload ? self.registration.navigationPreload.disable() : null; })
    .then(function () { return self.clients.claim(); }));
});
function fresh(e, req, key) {
  var net = (req.mode === "navigate" ? fetch(req.url, { cache: "no-cache", redirect: "manual", credentials: "same-origin" }) : fetch(new Request(req, { cache: "no-cache" })))
    .then(function (r) {
      if (r && (r.ok || (r.type === "opaque" && req.mode !== "navigate"))) { var c = r.clone(); caches.open(VER).then(function (b) { return b.put(key, c); }); }
      return r;
    });
  var late = new Promise(function (ok) { setTimeout(ok, 4000); }).then(function () { return caches.match(key, { cacheName: VER }); });
  return new Promise(function (ok, no) {
    var done = false;
    net.then(function (r) { done = true; ok(r); }, function (er) {
      caches.match(key, { cacheName: VER }).then(function (c) { done = true; c ? ok(c) : no(er); });
    });
    late.then(function (c) { if (!done && c) { done = true; ok(c); } });
  });
}
self.addEventListener("fetch", function (e) {
  var req = e.request;
  if (req.method !== "GET") return;
  var u = new URL(req.url);
  if (req.mode === "navigate" && u.origin === location.origin) {
    e.respondWith(fresh(e, req, u.origin + u.pathname));   // ?s=업체코드 같은 뒤쪽은 빼고 보관 (입구는 하나)
    return;
  }
  if (/\/app\/loader\.js$/.test(u.pathname)) e.respondWith(fresh(e, req, u.origin + u.pathname));
});
