#!/usr/bin/env python3
"""판매허브 세무·가계부 화면(hye-market/hyemarket-tax) → 「오더혜 판매 전용」 가계부·세무 (app/hub-books.html · app/hub-tax.html)

 - 화면(기능)만 판매허브 것을 쓰고, 장부는 완전히 따로예요 (혜 요청 2026-12-10: 혜마켓 장부와 서로 다른 가계부·세무)
   혜마켓: ledger · ledger_fixed · hub_docs  →  오더혜 판매: ohye_ledger · ohye_ledger_fixed · ohye_docs (sql/ohye-books.sql, 대표 계정만)
 - 매출은 오더혜 관리(주문관리) 입금이 저절로 들어와요 (admin.html ohyeBooksSync → ohye_books_sync). 혜마켓 오더 동기화(order-sync)는 안 써요
 - 항목·사용법·이름은 오더혜 판매용으로 바꿔요 (혜마켓 문구가 남으면 멈춤)
 - 서버는 같은 판매허브 서버(hyemarket-tax)라 로그인 계정이 같아요
 - 로그인 보관 이름을 오더혜 관리(주문관리)와 같게(crm-hye-auth) → 관리에 들어가 있으면 세무·가계부는 로그인 없이 바로 열려요
 - 관리 화면 안(같은 주소 iframe)에서만 겹쳐 열 수 있어요. 다른 사이트가 감싸면 화면을 숨겨요(클릭재킹 막기)
 - 관리 안에서는 세무·가계부의 「로그아웃」을 숨겨요 (관리 로그아웃 하나로 함께 나가요)
 - supabase-js 2.119.2 · xlsx 0.18.5 고정 + SRI, CSP
사용: python3 scripts/build_hub_apps.py <hyemarket-tax 폴더>
  → app/hub-tax.html · app/hub-books.html 을 새로 써요 (직접 고치지 말고 원본을 고친 뒤 다시 돌려요)
"""
import os, re, sys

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
    from card_sms import strip; h = strip(h)   # 카드 문자 자동 입력은 혜마켓 장부로 들어가므로 오더혜 장부 화면에는 안 넣어요
    for fx in fixes:
        if fx[0] == "re":   # ("re", 정규식, 바꿀 것, 횟수)
            h, c = re.subn(fx[1], fx[2], h, flags=re.S)
            if c != fx[3]: sys.exit(f"[멈춤] {name}: 정규식 {fx[3]}번이어야 하는데 {c}번: {fx[1][:80]!r}")
            continue
        old, new, n = fx
        c = h.count(old)
        if n == 0:   # 0 = 있으면 모두 (1번 이상)
            if not c: sys.exit(f"[멈춤] {name}: 없어요: {old[:80]!r}")
        elif c != n: sys.exit(f"[멈춤] {name}: {n}번 있어야 하는데 {c}번 — 원본이 바뀌었어요: {old[:80]!r}")
        h = h.replace(old, new)
    for bad in banned:
        if bad in h: i = h.index(bad); sys.exit(f"[멈춤] {name}: 남으면 안 되는 것이 남았어요: {bad!r} … {h[max(0, i - 80):i + 40]!r}")
    from ko_input import apply as koinput; h = koinput(h)   # 가 입력칸 기본 입력 한글
    open(os.path.join(ROOT, "app", out), "w", encoding="utf-8").write(h)
    print(f"완료: app/{out} ({len(h):,}자)")


HEAD = lambda title: ('<head>\n<!-- 자동 생성 — scripts/build_hub_apps.py (원본: hye-market/hyemarket-tax). 직접 고치지 마세요 -->\n'
                      f'<meta http-equiv="Content-Security-Policy" content="{CSP}">\n'
                      '<meta name="robots" content="noindex,nofollow">\n<meta name="referrer" content="no-referrer">\n' + GUARD)
EMBED_CSS = lambda extra: f'<style>/* 오더혜 관리 안 */html.inadmin {extra}{{display:none!important}}</style>\n</head>'
NOSIGNOUT = "(window.OHYE_IN?Promise.resolve():{c}.auth.signOut())"
# 오더혜 판매 항목 (세무·가계부 같은 목록)
CH_IN = "['오더혜 이용료','설치비','추가기능','예치금 입금','기타']"
CH_OUT = "['서버·호스팅','도메인·구독료','광고·마케팅','카드·결제수수료','통신비','외주·인건비','교육·도서','소모품','세금과공과','이자비용','기타']"
RULES = "['Supabase=서버·호스팅','GitHub=도메인·구독료','Anthropic=도메인·구독료','Claude=도메인·구독료','OpenAI=도메인·구독료','메타=광고·마케팅','페이스북=광고·마케팅','네이버광고=광고·마케팅','카카오광고=광고·마케팅','SKT=통신비','KT=통신비','LG유플러스=통신비','다이소=소모품']"
# 가계부 「관리 입금 반영」: 관리 화면(부모)이 주문관리 입금을 모아 서버에 보냄
OHYE_SYNC = ("function ohyeSync(body) {\n"
             "  try { if (window.OHYE_IN && window.top.ohyeBooksSync) return window.top.ohyeBooksSync(true).then(function (d) { return { data: d }; }, function (e) { return { data: { ok: false, error: (e && e.message) || String(e) } }; }); } catch (e) {}\n"
             "  return Promise.resolve({ data: { ok: false, error: '오더혜 관리 화면에서 「돈 관리 → 가계부」로 열면 반영돼요' } });\n}\n")
OPEN_ORDER = ("function openOrder() {\n"
              "  openModal('<h4>관리 입금 반영</h4><p class=\"note\">오더혜 관리 <b>주문관리 고객의 입금</b>(월 이용료·설치비·추가기능·예치금 입금)이 <b>저절로</b> 매출로 들어와요. "
              "관리 화면을 열 때와 입금을 넣거나 고칠 때마다 맞춰져요. 입금을 고치거나 지우면 가계부도 같이 바뀌고, 두 번 들어가지 않아요. 예치금에서 빠지는 월정액은 예치금을 받을 때 이미 매출이라 다시 넣지 않아요.</p>"
              "<div id=\"o_body\"><div class=\"btns\" style=\"justify-content:stretch;flex-direction:column\"><button class=\"pri\" onclick=\"orderImport(\\'month\\')\">지금 바로 맞추기</button>"
              "<button class=\"ghost\" onclick=\"closeModal()\">닫기</button></div></div>');\n}\n")
GUIDE = ('<section id="v_guide" class="hide">\n'
         '   <div class="ghead"><div><h2>오더혜 판매 가계부 쓰는 법</h2><p>오더혜 앱을 팔아서 들어온 돈과 나간 돈만 적는 <b>오더혜 판매 전용 장부</b>예요. 라방·오더 PRO 정산 장부와는 완전히 따로예요.</p></div></div>\n'
         '   <div class="flow"><b>관리 고객 입금</b><span>저절로 →</span><b>가계부 매출</b><span>← 지출은 직접·고정비</span><span>→ 실시간 →</span><b>오더혜 세무</b></div>\n'
         '   <div class="gg">\n'
         '    <details class="gc" open><summary><span class="gi"><i>1</i></span><span class="gt"><b>매출은 저절로</b><small>주문관리 입금 → 가계부</small><span class="st on">지금 사용</span></span></summary>\n'
         '     <div class="gb"><ol><li>오더혜 관리 → 고객 창 → <b>결제·예치금</b>에 입금을 넣으면 가계부 <b>매출</b>로 들어와요 (항목: 오더혜 이용료·설치비·추가기능·예치금 입금)</li><li>입금을 고치거나 지우면 가계부도 같이 바뀌어요. 이 줄은 「관리 자동」 표시가 붙고 가계부에서는 못 고쳐요</li><li>예치금에서 자동으로 빠지는 월정액은 <b>예치금을 받을 때</b> 이미 매출로 잡혀서 다시 넣지 않아요</li></ol><div class="tip">관리 밖에서 받은 돈(현금 등)은 <b>입력·내역</b>에서 매출로 직접 넣어요.</div><button onclick="go(\'entry\')">입력·내역으로 →</button></div></details>\n'
         '    <details class="gc"><summary><span class="gi"><i>2</i></span><span class="gt"><b>지출 넣기</b><small>서버비·구독료·광고비</small><span class="st on">지금 사용</span></span></summary>\n'
         '     <div class="gb"><ol><li><b>입력·내역</b>에서 지출을 고르고 항목(서버·호스팅, 도메인·구독료, 광고·마케팅 …)·금액·증빙을 넣어요</li><li>증빙은 카드·현금영수증·세금계산서로 골라야 세금 계산이 정확해요</li></ol><button onclick="go(\'entry\')">입력·내역으로 →</button></div></details>\n'
         '    <details class="gc"><summary><span class="gi"><i>3</i></span><span class="gt"><b>고정비 한 번만 등록</b><small>매달 나가는 구독료·서버비</small><span class="st on">지금 사용</span></span></summary>\n'
         '     <div class="gb"><ol><li><b>고정비</b> 탭에서 이름·항목·증빙·금액·나가는 날을 넣고 등록해요</li><li>매달 초에 「○월에 ○건 넣기」만 눌러요</li></ol><button onclick="go(\'fixed\')">고정비 등록하기 →</button></div></details>\n'
         '    <details class="gc"><summary><span class="gi"><i>4</i></span><span class="gt"><b>세무와 함께</b><small>부가세·종합소득세 미리 보기</small><span class="st on">지금 사용</span></span></summary>\n'
         '     <div class="gb"><ol><li>가계부 매출·지출은 왼쪽 메뉴 <b>세무</b>에 바로 반영돼요 (오더혜 판매 세무)</li><li>세무 → <b>설정</b>에서 상호·사업자번호·과세 유형·업종코드를 오더혜 사업에 맞게 한 번 넣어 주세요 (업종코드는 세무사와 확인)</li></ol></div></details>\n'
         '   </div>\n'
         '  </section>')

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
    # ── 오더혜 판매 전용 장부 ──
    ("from('hub_docs')", "from('ohye_docs')", 4), ("table:'hub_docs'", "table:'ohye_docs'", 1), ("channel('hub_docs_live'", "channel('ohye_docs_live'", 1),
    ("from('ledger')", "from('ohye_ledger')", 1), ("table:'ledger'", "table:'ohye_ledger'", 1), ("channel('ledger_live'", "channel('ohye_ledger_live'", 1),
    ("path=today().slice(0,7)+'/'+newId()+ext;", "path='ohye/'+today().slice(0,7)+'/'+newId()+ext;", 1),
    ("<title>라이브커머스 판매허브 · 세무</title>", "<title>오더혜 판매 · 세무</title>", 1),
    ("<b>판매허브 세무</b><small>라이브커머스 세무관리</small>", "<b>오더혜 세무</b><small>오더혜 판매 전용 장부</small>", 1),
    ("라이브커머스 세무 현황", "오더혜 판매 세무 현황", 1),
    ('<h2 style="text-align:center;margin:0">판매허브 세무</h2>', '<h2 style="text-align:center;margin:0">오더혜 세무</h2><p class="muted" style="text-align:center;margin:4px 0 0">오더혜 판매 전용 장부</p>', 1),
    ("혜마켓오더 주문 엑셀, ", "", 1),
    ("혜마켓라이브", "오더혜", 0), ("'혜마켓'", "'오더혜'", 0),
    ("channels:['라방(계좌이체)','네이버','카카오','쿠팡','토스','인스타/DM','오프라인','기타']", "channels:" + CH_IN, 1),
    ("cats:['상품매입','택배·배송비','포장재','플랫폼수수료','광고·마케팅','촬영·방송장비','통신비','차량·유류비','임차료','인건비','4대보험','복리후생비','소모품','세금과공과','이자비용','기타']", "cats:" + CH_OUT, 1),
    ("settleDays:{'네이버':3,'카카오':5,'쿠팡':15,'토스':3}", "settleDays:{}", 1),
    ("re", r"rules:\[[^\]]*\]", "rules:" + RULES, 1),
], ["../ledger", "supabase-js@2'", "manifest.webmanifest", "혜마켓", "from('hub_docs')", "from('ledger')", "'ledger_live'"])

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
    # ── 오더혜 판매 전용 장부 ──
    ("from('hub_docs')", "from('ohye_docs')", 3), ("from('ledger')", "from('ohye_ledger')", 5), ("from('ledger_fixed')", "from('ohye_ledger_fixed')", 4),
    ("rpc('order_sync_status')", "rpc('ohye_sync_status')", 1),
    ("sb.functions.invoke('order-sync', { body: body })", "ohyeSync(body)", 1),
    ("/* ---------- 오더 매출 동기화 (서버 자동 + 지금 바로) ---------- */", "/* ---------- 오더혜 관리 입금 → 매출 (관리 화면이 바로 반영) ---------- */\n" + OHYE_SYNC, 1),
    ("<title>판매허브 가계부</title>", "<title>오더혜 가계부</title>", 1),
    ("<h1>판매허브 가계부</h1>\n  <p>매출부터 순수익까지, 혜마켓 장부</p>", "<h1>오더혜 가계부</h1>\n  <p>오더혜 판매 전용 장부 (라방 장부와 따로)</p>", 1),
    ('<span class="ohlogo" aria-label="오더혜">오더<b>혜</b></span> 판매허브 가계부</div>', '<span class="ohlogo" aria-label="오더혜">오더<b>혜</b></span> 오더혜 가계부 <small style="font-weight:400;opacity:.7;font-size:12px">판매 전용</small></div>', 1),
    ('<button onclick="openOrder()" title="입금 확인된 오더 주문은 30분마다 자동으로 들어와요">오더 매출 동기화</button>', '<button onclick="openOrder()" title="오더혜 관리 고객 입금이 저절로 매출로 들어와요">관리 입금 반영</button>', 1),
    ("var DEF_IN = ['혜마켓오더', '라방(계좌이체)', '네이버', '카카오', '쿠팡', '토스', '인스타/DM', '오프라인', '기타'];", "var DEF_IN = " + CH_IN.replace(",", ", ") + ";", 1),
    ("re", r"var DEF_OUT = \[[^\]]*\];", "var DEF_OUT = " + CH_OUT.replace(",", ", ") + ";", 1),
    ("/* 혜마켓 오더 → 가계부: 서버가 30분마다 자동 동기화 (order-sync) */", "/* 오더혜 관리(주문관리) 입금 → 가계부 매출: 관리 화면이 바로 반영 (ohye_books_sync) */", 1),
    ("var ORDER_CH = '혜마켓오더';", "var ORDER_CH = '오더혜 이용료';", 1),
    ("/* 판매허브 세무와 같은 규칙 */", "/* 오더혜 세무와 같은 규칙 */", 1),
    ("판매허브 멤버로 등록된 계정이 아니에요.", "오더혜 대표 계정이 아니에요.", 1),
    ("/* 판매허브 세무에서 직접 넣은", "/* 오더혜 세무에서 직접 넣은", 1),
    ('<span class="tag ord">오더 자동</span>', '<span class="tag ord">관리 자동</span>', 1),
    ('<span class="note">오더에서 수정</span>', '<span class="note">관리 결제에서 수정</span>', 1),
    ("r.source === 'order' ? '오더 자동' : '가", "r.source === 'order' ? '관리 자동' : '가", 1),
    ("'혜마켓_가계부_'", "'오더혜_가계부_'", 3),
    ("처음에는 판매허브 세무의 지출 항목을 그대로 가져와요.", "처음에는 오더혜 세무의 지출 항목을 그대로 가져와요.", 1),
    ("'오더 자동 동기화 대기 중'", "'관리 입금 자동 반영 대기 중'", 1),
    ("'오더 자동 반영 · '", "'관리 입금 자동 반영 · '", 1),
    ("' · 입금 전 ' + comma(x.unpaid) + '원 제외'", "' · 아직 안 받은 돈 ' + comma(x.unpaid) + '원은 빠짐'", 1),
    ("re", r"function openOrder\(\) \{\n.*?\n\}\n", OPEN_ORDER, 1),
    ("$('o_body').innerHTML = '<p class=\"note\">오더에서 가져오는 중…</p>';", "$('o_body').innerHTML = '<p class=\"note\">관리 입금을 반영하는 중…</p>';", 1),
    ("건</b>(날짜·결제별) · 오더 매출 <b>", "건</b>(입금별) · 관리 입금 매출 <b>", 1),
    ("re", r'<section id="v_guide" class="hide">.*?</section>', GUIDE, 1),
], ["2.45.4", "혜마켓", "판매허브", "order-sync", "order_sync_status", "'hub_docs'", "from('ledger')", "from('ledger_fixed')"])
