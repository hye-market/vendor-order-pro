#!/usr/bin/env python3
"""판매허브 세무·가계부(hye-market/hyemarket-tax) → 오더혜 관리 안에서 여는 사본 (app/hub-tax.html · app/hub-books.html)

 - 데이터는 그대로 판매허브 서버(hyemarket-tax)예요. 같은 장부를 여는 거라 원래 주소(hye-market.github.io/hyemarket-tax/)와 내용이 같아요
 - 로그인 보관 이름을 오더혜 관리(주문관리)와 같게(crm-hye-auth) → 관리에 들어가 있으면 세무·가계부는 로그인 없이 바로 열려요
 - 관리 화면 안(같은 주소 iframe)에서만 겹쳐 열 수 있어요. 다른 사이트가 감싸면 화면을 숨겨요(클릭재킹 막기)
 - 관리 안에서는 세무·가계부의 「로그아웃」을 숨겨요 (관리 로그아웃 하나로 함께 나가요)
 - supabase-js 2.119.2 · xlsx 0.18.5 고정 + SRI, CSP
사용: python3 scripts/build_hub_apps.py <hyemarket-tax 폴더>
  → app/hub-tax.html · app/hub-books.html 을 새로 써요 (직접 고치지 말고 원본을 고친 뒤 다시 돌려요)
"""
import os, sys

src = sys.argv[1]
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SB = "https://qiftxoamhjptmxrhnqnd.supabase.co"
SUPA_JS = "https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.119.2/dist/umd/supabase.js"
SUPA_SRI = "sha384-A97u3Qnt9GZHURO9YJZRe7VQgGUeFzcv6I1oIGnUTxQrCxnpQMwR0/G8F2zt9abZ"
XLSX_JS = "https://cdnjs.cloudflare.com/ajax/libs/xlsx/0.18.5/xlsx.full.min.js"
XLSX_SRI = "sha384-vtjasyidUo0kW94K5MXDXntzOJpQgBKXmE7e2Ga4LG0skTTLeBi97eFAXsqewJjw"
AUTH_KEY = "crm-hye-auth"   # app/admin.html 주문관리 로그인과 같은 보관 이름
CSP = ("default-src 'self'; "
       f"script-src 'self' 'unsafe-inline' {SUPA_JS} {XLSX_JS}; "
       "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
       "font-src 'self' https://fonts.gstatic.com data:; "
       f"img-src 'self' data: blob: {SB}; "
       f"connect-src 'self' {SB} {SB.replace('https', 'wss')}; "
       "frame-src 'self'; object-src 'none'; base-uri 'none'; form-action 'self'")
# 관리 안(같은 주소)에서만 열기 + 관리 안이면 html.inadmin
GUARD = ('<script>/* 클릭재킹 막기 — 오더혜 관리(같은 주소) 안에서만 겹쳐 열기 */(function(){window.OHYE_IN=false;if(window.top===window.self)return;var ok=false;'
         'try{ok=window.top.location.origin===location.origin}catch(e){}if(!ok){document.documentElement.style.display="none";try{window.top.location=window.self.location.href}catch(e){}return}'
         'window.OHYE_IN=true;document.documentElement.className+=" inadmin"})();'
         f'window.OHYE_SRI={{"{SUPA_JS}":"{SUPA_SRI}","{XLSX_JS}":"{XLSX_SRI}"}};</script>')
# 관리 안에서 「가계부 열기」 등 → 관리 왼쪽 메뉴로 넘기기
GO = ('function ohyeGo(r,href){if(window.OHYE_IN){try{window.top.location.hash="#"+r;return false}catch(e){}}location.href=href;return false}')


def build(name, path, out, fixes, banned):
    h = open(os.path.join(src, path), encoding="utf-8").read()
    for old, new, n in fixes:
        c = h.count(old)
        if c != n: sys.exit(f"[멈춤] {name}: {n}번 있어야 하는데 {c}번 — 원본이 바뀌었어요: {old[:80]!r}")
        h = h.replace(old, new)
    for bad in banned:
        if bad in h: sys.exit(f"[멈춤] {name}: 남으면 안 되는 것이 남았어요: {bad!r}")
    open(os.path.join(ROOT, "app", out), "w", encoding="utf-8").write(h)
    print(f"완료: app/{out} ({len(h):,}자)")


HEAD = lambda title: ('<head>\n<!-- 자동 생성 — scripts/build_hub_apps.py (원본: hye-market/hyemarket-tax). 직접 고치지 마세요 -->\n'
                      f'<meta http-equiv="Content-Security-Policy" content="{CSP}">\n'
                      '<meta name="robots" content="noindex,nofollow">\n<meta name="referrer" content="no-referrer">\n' + GUARD)
EMBED_CSS = lambda extra: f'<style>/* 오더혜 관리 안 */html.inadmin {extra}{{display:none!important}}</style>\n</head>'
NOSIGNOUT = "(window.OHYE_IN?Promise.resolve():{c}.auth.signOut())"

# ---- 세무 (판매허브 세무 = hyemarket-tax-upload/index.html) ----
build("세무", "hyemarket-tax-upload/index.html", "hub-tax.html", [
    ("<head>", HEAD("세무"), 1),
    ('<link rel="manifest" href="manifest.webmanifest">\n', "", 1),
    ('<link rel="apple-touch-icon" href="icon-180.png">\n', "", 1),
    ('<meta name="apple-mobile-web-app-title" content="혜마켓 세무">', '<meta name="apple-mobile-web-app-title" content="오더혜 세무">', 1),
    ("</head>", EMBED_CSS('.userbox button[onclick="logout()"]'), 1),
    ("function loadScript(src,cb){ var s=document.createElement('script'); s.src=src;",
     "function loadScript(src,cb){ var s=document.createElement('script'); s.src=src; if(window.OHYE_SRI[src]){ s.integrity=window.OHYE_SRI[src]; s.crossOrigin='anonymous'; }", 1),
    ("s.src='https://cdnjs.cloudflare.com/ajax/libs/xlsx/0.18.5/xlsx.full.min.js';",
     f"s.src='{XLSX_JS}'; s.integrity='{XLSX_SRI}'; s.crossOrigin='anonymous';", 1),
    ("loadScript('https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2',", f"loadScript('{SUPA_JS}',", 1),
    ("{auth:{persistSession:true,autoRefreshToken:true}}", f"{{auth:{{storageKey:'{AUTH_KEY}',persistSession:true,autoRefreshToken:true}}}}", 1),
    ("if(!m){ SB.auth.signOut();", "if(!m){ " + NOSIGNOUT.format(c="SB") + ";", 1),
    ('href="../ledger/"', 'href="./hub-books.html" onclick="return ohyeGo(\'books\',\'./hub-books.html\')"', 1),
    ("function loadScript(", GO + "\nfunction loadScript(", 1),
], ["../ledger", "supabase-js@2'", "manifest.webmanifest"])

# ---- 가계부 (판매허브 가계부 = ledger/index.html) ----
build("가계부", "ledger/index.html", "hub-books.html", [
    ("<head>", HEAD("가계부"), 1),
    ("<title>판매허브 가계부</title>", '<title>판매허브 가계부</title>\n<meta name="apple-mobile-web-app-title" content="오더혜 가계부">', 1),
    ("</head>", EMBED_CSS('header .out'), 1),
    ('<script src="https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.45.4/dist/umd/supabase.min.js"></script>',
     f'<script src="{SUPA_JS}" integrity="{SUPA_SRI}" crossorigin="anonymous"></script>', 1),
    ("var sb = supabase.createClient(SB_URL, SB_KEY);",
     f"var sb = supabase.createClient(SB_URL, SB_KEY, {{ auth: {{ storageKey: '{AUTH_KEY}', persistSession: true, autoRefreshToken: true }} }});", 1),
    ("sb.auth.signOut(); showLogin(); ret", NOSIGNOUT.format(c="sb") + "; showLogin(); ret", 1),
], ["2.45.4"])
