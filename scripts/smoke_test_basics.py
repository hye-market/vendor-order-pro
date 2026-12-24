#!/usr/bin/env python3
"""타업체 오더 basics 판매본 화면 시험 (가짜 Supabase 서버 + npm 자료)
사용: python3 smoke_test_basics.py <make_shop.py --basics 로 만든 폴더> <npm 자료 폴더> [크롬 경로]
확인: 로그인 → 주문 1건 추가(서버 저장) → 「오더혜 문의」 주소 → 「PRO 업그레이드」 창·체험 주소 → 개인정보 링크 → 폰 폭 → 콘솔 오류 없음
"""
import os, json, re, sys, time, uuid
from urllib.parse import urlparse, parse_qs
from playwright.sync_api import sync_playwright
from qe_smoke import quick_checks   # ⚡ 빠른 입력 · ⏹ 방송 마감 (2026-12-16)

SHOP_DIR, ASSETS = sys.argv[1], sys.argv[2]
CHROME = sys.argv[3] if len(sys.argv) > 3 else None
html = open(f"{SHOP_DIR}/index.html", encoding="utf-8").read()
REF = re.search(r"https://([a-z0-9]{20})\.supabase\.co", html).group(1)
NAME = re.search(r'title: "([^"]+)"', html).group(1)
ORIGIN = "https://shop.test/"
UID = str(uuid.uuid4())
DB = {t: [] for t in ["orders", "trash", "customers", "customer_totals", "memos", "product_costs", "sales_archive", "shop_config"]}
DB["members"] = [{"user_id": UID, "shop_id": "shop1", "role": "owner", "login_id": "boss"}]
USER = {"id": UID, "email": "boss@liveorder.local", "user_metadata": {}, "aud": "authenticated", "role": "authenticated"}
LOG = {"rest": [], "errors": []}
OK, FAIL = [], []


def check(name, cond, detail=""):
    (OK if cond else FAIL).append(name)
    print(("  ✔ " if cond else "  ✘ ") + name + ("" if cond or detail == "" else f"  ← {detail}"))


def jf(route, body, status=200):
    route.fulfill(status=status, headers={"content-type": "application/json", "access-control-allow-origin": "*",
                  "access-control-allow-headers": "*", "access-control-allow-methods": "*",
                  "access-control-expose-headers": "content-range"}, body=json.dumps(body))


def supa(route, req):
    u = urlparse(req.url); path = u.path; qs = parse_qs(u.query); m = req.method
    if m == "OPTIONS": return jf(route, {})
    if path.startswith("/auth/v1/token"):
        b = json.loads(req.post_data or "{}")
        if b.get("password") == "goodpass1":
            return jf(route, {"access_token": "tok", "token_type": "bearer", "expires_in": 3600,
                              "expires_at": int(time.time()) + 3600, "refresh_token": "r", "user": USER})
        return jf(route, {"error": "invalid_grant", "msg": "Invalid login credentials", "code": "invalid_credentials"}, 400)
    if path.startswith("/auth/v1/user"): return jf(route, USER)
    if path.startswith("/auth/v1/logout"): return route.fulfill(status=204, headers={"access-control-allow-origin": "*"})
    if path.startswith("/rest/v1/rpc/"):
        fn = path.rsplit("/", 1)[1]; LOG["rest"].append("rpc:" + fn)
        if fn == "storage_usage": return jf(route, {"db_bytes": 9_000_000, "orders": len(DB["orders"]), "trash": 0})
        return jf(route, [])
    if path.startswith("/realtime"): return jf(route, {})
    t = path.split("/rest/v1/")[1]
    LOG["rest"].append(f"{m}:{t}")
    rows = DB.setdefault(t, [])
    single = "vnd.pgrst.object" in (req.headers.get("accept") or "")
    if m in ("GET", "HEAD"):
        out = [r for r in rows if all(r.get(k) is not None and str(r.get(k)) == v[0].split(".", 1)[1]
                                       for k, v in qs.items() if v[0].startswith("eq."))]
        if single: return jf(route, out[0] if out else None) if out else jf(route, {"code": "PGRST116"}, 406)
        return jf(route, out)
    if m == "POST":
        b = json.loads(req.post_data or "[]"); b = b if isinstance(b, list) else [b]
        keys = (qs.get("on_conflict") or [""])[0].split(",") if "merge-duplicates" in (req.headers.get("prefer") or "") else []
        for r in b:   # upsert(진짜 서버처럼 같은 키면 바꿔 쓰기 — 설정을 두 번 저장해도 한 줄)
            same = [x for x in rows if keys and keys != [""] and all(x.get(k) == r.get(k) for k in keys)] or \
                   ([x for x in rows if t == "shop_config" and x.get("shop_id") == r.get("shop_id")] if "merge-duplicates" in (req.headers.get("prefer") or "") else [])
            if same: same[0].update(r); continue
            r.setdefault("id", str(uuid.uuid4())); rows.append(r)
        return jf(route, b[0] if single else b, 201)
    if m == "PATCH":
        b = json.loads(req.post_data or "{}")
        for r in rows: r.update(b)
        return jf(route, rows)
    if m == "DELETE": return jf(route, [])
    return jf(route, [])


def static(route, f, ctype):
    route.fulfill(status=200, headers={"content-type": ctype, "access-control-allow-origin": "*"}, body=open(f, "rb").read())


def handler(route, req):
    url = req.url
    if f"{REF}.supabase.co" in url: return supa(route, req)
    if url.startswith(ORIGIN):
        f = urlparse(url).path.lstrip("/") or "index.html"
        if f.startswith("icons/"):   # 로고 그림 — 실제로는 app/icons/ (입구와 같은 주소)
            return static(route, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app", f), "image/png")
        try: return static(route, f"{SHOP_DIR}/{f}", "text/html; charset=utf-8")
        except FileNotFoundError: return route.fulfill(status=404, body="")
    if "supabase-js@2.119.2/dist/umd/supabase.js" in url:
        return static(route, f"{ASSETS}/supabase-supabase-js-2.119.2/package/dist/umd/supabase.js", "application/javascript")
    if "xlsx/0.18.5/xlsx.full.min.js" in url:
        return static(route, f"{ASSETS}/xlsx-0.18.5/package/dist/xlsx.full.min.js", "application/javascript")
    if "pretendard@1.3.9/dist/web/variable/" in url:   # 글꼴 (PRO와 같은 파일 — 무결성 검사까지 진짜로 확인)
        rest = url.split("/dist/web/variable/")[1]
        return static(route, f"{ASSETS}/pretendard/package/dist/web/variable/{rest}", "text/css" if rest.endswith(".css") else "font/woff2")
    return route.fulfill(status=200, headers={"content-type": "text/css"}, body="")   # 그 밖


with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME) if CHROME else p.chromium.launch()
    for label, vp in (("컴퓨터", {"width": 1280, "height": 900}), ("폰", {"width": 390, "height": 844})):
        print(f"[{label}]")
        ctx = b.new_context(viewport=vp)
        ctx.route("**/*", handler)
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: LOG["errors"].append(str(e)))
        pg.on("console", lambda m: m.type == "error" and LOG["errors"].append(m.text))
        pg.goto(ORIGIN + "index.html")
        pg.wait_for_selector("#lgId")
        check("로그인 화면에 업체명", NAME in pg.inner_text("#lgTitle"))
        check("로그인 화면 「오더혜 문의」", pg.locator("a.lgask").get_attribute("href") == "https://pf.kakao.com/_xnwteX")
        pg.fill("#lgId", "boss"); pg.fill("#lgPw", "wrongpass"); pg.click("#lgBtn")
        pg.wait_for_timeout(600)
        check("틀린 비밀번호 거절", pg.is_visible("#lgId"))
        pg.fill("#lgPw", "goodpass1"); pg.click("#lgBtn")
        if True:   # 폰·태블릿·컴퓨터 첫 화면 = 📊 현황판 → 「✏️ 주문 작업」 (12-15 혜 요청)
            pg.wait_for_selector("#ckTabs", state="visible", timeout=8000); pg.wait_for_timeout(400)
            check(f"{label} 첫 화면은 현황판 (주문 현황 보임 · 주문 입력 숨김)", pg.is_visible("#ckBoard .ck-flow") and not pg.is_visible("#formCard"))
            check(f"{label} 현황판에 ↩ 반품·교환·불량 판", pg.is_visible("#ckRx .rx-card"))
            pg.click("#ckTabs [data-ckv=work]"); pg.wait_for_timeout(300)
        pg.wait_for_selector("#fName", state="visible", timeout=8000)
        check("로그인 후 주문 화면", pg.is_visible("#orderForm"))
        if label == "컴퓨터":
            n0 = sum(1 for x in LOG["rest"] if x == "POST:orders")
            pg.fill("#fName", "김손님"); pg.fill("#fProd", "니트"); pg.fill("#fQty", "2"); pg.fill("#fPrice", "15000")
            pg.click("#fSubmit"); pg.wait_for_timeout(800)
            check("주문 추가 → 서버 저장", sum(1 for x in LOG["rest"] if x == "POST:orders") == n0 + 1
                  and any(o.get("customer_name") == "김손님" and o.get("shop_id") == "shop1" for o in DB["orders"]))
            # 🔁 연속 입력: 켜면 고객명이 남고 상품칸으로 (12-15 혜 요청)
            pg.check("#fCont", force=True); pg.wait_for_timeout(200)
            pg.fill("#fName", "연속손님"); pg.fill("#fProd", "바지"); pg.fill("#fPrice", "9000")
            pg.click("#fSubmit"); pg.wait_for_timeout(700)
            check("연속 입력 켬 → 추가 뒤 고객명 남고 상품칸으로", pg.input_value("#fName") == "연속손님" and pg.input_value("#fProd") == ""
                  and pg.evaluate("document.activeElement.id") == "fProd")
            pg.fill("#fProd", "셔츠"); pg.fill("#fPrice", "7000"); pg.press("#fPrice", "Enter"); pg.wait_for_timeout(700)
            check("연속 입력: 같은 고객으로 두 번째 주문 저장", sum(1 for o in DB["orders"] if o.get("customer_name") == "연속손님") == 2)
            pg.uncheck("#fCont", force=True); pg.wait_for_timeout(200)
            pg.fill("#fName", "한번손님"); pg.fill("#fProd", "양말"); pg.fill("#fPrice", "3000"); pg.press("#fPrice", "Shift+Enter"); pg.wait_for_timeout(700)
            check("연속 입력 끔 + 단가칸 Shift+Enter → 그 한 번만 고객명 남음", pg.input_value("#fName") == "한번손님")
            pg.fill("#fProd", "모자"); pg.fill("#fPrice", "5000"); pg.press("#fPrice", "Enter"); pg.wait_for_timeout(700)
            check("연속 입력 끔 → 추가 뒤 고객명 비움", pg.input_value("#fName") == "")
            # 📅 체크한 주문 날짜 옮기기 (12-15 혜 요청)
            pg.locator("#tableWrap tr", has_text="한번손님").first.locator("[data-act=sel]").check(); pg.wait_for_timeout(300)
            check("주문 체크 → 「📅 N건 날짜 변경」 버튼", pg.is_visible("#bDateSel") and "날짜 변경" in pg.inner_text("#bDateSel"))
            pg.click("#bDateSel"); pg.wait_for_selector("#bdDate"); pg.fill("#bdDate", "2026-12-01"); pg.click("#mOk"); pg.wait_for_timeout(800)
            check("날짜 변경 → 서버 저장 + 리스트에서 옮겨짐", any("26-12-01" == o.get("date") for o in DB["orders"]) and "한번손님" not in pg.text_content("#tableWrap") and not pg.is_visible("#bDateSel"))
            quick_checks(pg, check, DB, "basics", parcel=False)
        check("상단 「오더혜 문의」 주소", pg.get_attribute("#bAsk", "href") == "https://pf.kakao.com/_xnwteX")
        dif = pg.locator(".fl-dif")
        check("입금 차액 고객 칸: 비어도 「데이터 없음」 표시", dif.count() == 1 and "데이터 없음" in dif.inner_text())
        pg.click("#bUpg"); pg.wait_for_timeout(300)
        body = pg.inner_text(".modal")
        check("PRO 업그레이드 창 (택배센터·가계부 안내)", "택배센터" in body and "가계부" in body)
        check("PRO 체험 링크 = 전체 주소",
              pg.locator(".modal a.upg").get_attribute("href") == "https://hye-market.github.io/vendor-order-pro/demo/")
        pg.keyboard.press("Escape")
        check("개인정보 처리 안내에 업체명", NAME in open(f"{SHOP_DIR}/privacy.html", encoding="utf-8").read())
        if label == "폰":
            w = pg.evaluate("document.documentElement.scrollWidth")
            check("폰 폭에서 가로 넘침 없음", w <= 392)
            check("폰 위쪽 버튼은 글씨로만 (그림 숨김)", not pg.is_visible("#bHelp svg") and "사용법" in pg.inner_text("#bHelp") and "설정" in pg.inner_text("#bSettings"))
        ctx.close()
    b.close()

# 예상된 것 제외: 틀린 비밀번호 시험의 400, 가짜 서버가 못 여는 실시간(wss) 연결
errs = [e for e in LOG["errors"] if "favicon" not in e and "status of 400" not in e and "/realtime/v1/websocket" not in e]
check("콘솔 오류 없음", not errs)
for e in errs[:5]: print("    오류:", e[:200])
print(f"\n결과: 통과 {len(OK)} · 실패 {len(FAIL)}")
sys.exit(1 if FAIL else 0)
