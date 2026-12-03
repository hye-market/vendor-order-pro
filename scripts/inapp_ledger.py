#!/usr/bin/env python3
"""가계부를 오더 화면 안에서 바로 열기 (로그인 화면 없이)

왜: 가계부를 새 창으로 열면
  · 가계부 화면이 처음 1초 정도 로그인 칸부터 보였고 (세션 확인 전)
  · 폰 「홈 화면에 추가」 앱에서는 새 창이 사파리/크롬으로 열려 로그인 보관함이 달라서 로그인 화면이 떴어요.
그래서 가계부를 오더 화면 위에 겹쳐서(같은 주소 안 iframe) 열어요 → 어느 기기에서든 오더 로그인 그대로.

  patch_order(html)  : 오더 PRO index.html 에 적용
  patch_ledger(html) : 가계부 ledger.html 에 적용
두 함수 모두 여러 번 돌려도 한 번만 바뀌어요. build_template.py · build_ledger.py 가 마지막에 불러요.
직접 실행: python3 scripts/inapp_ledger.py template/index.html template/ledger.html [demo/index.html demo/ledger.html …]
"""
import sys

MARK = "/* 가계부: 오더 화면 안에서 열기 */"


def _rep(h, old, new):
    if h.count(old) != 1:
        raise SystemExit(f"[실패] 바꿀 자리를 정확히 못 찾았어요({h.count(old)}곳): {old[:70]}")
    return h.replace(old, new)


def patch_order(h):
    if MARK in h:
        return h
    h = _rep(h, "frame-src 'none'", "frame-src 'self'")   # 같은 앱 안 가계부만 (다른 사이트는 여전히 막힘)
    h = _rep(h, 'id="bLedger" href="./ledger.html" target="_blank" rel="noopener" title="가계부 — 로그인 없이 바로 열려요"',
             'id="bLedger" href="./ledger.html" target="_blank" rel="noopener" title="가계부 — 오더 화면 안에서 로그인 없이 바로 열려요"')
    h = _rep(h, "위쪽 「가계부」를 누르면 새 창으로 가계부가 열려요(로그인 없이 바로).",
             "위쪽 「가계부」를 누르면 오더 화면 안에서 가계부가 바로 열려요(로그인 없이, 폰 홈 화면 앱에서도). 다 보면 가계부 위쪽 「← 오더 PRO」로 돌아와요.")
    js = ("<script>" + MARK + "\n(function () {\n"
          "  var BG = '#f4f4f2';\n"
          "  function open(href) {\n"
          "    if (document.getElementById('ledgerLayer')) return;\n"
          "    var w = document.createElement('div'); w.id = 'ledgerLayer';\n"
          "    w.style.cssText = 'position:fixed;inset:0;z-index:2147483000;background:' + BG + ';display:flex;align-items:center;justify-content:center;color:#6b6b6b;font-size:14px';\n"
          "    w.textContent = '가계부 여는 중…';\n"
          "    var f = document.createElement('iframe'); f.src = href; f.title = '가계부';\n"
          "    f.style.cssText = 'position:absolute;inset:0;border:0;width:100%;height:100%;display:block;background:' + BG;\n"
          "    w.appendChild(f); document.body.appendChild(w);\n"
          "    document.documentElement.style.overflow = 'hidden';\n"
          "    try { history.pushState({ ledger: 1 }, ''); } catch (e) {}\n"
          "  }\n"
          "  function close(fromBack) {\n"
          "    var w = document.getElementById('ledgerLayer'); if (!w) return;\n"
          "    w.remove(); document.documentElement.style.overflow = '';\n"
          "    if (!fromBack && history.state && history.state.ledger) { try { history.back(); } catch (e) {} }\n"
          "  }\n"
          "  document.addEventListener('click', function (e) {\n"
          "    var a = e.target.closest && e.target.closest('#bLedger');\n"
          "    if (!a || e.ctrlKey || e.metaKey || e.shiftKey || e.button !== 0) return;   // 새 창을 원하면 Ctrl/⌘ 클릭\n"
          "    e.preventDefault(); open(a.getAttribute('href'));\n"
          "  }, true);\n"
          "  window.addEventListener('message', function (e) { if (e.origin === location.origin && e.data && e.data.hm === 'ledger-close') close(false); });\n"
          "  window.addEventListener('popstate', function () { close(true); });   // 폰 뒤로가기\n"
          "  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') close(false); });\n"
          "})();\n</script>\n")
    at = h.rfind("</body>")
    if at < 0:
        raise SystemExit("[실패] </body> 를 못 찾았어요")
    return h[:at] + js + h[at:]


LEDGER_MARK = "/* 오더 화면 안에서 열렸을 때 */"


def patch_ledger(h):
    if LEDGER_MARK in h:
        return h
    # 1) 같은 오더 앱 안에서 여는 것만 허용 (다른 사이트 안에 넣는 클릭재킹은 그대로 막음)
    h = _rep(h, '<script>/* 클릭재킹 막기 */if (window.top !== window.self) { document.documentElement.style.display = "none"; try { window.top.location = window.self.location.href; } catch (e) {} }</script>',
             '<script>/* 클릭재킹 막기 — 같은 오더 앱 안에서 여는 것만 허용 */(function () { if (window.top === window.self) return; var ok = false; try { ok = window.top.location.origin === location.origin; } catch (e) {} if (!ok) { document.documentElement.style.display = "none"; try { window.top.location = window.self.location.href; } catch (e) {} } else document.documentElement.className += " inapp"; })();</script>')
    # 2) 처음엔 로그인 칸 대신 「여는 중…」 (오더에서 로그인했으면 로그인 칸은 아예 안 보여요)
    h = _rep(h, ".hide{display:none!important}",
             ".hide{display:none!important}\n#lload{min-height:100vh;display:flex;align-items:center;justify-content:center;color:var(--sub);font-size:14px;padding:20px;text-align:center;line-height:1.6}")
    h = _rep(h, '<div id="login">', '<div id="lload">가계부 여는 중…</div>\n<div id="login" class="hide">')
    h = _rep(h, "function showLogin() { $('login').className = ''; $('app').className = 'hide'; }",
             "function showLogin() { $('lload').className = 'hide'; $('login').className = ''; $('app').className = 'hide'; }")
    h = _rep(h, "    $('login').className = 'hide'; $('app').className = '';",
             "    $('lload').className = 'hide'; $('login').className = 'hide'; $('app').className = '';")
    # 3) 인터넷이 잠깐 끊긴 것을 「로그인 필요」로 착각하지 않게
    h = _rep(h, "    if (!r.data) { $('lerr').textContent = '이 계정은 아직 업체에 연결되지 않았어요.'; showLogin(); return; }",
             "    if (r.error) { $('lload').innerHTML = '연결이 잠깐 안 돼요.<br>인터넷을 확인하고 새로고침해 주세요.'; return; }\n"
             "    if (!r.data) { $('lerr').textContent = '이 계정은 아직 업체에 연결되지 않았어요.'; showLogin(); return; }")
    # 4) 오더 화면 안에서는 「← 오더 PRO」가 가계부를 닫아요
    js = ("<script>" + LEDGER_MARK + "\n(function () {\n"
          "  if (!/\\binapp\\b/.test(document.documentElement.className)) return;\n"
          "  document.addEventListener('click', function (e) {\n"
          "    var a = e.target.closest && e.target.closest('a[href=\"./\"]'); if (!a) return;\n"
          "    e.preventDefault(); try { parent.postMessage({ hm: 'ledger-close' }, location.origin); } catch (x) {}\n"
          "  }, true);\n"
          "})();\n</script>\n")
    at = h.rfind("</body>")
    if at < 0:
        raise SystemExit("[실패] </body> 를 못 찾았어요")
    return h[:at] + js + h[at:]


if __name__ == "__main__":
    for p in sys.argv[1:]:
        s = open(p, encoding="utf-8").read()
        t = patch_ledger(s) if p.endswith("ledger.html") else patch_order(s)
        if t != s:
            open(p, "w", encoding="utf-8").write(t); print("적용:", p)
        else:
            print("이미 적용됨:", p)
