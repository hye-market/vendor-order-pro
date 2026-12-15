#!/usr/bin/env python3
"""속도 확인표 (#속도, 4판: 주문 받기를 「요청 보내기·네트워크·앱이 받기」로 나눠 봐요) — 실제 기기에서 어디가 느린지 숫자로 보기 (여러 번 돌려도 같은 결과)

  python3 scripts/speed_probe.py <파일> [<파일> ...]

주소 끝에 #속도 (또는 #speed) 를 붙여 열고 로그인하면, 10초 뒤 화면 아래에 이런 표가 떠요:
  화면 파일 받기 · 로그인 화면 뜨기 · 로그인 확인(서버) · 주문 받기(서버) · 첫 화면 그리기 · 그 뒤 10초 동안 멈칫한 횟수·시간
  + 기기 정보(코어 수·메모리·인터넷 종류). 「복사」를 눌러 카톡으로 보내 주면 원인을 바로 알 수 있어요.
평소(#속도 없이)에는 아무것도 안 보이고, 기록만 이 기기에 남겨요(localStorage ohye-speed). 서버로 보내는 것은 없어요.
"""
import re, sys

MARK = "/*ohye-speed-probe*/"

DATA_OLD = "    await dataP;\n"
DATA_NEW = "    await dataP; try { performance.mark(\"oh-data\"); } catch (e) {}\n"
PAINT_OLD = 'S.mode = "db"; afterFirstOrders();'
PAINT_NEW = 'S.mode = "db"; try { requestAnimationFrame(() => setTimeout(() => performance.mark("oh-paint"), 0)); } catch (e) {} afterFirstOrders();'
AUTH_RE = re.compile(r'^(      const \{ data, error \} = await sb\.auth\.signInWithPassword\(\{ email: idToEmail\(id\), password: (?:pw|authPw\(pw\)) \}\);\n)', re.M)
EXTRA = [   # (찾을 줄 시작, 넣을 표시) — 2판: 단계를 더 잘게
    ("async function boot() {\n", "async function boot() {\n  try { performance.mark(\"oh-boot\"); if (document.hidden) performance.mark(\"oh-hid\"); } catch (e) {}\n"),
    ("{ auth: { persistSession: true, autoRefreshToken: true", "{ auth: { ...(/^#(속도|speed)$/.test(decodeURIComponent(location.hash)) ? { debug: (p, a, b) => (window.__ohAD = window.__ohAD || []).push([performance.now(), String(a) + \" \" + String(b == null ? \"\" : b).slice(0, 40)]) } : {}), persistSession: true, autoRefreshToken: true"),
    ("  const { data } = await sb.auth.getSession();\n", "  const { data } = await sb.auth.getSession(); try { performance.mark(\"oh-sess\"); } catch (e) {}\n"),
    ("function renderNow() {", "function renderNow() { try { performance.mark(\"oh-r\"); } catch (e) {}"),
    ("function touch(...tables) {\n", "function touch(...tables) {\n  try { performance.mark(\"oh-t\"); } catch (e) {}\n"),
    ("function applyOrderEvent(p) {\n", "function applyOrderEvent(p) {\n  try { performance.mark(\"oh-ev\"); } catch (e) {}\n"),
]
AUTH_ADD = "      try { performance.mark(\"oh-auth\"); } catch (e) {}\n"

PROBE = """<script>""" + MARK + """
(function () {
  var LT = [], t0 = 0;
  try { new PerformanceObserver(function (l) { l.getEntries().forEach(function (e) { LT.push([e.startTime, e.duration]); }); }).observe({ type: "longtask", buffered: true }); } catch (e) {}
  document.addEventListener("submit", function (e) { if (e.target && e.target.id === "lgForm") { t0 = performance.now(); try { performance.mark("oh-click"); } catch (x) {} } }, true);
  function m(n) { var a = performance.getEntriesByName(n); return a.length ? a[a.length - 1].startTime : 0; }
  function vis(sel) { var el = document.querySelector(sel); return el && !el.classList.contains("hide"); }
  var lgAt = 0, iv = setInterval(function () { if (!lgAt && vis("#login")) lgAt = performance.now(); if (vis("#app")) { clearInterval(iv); setTimeout(report, 10000); } }, 50);
  function report() {
    var nav = (performance.getEntriesByType("navigation") || [])[0] || {}, start = t0 || 0, paint = m("oh-paint");
    var after = LT.filter(function (x) { return x[0] >= paint; }), sum = 0, max = 0; after.forEach(function (x) { sum += x[1]; if (x[1] > max) max = x[1]; });
    var c = navigator.connection || {}, s = function (v) { return v > 0 ? (v / 1000).toFixed(2) + "초" : "-"; };
    var cnt = function (n) { return performance.getEntriesByName(n).filter(function (e) { return e.startTime >= paint && e.startTime < paint + 10000; }).length; };
    var sj = performance.getEntriesByType("resource").filter(function (r) { return /supabase-js|supabase\.js/.test(r.name); })[0];
    var top = after.slice().sort(function (a, b) { return b[1] - a[1]; }).slice(0, 4).map(function (x) { return "+" + ((x[0] - paint) / 1000).toFixed(1) + "초 " + (x[1] / 1000).toFixed(2); }).join(", ");
    var RS = performance.getEntriesByType("resource").filter(function (r) { return /\/(rest|auth)\/v1\//.test(r.name); });   /* 4판: 네트워크 ↔ 앱 나눠 보기 */
    var NB = RS.filter(function (r) { return /\/rest\/v1\//.test(r.name) && r.startTime >= (m("oh-auth") || m("oh-sess")) - 5 && r.startTime <= m("oh-data"); }).sort(function (a, b) { return a.startTime - b.startTime; });
    var NS = null, NE = 0; NB.forEach(function (r) { if (!NS || r.duration > NS.duration) NS = r; if (r.responseEnd > NE) NE = r.responseEnd; });
    var TK = RS.filter(function (r) { return /\/auth\/v1\/token/.test(r.name) && r.startTime <= paint; });
    var rows = [
      ["화면 파일 받기", s(nav.responseEnd - nav.requestStart) + (nav.transferSize ? " (" + Math.round(nav.transferSize / 1024) + "KB" + (nav.transferSize < 1000 ? ", 저장본" : "") + ")" : "")],
      ["서버 도구(supabase.js)", sj ? s(sj.duration) + (sj.transferSize === 0 ? " (저장본)" : " (" + Math.round(sj.transferSize / 1024) + "KB 받음)") : "-"],
      ["앱 준비(파일 읽기 끝)", s(m("oh-boot"))],
      ["로그인 화면 뜨기(열고 나서)", s(lgAt)],
      ["로그인 기억 확인", m("oh-sess") ? s(m("oh-sess") - m("oh-boot")) : "-"],
      ["└ 가장 긴 기다림", (function () { var L = (window.__ohAD || []).filter(function (x) { return x[0] >= m("oh-boot") && x[0] <= (m("oh-sess") || 1e12); }), best = null; for (var i = 1; i < L.length; i++) { var g = L[i][0] - L[i - 1][0]; if (!best || g > best[0]) best = [g, L[i - 1][1], L[i][1]]; } return best ? s(best[0]) + " : " + best[1] + " → " + best[2] + " (" + L.length + "단계)" : "-"; })()],
      ["창 상태", (m("oh-hid") ? "열 때 뒤쪽 탭(숨김)" : "열 때 보이는 탭") + " · 지금 " + (document.hidden ? "숨김" : "보임")],
      ["로그인 확인(서버)", t0 && m("oh-auth") ? s(m("oh-auth") - t0) : "자동 로그인"],
      ["주문·고객 받기(서버)", s(m("oh-data") - (m("oh-auth") || m("oh-sess") || start))],
      ["└ 첫 요청 보내기까지", NB.length ? s(Math.max(0.001, NB[0].startTime - (m("oh-auth") || m("oh-sess")))) + " (" + NB.length + "개 동시)" : "-"],
      ["└ 서버에 묻고 답 오기(네트워크)", NS ? s(NS.duration) + " : 가장 늦은 " + NS.name.replace(/^.*\/(rest|auth)\/v1\//, "").split("?")[0] : "-"],
      ["└ 답 온 뒤 앱이 받기까지", NB.length ? s(Math.max(0.001, m("oh-data") - NE)) : "-"],
      ["토큰 새로 받기", TK.length ? TK.map(function (r) { return s(r.duration) + " (+" + (r.startTime / 1000).toFixed(1) + "초)"; }).join(", ") : "없음"],
      ["첫 화면 그리기", s(paint - m("oh-data"))],
      ["로그인 → 화면 합계", s(paint - start) + (t0 ? "" : " (열고 나서)")],
      ["그 뒤 10초 멈칫", after.length + "번 · 합계 " + s(sum) + " · 가장 길게 " + s(max)],
      ["멈칫 큰 순서", top || "-"],
      ["그 뒤 10초 다시 그리기", cnt("oh-r") + "번 · 다시 받기 " + cnt("oh-t") + "번 · 실시간 주문 " + cnt("oh-ev") + "건"],
      ["기기", (navigator.hardwareConcurrency || "?") + "코어 · " + (navigator.deviceMemory ? navigator.deviceMemory + "GB" : "?") + " · " + (c.effectiveType || "?") + (c.rtt ? " " + c.rtt + "ms" : "") + " · " + innerWidth + "px"],
      ["브라우저", (navigator.userAgent.match(/(SM-[A-Z0-9]+|iPad|iPhone|Android [0-9.]+|Windows NT [0-9.]+|Mac OS X [0-9_]+)/g) || []).join(" ") + " " + ((navigator.userAgent.match(/(Chrome|Safari|SamsungBrowser|Edg)\\/[0-9]+/) || [""])[0])]
    ];
    var txt = "⏱ 오더혜 속도 확인 " + new Date().toLocaleString("ko-KR") + "\\n" + rows.map(function (r) { return "· " + r[0] + ": " + r[1]; }).join("\\n");
    try { localStorage.setItem("ohye-speed", txt); } catch (e) {}
    if (!/^#(속도|speed)$/.test(decodeURIComponent(location.hash))) return;
    var b = document.createElement("div"); b.id = "ohSpeed";
    b.style.cssText = "position:fixed;left:8px;right:8px;bottom:8px;z-index:400;max-width:520px;margin:0 auto;padding:12px 14px;border-radius:14px;background:#1f2433;color:#fff;font:500 13px/1.55 Pretendard,system-ui,sans-serif;box-shadow:0 10px 28px rgba(0,0,0,.3);white-space:pre-wrap";
    b.textContent = txt;
    var bt = document.createElement("div"); bt.style.cssText = "display:flex;gap:8px;margin-top:8px";
    bt.innerHTML = '<button type="button" style="flex:1;border:0;border-radius:9px;padding:8px;background:#e9789a;color:#fff;font-weight:800">복사</button><button type="button" style="border:0;border-radius:9px;padding:8px 12px;background:#3a4157;color:#fff">닫기</button>';
    bt.children[0].onclick = function () { (navigator.clipboard ? navigator.clipboard.writeText(txt) : Promise.reject()).then(function () { bt.children[0].textContent = "복사했어요 ✓"; }, function () { bt.children[0].textContent = "길게 눌러 복사해 주세요"; }); };
    bt.children[1].onclick = function () { b.remove(); };
    b.appendChild(bt); document.body.appendChild(b);
  }
})();
</script>
"""


def extra(s):
    for a, b in EXTRA:
        if s.count(a) == 1 and b not in s: s = s.replace(a, b, 1)
    return s


def probe(s):
    if MARK in s:   # 예전 판 → 표 부분만 새로
        i = s.find("<script>" + MARK); j = s.find("</script>\n", i)
        if i > -1 and j > -1: s = s[:i] + PROBE + s[j + len("</script>\n"):]
        return extra(s)
    if s.count(DATA_OLD) != 1 or s.count(PAINT_OLD) != 1 or len(AUTH_RE.findall(s)) != 1 or "</body>" not in s:
        return s
    s = s.replace(DATA_OLD, DATA_NEW, 1).replace(PAINT_OLD, PAINT_NEW, 1)
    s = AUTH_RE.sub(lambda m: m.group(1) + AUTH_ADD, s, count=1)
    i = s.rfind("</body>")
    return extra(s[:i] + PROBE + s[i:])


if __name__ == "__main__":
    for p in sys.argv[1:]:
        s = open(p, encoding="utf-8").read(); t = probe(s)
        if t != s: open(p, "w", encoding="utf-8").write(t); print("✅", p)
        else: print("·", p, "(이미 적용됐거나 해당 없음)")
