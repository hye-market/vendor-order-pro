#!/usr/bin/env python3
"""카드 문자 자동 입력 화면 시험 (가짜 서버)
사용: python3 scripts/smoke_test_card.py <npm 자료 폴더> <가계부.html> [그림 폴더]
"""
import json, os, re, sys, time, urllib.parse as U
from playwright.sync_api import sync_playwright
assets, page_file = sys.argv[1], sys.argv[2]; shots = sys.argv[3] if len(sys.argv) > 3 else None
html = open(page_file, encoding="utf-8").read(); hub = "hub_members" in html
fails = []; n = 0
def check(name, ok, info=""):
    global n; n += 1; print(("✔ " if ok else "✘ ") + name + ("" if ok else f"  → {info}")); ok or fails.append(name)
today = time.strftime("%Y-%m-%d", time.gmtime(time.time() + 9 * 3600)); md = today[5:].replace("-", "/")
DB = {"ledger": []}; ME = {}; LOG = []
user = {"id": "u1", "aud": "authenticated", "role": "authenticated", "email": "a@b.c", "app_metadata": {}, "user_metadata": {}, "created_at": "2026-01-01T00:00:00Z"}
def handle(route):
    q = route.request; u = U.urlparse(q.url); p = u.path
    H = {"access-control-allow-origin": "*", "access-control-allow-headers": "*", "access-control-allow-methods": "*", "access-control-expose-headers": "*"}
    def js(b, s=200): route.fulfill(status=s, headers={**H, "content-type": "application/json"}, body=json.dumps(b))
    if u.netloc == "shop.local": return route.fulfill(status=200, headers={"content-type": "text/html; charset=utf-8"}, body=html) if p in ("/", "/ledger.html") else route.fulfill(status=404, body="")
    if p.endswith((".js", ".css")) and "supabase" in p: return route.fulfill(status=200, headers={**H, "content-type": "application/javascript"}, path=f"{assets}/supabase-supabase-js-2.119.2/package/dist/umd/supabase.js")
    if "pretendard" in q.url and "cdn.jsdelivr" in u.netloc: return route.fulfill(status=200, headers={**H, "content-type": "text/css" if p.endswith("css") else "font/woff2"}, path=f"{assets}/pretendard/package/" + p.split("pretendard@1.3.9/")[1])
    if not u.netloc.endswith("supabase.co"): return route.abort()
    if q.method == "OPTIONS": return route.fulfill(status=200, headers=H)
    if "/auth/" in p: return js({"access_token": "e30.e30.x", "token_type": "bearer", "expires_in": 3600, "expires_at": int(time.time()) + 3600, "refresh_token": "r", "user": user})
    b = json.loads(q.post_data or "null") if q.method in ("POST", "PATCH") else None
    if "/rpc/" in p:
        f = p.split("/")[-1]; LOG.append((f, b))
        if f == "ledger_card_me": return js(ME)
        if f == "ledger_card_set":
            if b["p_do"] == "on": ME.update(key="lc" + "a" * 40, only="", n=0, last_at=None, last_note="")
            if b["p_do"] == "only": ME["only"] = b["p_only"]
            if b["p_do"] == "off": ME.clear()
            return js(ME)
        if f == "ledger_card_paste":
            out = []
            for r in b["p_rows"]:
                DB["ledger"].append({"id": f"L{len(DB['ledger'])}", "d": r["d"], "kind": "out", "cat": r["pick"] or r["cat"], "amount": r["amount"], "memo": r["vendor"], "proof": "카드", "pay": "", "vendor": r["vendor"], "source": "card", "created_at": today})
                out.append({"r": "added"})
            return js(out)
        return js([])
    t = p.split("/")[-1]
    if t in ("hub_members", "members"): return js({"login_id": "test", "name": "혜", "role": "owner"})
    return js(DB["ledger"] if t == "ledger" and q.method == "GET" else [])
with sync_playwright() as pw:
    br = pw.chromium.launch()
    for name, vw, vh in (("PC", 1280, 900), ("폰", 390, 844)):
        DB["ledger"].clear(); ME.clear(); err = []
        ctx = br.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=2); pg = ctx.new_page()
        pg.on("pageerror", lambda e: err.append(str(e))); pg.on("console", lambda m: err.append(m.text) if m.type == "error" and "WebSocket" not in m.text and "Failed to load" not in m.text else None)
        pg.route("**/*", handle); pg.goto("https://shop.local/ledger.html"); pg.wait_for_selector("#lid", state="visible", timeout=8000)
        pg.fill("#lid", "test"); pg.fill("#lpw", "test1234"); pg.click("#lbtn"); pg.wait_for_selector("#app", state="visible"); pg.click("#t_entry"); pg.wait_for_timeout(300)
        check(f"[{name}] 카드 문자 칸이 보임 · 「폰 연결 전」", "카드 문자 자동 입력" in pg.inner_text(".cs h3") and "연결 전" in pg.inner_text("#cs_st"), pg.inner_text(".cs h3"))
        pg.fill("#cs_txt", f"[Web발신]\n신한카드(1234)승인 홍*동 45,300원(일시불){md} 09:05 CJ대한통운 누적1,234,560원\n[Web발신]\nKB국민카드1234승인\n홍*동님\n5,000원 일시불\n{md} 14:30\n동네가게\n누적123,456원\n[Web발신]\n[국민카드] 인증번호 123456")
        pg.wait_for_timeout(200); it = pg.locator("#cs_list .it")
        check(f"[{name}] 붙여 넣으면 바로 2건 읽고 인증번호는 뺌", it.count() == 3 and pg.locator("#cs_list .it.no").count() == 1 and "45,300" in it.nth(0).inner_text() and "CJ대한통운" in it.nth(0).inner_text(), pg.inner_text("#cs_list"))
        pg.select_option("#cs_k1", "상품매입")
        if shots: pg.locator(".cs").screenshot(path=f"{shots}/카드문자-붙여넣기-{name}.png")
        pg.click("#cs_go"); pg.wait_for_timeout(500); L = pg.inner_text("#list")
        check(f"[{name}] 지출 2건 저장 · 항목 자동/고른 것 · 「카드 자동」 표시", len(DB["ledger"]) == 2 and DB["ledger"][0]["cat"] == "택배·배송비" and DB["ledger"][1]["cat"] == "상품매입" and "카드 자동" in L, DB["ledger"])
        check(f"[{name}] 넣은 뒤 칸 비움 · 매출 대시보드 지출 합계", pg.input_value("#cs_txt") == "" and "50,300" in pg.inner_text("#q_sum"), pg.inner_text("#q_sum"))
        pg.click("#cs_d summary"); pg.wait_for_timeout(300); pg.click("#cs_set .pri"); pg.wait_for_timeout(300)
        url = pg.input_value("#cs_url"); check(f"[{name}] 연결 주소 만들기", re.search(r"^https://\w+\.supabase\.co/functions/v1/ledger-card\?k=lc[0-9a-f]{40}$", url) is not None or "__SUPABASE_REF__" in html, url)
        pg.click("#cs_set .seg button:nth-child(1)"); g = pg.inner_text("#cs_set ol")
        if shots: pg.locator(".cs").screenshot(path=f"{shots}/카드문자-갤럭시-{name}.png")
        pg.click("#cs_set .seg button:nth-child(2)"); a = pg.inner_text("#cs_set ol"); check(f"[{name}] 갤럭시·아이폰 안내", "MacroDroid" in g and "단축어" in a and "MacroDroid" not in a)
        if shots: pg.locator(".cs").screenshot(path=f"{shots}/카드문자-아이폰-{name}.png")
        pg.fill("#cs_only", "1234"); pg.click("#cs_only + button"); pg.wait_for_timeout(200); check(f"[{name}] 받을 카드 저장", ME.get("only") == "1234", ME)
        # 폰이 보낸 것이 들어오면 화면이 따라옴
        DB["ledger"].append({"id": "LX", "d": today, "kind": "out", "cat": "통신비", "amount": 33000, "memo": "SK텔레콤", "proof": "카드", "pay": "", "vendor": "SK텔레콤", "source": "card", "created_at": today})
        ME.update(last_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), last_note="SK텔레콤 33,000원 · 통신비"); pg.evaluate("csLoad()"); pg.wait_for_timeout(500)
        check(f"[{name}] 자동으로 받은 지출이 내역에 바로", "SK텔레콤" in pg.inner_text("#list") and "마지막 받음 방금" in pg.inner_text("#cs_st"), pg.inner_text("#cs_st"))
        pg.click("#list button:has-text('수정')"); pg.wait_for_timeout(100); check(f"[{name}] 카드 줄 수정 가능", "수정" in pg.inner_text("#ftitle")); pg.click("#f_cancel")
        check(f"[{name}] 가로로 넘치지 않음", pg.evaluate("document.documentElement.scrollWidth<=innerWidth"))
        pg.click("#t_guide"); pg.click("#v_guide .gc:has-text('카드 문자 자동 입력') summary"); check(f"[{name}] 사용법에 안내", "승인 연결시험" in pg.inner_text("#v_guide"))
        if shots and name == "PC": pg.screenshot(path=f"{shots}/카드문자-사용법-PC.png")
        check(f"[{name}] 화면 오류 없음", not err, err[:3]); ctx.close()
    br.close()
print(f"카드 문자 화면({'혜마켓' if hub else '업체'}) {n - len(fails)}/{n} 통과"); sys.exit(1 if fails else 0)
