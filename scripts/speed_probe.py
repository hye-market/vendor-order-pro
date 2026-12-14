#!/usr/bin/env python3
"""속도 확인표 (#속도) — 실제 기기에서 어디가 느린지 숫자로 보기 (여러 번 돌려도 같은 결과)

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
    var rows = [
      ["화면 파일 받기", s(nav.responseEnd - nav.requestStart) + (nav.transferSize ? " (" + Math.round(nav.transferSize / 1024) + "KB" + (nav.transferSize < 1000 ? ", 저장본" : "") + ")" : "")],
      ["로그인 화면 뜨기(열고 나서)", s(lgAt)],
      ["로그인 확인(서버)", t0 && m("oh-auth") ? s(m("oh-auth") - t0) : "자동 로그인"],
      ["주문·고객 받기(서버)", s(m("oh-data") - (m("oh-auth") || start))],
      ["첫 화면 그리기", s(paint - m("oh-data"))],
      ["로그인 → 화면 합계", s(paint - start)],
      ["그 뒤 10초 멈칫", after.length + "번 · 합계 " + s(sum) + " · 가장 길게 " + s(max)],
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


def probe(s):
    if MARK in s: return s
    if s.count(DATA_OLD) != 1 or s.count(PAINT_OLD) != 1 or len(AUTH_RE.findall(s)) != 1 or "</body>" not in s:
        return s
    s = s.replace(DATA_OLD, DATA_NEW, 1).replace(PAINT_OLD, PAINT_NEW, 1)
    s = AUTH_RE.sub(lambda m: m.group(1) + AUTH_ADD, s, count=1)
    i = s.rfind("</body>")
    return s[:i] + PROBE + s[i:]


if __name__ == "__main__":
    for p in sys.argv[1:]:
        s = open(p, encoding="utf-8").read(); t = probe(s)
        if t != s: open(p, "w", encoding="utf-8").write(t); print("✅", p)
        else: print("·", p, "(이미 적용됐거나 해당 없음)")
