#!/usr/bin/env python3
"""카드 문자·알림 → 가계부 지출 자동 입력

  python3 scripts/card_sms.py <가계부.html> [...]      화면 넣기 (혜마켓 hyemarket-tax/ledger/index.html · 업체 template/ledger.html · demo/ledger.html)
  python3 scripts/card_sms.py --edge                    서버 함수 원본 만들기 (supabase/functions/ledger-card/index.ts)
  python3 scripts/card_sms.py --sql <ledger-card.sql>   혜마켓 판매허브(hyemarket-tax 서버)용 SQL 만들기

- 여러 번 돌려도 같은 결과(다시 돌리면 바꿔 끼움). build_ledger.py 가 마지막에 자동으로 불러요
- 문자 읽는 코드는 card_sms_parse.js 하나 → 화면(붙여넣기)·서버(자동)가 똑같이 읽어요. 고치면 test_card_sms.js 통과 후 화면·서버 둘 다 다시
- 오더혜 장부(app/hub-books.html)에는 넣지 않아요: 카드 지출은 혜마켓 장부로 들어가서 장부가 섞여요 → build_hub_apps.py 가 strip() 으로 빼요
"""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PARSER = open(os.path.join(HERE, "card_sms_parse.js"), encoding="utf-8").read()
B, E = "<!--card-sms-->", "<!--/card-sms-->"
JB, JE = "/*card-sms*/", "/*/card-sms*/"

CSS = """<style id="card-sms-css">
.cs h3{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.cs textarea{font:inherit;font-size:16px;width:100%;min-height:76px;padding:10px 12px;border:1px solid var(--line);border-radius:10px;background:#fff;color:inherit;resize:vertical;display:block}
.cs textarea:focus{outline:2px solid var(--ink);outline-offset:1px}
.cs .row{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-top:8px}
.cs .st{font-size:12px;font-weight:400;color:var(--sub);margin-left:auto}
.cs .st i{display:inline-block;width:8px;height:8px;border-radius:50%;background:#c4c4c4;margin-right:5px}.cs .st.on i{background:#2f7d4f}
.cs .it{display:grid;grid-template-columns:24px 96px minmax(0,1fr) 170px 110px;gap:8px;align-items:center;padding:8px 0;border-bottom:1px solid var(--line);font-size:14px}
.cs .it input[type=checkbox]{width:20px;height:20px;padding:0}.cs .it select{height:36px;font-size:14px}.cs .it b{text-align:right}
.cs .it.no{display:block;color:var(--sub);font-size:13px}
.cs details{margin-top:12px;border-top:1px solid var(--line);padding-top:10px}.cs summary{cursor:pointer;font-weight:700;padding:4px 0}
.cs .url{display:flex;gap:6px;margin:8px 0}.cs .url input{font-size:13px}.cs .url input[readonly]{background:var(--soft)}
.cs ol{margin:10px 0;padding-left:20px}.cs li{margin:6px 0}
.cs .seg{max-width:260px;margin:10px 0}
.tag.cd{background:#fff;border:1px solid #2f7d4f;color:#2f7d4f}
@media(max-width:700px){.cs .it{grid-template-columns:24px minmax(0,1fr) auto}.cs .it .w{grid-column:2;grid-row:2;color:var(--sub);font-size:12.5px}.cs .it select{grid-column:2/4;grid-row:3}.cs .it b{grid-column:3;grid-row:1}.cs .it .n{grid-column:2;grid-row:1}.cs .st{margin-left:0;width:100%}}
</style>"""

PANEL = """   <div class="card cs" style="margin-top:14px">
    <h3>카드 문자 자동 입력 <span class="st" id="cs_st"></span></h3>
    <textarea id="cs_txt" data-koi="off" placeholder="카드 승인 문자나 알림을 복사해서 여기에 붙여 넣으세요 (여러 건도 한 번에)" oninput="csRead()"></textarea>
    <div id="cs_list"></div>
    <details id="cs_d" ontoggle="if(this.open)csLoad(1)"><summary>폰을 연결하면 카드를 쓸 때마다 저절로 들어와요</summary>
     <div id="cs_set"></div>
    </details>
   </div>
"""

JS = r"""
/* ---------- 카드 문자·알림 → 지출 (scripts/card_sms.py) ---------- */
__PARSER__
var csRows = [], csMe = null, csOs = /iPhone|iPad|Mac/i.test(navigator.userAgent) ? 'i' : 'g', csSeen = null, csBusy = false;
function csRead() {
  var t = $('cs_txt').value, a = cardSmsSplit(t), h = '', n = 0;
  csRows = [];
  for (var i = 0; i < a.length; i++) {
    var p = cardSmsParse(a[i]); csRows.push(p);
    if (!p.ok) { h += '<div class="it no">넣지 않아요: ' + esc(p.why) + ' · ' + esc(a[i].replace(/\s+/g, ' ').trim().slice(0, 40)) + '</div>'; continue; }
    n++;
    h += '<label class="it"><input type="checkbox" id="cs_c' + i + '" checked><span class="num w">' + p.d.substr(5).replace('-', '/') + (p.hm ? ' ' + p.hm : '') + '</span><span class="n">' + esc(p.vendor || '가맹점 모름') + (p.card ? ' <span class="note">' + esc(p.card) + '</span>' : '') + '</span>'
      + (p.cancel ? '<span class="note">승인취소 → 원래 줄에서 빼요</span>' : '<select id="cs_k' + i + '" aria-label="지출 항목"><option value="">자동 (' + esc(p.cat) + ')</option>' + opts(CFG.outCats, '') + '</select>') + '<b class="num">' + (p.cancel ? '취소 ' : '') + comma(p.amount) + '</b></label>';
  }
  $('cs_list').innerHTML = h + (n ? '<div class="row"><button class="pri" id="cs_go" onclick="csSave()">지출로 넣기</button><button onclick="csClear()">지우기</button></div>' : '');
}
function csClear() { $('cs_txt').value = ''; csRead(); }
function csSave() {
  var out = [];
  for (var i = 0; i < csRows.length; i++) { var p = csRows[i]; if (!p.ok || !$('cs_c' + i).checked) continue; var k = $('cs_k' + i); out.push({ d: p.d, hm: p.hm, amount: p.amount, vendor: p.vendor, card: p.card, cancel: p.cancel, cat: p.cat, pick: k ? k.value : '' }); }
  if (!out.length) { toast('넣을 내역을 골라 주세요'); return; }
  $('cs_go').disabled = true;
  sb.rpc('ledger_card_paste', { p_rows: out }).then(function (r) {
    if (r.error) { $('cs_go').disabled = false; toast('넣지 못했어요: ' + r.error.message); return; }
    var c = { added: 0, dup: 0, canceled: 0, nocancel: 0 }; (r.data || []).forEach(function (x) { c[x.r]++; });
    var m = []; if (c.added) m.push('지출 ' + c.added + '건을 넣었어요'); if (c.canceled) m.push('취소 ' + c.canceled + '건을 뺐어요'); if (c.dup) m.push(c.dup + '건은 이미 있어요'); if (c.nocancel) m.push('취소 ' + c.nocancel + '건은 원래 결제가 없어요');
    csClear(); toast(m.join(' · ')); loadMonth();
  });
}
function csUrl() { return SB_URL + '/functions/v1/ledger-card?k=' + csMe.key; }
function csWhen(s) { var t = new Date(s), m = Math.round((new Date() - t) / 60000); return m < 1 ? '방금' : m < 60 ? m + '분 전' : (t.getMonth() + 1) + '/' + t.getDate() + ' ' + pad(t.getHours()) + ':' + pad(t.getMinutes()); }
function csStatus() {
  var on = csMe && csMe.key, el = $('cs_st');
  el.className = 'st' + (on && csMe.last_at ? ' on' : '');
  el.innerHTML = '<i></i>' + (!on ? '폰 연결 전' : !csMe.last_at ? '연결 주소 만듦 · 아직 받은 문자 없음' : '마지막 받음 ' + csWhen(csMe.last_at) + ' · ' + esc(csMe.last_note));
}
/* draw=1: 연결 칸도 다시 그리기. 새로 받은 것이 있으면 내역도 새로 */
function csLoad(draw) {
  if (csBusy) return; csBusy = true;
  sb.rpc('ledger_card_me').then(function (r) {
    csBusy = false;
    if (r.error) { $('cs_st').textContent = ''; if (draw) $('cs_set').innerHTML = '<p class="note">연결 상태를 못 불러왔어요. 잠시 뒤 다시 열어 주세요.</p>'; return; }
    csMe = r.data || {}; csStatus();
    if (csSeen !== null && csMe.last_at && csMe.last_at !== csSeen && !editId && !$('f_amt').value) loadMonth();
    csSeen = csMe.last_at || '';
    if (draw) csDraw();
  });
}
function csDo(what, only) {
  sb.rpc('ledger_card_set', { p_do: what, p_only: only || null }).then(function (r) {
    if (r.error) { toast('저장하지 못했어요: ' + r.error.message); return; }
    csMe = r.data || {}; csStatus(); csDraw(); closeModal();
    toast(what === 'only' ? '받을 카드를 저장했어요' : what === 'off' ? '연결을 끊었어요' : '연결 주소가 준비됐어요');
  });
}
function csAsk(what) {
  openModal('<h4>' + (what === 'off' ? '폰 연결을 끊을까요?' : '새 주소로 바꿀까요?') + '</h4><p class="note">' + (what === 'off' ? '이제 카드 문자가 저절로 들어오지 않아요. 이미 들어온 지출은 그대로 남아요.' : '지금 주소는 바로 막혀요. 폰마다 새 주소를 다시 붙여 넣어야 해요.') + '</p><div class="btns"><button onclick="closeModal()">취소</button><button class="pri" onclick="csDo(\'' + what + '\')">' + (what === 'off' ? '끊기' : '바꾸기') + '</button></div>');
}
function csCopy() {
  var el = $('cs_url'); el.select();
  var ok = function () { toast('주소를 복사했어요'); };
  if (navigator.clipboard) navigator.clipboard.writeText(el.value).then(ok, function () { document.execCommand('copy'); ok(); }); else { document.execCommand('copy'); ok(); }
}
function csPhone(o) { csOs = o; csDraw(); }
function csDraw() {
  if (!csMe || !csMe.key) { $('cs_set').innerHTML = '<p class="note">내 가계부 전용 주소를 만들어 폰에 한 번만 넣으면 끝이에요. 갤럭시·아이폰 여러 대도 같은 주소로 돼요.</p><button class="pri" onclick="csDo(\'on\')">연결 주소 만들기</button>'; return; }
  var g = '<ol><li>Play 스토어에서 <b>MacroDroid</b>를 깔고, 처음 열 때 묻는 <b>알림 접근</b>을 허용해요.</li>'
    + '<li><b>매크로 추가 → 트리거 +</b> → 알림 → <b>알림 받음</b>. 앱은 <b>메시지</b>와 쓰는 <b>카드 앱</b>만 고르고, 내용은 <b>포함: 승인</b>으로 해요.</li>'
    + '<li><b>액션 +</b> → 웹 → <b>HTTP 요청</b>. 방식은 <b>POST</b>, 주소에 위 주소를 붙여 넣어요.</li>'
    + '<li><b>콘텐츠 본문</b> 탭에서 형식은 <b>text/plain</b>, 글 칸은 <b>…</b> 버튼으로 <b>알림 제목</b>과 <b>알림 내용</b>을 넣어요.</li>'
    + '<li>이름을 「카드 가계부」로 저장해요. 폰 설정 → 배터리에서 MacroDroid를 <b>제한 없음</b>으로 하면 놓치지 않아요.</li></ol>';
  var a = '<ol><li><b>단축어</b> 앱 → <b>자동화 → +</b> → <b>메시지</b>를 골라요.</li>'
    + '<li>「메시지 내용」에 <b>승인</b>을 넣고(보낸 사람은 비워도 돼요) <b>즉시 실행</b>을 골라 다음으로 가요.</li>'
    + '<li><b>새로운 빈 자동화</b> → 동작 <b>URL 콘텐츠 가져오기</b>를 넣고, 위 주소를 붙여 넣어요.</li>'
    + '<li>동작의 <b>&gt;</b>를 눌러 방법 <b>POST</b>, 본문 요청 <b>JSON</b> → 새로운 필드 <b>텍스트</b> → 키는 <b>t</b>, 값은 <b>단축어 입력</b>을 골라 저장해요.</li>'
    + '<li>카드 <b>앱 알림</b>은 iOS 27부터 돼요. 1번에서 메시지 대신 <b>알림</b> → 카드 앱을 고르고, 4번 값은 <b>알림 메시지</b>로 해요. 그 전 iOS는 카드사에서 <b>문자 알림</b>을 켜 주세요.</li></ol>';
  $('cs_set').innerHTML = '<div class="url"><input id="cs_url" readonly value="' + esc(csUrl()) + '" onclick="this.select()"><button class="pri" onclick="csCopy()">주소 복사</button></div>'
    + '<div class="seg"><button class="' + (csOs === 'g' ? 'on' : '') + '" onclick="csPhone(\'g\')">갤럭시</button><button class="' + (csOs === 'i' ? 'on' : '') + '" onclick="csPhone(\'i\')">아이폰</button></div>' + (csOs === 'g' ? g : a)
    + '<p class="note"><b>잘 됐는지 보기</b>: 내 번호로 「승인 연결시험」이라고 문자를 보내요. 1분 안에 위에 「연결 시험 성공」이 보이면 끝이에요.</p>'
    + '<label for="cs_only" style="font-size:13px;color:var(--sub)">받을 카드 (비우면 모두) — 사업용 카드만 받으려면 문자에 나오는 카드 이름이나 끝 4자리를 쉼표로</label><div class="url"><input id="cs_only" value="' + esc(csMe.only || '') + '" placeholder="예: 1234, 삼성"><button onclick="csDo(\'only\',$(\'cs_only\').value)">저장</button></div>'
    + '<p class="note">이 주소는 지출을 넣는 데만 쓰이고 장부를 볼 수는 없어요. 그래도 남에게 보내지 마세요. 문자 원문은 저장하지 않아요.</p>'
    + '<div class="row"><button class="sm" onclick="csLoad(1)">상태 새로고침</button><button class="sm" onclick="csAsk(\'new\')">새 주소로 바꾸기</button><button class="sm" onclick="csAsk(\'off\')">연결 끊기</button></div>';
}
setInterval(function () { if (!document.hidden && csMe && csMe.key) csLoad(); }, 60000);
document.addEventListener('visibilitychange', function () { if (!document.hidden && csMe && csMe.key) csLoad(); });
"""

GUIDE = ("""    <details class="gc"><summary><span class="gi"><i>8</i><svg viewBox="0 0 32 32" aria-hidden="true"><rect x="9" y="3" width="14" height="26" rx="3"/><path d="M13 10h6M13 14h6M13 18h4M14.5 25.5h3"/></svg></span><span class="gt"><b>카드 문자 자동 입력</b><small>카드를 쓰면 지출이 저절로</small><span class="st on">지금 사용</span></span></summary>
     <div class="gb"><ol><li><b>바로 쓰기</b>: 카드 승인 문자를 복사해 <b>입력·내역 → 카드 문자 자동 입력</b>에 붙여 넣고 「지출로 넣기」를 눌러요. 여러 건도 한 번에 돼요</li><li><b>저절로 받기</b>: 같은 칸의 「폰을 연결하면…」을 펼쳐 <b>연결 주소 만들기</b> → 갤럭시·아이폰 순서대로 한 번만 넣어요</li><li>내 번호로 <b>「승인 연결시험」</b> 문자를 보내 「연결 시험 성공」이 뜨는지 봐요</li><li>항목이 다르면 그 줄을 <b>수정</b>해요. 다음부터 같은 가맹점은 고친 항목으로 들어가요</li><li>같은 결제가 문자와 앱 알림으로 두 번 와도 <b>한 번만</b> 들어가고, <b>승인취소</b> 문자가 오면 원래 줄에서 빠져요</li></ol><div class="tip">개인 카드도 쓰는 폰이면 「받을 카드」에 사업용 카드 끝 4자리를 넣어 주세요. 해외 결제는 원화 금액이 문자에 없어서 직접 넣어야 해요. 카드값을 홈택스·카드사 내역으로 또 넣으면 두 번 잡혀요.</div><button onclick="go('entry')">카드 문자 넣으러 가기 →</button></div></details>
""")

TAG0 = "' <span class=\"tag ord\">오더 자동</span>' : r.fixed_id"
TAG1 = "' <span class=\"tag ord\">오더 자동</span>' : r.source === 'card' ? ' <span class=\"tag cd\">카드 자동</span>' : r.fixed_id"
CSV0 = "r.source === 'order' ? '오더 자동' : '가계부'"
CSV1 = "r.source === 'order' ? '오더 자동' : r.source === 'card' ? '카드 자동' : '가계부'"
LOAD0 = "loadConfig(function () { fillSelects(); loadMonth(); loadFixed(); });"
LOAD1 = "loadConfig(function () { fillSelects(); loadMonth(); loadFixed(); csLoad(); });"


def strip(h):
    """카드 문자 기능을 뺀 원래 화면 (여러 번 돌려도 같음)"""
    h = re.sub(re.escape(B) + r".*?" + re.escape(E) + "\n?", "", h, flags=re.S)
    h = re.sub(re.escape(JB) + r".*?" + re.escape(JE) + "\n?", "", h, flags=re.S)
    return h.replace(TAG1, TAG0).replace(CSV1, CSV0).replace(LOAD1, LOAD0)


def apply(h):
    h = strip(h)

    def rep(old, new):
        nonlocal h
        if h.count(old) != 1: sys.exit(f"[실패] 1번 있어야 하는데 {h.count(old)}번: {old[:80]!r}")
        h = h.replace(old, new)
    rep(TAG0, TAG1); rep(CSV0, CSV1); rep(LOAD0, LOAD1)
    at = h.index("</head>"); h = h[:at] + B + CSS + E + "\n" + h[at:]
    rep('    <div id="f_warn"></div>\n   </div>\n', '    <div id="f_warn"></div>\n   </div>\n' + B + PANEL + E + "\n")
    g = h.index('<section id="v_guide"'); e = h.index("   </div>\n  </section>", g)
    h = h[:e] + B + GUIDE + E + "\n" + h[e:]
    rep("/* ---------- 모달 ---------- */", JB + JS.replace("__PARSER__", PARSER) + JE + "\n/* ---------- 모달 ---------- */")
    return h


def edge():
    d = os.path.join(HERE, "..", "supabase", "functions", "ledger-card"); os.makedirs(d, exist_ok=True)
    t = open(os.path.join(HERE, "card_edge.ts"), encoding="utf-8").read().replace("__PARSER__", "// deno-lint-ignore-file\n// @ts-nocheck\n" + PARSER.strip())
    t = "// @ts-nocheck\n" + t.replace("// deno-lint-ignore-file\n// @ts-nocheck\n", "")
    open(os.path.join(d, "index.ts"), "w", encoding="utf-8").write(t); print("완료: supabase/functions/ledger-card/index.ts")


def hub_sql(dst):
    """업체용 SQL → 판매허브용 (업체 칸이 없는 장부 하나, 멤버만)"""
    s = open(os.path.join(HERE, "..", "sql", "ledger-card.sql"), encoding="utf-8").read()
    def r(old, new, n=1):
        nonlocal s
        if s.count(old) != n: sys.exit(f"[실패] {n}번 있어야 하는데 {s.count(old)}번: {old[:80]!r}")
        s = s.replace(old, new)
    r("(live-order 서버 = 업체 PRO 가계부)", "(hyemarket-tax 서버 = 판매허브 가계부, 혜마켓 장부)")
    r("--  · 여러 번 실행해도 안전 (추가만). 혜마켓 판매허브용은 hyemarket-tax 저장소 ledger/ledger-card.sql (scripts/card_sms.py --sql 이 만들어요)",
      "--  · 여러 번 실행해도 안전 (추가만). 직접 고치지 말고 vendor-order-pro sql/ledger-card.sql 을 고친 뒤 scripts/card_sms.py --sql 로 다시 만들어요")
    r(" references public.shops(id) on delete cascade", "", 2)
    r("create table if not exists public.ledger_card_keys (",
      "-- 카드 자동 표시(source = 'card') 허용\nalter table public.ledger drop constraint if exists ledger_source_check;\n"
      "alter table public.ledger add constraint ledger_source_check check (source in ('manual', 'order', 'fixed', 'card'));\n"
      "create or replace function public._ledger_card_who() returns text language sql stable security definer set search_path to 'public' as $$\n"
      "  select case when public.hub_role() is not null then 'hub' end\n$$;\nrevoke execute on function public._ledger_card_who() from public, anon, authenticated;\n\n"
      "create table if not exists public.ledger_card_keys (")
    r("public.my_shop()", "public._ledger_card_who()", 3)
    r("g.shop_id = p_shop and ", "", 2)
    r("insert into public.ledger (shop_id, d,", "insert into public.ledger (d,"); r("values (p_shop, v_d, 'out'", "values (v_d, 'out'")
    r("select c.shop_id, c.only_text, c.last_note, sh.paused, sh.trial_until into k from public.ledger_card_keys c join public.shops sh on sh.id = c.shop_id where",
      "select c.shop_id, c.only_text, c.last_note into k from public.ledger_card_keys c where")
    s = re.sub(r"  if k\.paused or .*?end if;\n", "", s)
    for bad in ("shops", "my_shop", "paused"):
        if bad in s: sys.exit(f"[실패] 남으면 안 돼요: {bad}")
    open(dst, "w", encoding="utf-8").write(s); print("완료:", dst)


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a: sys.exit(__doc__)
    if a[0] == "--edge": edge()
    elif a[0] == "--sql": hub_sql(a[1])
    else:
        for f in a:
            t = open(f, encoding="utf-8").read(); open(f, "w", encoding="utf-8").write(apply(t)); print("완료:", f)
