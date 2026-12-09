#!/usr/bin/env python3
"""로그인·첫 화면 빨리 뜨게 (여러 번 돌려도 같은 결과)

  python3 scripts/fast_start.py <파일> [<파일> ...]

로그인을 누른 뒤 주문 화면이 뜨기까지 서버에 「차례로」 묻던 것을 「한꺼번에」 묻도록 바꿔요.
화면·기능·데이터는 하나도 안 바뀌어요. 바뀌는 건 기다리는 시간뿐이에요.

1) 업체 확인(members)과 주문·고객·휴지통… 받기를 동시에 시작 (예전: 업체 확인이 끝나야 받기 시작)
   - 데이터는 서버 보안 규칙(RLS)이 원래대로 막아 주므로 순서를 바꿔도 다른 업체 것은 안 와요.
   - 업체 번호(SHOP)가 필요한 뒷정리(미입금·상품 합계 등)는 업체 확인이 끝난 뒤에 해요(SHOP_READY).
2) 주문이 1,000건이 넘으면 1,000건씩 「한 쪽씩 차례로」 받던 것을 「전체 개수를 먼저 알고 나머지 쪽을 한꺼번에」 받아요.
3) 지난 주문 합계(order_totals_before)를 주문 받기와 동시에 받아요.
5) 새 버전 확인(10분마다·화면으로 돌아올 때)은 파일 앞부분(빌드 번호가 적힌 곳)만 읽고 멈춰요 (예전: 매번 화면 파일 전체 약 0.5MB)
4) 엑셀 도구(xlsx, 약 880KB)는 첫 화면·주문 데이터를 다 받은 뒤 받아요 (예전 defer 는 주문 데이터와 통신을 나눠 써서 폰에서 느렸어요).
   엑셀 버튼을 그 전에 누르면 바로 받기 시작하고 「준비하고 있어요」 안내.

build_template.py · build_basics.py 는 brand_ohye.py 를 거치면서 자동으로 넣어요. 오더 PRO 원본(hye-market/order)에도 같은 내용이 들어 있어요.
"""
import re, sys

MARK = "/*ohye-fast-start*/"

SELECT_OLD = """async function selectAll(table, order, filter) {
  const out = []; let from = 0;
  for (;;) {
    let qq = sb.from(table).select("*").range(from, from + 999);
    if (filter) qq = filter(qq);
    if (order) qq = qq.order(order, { ascending: true });
    const d = await q(qq); out.push(...(d || []));
    if (!d || d.length < 1000) break; from += 1000;
  }
  return out;
}"""
SELECT_NEW = """async function selectAll(table, order, filter) {   """ + MARK + """
  // 첫 쪽에서 전체 개수를 같이 받고, 나머지 쪽(1,000건씩)은 한꺼번에 받아요 (예전: 한 쪽씩 차례로)
  const page = (from, cnt) => { let qq = sb.from(table).select("*", cnt ? { count: "exact" } : undefined).range(from, from + 999); if (filter) qq = filter(qq); if (order) qq = qq.order(order, { ascending: true }); return qq; };
  const first = await page(0, true); if (first.error) throw first.error;
  const out = first.data || []; if (out.length < 1000) return out;
  const total = Number(first.count) || 0, froms = [];
  for (let f = 1000; f < total; f += 1000) froms.push(f);
  const rest = await Promise.all(froms.map((f) => q(page(f))));
  rest.forEach((d) => out.push(...(d || [])));
  // 받는 사이에 늘어났거나 개수를 몰랐으면 끝까지 이어서
  let from = 1000 + froms.length * 1000, last = rest.length ? rest[rest.length - 1] : out;
  while (last && last.length >= 1000) { last = await q(page(from)); out.push(...(last || [])); from += 1000; }
  return out;
}"""

OLDER_RAW = 'const raw = await selectAll("orders", "created_at", cut ? (qq) => qq.gte("date", cut) : null);'
OLDER_RAW_NEW = ('const olderP = cut ? q(sb.rpc("order_totals_before", { cutoff: cut })).catch((e) => { console.warn("order_totals_before 없음", e); return null; }) : null;   // 지난 합계도 동시에\n'
                 '    ' + OLDER_RAW)
OLDER_USE = 'try { (await q(sb.rpc("order_totals_before", { cutoff: cut }))).forEach('
OLDER_USE_NEW = 'try { ((await olderP) || []).forEach('

TAIL = re.compile(r'^(    )(loadUsage\(\); loadYearUnpaid\(\);[^\n]*)$', re.M)

START_OLD = re.compile(
    r'(async function startApp\(session\) \{\n(?:.*\n){0,4}?)'
    r'(\s*)const m = await q\(sb\.from\("members"\)\.select\("shop_id, role, login_id"\)\.eq\("user_id", session\.user\.id\)\.maybeSingle\(\)\);\n'
    r'(\s*if \(!m\) \{[^\n]*\}\n)'
    r'(\s*SHOP = m\.shop_id;[^\n]*)\n'
    r'\s*await Promise\.all\(TABLES\.map\(\(t\) => loaders\[t\]\(\)\)\);\n')


def _start(m):
    ind = m.group(2)
    return (m.group(1).replace("async function startApp(session) {", "let SHOP_READY = Promise.resolve();   // 업체 확인이 끝나면 풀려요 (뒷정리용)\nasync function startApp(session) {", 1)
            + ind + "// 업체 확인과 데이터 받기를 동시에 (로그인 빨라짐 · 다른 업체 데이터는 서버 규칙이 막아요)\n"
            + ind + "let shopOK; SHOP_READY = new Promise((r) => { shopOK = r; });\n"
            + ind + "const dataP = Promise.all(TABLES.map((t) => loaders[t]())); dataP.catch(() => {});\n"
            + ind + 'const m = await q(sb.from("members").select("shop_id, role, login_id").eq("user_id", session.user.id).maybeSingle());\n'
            + m.group(3)
            + m.group(4) + " shopOK();\n"
            + ind + "await dataP;\n"
            + ind + "setTimeout(() => { if (window.ohXLSX) ohXLSX(); }, 1500);   // 엑셀 도구는 주문 화면이 뜬 뒤\n")


XLSX_TAG = re.compile(r'<script src="(https://cdnjs\.cloudflare\.com/ajax/libs/xlsx/[^"]+)"([^>]*)></script>')
GUARD = re.compile(r'if \(!window\.XLSX\) \{ toast\("엑셀 (?:도구|기능)를 불러오지 못했어요[^"]*", "err"\);')
GUARD_NEW = 'if (!window.XLSX) { if (window.ohXLSX) ohXLSX(); toast("엑셀 도구를 준비하고 있어요. 2~3초 뒤 다시 눌러 주세요", "warn");'


def _xlsx_loader(m):
    attrs = m.group(2)
    integ = re.search(r'integrity="([^"]+)"', attrs)
    js = ('var s=document.createElement("script");s.src=' + '"' + m.group(1) + '"'
          + (';s.integrity="' + integ.group(1) + '"' if integ else "")
          + (';s.crossOrigin="anonymous"' if "crossorigin" in attrs else ""))
    # 엑셀 도구: 주문 화면이 다 뜬 뒤 받기 (로그인 화면에 오래 있으면 10초 뒤)
    return ('<script data-xlsx>window.ohXLSX=function(){if(window.XLSX||window.__ohX)return;window.__ohX=1;'
            + js + ';s.onerror=function(){window.__ohX=0;s.remove()};document.head.appendChild(s)};'
            'addEventListener("load",function(){setTimeout(window.ohXLSX,10000)})</script>')


VER_OLD = '{ cache: "no-store" }).then((r) => (r.ok ? r.text() : "")).then((t) => {\n    const m = t.match(/name="app-build" content="([^"]+)"/);'
VER_NEW = '{ cache: "no-store" }).then((r) => (r.ok ? verHead(r) : "")).then((t) => {\n    const m = t.match(/name="app-build" content="([^"]+)"/);'
VER_FN = ("// 새 버전 확인은 파일 앞부분(빌드 번호가 적힌 곳)만 읽고 멈춰요 → 매번 화면 파일 전체(약 0.5MB) 대신 몇 KB " + MARK + "\n"
          "async function verHead(r) {\n"
          "  if (!r.body || !r.body.getReader || typeof TextDecoder === \"undefined\") return r.text();\n"
          "  const rd = r.body.getReader(), dec = new TextDecoder(); let t = \"\";\n"
          "  try { for (;;) { const { done, value } = await rd.read(); if (done) break; t += dec.decode(value, { stream: true }); if (/name=\"app-build\" content=\"[^\"]+\"/.test(t) || t.length > 60000) break; } }\n"
          "  finally { try { rd.cancel(); } catch (e) {} }\n"
          "  return t;\n"
          "}\n")


def _verhead(s):
    if "async function verHead(r)" in s or VER_OLD not in s:
        return s
    s = s.replace(VER_OLD, VER_NEW, 1)
    i = s.find("function checkVersion() {")
    return s[:i] + VER_FN + s[i:] if i > -1 else s


def faststart(s):
    if "async function startApp(session)" not in s or "async function selectAll(table, order, filter)" not in s:
        return s   # 주문 화면이 아닌 파일(가계부 등)은 그대로
    if MARK not in s:
        s = _code(s)
    if XLSX_TAG.search(s):   # 엑셀 도구 받는 줄 → 화면 뜬 뒤 받기 (틀을 다시 뽑아도 다시 적용)
        s = XLSX_TAG.sub(_xlsx_loader, s, count=1)
    s = _verhead(s)
    return GUARD.sub(GUARD_NEW, s)


def _code(s):
    def need(cond, what):
        if not cond:
            sys.exit("[fast_start 실패] 바꿀 자리를 못 찾았어요: " + what)
    need(s.count(SELECT_OLD) == 1, "selectAll"); s = s.replace(SELECT_OLD, SELECT_NEW, 1)
    need(s.count(OLDER_RAW) == 1 and s.count(OLDER_USE) == 1, "order_totals_before")
    s = s.replace(OLDER_RAW, OLDER_RAW_NEW, 1).replace(OLDER_USE, OLDER_USE_NEW, 1)
    need(len(TAIL.findall(s)) == 1, "주문 받은 뒤 뒷정리 줄")
    s = TAIL.sub(lambda m: m.group(1) + "SHOP_READY.then(() => { " + m.group(2) + " });", s, count=1)
    need(len(START_OLD.findall(s)) == 1, "startApp 업체 확인")
    s = START_OLD.sub(_start, s, count=1)
    return s


if __name__ == "__main__":
    for f in sys.argv[1:]:
        t = open(f, encoding="utf-8").read()
        n = faststart(t)
        if n != t:
            open(f, "w", encoding="utf-8").write(n)
            print("로그인 빨리 적용:", f)
