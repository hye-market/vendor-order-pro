#!/usr/bin/env python3
"""오더 ZERO 판매본 화면 시험 (SIMPLE 에서 닉네임·상품·사이즈 입력을 뺀 판) (가짜 Supabase 서버 + npm 자료)
사용: python3 smoke_test_zero.py <make_shop.py --zero 로 만든 폴더> <npm 자료 폴더> [크롬 경로]
확인: 로그인 → 닉네임·상품·사이즈 칸 없음 → 주문(엔터·고정·빈칸) → 앞 고객 이름을 안 가져옴 → 목록·수정(예전 고객명·상품 보존)·엑셀 → 현황판·마감·현황창 → 설정·업그레이드·사용법 → 폰 → 콘솔 오류 없음
"""
import os, json, re, sys, time, uuid
from urllib.parse import urlparse, parse_qs
from playwright.sync_api import sync_playwright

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
        for r in b:   # upsert(진짜 서버처럼 같은 키면 바꿔 쓰기)
            same = [x for x in rows if keys and keys != [""] and all(x.get(k) == r.get(k) for k in keys)] or \
                   ([x for x in rows if t == "shop_config" and x.get("shop_id") == r.get("shop_id")] if "merge-duplicates" in (req.headers.get("prefer") or "") else [])
            if same: same[0].update(r); continue
            r.setdefault("id", str(uuid.uuid4())); rows.append(r)
        return jf(route, b[0] if single else b, 201)
    if m == "PATCH":
        b = json.loads(req.post_data or "{}")
        hit = [r for r in rows if "id" not in qs or str(r.get("id")) == qs["id"][0].split(".", 1)[1]]
        for r in hit: r.update(b)
        return jf(route, hit)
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



HIDDEN = ["#fName", "#fProd", "#fSize", "#qeRow", "#productPanel", "#ckRx", "#search", "[data-rxo]", "#fCont", "#panels3", "#qeRecent", "#custHint", "#statement", "#costPanel", "#chartPanel", "#panels2", "#bImport", "#bMonth", "#bSales", "#bReset", "#bBackup", "#favBar", "#usdIn"]
TODAY = time.strftime("%y-%m-%d")
# SIMPLE 을 쓰다가 ZERO 로 바꾼 업체처럼: 예전 고객명이 있는 주문 1건
DB["orders"].append({"id": str(uuid.uuid4()), "shop_id": "shop1", "date": TODAY, "customer_name": "예전손님", "product_number": "모자", "size": "L", "quantity": 1,
                     "unit_price": 5000, "is_paid": True, "is_card": False, "created_at": int(time.time() * 1000) - 3600_000})

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME) if CHROME else p.chromium.launch()
    for label, vp in (("컴퓨터", {"width": 1280, "height": 900}), ("폰", {"width": 390, "height": 844})):
        print(f"[{label}]")
        ctx = b.new_context(viewport=vp, accept_downloads=True)
        ctx.grant_permissions(["clipboard-read", "clipboard-write"], origin=ORIGIN)
        ctx.route("**/*", handler)
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: LOG["errors"].append(str(e)))
        pg.on("console", lambda m: m.type == "error" and LOG["errors"].append(m.text))
        pg.goto(ORIGIN + "index.html"); pg.wait_for_selector("#lgId")
        check("로그인 화면: 업체명 + ZERO", NAME in pg.inner_text("#lgTitle") and "ZERO" in pg.inner_text("#lgTitle"))
        pg.fill("#lgId", "boss"); pg.fill("#lgPw", "goodpass1"); pg.click("#lgBtn")
        pg.wait_for_selector("#ckTabs", state="visible", timeout=8000); pg.wait_for_timeout(600)
        bd = pg.inner_text("#ckBoard")
        check("현황판: 고객 수 대신 건수", "고객" not in bd and "판매 수량" in bd and "명" not in bd and "반품" not in bd and "상품" not in bd, bd)
        pg.click("#ckTabs [data-ckv=work]"); pg.wait_for_selector("#fQty", state="visible"); pg.wait_for_timeout(500)
        check("닉네임·상품·사이즈 칸, 고객별·상품별 칸이 안 보임", all(pg.locator(s).filter(visible=True).count() == 0 for s in HIDDEN), [s for s in HIDDEN if pg.locator(s).filter(visible=True).count()])
        check("화면 글자에 고객명·상품·사이즈 없음", not any(w in pg.inner_text("#app") for w in ("고객명", "닉네임", "예전손님", "(미입력)", "상품", "사이즈", "모자")), pg.inner_text("#app"))
        box = {i: pg.locator(i).bounding_box() for i in ("#fQty", "#fPrice")}
        left = pg.locator("#orderForm").bounding_box()["x"]
        check("입력칸 배치: 수량칸이 맨 왼쪽, 단가와 한 줄", abs(box["#fQty"]["x"] - left) < 4 and len({round(v["y"]) for v in box.values()}) == 1, box)
        if label == "컴퓨터":
            new = lambda: [o for o in DB["orders"] if o.get("customer_name") != "예전손님"]
            # 엔터로만 입력
            pg.click("#fQty"); pg.keyboard.press("Control+a"); pg.keyboard.type("2"); pg.keyboard.press("Enter"); pg.keyboard.type("15000"); pg.keyboard.press("Enter"); pg.wait_for_timeout(700)
            o = new()[-1] if new() else {}
            check("수량→단가 엔터만으로 주문 1건 (상품·사이즈는 빈칸)", len(new()) == 1 and (o.get("product_number"), o.get("size"), o.get("quantity"), o.get("unit_price")) == ("", "", 2, 15000), o)
            check("앞 고객(예전손님) 이름을 가져오지 않음 → 「(미입력)」", o.get("customer_name") == "(미입력)", o)
            check("넣은 뒤 커서는 수량칸", pg.evaluate("document.activeElement.id") == "fQty")
            pg.keyboard.press("Enter"); pg.keyboard.press("Enter"); pg.keyboard.press("Shift+Enter"); pg.wait_for_timeout(300)
            check("단가 없이 엔터 → 주문 안 들어가고 단가칸으로", len(new()) == 1 and pg.evaluate("document.activeElement.id") == "fPrice")
            pg.fill("#fQty", "1"); pg.fill("#fPrice", "20000"); pg.check("#fCard"); pg.click("#fSubmit"); pg.wait_for_timeout(700)
            check("카드 주문 저장", new()[-1].get("is_card") is True and new()[-1].get("is_paid") is True)
            # 고정: 수량만 쓰고 엔터 — 같은 주문이 연달아도 확인창 없이
            pg.fill("#fPrice", "3000"); pg.check("#fPin"); pg.wait_for_timeout(200)
            check("고정 켜면 커서가 수량칸", pg.evaluate("document.activeElement.id") == "fQty")
            for _ in range(2): pg.keyboard.press("Enter"); pg.wait_for_timeout(700)
            check("고정: 수량칸 엔터만으로 2건", [x.get("unit_price") for x in new()][-2:] == [3000, 3000] and len(new()) == 4 and not pg.is_visible(".modal"), len(new()))
            pg.keyboard.press("Escape"); pg.wait_for_timeout(150); check("고정 중 Esc → 단가는 남음", pg.input_value("#fPrice") == "3000")
            pg.uncheck("#fPin"); pg.focus("#fPrice"); pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
            check("Esc → 비우고 수량칸", pg.input_value("#fPrice") == "" and pg.evaluate("document.activeElement.id") == "fQty")
            mt = pg.inner_text("#metrics")
            check("숫자 3개 (61,000 / 입금 25,000 / 미입금 36,000)", all(x in mt for x in ("61,000", "25,000", "36,000")), mt)
            head_ = pg.inner_text("#tableWrap thead"); check("주문 목록에 고객명·상품·사이즈 칸 없음 (칸 수 맞음)", not any(w in head_ for w in ("고객명", "상품", "사이즈")) and pg.locator("#tableWrap thead th").count() == pg.locator("#tableWrap tbody tr").first.locator("td").count() == 8, head_)
            check("목록에 주문 시간", bool(re.search(r"\d\d:\d\d", pg.locator("#tableWrap tbody tr").last.inner_text())))
            # 수정: 예전 고객명·상품·사이즈는 그대로
            row = pg.locator("#tableWrap tbody tr").first; row.locator("[data-act=edit]").click(); pg.wait_for_timeout(200)
            check("수정 줄 칸 수 맞음 · 수량칸 커서", pg.locator("#tableWrap tbody tr:has([data-edit]) td").count() == 8 and pg.evaluate("document.activeElement.dataset.edit") == "quantity")
            pg.fill("[data-edit=quantity]", "2"); pg.fill("[data-edit=unitPrice]", "2500"); pg.click("[data-act=save]"); pg.wait_for_timeout(700)
            old = [x for x in DB["orders"] if x.get("customer_name") == "예전손님"]
            check("수정해도 예전 고객명·상품·사이즈 보존", len(old) == 1 and (old[0].get("quantity"), old[0].get("product_number"), old[0].get("size")) == (2, "모자", "L"), old)
            # 엑셀
            def xl():
                with pg.expect_download() as d: pg.click("#bExcel")
                f = d.value.path(); return pg.evaluate("(b)=>JSON.stringify(XLSX.utils.sheet_to_json(XLSX.read(b,{type:'base64'}).Sheets['주문']||Object.values(XLSX.read(b,{type:'base64'}).Sheets)[0],{header:1})[0])", __import__("base64").b64encode(open(f, "rb").read()).decode())
            pg.wait_for_function("window.XLSX", timeout=15000)
            x1 = xl(); main_ = pg; old_ = DB["orders"].pop(0)   # 예전 주문이 없는 가게로 새 창에서 한 번 더
            pg = ctx.new_page(); pg.goto(ORIGIN + "index.html"); pg.wait_for_selector("#ckTabs", state="visible", timeout=8000); pg.wait_for_timeout(1500); x2 = xl(); pg.close(); pg = main_
            check("엑셀: ZERO 주문만이면 고객명·상품·사이즈 칸 없음, 예전 것이 있으면 남김", all(w in x1 for w in ("고객명", "상품/품목", "사이즈")) and not any(w in x2 for w in ("고객명", "상품", "사이즈")) and "수량" in x2, (x1, x2))
            DB["orders"].insert(0, old_)
            # 삭제 확인 글·휴지통
            pg.click("#lcBtn"); pg.wait_for_selector(".lc-sum"); t = pg.inner_text("#modalRoot")
            check("방송 마감: 고객·미입금 안내 버튼 없음", "고객" not in t and "미입금 안내" not in t and "상품" not in t and "미입금 3건" in t, t)
            pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
            pg.click("#bSettings"); pg.wait_for_selector("#sName")
            check("설정: 업체명만 (사이즈·계좌·차액·문구 숨김)", pg.is_visible("#sName") and not any(pg.is_visible(s) for s in ("#sQeSizes", "#sAcc", "#sDepOn", "#sTpl", "#sRate", "#sFx", "#sTplYear")))
            pg.fill("#sName", "제로가게"); pg.click("#mOk"); pg.wait_for_timeout(800)
            check("설정 저장", "제로가게" in pg.inner_text("#brandName") and "ZERO" in pg.inner_text("#brandName"))
            check("화면 아래 버전 「오더 ZERO 1.0」", "오더 ZERO 1.0" in pg.inner_text("#appVer"))
        else:
            n0 = len(DB["orders"]); pg.fill("#fPrice", "9000"); pg.click("#fSubmit"); pg.wait_for_timeout(700)
            check("폰: 주문 추가", len(DB["orders"]) == n0 + 1 and "9,000원" in pg.text_content("#tableWrap"), (n0, len(DB["orders"])))   # 화면 밖 카드는 inner_text 에 안 잡혀요(content-visibility)
            pg.locator("[data-act=medit]").last.click(); pg.wait_for_selector("#e_quantity")
            check("폰 수정 창: 고객명·상품·사이즈 칸 없음", pg.locator("#e_customerName, #e_productNumber, #e_size").count() == 0)
            pg.fill("#e_quantity", "3"); pg.click("#mOk"); pg.wait_for_timeout(700)
            check("폰 수정 저장", any(x.get("quantity") == 3 for x in DB["orders"]))
            check("폰 폭에서 가로 넘침 없음", pg.evaluate("document.documentElement.scrollWidth") <= 392)
        pg.click("#bUpg"); pg.wait_for_timeout(300); body = pg.inner_text(".modal")
        check("업그레이드 창 (SIMPLE·BASIC·PRO)", all(x in body for x in ("오더 ZERO", "오더 SIMPLE", "월 4,900원", "오더 BASIC", "월 9,900원", "오더 PRO", "월 14,900원")))
        pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
        pg.click("#bHelp"); pg.wait_for_selector("#helpTabs"); pg.click('#helpTabs [data-help="during"]'); pg.wait_for_timeout(150)
        hb = pg.inner_text("#helpBody"); check("사용법: 수량·단가만 쓰는 방법", "닉네임·상품·사이즈는 쓰지 않아요" in hb and "고객명" not in hb and "연속 입력" not in hb)
        pg.keyboard.press("Escape")
        ctx.close()
    b.close()

errs = [e for e in LOG["errors"] if "favicon" not in e and "/realtime/v1/websocket" not in e]
check("콘솔 오류 없음", not errs)
for e in errs[:5]: print("    오류:", e[:200])
print(f"\n결과: 통과 {len(OK)} · 실패 {len(FAIL)}")
sys.exit(1 if FAIL else 0)
