#!/usr/bin/env python3
"""판매허브 가계부(hye-market/hyemarket-tax ledger/index.html) → 업체 오더 PRO 가계부 틀(template/ledger.html)

 - 업체 자기 서버(오더 PRO와 같은 Supabase)에 저장, 오더 PRO 로그인을 그대로 이어 씀 (따로 로그인 없음)
 - 오더 매출은 서버 동기화 대신 ledger_order_sales()로 바로 계산 (입금·카드 주문 + 지운 주문 보관분)
 - 세무 연동·혜마켓 문구 제거, 보안(CSP·SRI·클릭재킹), 상단 「혜랑이 문의」·「오더 PRO」, 하단 by 혜랑이
사용: python3 build_ledger.py <판매허브 ledger/index.html> <출력 ledger.html>
"""
import os, re, sys

src, dst = sys.argv[1], sys.argv[2]
h = open(src, encoding="utf-8").read()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import card_sms; h = card_sms.strip(h)   # 카드 문자 칸은 마지막에 다시 넣어요


def rep(old, new, count=1):
    global h
    n = h.count(old)
    if n != count:
        sys.exit(f"[실패] {count}번 있어야 하는데 {n}번: {old[:90]!r}")
    h = h.replace(old, new)


def rep_re(pat, new, count=1, flags=0):
    global h
    h2, n = re.subn(pat, new, h, flags=flags)
    if n != count:
        sys.exit(f"[실패] 정규식 {count}번 있어야 하는데 {n}번: {pat[:90]!r}")
    h = h2


SUPA_JS = "https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.119.2/dist/umd/supabase.js"
SUPA_SRI = "sha384-A97u3Qnt9GZHURO9YJZRe7VQgGUeFzcv6I1oIGnUTxQrCxnpQMwR0/G8F2zt9abZ"
FONT_CSS = "https://cdn.jsdelivr.net/npm/pretendard@1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.css"
FONT_SRI = "sha384-uR1wgObmx89ZQ4VVXHdzjbDJZ1PvBK01K+E3GebmaBKdZ87qRJvBWPoPbzWeEd5T"
FONT_DIR = "https://cdn.jsdelivr.net/npm/pretendard@1.3.9/dist/web/variable/woff2-dynamic-subset/"
SUPPORT_URL = "https://open.kakao.com/o/sGXX5AWi"
CSP = ("default-src 'self'; "
       f"script-src 'self' 'unsafe-inline' {SUPA_JS}; "
       f"style-src 'self' 'unsafe-inline' {FONT_CSS}; "
       f"font-src 'self' {FONT_DIR} data:; "
       "img-src 'self' data: blob:; "
       "connect-src 'self' https://__SUPABASE_REF__.supabase.co wss://__SUPABASE_REF__.supabase.co; "
       "object-src 'none'; base-uri 'none'; form-action 'self'; frame-src 'none'")

# ───────── 머리말 ─────────
rep('<meta charset="utf-8">\n',
    '<meta charset="utf-8">\n'
    f'<meta http-equiv="Content-Security-Policy" content="{CSP}">\n'
    '<meta name="referrer" content="no-referrer">\n'
    '<script>/* 클릭재킹 막기 */if (window.top !== window.self) { document.documentElement.style.display = "none"; try { window.top.location = window.self.location.href; } catch (e) {} }</script>\n')
rep("<title>판매허브 가계부</title>", "<title>__SHOP_NAME__ 가계부</title>")
rep('<link rel="preconnect" href="https://fonts.googleapis.com">\n'
    '<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700;900&display=swap" rel="stylesheet">\n',
    '<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>\n'
    f'<link rel="stylesheet" href="{FONT_CSS}" integrity="{FONT_SRI}" crossorigin="anonymous">\n')
rep("font:15px/1.5 'Noto Sans KR',system-ui,sans-serif",
    "font:15px/1.5 'Pretendard Variable',Pretendard,-apple-system,system-ui,'Apple SD Gothic Neo','Malgun Gothic',sans-serif")
rep('<script src="https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.45.4/dist/umd/supabase.min.js"></script>',
    f'<script src="{SUPA_JS}" integrity="{SUPA_SRI}" crossorigin="anonymous"></script>')

# 상단 버튼·하단 서명 모양
rep("header .out{background:transparent;color:#fff;border-color:#555;height:34px;font-size:13px}",
    "header .out{background:transparent;color:#fff;border:1px solid #555;height:34px;font-size:13px;display:inline-flex;align-items:center;padding:0 12px;border-radius:10px;text-decoration:none;white-space:nowrap}\n"
    "header .ask{background:#FEE500;color:#191919;border:1px solid #FEE500;height:34px;font-size:13px;font-weight:700;display:inline-flex;align-items:center;gap:4px;padding:0 12px;border-radius:10px;text-decoration:none;white-space:nowrap}\n"
    "header .ask svg{width:15px;height:15px}\n"
    ".madeby{text-align:center;font-weight:700;font-size:13px;padding:18px 0 26px;letter-spacing:-.2px}\n"
    ".madeby a{display:block;font-weight:400;font-size:11.5px;color:var(--sub);margin-top:4px}")
rep(" header .out{height:30px;padding:0 10px;font-size:12px}",
    " header .out,header .ask{height:30px;padding:0 10px;font-size:12px}")

# ───────── 로그인 화면·머리줄 ─────────
rep("  <h1>판매허브 가계부</h1>\n  <p>매출부터 순수익까지, 혜마켓 장부</p>",
    "  <h1>__SHOP_NAME__ 가계부</h1>\n  <p>매출부터 순수익까지, 오더 PRO 장부</p>")
rep(' <div class="err" id="lerr"></div>\n </form>',
    ' <div class="err" id="lerr"></div>\n  <p style="margin:14px 0 0;font-size:12.5px;text-align:center"><a href="./" style="color:var(--sub)">오더 PRO에서 로그인하면 여기도 바로 열려요</a></p>\n  <div class="madeby" style="padding-bottom:0">by 혜랑이</div>\n </form>')
rep('   <div class="brand">판매허브 가계부</div>', '   <div class="brand">__SHOP_NAME__ 가계부</div>')
rep('   <button class="out" onclick="doLogout()">로그아웃</button>',
    f'   <a class="ask" href="{SUPPORT_URL}" target="_blank" rel="noopener" title="혜랑이에게 문의하기 (오픈카톡)"><svg viewBox="0 0 24 24" fill="currentColor"><path d="M12 3C6.5 3 2 6.6 2 11c0 2.8 1.9 5.3 4.7 6.7l-1 3.6c-.1.4.3.7.6.5l4.3-2.8c.5.1 1 .1 1.4.1 5.5 0 10-3.6 10-8S17.5 3 12 3z"/></svg>혜랑이 문의</a>\n'
    '   <a class="out" href="./" title="주문 화면으로">← 오더 PRO</a>')
rep(" </main>\n</div>", ' </main>\n <footer class="madeby">by 혜랑이<a href="./privacy.html" target="_blank" rel="noopener">개인정보 처리 안내</a></footer>\n</div>')

# ───────── 서버·로그인 ─────────
rep("var SB_URL = 'https://qiftxoamhjptmxrhnqnd.supabase.co';\nvar SB_KEY = 'sb_publishable_eKlArOsIwfV7x49EjAV19A_KlU4blFi';\nvar DOMAIN = '@hyemarket.app';\nvar sb = supabase.createClient(SB_URL, SB_KEY);",
    "/* 오더 PRO와 같은 서버·같은 로그인 (오더에서 로그인했으면 바로 열려요) */\n"
    "var SHOP_NAME = '__SHOP_NAME__';\n"
    "var SB_URL = 'https://__SUPABASE_REF__.supabase.co';\nvar SB_KEY = '__SUPABASE_KEY__';\nvar DOMAIN = '@liveorder.local';\n"
    "var sb = supabase.createClient(SB_URL, SB_KEY, { auth: { persistSession: true, autoRefreshToken: true, storageKey: '__AUTH_KEY__' } });\n"
    "function authPw(pw) { return String(pw).length < 6 ? 'lo-' + pw + '-pin' : String(pw); }")
rep("var DEF_IN = ['혜마켓오더', ", "var DEF_IN = ['오더 매출', ")
rep("/* 혜마켓 오더 → 가계부: 서버가 30분마다 자동 동기화 (order-sync) */\nvar ORDER_CH = '혜마켓오더';",
    "/* 오더 PRO 매출 → 가계부: 입금·카드 체크된 주문이 바로 들어와요 (지운 주문도 보관분으로 남음) */\nvar ORDER_CH = '오더 매출';")
rep("  sb.auth.signInWithPassword({ email: email, password: pw }).then(function (r) {",
    "  sb.auth.signInWithPassword({ email: email, password: authPw(pw) }).then(function (r) {")
rep("  sb.from('hub_members').select('login_id,name,role').eq('user_id', user.id).maybeSingle().then(function (r) {\n"
    "    if (!r.data) { $('lerr').textContent = '판매허브 멤버로 등록된 계정이 아니에요.'; sb.auth.signOut(); showLogin(); return; }",
    "  sb.from('members').select('login_id,role').eq('user_id', user.id).maybeSingle().then(function (r) {\n"
    "    if (!r.data) { $('lerr').textContent = '이 계정은 아직 업체에 연결되지 않았어요.'; showLogin(); return; }")

# ───────── 설정 저장 ─────────
rep("  sb.from('hub_docs').select('id,body').in('id', ['ledger_config', 'settings']).then(function (r) {",
    "  sb.from('ledger_docs').select('id,body').in('id', ['ledger_config']).then(function (r) {")
rep("  sb.from('hub_docs').upsert({ id: 'ledger_config', body: { inCats: CFG.inCats, outCats: CFG.outCats }, updated_by: (me && me.user_id) || null, updated_at: new Date().toISOString() })",
    "  sb.from('ledger_docs').upsert({ id: 'ledger_config', body: { inCats: CFG.inCats, outCats: CFG.outCats }, updated_at: new Date().toISOString() }, { onConflict: 'shop_id,id' })")
rep('     <p class="note">처음에는 판매허브 세무의 지출 항목을 그대로 가져와요.</p>',
    '     <p class="note">처음엔 자주 쓰는 항목이 들어 있어요. 안 쓰는 건 빼고 필요한 건 추가해요.</p>')

# ───────── 세무 → 오더 매출 (바로 계산) ─────────
rep_re(r"/\* 판매허브 세무에서 직접 넣은 매출·경비·프리랜서 지급 \(읽기 전용\) \*/\nfunction fetchTax\(fromYm, toYm, cb\) \{\n.*?\n\}\n(?=/\* ---------- 월간 대시보드)",
       "/* 오더 PRO 매출 (입금·카드 주문, 날짜·결제별 합계) — 읽기 전용, 고치려면 오더에서 */\n"
       "function fetchTax(fromYm, toYm, cb) {\n"
       "  var from = fromYm + '-01', p = toYm.split('-'), to = toYm + '-' + pad(lastDay(+p[0], +p[1]));\n"
       "  sb.rpc('ledger_order_sales', { p_from: from, p_to: to }).then(function (r) {\n"
       "    var out = [];\n"
       "    if (r.error || !r.data) { if (r.error) toast('오더 매출을 못 불러왔어요: ' + r.error.message); cb(out); return; }\n"
       "    for (var i = 0; i < r.data.length; i++) { var x = r.data[i]; if (!Number(x.amount)) continue;\n"
       "      out.push({ id: 'O' + x.d + x.pay, d: x.d, kind: 'in', cat: ORDER_CH, amount: Number(x.amount), memo: '오더 ' + x.n + '건', pay: x.pay, source: 'order' }); }\n"
       "    cb(out);\n"
       "  });\n"
       "}\n", flags=re.S)
rep_re(r"/\* ---------- 오더 매출 동기화 \(서버 자동 \+ 지금 바로\) ---------- \*/\nfunction syncStatus\(\) \{\n.*?\n\}\nfunction openOrder\(\) \{\n.*?\n\}\nfunction orderImport\(scope\) \{\n.*?\n\}\n(?=\n/\* ---------- 모달)",
       "/* ---------- 오더 매출 (바로 반영) ---------- */\n"
       "function syncStatus() {\n"
       "  var from = ymd(curY, curM, 1), to = ymd(curY, curM, lastDay(curY, curM));\n"
       "  sb.rpc('ledger_order_unpaid', { p_from: from, p_to: to }).then(function (r) {\n"
       "    var u = Number(r.data) || 0;\n"
       "    $('o_status').innerHTML = '오더 매출 바로 반영' + (u ? ' · 입금 전 ' + comma(u) + '원 제외' : '');\n"
       "  });\n"
       "}\n"
       "function openOrder() {\n"
       "  openModal('<h4>오더 매출</h4><p class=\"note\">오더 PRO에서 <b>입금</b>이나 <b>카드</b>로 체크한 주문이 <b>바로</b> 가계부 매출로 들어와요. 카드 주문은 \"카드\", 나머지는 \"계좌이체\"로 날짜별로 합쳐져요.</p><p class=\"note\">하루 정리·당월초기화로 지운 날도 가계부에는 그대로 남아요. 휴지통으로 옮긴 실수 주문은 빠져요. 금액을 고치려면 오더에서 주문을 고쳐요.</p><div class=\"btns\"><button onclick=\"closeModal()\">닫기</button><button class=\"pri\" onclick=\"closeModal();loadMonth();if(view===\\'year\\')loadYear();toast(\\'최신 오더 매출로 바꿨어요\\')\">지금 새로고침</button></div>');\n"
       "}\n", flags=re.S)
rep('    <button onclick="openOrder()" title="입금 확인된 오더 주문은 30분마다 자동으로 들어와요">오더 매출 동기화</button>',
    '    <button onclick="openOrder()" title="오더에서 입금·카드 체크한 주문이 바로 들어와요">오더 매출</button>')
rep("if (scope === 'month') go2(rows, '혜마켓_가계부_' + curY", "if (scope === 'month') go2(rows, SHOP_NAME + '_가계부_' + curY")
rep("else if (yearLoadedFor === curY) go2(yearRows, '혜마켓_가계부_' + curY", "else if (yearLoadedFor === curY) go2(yearRows, SHOP_NAME + '_가계부_' + curY")
rep("else loadYear(function () { go2(yearRows, '혜마켓_가계부_' + curY", "else loadYear(function () { go2(yearRows, SHOP_NAME + '_가계부_' + curY")

# ───────── 사용법 (업체용으로 다시 씀) ─────────
def card(n, icon, title, sub, steps, tip, btn=None):
    b = f'<button onclick="go(\'{btn[0]}\')">{btn[1]}</button>' if btn else ""
    ol = "".join(f"<li>{s}</li>" for s in steps)
    return (f'    <details class="gc"><summary><span class="gi"><i>{n}</i><svg viewBox="0 0 32 32" aria-hidden="true">{icon}</svg></span>'
            f'<span class="gt"><b>{title}</b><small>{sub}</small><span class="st on">지금 사용</span></span></summary>\n'
            f'     <div class="gb"><ol>{ol}</ol><div class="tip">{tip}</div>{b}</div></details>\n')

ICON = {
    "order": '<rect x="5" y="4" width="22" height="24" rx="3"/><path d="M10 11h12M10 16h12M10 21h7"/>',
    "card": '<rect x="3" y="8" width="26" height="17" rx="3"/><path d="M3 13h26M8 20h5"/><circle cx="23" cy="20" r="2.5"/>',
    "truck": '<path d="M3 9h15v13H3zM18 13h6l4 5v4h-10"/><circle cx="8" cy="24" r="2.5"/><circle cx="23" cy="24" r="2.5"/>',
    "cal": '<rect x="5" y="6" width="22" height="21" rx="3"/><path d="M5 12h22M11 3v6M21 3v6"/><path d="M12 19a4 4 0 1 0 1.2-2.8M12 15v2.5h2.5"/>',
    "box": '<path d="M4 10 16 4l12 6v13l-12 6-12-6z"/><path d="M4 10l12 6 12-6M16 16v13"/>',
    "warn": '<path d="M16 4 3 27h26z"/><path d="M16 13v6M16 23v.5"/>',
    "chart": '<path d="M4 26h24"/><rect x="7" y="16" width="4" height="10"/><rect x="14" y="11" width="4" height="15"/><rect x="21" y="6" width="4" height="20"/>',
}
GUIDE = (
    '  <section id="v_guide" class="hide">\n'
    '   <div class="ghead"><div><h2>순이익 제대로 잡는 법</h2><p>오더 매출은 자동으로 들어와요. 이제 <b>지출만 채우면</b> 진짜 순이익이 보여요. 카드를 누르면 방법이 펼쳐져요.</p></div></div>\n'
    '   <div class="flow"><b>오더 PRO</b><span>입금·카드 체크하면 바로 →</span><b>가계부</b><span>← 지출은 1~6번으로 채우기</span></div>\n'
    '   <div class="gg">\n'
    + card(1, ICON["order"], "오더 매출은 자동", "따로 넣지 않아도 돼요",
           ["오더 PRO에서 주문을 <b>입금</b> 또는 <b>카드</b>로 체크하면 가계부 매출로 바로 들어와요",
            "날짜마다 <b>계좌이체</b>·<b>카드</b>로 나뉘어 합쳐져요 (입력·내역에 「오더 자동」 표시)",
            "하루 정리·당월초기화로 지워도 가계부에는 남아요. 휴지통으로 옮긴 실수 주문은 빠져요",
            "오더 말고 다른 곳(스마트스토어·오프라인 등) 매출만 <b>입력·내역</b>에서 직접 넣어요"],
           "금액이 틀리면 가계부가 아니라 <b>오더에서 주문을 고쳐요</b>. 가계부는 오더를 그대로 따라가요.", ("entry", "입력·내역 보기 →"))
    + card(2, ICON["box"], "상품 사입비 넣기", "지출에서 가장 큰 돈",
           ["상품을 사 올 때마다 <b>지출 → 상품매입</b>으로 넣어요",
            "증빙은 받은 대로 골라요 (세금계산서·카드·현금영수증)",
            "거래처가 여러 곳이면 메모에 거래처 이름을 적어 두면 찾기 쉬워요"],
           "사입비가 빠지면 순이익이 실제보다 훨씬 크게 보여요. 가장 먼저 채워 주세요.", ("entry", "지출 넣으러 가기 →"))
    + card(3, ICON["truck"], "택배비", "고객에게 받은 택배비 ≠ 내가 낸 택배비",
           ["오더에서 받은 택배비(🚚 택배비 줄)는 <b>매출</b>로 이미 잡혀 있어요",
            "택배사에 실제로 낸 돈은 <b>지출 → 택배·배송비</b>로 넣어요",
            "월 정산이면 매달 정산 금액을 한 번에 넣고, 증빙은 \"세금계산서\"를 골라요"],
           "금액이 매달 비슷하면 4번 고정비에 등록해 두고 실제 금액만 고쳐도 돼요.", ("entry", "지출 넣으러 가기 →"))
    + card(4, ICON["cal"], "고정비 한 번만 등록", "월세·통신비·구독료는 버튼 하나로",
           ["<b>고정비</b> 탭에서 이름·항목·증빙·금액·매달 나가는 날을 넣고 <b>등록</b>해요",
            "매달 초에 <b>\"○월에 ○건 넣기\"</b> 버튼만 눌러요",
            "이미 넣은 달은 다시 들어가지 않아요. 잠시 안 나가는 건 <b>쉬기</b>를 눌러요"],
           "월세·통신비·차량 할부·프로그램 구독·보험료처럼 매달 같은 돈이 대상이에요.", ("fixed", "고정비 등록하기 →"))
    + card(5, ICON["card"], "카드 수수료·플랫폼 수수료", "카드로 받은 매출엔 수수료가 붙어요",
           ["오더에서 카드로 받은 매출은 가계부에 <b>\"카드\"</b>로 들어와요",
            "한 달에 한 번, 카드사·결제링크 정산 내역의 <b>수수료 합계</b>를 확인해요",
            "<b>지출 → 플랫폼수수료</b>로 넣어요"],
           "결제링크 회사 정산 화면에서 \"수수료\" 합계만 보면 돼요.", ("entry", "지출 넣으러 가기 →"))
    + card(6, ICON["warn"], "지출 빠짐 확인", "순이익이 부풀려졌는지 점검",
           ["<b>월간 대시보드</b>에서 지출이 매출에 비해 너무 작은지 봐요",
            "상품을 사입해서 파는 구조라면 지출이 매출의 <b>절반 이상</b>인 게 보통이에요",
            "<b>연간</b> 탭에서 달마다 순이익률이 들쭉날쭉하면 빠진 지출이 없는지 봐요"],
           "지출이 0원인 달의 순이익은 \"매출\"과 같아요. 판단에 쓰기 전에 꼭 확인하세요.", ("month", "대시보드 보기 →"))
    + card(7, ICON["chart"], "엑셀로 보관·세무사 전달", "한 달에 한 번 받아 두기",
           ["<b>입력·내역</b>의 「이번 달 엑셀(CSV)」로 그달 장부를 받아요",
            "<b>연간</b>의 「올해 전체 엑셀(CSV)」은 종합소득세 신고 때 세무사에게 그대로 보내면 돼요",
            "오더 PRO의 「백업」과 함께 받아 두면 더 안심이에요"],
           "엑셀 파일에는 「오더 자동 / 가계부」로 어디서 들어온 줄인지 표시돼요.", ("year", "연간 보기 →"))
    + '   </div>\n  </section>\n')
rep_re(r'  <section id="v_guide" class="hide">\n.*?\n  </section>\n', GUIDE.replace("\\", "\\\\"), flags=re.S)

rep("/* 판매허브 세무와 같은 규칙 */", "/* 세무 신고 때 쓰는 결제·증빙 구분 */")

# ───────── 마지막 점검 ─────────
for bad in ["혜마켓", "판매허브", "qiftxoamhjptmxrhnqnd", "hub_", "order-sync", "30분", "hyemarket.app"]:
    if bad in h:
        sys.exit(f"[실패] 남아 있으면 안 되는 문구: {bad} → {re.findall('.{0,40}' + re.escape(bad) + '.{0,40}', h)[:2]}")
# 가계부를 오더 화면 안에서 열기 (로그인 화면 없이) — scripts/inapp_ledger.py
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from inapp_ledger import patch_ledger
h = patch_ledger(h)
from brand_ohye import brand   # 오더혜 로고·서명·문의(카카오톡 채널)
h = brand(h, True)
h = card_sms.apply(h)   # 카드 문자·알림 → 지출 자동 입력
open(dst, "w", encoding="utf-8").write(h)
print("완료:", dst, len(h.encode()), "bytes")
