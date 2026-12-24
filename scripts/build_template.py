#!/usr/bin/env python3
"""오더 PRO(hye-market/order index.html) → 타업체 오더 PRO 틀(template/index.html)

바꾸는 것
 - 공구 고객 기능 숨김 (FEAT_GROUP = false)
 - 가계부·세무 메뉴와 혜마켓 가계부 자동 전송 제거
 - 업체 보안: CSP·SRI·클릭재킹 차단·referrer, 로그인 5회 잠금, 4자리 PIN, 비밀번호 변경·8자 안내 띠
   (자동 로그아웃은 넣지 않음)
 - 혜마켓 문구 → 업체명, 하단 'by 혜랑이' + 업체 개인정보 처리 안내 링크
 - 업체 설정 자리표시: __SHOP_NAME__, __SUPABASE_REF__, __SUPABASE_KEY__

사용: python3 build_template.py <pro index.html> <출력 index.html>
"""
import os, sys, re

src, dst = sys.argv[1], sys.argv[2]
h = open(src, encoding="utf-8").read()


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
XLSX_JS = "https://cdnjs.cloudflare.com/ajax/libs/xlsx/0.18.5/xlsx.full.min.js"
XLSX_SRI = "sha384-vtjasyidUo0kW94K5MXDXntzOJpQgBKXmE7e2Ga4LG0skTTLeBi97eFAXsqewJjw"
FONT_CSS = "https://cdn.jsdelivr.net/npm/pretendard@1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.css"
FONT_SRI = "sha384-uR1wgObmx89ZQ4VVXHdzjbDJZ1PvBK01K+E3GebmaBKdZ87qRJvBWPoPbzWeEd5T"
FONT_DIR = "https://cdn.jsdelivr.net/npm/pretendard@1.3.9/dist/web/variable/woff2-dynamic-subset/"

# ───────── 1) 머리말: 보안 + 업체명 ─────────
CSP = ("default-src 'self'; "
       f"script-src 'self' 'unsafe-inline' {SUPA_JS} {XLSX_JS}; "
       f"style-src 'self' 'unsafe-inline' {FONT_CSS}; "
       f"font-src 'self' {FONT_DIR} data:; "
       "img-src 'self' data: blob:; "
       "connect-src 'self' https://__SUPABASE_REF__.supabase.co wss://__SUPABASE_REF__.supabase.co https://open.er-api.com https://api.frankfurter.dev; "
       "object-src 'none'; base-uri 'none'; form-action 'self'; frame-src 'none'; worker-src 'self' blob:")
rep('<meta charset="utf-8">\n',
    '<meta charset="utf-8">\n'
    f'<meta http-equiv="Content-Security-Policy" content="{CSP}">\n'
    '<meta name="referrer" content="no-referrer">\n'
    '<script>/* 다른 사이트 안에 몰래 넣어 띄우는 것(클릭재킹) 막기 */if (window.top !== window.self) { document.documentElement.style.display = "none"; try { window.top.location = window.self.location.href; } catch (e) {} }</script>\n')
rep("<title>오더혜 PRO</title>", "<title>__SHOP_NAME__ 오더 PRO</title>")
# 혜마켓 앱은 상단 로고가 「오더혜 PRO」 — 업체 앱은 「(가게 이름) 오더 PRO」 그대로
rep('<meta name="apple-mobile-web-app-title" content="오더혜">', '<meta name="apple-mobile-web-app-title" content="오더 PRO">')
rep('<label>업체명 (안내 문구·정산서·엑셀 파일 이름에 들어가요 · 화면 위 로고는 오더혜)</label>', '<label>업체명 (화면 위 제목, 엑셀 파일 이름에 들어가요)</label>')
rep('<h1 id="brandName"><span class="pro">PRO</span></h1>', '<h1 id="brandName">오더<span class="pro">PRO</span></h1>')
rep('<h1 id="lgTitle">오더혜<span class="pro">PRO</span></h1>', '<h1 id="lgTitle">오더<span class="pro">PRO</span></h1>')
rep('<span id="lgBrand"></span>', '<span id="lgBrand">오더</span>')
rep('''  // 상단 로고: 오더혜 PRO (가게 이름은 안내 문구·정산서에 그대로 써요)
  $("#brandName").innerHTML = `<span class="pro">PRO</span>`;
  document.title = "오더혜 PRO";''', '''  const name = (S.config.storeName || CFG.title || "").trim();
  $("#brandName").innerHTML = `${esc(name || "라이브")} 오더<span class="pro">PRO</span>`;
  document.title = (name || "라이브") + " 오더 PRO";''')
rep('$("#lgTitle").innerHTML = `오더혜<span class="pro">PRO</span>`; $("#lgBrand").textContent = "";', '$("#lgTitle").innerHTML = `${esc(CFG.title || "라이브")} 오더<span class="pro">PRO</span>`; $("#lgBrand").textContent = `${CFG.title || "라이브"} 오더`;')
rep('  document.title = "오더혜 PRO";\n  bind();', '  document.title = (CFG.title || "라이브") + " 오더 PRO";\n  bind();')
rep('「홈 화면에 추가」를 하면 「오더혜」 앱처럼', '「홈 화면에 추가」를 하면 「오더 PRO」 앱처럼')
rep('modal({ title: "오더혜 PRO 사용법"', 'modal({ title: "오더 PRO 사용법"')
rep('document.title="오더혜 택배센터 PRO";', 'document.title="__SHOP_NAME__ 택배센터 PRO";')
# 원본의 엑셀 도구 줄(나중에 받기·defer)은 원래 모양으로 되돌린 뒤 SRI를 붙여요 → brand_ohye(fast_start)가 다시 「화면 뜬 뒤 받기」로
h = re.sub(r'<script data-xlsx>.*?</script>', f'<script src="{XLSX_JS}"></script>', h, count=1)
h = h.replace(f'<script src="{XLSX_JS}" defer></script>', f'<script src="{XLSX_JS}"></script>', 1)
rep('<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>\n'
    '<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">\n'
    f'<script src="{XLSX_JS}"></script>\n'
    '<script src="https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2"></script>\n',
    '<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>\n'
    f'<link rel="stylesheet" href="{FONT_CSS}" integrity="{FONT_SRI}" crossorigin="anonymous">\n'
    f'<script src="{XLSX_JS}" integrity="{XLSX_SRI}" crossorigin="anonymous"></script>\n'
    f'<script src="{SUPA_JS}" integrity="{SUPA_SRI}" crossorigin="anonymous"></script>\n')
rep('  title: "혜마켓",\n  supabaseUrl: "https://pderfthftwkemhyxwrzx.supabase.co",\n  supabaseAnonKey: "sb_publishable_fhfbUFfz6MUVbF2yGutuIw_mPk9eSlu",\n',
    '  title: "__SHOP_NAME__",\n  supabaseUrl: "https://__SUPABASE_REF__.supabase.co",\n  supabaseAnonKey: "__SUPABASE_KEY__",\n  authKey: "__AUTH_KEY__",   // 로그인 보관 이름 — 가계부(ledger.html)와 같아야 로그인 없이 열려요\n')

# ───────── 2) 하단 서명 + 업체 개인정보 처리 안내 ─────────
rep('.pvfoot{text-align:center;padding:14px 0 20px;font-size:12px}\n',
    '.pvfoot{text-align:center;padding:14px 0 20px;font-size:12px}\n'
    '.madeby{display:block;text-align:center;font-weight:700;color:inherit;font-size:13px;letter-spacing:-.2px}\n'
    '.lgcard .madeby{margin-top:14px}.pvfoot .madeby{margin-bottom:6px}\n'
    '.pwwarn{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin:10px auto 0;max-width:1200px;padding:10px 14px;border-radius:var(--r-md);border:1px solid color-mix(in srgb,var(--danger) 45%,transparent);background:color-mix(in srgb,var(--danger) 10%,transparent);font-size:13px}\n'
    '.pwwarn b{color:var(--danger)}\n')
rep('      <a class="lgpv" href="https://hye-market.github.io/live/privacy.html" target="_blank" rel="noopener">개인정보처리방침</a>\n',
    '      <a class="lgpv" href="./privacy.html" target="_blank" rel="noopener">개인정보 처리 안내</a>\n'
    '      <div class="madeby">by 혜랑이</div>\n')
rep('<footer class="pvfoot"><span class="appver" id="appVer"></span><a href="https://hye-market.github.io/live/privacy.html" target="_blank" rel="noopener">개인정보처리방침</a></footer>',
    '<footer class="pvfoot"><span class="madeby">by 혜랑이</span><span class="appver" id="appVer"></span><a href="./privacy.html" target="_blank" rel="noopener">개인정보 처리 안내</a></footer>')

# ───────── 3) 가계부·세무 제거 (업체 매출이 혜마켓 가계부로 가지 않게) ─────────
rep_re(r'      <button class="btn" id="bBooks"[^\n]*</button>\n', '')
rep('  $("#bBooks").addEventListener("click", (e) => { e.stopPropagation(); openBooksMenu(e.currentTarget); });\n', '')
rep_re(r'// 📒 가계부·세무 바로 가기 \(새 창으로 열려요\)\nconst BOOKS = .*?\nfunction openBooksMenu\(btn\) \{\n.*?\n\}\n// 📒 가계부에 지금 바로 반영 요청[^\n]*\nconst LEDGER_API = [^\n]*\nfunction ledgerSync\(manual\) \{\n.*?\n\}\n',
       '// 업체 앱은 가계부 연동이 없어요\nfunction ledgerSync() { return Promise.resolve(null); }\n', flags=re.S)
if "qiftxoamhjptmxrhnqnd" in h or "hyemarket-tax" in h:
    sys.exit("[실패] 가계부 주소가 남아 있어요")

# ───────── 4) 공구 고객 숨김 ─────────
rep('const isGroup = (name) => !!name && (S.config.groupNames || []).includes(name); // 🤝 공구 고객',
    'const FEAT_GROUP = false; // 🤝 공구 고객 — 업체 앱에서는 꺼 둠\n'
    'const isGroup = (name) => FEAT_GROUP && !!name && (S.config.groupNames || []).includes(name); // 🤝 공구 고객')
rep('function flagPanelsHTML() { return flagPanel("keep") + flagPanel("group"); }',
    'function flagPanelsHTML() { return flagPanel("keep") + (FEAT_GROUP ? flagPanel("group") : ""); }')
rep('<option value="group">공구 고객만</option>', '')
rep('<label class="row" style="gap:6px"><input type="checkbox" id="cuGroup" ${isGroup(name) ? "checked" : ""}> 🤝 공구 고객</label>',
    '${FEAT_GROUP ? `<label class="row" style="gap:6px"><input type="checkbox" id="cuGroup" ${isGroup(name) ? "checked" : ""}> 🤝 공구 고객</label>` : ""}')
rep('group: $("#cuGroup").checked', 'group: FEAT_GROUP ? $("#cuGroup").checked : false')
rep_re(r'<button type="button" class="pmb gg\$\{gg \? " on" : ""\}" data-act="ggroup"(.*?)</button>',
       r'${FEAT_GROUP ? `<button type="button" class="pmb gg${gg ? " on" : ""}" data-act="ggroup"\1</button>` : ""}')
rep('const gdue = (S.config.groupNames || []).filter(', 'const gdue = (FEAT_GROUP ? S.config.groupNames || [] : []).filter(')
# ⚙ 설정의 「공구 문구」 탭도 숨김 (입력칸은 저장 코드가 쓰니까 숨겨서 남겨 둠)
# 사용법 「주문 리스트 보기」의 묶음 버튼 안내에서 공구 빼기
rep('[고객: 킵|공구|거파]', '[고객: 킵|거파]')
rep('    ${sec("공구 출고일 안내 문구", "공구 문구")}\n', '    ${FEAT_GROUP ? sec("공구 출고일 안내 문구", "공구 문구") : `<div hidden>`}\n')
rep_re(r'(    <div class="tplpv"><label>미리보기 <select class="inp sm" id="pvGroup">[^\n]*</div>\n)', r'\1    ${FEAT_GROUP ? "" : "</div>"}\n')

# ───────── 5) 혜마켓 문구 정리 ─────────
rep('CFG.title || "혜마켓"', 'CFG.title || "라이브"', count=h.count('CFG.title || "혜마켓"'))
rep('placeholder="예: 혜마켓"', 'placeholder="예: __SHOP_NAME__"')
rep('document.title = "오더혜 택배센터 PRO";', 'document.title = (CFG.title || "라이브") + " 택배센터 PRO";')
rep('document.title = "오더혜 PRO";', 'document.title = (CFG.title || "라이브") + " 오더 PRO";')
rep("오더혜 닉네임 (자동 연결용)", "오더 닉네임 (자동 연결용)")
rep("혜마켓오더 주문 → 주소록", "오더 주문 → 주소록")
rep("/* ── 혜마켓오더 주문 → 주문자별 묶음 ── */", "/* ── 오더 주문 → 주문자별 묶음 ── */")
rep("혜마켓 등록 형식 '수하인 형식(통합형)'", "LoIS 등록 형식 '수하인 형식(통합형)'")
rep("// 예전 혜마켓오더의 customer_totals_archive", "// 예전 프로그램의 customer_totals_archive")
rep("<b>예전 러버블 오더 앱에서 옮길 때</b> — 러버블 데이터베이스의", "<b>예전 프로그램에서 옮길 때</b> — 예전 데이터베이스의")
rep('      // 공구 표시할 때 그 묶음 줄 날짜를 주문일로 저장해요 (가계부 「혜마켓 공구」 분류 기준)\n',
    '      // 공구 표시할 때 그 묶음 줄 날짜를 주문일로 저장해요\n')

# ───────── 6) 사용법: 공구·가계부 항목 빼고 보안 안내 넣기 ─────────
rep_re(r'    \["가계부·세무", "[^"]*"\],\n', '    ["가계부", "위쪽 「가계부」를 누르면 새 창으로 가계부가 열려요(로그인 없이 바로). 오더에서 입금·카드로 체크한 주문은 가계부 매출로 바로 들어가고, 하루 정리·당월초기화로 지워도 가계부에는 남아요(휴지통으로 옮긴 실수 주문은 빠져요). 가계부에서는 사입비·택배비·고정비 같은 지출만 넣으면 월·연 순이익이 보여요. 카드로 쓴 돈은 카드 승인 문자를 붙여 넣거나 폰을 한 번 연결해 두면 저절로 들어가요(가계부 「입력·내역 → 카드 문자 자동 입력」)."],\n')
rep_re(r'    \["공구 고객", "[^"]*"\],\n', '')
rep("주문 리스트에서 그 고객 주문을 모두 지우면(줄 삭제·선택 삭제·일 리스트 삭제·하루 정리·초기화) 킵·공구 칸에서도 자동으로 빠지고",
    "주문 리스트에서 그 고객 주문을 모두 지우면(줄 삭제·선택 삭제·일 리스트 삭제·하루 정리·초기화) 킵 칸에서도 자동으로 빠지고")
rep('["하루 정리", "주문 리스트의 「일 리스트 삭제」나', '["하루 정리", "주문 리스트의 「일 리스트 삭제」나')
rep('    ["모든 기기 공통", "한 번 로그인하면 계속 로그인돼 있어요.',
    '    ["비밀번호", "위쪽 🔑(폰은 ⋯ 더보기 → 비밀번호 변경)으로 8자 이상, 영문+숫자 비밀번호로 바꿔요. 바꾸기 전까지는 위쪽에 빨간 안내 띠가 보여요. 로그인을 5번 틀리면 잠시(30초부터) 막혀요."],\n'
    '    ["모든 기기 공통", "한 번 로그인하면 계속 로그인돼 있어요.')

# ───────── 7) 로그인 보안 (잠금·PIN·비밀번호 변경) ─────────
SEC = r'''let started = false;
const authPw = (pw) => (String(pw).length < 6 ? `lo-${pw}-pin` : String(pw));
/* ───────── 보안 (업체 오더 PRO) ─────────
   · 로그인 5번 틀리면 30초 잠금, 더 틀리면 2배씩 늘어나요 (최대 15분)
   · 비밀번호를 아직 8자 이상으로 바꾸지 않은 계정은 위쪽에 안내 띠가 보여요
   · 자동 로그아웃은 없어요 (한 번 로그인하면 계속 유지) */
const FAIL_KEY = "lo-login-fail";
function failState() { const f = lsGet(FAIL_KEY, null); return f && typeof f === "object" ? f : { n: 0, until: 0 }; }
function lockLeft() { const f = failState(); return Math.max(0, Math.ceil(((f.until || 0) - Date.now()) / 1000)); }
function noteFail() {
  const f = failState(); f.n = (f.n || 0) + 1;
  if (f.n >= 5) f.until = Date.now() + Math.min(15 * 60, 30 * Math.pow(2, f.n - 5)) * 1000;
  lsSet(FAIL_KEY, f);
}
function clearFail() { lsSet(FAIL_KEY, { n: 0, until: 0 }); }
const pwRuleMsg = (pw, id) => {
  const p = String(pw || "");
  if (p.length < 8) return "8자 이상으로 만들어 주세요.";
  if (!/[A-Za-z]/.test(p) || !/[0-9]/.test(p)) return "영문과 숫자를 함께 넣어 주세요.";
  if (/^(.)\1+$/.test(p)) return "같은 글자만 반복하면 안 돼요.";
  if (id && p.toLowerCase().includes(String(id).toLowerCase())) return "아이디가 들어가지 않게 해 주세요.";
  if (/^(?:12345678|password|qwerty)/i.test(p)) return "너무 흔한 비밀번호예요.";
  return "";
};
async function showPwWarn(session) {
  try {
    const u = (session && session.user) || ((await sb.auth.getUser()).data || {}).user;
    const done = u && u.user_metadata && u.user_metadata.pw_updated_at;
    let el = $("#pwWarn");
    if (done || sessionStorage.getItem("lo-pw-later")) { if (el) el.remove(); return; }
    if (!el) {
      el = document.createElement("div"); el.id = "pwWarn"; el.className = "pwwarn";
      el.innerHTML = `<span>🔒 <b>비밀번호를 바꿔 주세요.</b> 지금 비밀번호는 짧아서 다른 사람이 맞힐 수 있어요. 8자 이상(영문+숫자)으로 바꾸면 이 안내가 사라져요.</span>
        <span class="row" style="gap:6px;margin-left:auto"><button type="button" class="btn sm primary always" id="pwNow">🔑 지금 바꾸기</button><button type="button" class="btn sm always" id="pwLater">나중에</button></span>`;
      document.querySelector("header").after(el);
      el.querySelector("#pwNow").addEventListener("click", () => openPwChange());
      el.querySelector("#pwLater").addEventListener("click", () => { sessionStorage.setItem("lo-pw-later", "1"); el.remove(); });
    }
  } catch (e) { console.warn(e); }
}
async function openPwChange() {
  const body = `<p class="muted" style="font-size:12.5px;margin:0 0 10px">8자 이상, 영문과 숫자를 함께 넣어 주세요. 바꾼 뒤에는 다른 기기에서도 새 비밀번호로 로그인해요.</p>
    <div class="field"><label>지금 비밀번호</label><input class="inp" id="pwCur" type="password" autocomplete="current-password"></div>
    <div class="field" style="margin-top:8px"><label>새 비밀번호</label><input class="inp" id="pwNew" type="password" autocomplete="new-password"></div>
    <div class="field" style="margin-top:8px"><label>새 비밀번호 한 번 더</label><input class="inp" id="pwNew2" type="password" autocomplete="new-password"></div>
    <div id="pwErr" class="lgerr" style="margin-top:8px"></div>`;
  const res = await modal({ title: "🔑 비밀번호 변경", bodyHTML: body, okText: "바꾸기",
    onMount: (r) => setTimeout(() => { const i = r.querySelector("#pwCur"); i && i.focus(); }, 30),
    validate: () => {
      const cur = $("#pwCur").value, n1 = $("#pwNew").value, n2 = $("#pwNew2").value, err = $("#pwErr");
      if (!cur) { err.textContent = "지금 비밀번호를 넣어 주세요."; return false; }
      const msg = pwRuleMsg(n1, S.loginId); if (msg) { err.textContent = msg; return false; }
      if (n1 !== n2) { err.textContent = "새 비밀번호 두 칸이 서로 달라요."; return false; }
      if (n1 === cur) { err.textContent = "지금과 다른 비밀번호로 만들어 주세요."; return false; }
      return { cur, n1 };
    } });
  if (!res) return;
  busy("비밀번호 바꾸는 중");
  try {
    const { data: ud } = await sb.auth.getUser(); const email = ud && ud.user && ud.user.email;
    if (!email) throw new Error("로그인 정보를 찾지 못했어요");
    const chk = await sb.auth.signInWithPassword({ email, password: authPw(res.cur) });
    if (chk.error) { busy(null); toast("지금 비밀번호가 맞지 않아요", "err"); return; }
    const { error } = await sb.auth.updateUser({ password: res.n1, data: { pw_updated_at: new Date().toISOString() } });
    if (error) {
      busy(null);
      toast(/reauth/i.test(error.message) ? "보안 확인이 필요해요. 로그아웃 후 다시 로그인해서 바꿔 주세요." : /same/i.test(error.message) ? "지금과 다른 비밀번호로 만들어 주세요." : "비밀번호를 바꾸지 못했어요: " + error.message, "err", 5000);
      return;
    }
    busy(null); const w = $("#pwWarn"); if (w) w.remove();
    toast("비밀번호를 바꿨어요. 다음부터 새 비밀번호로 로그인해요 🔒", "ok", 4500);
  } catch (e) { busy(null); console.error(e); toast(errMsg(e), "err"); }
}
'''
rep("let started = false;\n", SEC)
rep("  S.mode = \"db\"; afterFirstOrders(); render();\n  PCL.init();\n",
    "  S.mode = \"db\"; afterFirstOrders(); render();\n  PCL.init(); showPwWarn(session);\n")
rep('''    $("#lgBtn").disabled = true; $("#lgErr").textContent = "";
    try {
      const { data, error } = await sb.auth.signInWithPassword({ email: idToEmail(id), password: pw });
      if (error) { $("#lgErr").textContent = /invalid/i.test(error.message) ? "아이디 또는 비밀번호가 맞지 않아요." : "로그인하지 못했어요. 잠시 후 다시 시도해 주세요."; return; }
      $("#lgPw").value = "";''',
    '''    const left = lockLeft();
    if (left > 0) { $("#lgErr").textContent = `로그인을 여러 번 틀려서 잠시 막아 두었어요. ${left}초 뒤에 다시 해 주세요.`; return; }
    $("#lgBtn").disabled = true; $("#lgErr").textContent = "";
    try {
      const { data, error } = await sb.auth.signInWithPassword({ email: idToEmail(id), password: authPw(pw) });
      if (error) { if (/invalid/i.test(error.message)) noteFail(); $("#lgErr").textContent = /invalid/i.test(error.message) ? "아이디 또는 비밀번호가 맞지 않아요." : "로그인하지 못했어요. 잠시 후 다시 시도해 주세요."; return; }
      $("#lgPw").value = ""; clearFail();''')

# 🔑 버튼 (컴퓨터: 로그아웃 옆 / 폰: 더보기)
rep_re(r'(      <button class="btn desk-only" id="bLogout")',
       '      <button class="btn desk-only" id="bPw" title="비밀번호 변경"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="8" cy="15" r="4"/><path d="m10.8 12.2 8.7-8.7M17 6l2.5 2.5M14.5 8.5 17 11"/></svg><span class="lbl">비밀번호</span></button>\n\\1')
rep('  $("#bLogout").addEventListener("click", logout);\n',
    '  $("#bLogout").addEventListener("click", logout);\n  $("#bPw").addEventListener("click", () => openPwChange());\n')
rep('["bReset", "↺ 초기화", "하루 정리 · 휴지통 · 당월초기화 · 전체 초기화 중에서 골라요"], ["bLogout",',
    '["bReset", "↺ 초기화", "하루 정리 · 휴지통 · 당월초기화 · 전체 초기화 중에서 골라요"], ["bPw", "🔑 비밀번호 변경", "8자 이상 영문+숫자로 바꾸기"], ["bLogout",')

# ───────── 8) 상단 「혜랑이 문의」 (오픈카톡) — 모든 업체 공통, 업체가 바꿀 수 없음 ─────────
SUPPORT_URL = "https://open.kakao.com/o/sGXX5AWi"
rep('.pvfoot{text-align:center;padding:14px 0 20px;font-size:12px}\n',
    '.pvfoot{text-align:center;padding:14px 0 20px;font-size:12px}\n'
    '.btn.ask{background:#FEE500;border-color:#FEE500;color:#191919;font-weight:700;text-decoration:none}.btn.ask:hover{background:#FEE500;filter:brightness(.96)}\n'
    '.hbtns .btn.ask{width:auto;padding:0 10px}\n')
rep('      <button class="btn" id="bHelp"',
    f'      <a class="btn ask always" id="bAsk" href="{SUPPORT_URL}" target="_blank" rel="noopener" title="혜랑이에게 문의하기 (오픈카톡)"><svg viewBox="0 0 24 24" fill="currentColor"><path d="M12 3C6.5 3 2 6.6 2 11c0 2.8 1.9 5.3 4.7 6.7l-1 3.6c-.1.4.3.7.6.5l4.3-2.8c.5.1 1 .1 1.4.1 5.5 0 10-3.6 10-8S17.5 3 12 3z"/></svg><span class="lbl">혜랑이 문의</span></a>\n'
    '      <button class="btn" id="bHelp"')
rep('    ["모든 기기 공통", "한 번 로그인하면 계속 로그인돼 있어요.',
    '    ["혜랑이 문의", "위쪽 노란 「혜랑이 문의」를 누르면 혜랑이 오픈카톡방이 열려요. 쓰다가 궁금한 점이나 오류가 있으면 편하게 물어봐요. 화면 맨 아래 「오더 PRO 1.2」 같은 버전 번호를 함께 알려 주면 더 빨리 도와드려요."],\n'
    '    ["앱 주소·로그인", "오더혜는 모든 업체가 같은 앱을 써요. 주소 orderhye.github.io/app/ 에서 오더혜가 보내 준 아이디·비밀번호로 로그인하면 우리 가게가 바로 열려요 (업체 코드 없어도 돼요). 폰은 주소를 연 뒤 공유 → 「홈 화면에 추가」 하면 앱처럼 열려요. 컴퓨터·태블릿도 같은 주소예요. 예전부터 「?s=업체코드」 주소로 쓰던 업체는 그 주소 그대로 쓰면 돼요."],\n'
    '    ["모든 기기 공통", "한 번 로그인하면 계속 로그인돼 있어요.')

# ───────── 9) 가계부 버튼 (같은 로그인으로 바로 열림) ─────────
rep("sb = window.supabase.createClient(CFG.supabaseUrl, CFG.supabaseAnonKey, { auth: { persistSession: true, autoRefreshToken: true } });",
    "sb = window.supabase.createClient(CFG.supabaseUrl, CFG.supabaseAnonKey, { auth: { persistSession: true, autoRefreshToken: true, storageKey: CFG.authKey } });")
rep('      <button class="btn" id="bTheme"',
    '      <a class="btn" id="bLedger" href="./ledger.html" target="_blank" rel="noopener" title="가계부 — 로그인 없이 바로 열려요"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 4.5A2 2 0 0 1 6 2.5h14v16H6a2 2 0 0 0-2 2z"/><path d="M4 20.5a2 2 0 0 0 2 2h14v-4M9 7h7M9 11h5"/></svg><span class="lbl always" style="display:inline">가계부</span></a>\n'
    '      <button class="btn" id="bTheme"')
rep('.hbtns .btn.ask{width:auto;padding:0 10px}\n', '.hbtns .btn.ask{width:auto;padding:0 10px}\n.hbtns a.btn{text-decoration:none}\n#bLedger{width:auto;padding:0 10px;color:var(--text)}\n')

# ───────── 판매본 표시 + 새 버전 알림용 빌드 번호 ─────────
import datetime as _dt
VERSION = "1.9"   # 업체용은 늘 1.x (혜마켓 오더 2.x · 송금링크 0.x — README 「버전 번호 규칙」)
if not VERSION.startswith("1."): sys.exit("[실패] 업체용 PRO 버전은 1.x 여야 해요")
rep_re(r'const APP_VER = "[^"]*";[^\n]*', f'const APP_VER = "{VERSION}";')
rep('"혜마켓 오더 " + APP_VER', '"오더 PRO " + APP_VER')
stamp = _dt.datetime.now(_dt.timezone(_dt.timedelta(hours=9))).strftime("%y%m%d%H%M")
rep_re(r'<meta name="app-build" content="[^"]*">', f'<meta name="app-build" content="{stamp}">\n<meta name="app-version" content="PRO {VERSION}">')
rep('<span class="appver" id="appVer"></span>', f'<span class="appver" id="appVer">오더 PRO {VERSION} · 빌드 {stamp}</span>')

rep_re(r'화면 맨 아래 가운데에 「혜마켓 오더 [\d.]+ · 빌드 ○○」처럼', f'화면 맨 아래 가운데에 「오더 PRO {VERSION} · 빌드 ○○」처럼')
h = re.sub(r'\["[^"]*혜마켓 오더 2\.\d[^"]*", "[^"]*"\], ', '', h)   # 혜마켓 오더 2.x 소식은 업체 판에 넣지 않아요
h = re.sub(r'"🆕 업데이트 · [^"]*혜마켓 오더 2\.\d[^"]*"', '"🆕 업데이트"', h)   # 알림 제목은 brand → news.py 가 다시 채워요
# ───────── 마지막 점검 ─────────
left = [m for m in re.findall(r"[^\n]{0,40}혜마켓[^\n]{0,40}", h)]
if left:
    sys.exit("[실패] 혜마켓 문구가 남아 있어요:\n" + "\n".join(left))
for bad in ["pderfthftwkemhyxwrzx", "sb_publishable_fhfb", "hye-market.github.io/live"]:
    if bad in h:
        sys.exit(f"[실패] 혜마켓 서버 정보가 남아 있어요: {bad}")
if re.search(r"체험|demo-vendor", h):
    sys.exit("[실패] 판매본에 체험(데모) 흔적이 있어요")
# 가계부를 오더 화면 안에서 열기 (로그인 화면 없이) — scripts/inapp_ledger.py
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from inapp_ledger import patch_order
h = patch_order(h)
from brand_ohye import brand   # 오더혜 로고·서명·문의(카카오톡 채널)
h = brand(h, True)
open(dst, "w", encoding="utf-8").write(h)
print("완료:", dst, len(h.encode()), "bytes")
