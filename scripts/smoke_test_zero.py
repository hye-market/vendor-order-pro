#!/usr/bin/env python3
"""오더 ZERO 판매본 화면 시험 (SIMPLE 에서 상품·사이즈만 뺀 판) (가짜 Supabase 서버 + npm 자료)
사용: python3 smoke_test_zero.py <make_shop.py --zero 로 만든 폴더> <npm 자료 폴더> [크롬 경로]
확인: 로그인 → 상품·사이즈 칸만 없음 → 고객명·수량·단가 엔터 입력 → 고정·연속 입력·최근 고객·같은 주문 경고 → 고객별 칸·안내 문구·차액 → 목록·수정(예전 상품 보존)·검색·엑셀 → 반품·마감 → 설정·업그레이드·사용법 → 폰 → 콘솔 오류 없음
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



HIDDEN = ["#fProd", "#fSize", "#qeSizes", "#productPanel", "#statement", "#costPanel", "#chartPanel", "#panels2", "#bImport", "#bMonth", "#bSales", "#bReset", "#bBackup", "#favBar", "#usdIn"]
SHOWN = ["#fName", "#fQty", "#fPrice", "#fSubmit", "#search", "#fPin", "#fCont", "#panels3", "#memo", "#lcBtn"]   # SIMPLE 과 같아야 하는 것
TODAY = time.strftime("%y-%m-%d")
OLD = "예전손님"
# SIMPLE 을 쓰다가 ZERO 로 바꾼 업체처럼: 예전 상품·사이즈가 있는 주문 1건
DB["orders"].append({"id": str(uuid.uuid4()), "shop_id": "shop1", "date": TODAY, "customer_name": OLD, "product_number": "모자", "size": "L", "quantity": 1,
                     "unit_price": 5000, "is_paid": True, "is_card": False, "created_at": int(time.time() * 1000) - 3600_000})
new = lambda: [o for o in DB["orders"] if o.get("customer_name") != OLD]
foc = lambda pg: pg.evaluate("document.activeElement.id")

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
        check("현황판: 고객 수·반품 판이 SIMPLE 과 같음", "주문 고객" in pg.inner_text("#ckBoard") and pg.is_visible("#ckRx .rx-card"))
        pg.click("#ckTabs [data-ckv=work]"); pg.wait_for_selector("#fName", state="visible"); pg.wait_for_timeout(500)
        vis = lambda s: pg.locator(s).filter(visible=True).count()
        check("상품·사이즈 칸과 상품별 수량이 안 보임", not any(vis(s) for s in HIDDEN), [s for s in HIDDEN if vis(s)])
        # 체크칸(#fPin·#fCont)은 글자(라벨)로 확인
        check("고객명·고객별 칸·검색·연속 입력 등은 그대로 보임", all(vis(s) or vis(f"label:has({s})") for s in SHOWN), [s for s in SHOWN if not (vis(s) or vis(f"label:has({s})"))])
        lab = pg.inner_text("#formCard"); check("주문 입력 글자에 상품·사이즈 없음", "고객명" in lab and "상품" not in lab and "사이즈" not in lab, lab)
        box = {i: pg.locator(i).bounding_box() for i in ("#fName", "#fQty", "#fPrice")}
        ys = {k: round(v["y"]) for k, v in box.items()}
        check("입력칸 배치 (컴퓨터 한 줄 · 폰은 고객명 위, 수량·단가 한 줄)", ys["#fQty"] == ys["#fPrice"] and (ys["#fName"] == ys["#fQty"] if label == "컴퓨터" else ys["#fName"] < ys["#fQty"]) and box["#fName"]["x"] <= box["#fQty"]["x"] < box["#fPrice"]["x"], box)
        if label == "컴퓨터":
            K = pg.keyboard
            pg.click("#fName"); K.type("김손님"); K.press("Enter"); K.type("2"); K.press("Enter"); K.type("15000"); K.press("Enter"); pg.wait_for_timeout(700)
            o = new()[-1] if new() else {}
            check("고객명→수량→단가 엔터만으로 주문 1건 (상품·사이즈는 빈칸)", len(new()) == 1 and (o.get("customer_name"), o.get("product_number"), o.get("size"), o.get("quantity"), o.get("unit_price")) == ("김손님", "", "", 2, 15000), o)
            check("넣은 뒤 커서는 고객명", foc(pg) == "fName")
            K.press("Enter"); K.press("Enter"); K.press("Enter"); pg.wait_for_timeout(400)
            check("빈칸에서 엔터만 → 주문 안 들어감", len(new()) == 1)
            # 카드 + 최근 고객 버튼
            pg.fill("#fName", "이손님"); pg.fill("#fPrice", "20000"); pg.check("#fCard"); pg.click("#fSubmit"); pg.wait_for_timeout(700)
            check("카드 주문 저장", new()[-1].get("is_card") is True and new()[-1].get("is_paid") is True)
            pg.click('[data-qen="김손님"]'); check("최근 고객 버튼 → 이름이 들어가고 수량칸으로", pg.input_value("#fName") == "김손님" and foc(pg) == "fQty")
            # 같은 고객, 다른 금액은 바로 / 똑같은 주문은 물어봄
            K.type("1"); K.press("Enter"); K.type("7000"); K.press("Enter"); pg.wait_for_timeout(700)
            check("같은 고객 다른 금액 → 확인창 없이 바로", len(new()) == 3 and not vis(".modal"), len(new()))
            pg.fill("#fName", "김손님"); pg.fill("#fPrice", "7000"); pg.press("#fPrice", "Enter"); pg.wait_for_timeout(400)
            t = pg.inner_text(".modal") if vis(".modal") else ""
            check("방금 넣은 똑같은 주문은 물어봄 (금액으로 보여 줌)", "방금 같은 주문" in t and "7,000원 ×1" in t and "상품" not in t, t)
            K.press("Escape"); pg.wait_for_timeout(300); check("취소하면 안 들어감", len(new()) == 3)
            pg.focus("#fName"); K.press("Escape"); pg.wait_for_timeout(200); check("Esc → 비우고 고객명으로", pg.input_value("#fPrice") == "" and foc(pg) == "fName")
            # 가격 고정
            pg.fill("#fPrice", "3000"); pg.check("#fPin"); pg.wait_for_timeout(200); check("가격 고정 켜면 커서가 고객명", foc(pg) == "fName")
            for n in ("박손님", "최손님"): K.type(n); K.press("Enter"); pg.wait_for_timeout(700)
            check("가격 고정: 고객명만 쓰고 엔터로 2건", [(x["customer_name"], x["unit_price"]) for x in new()][-2:] == [("박손님", 3000), ("최손님", 3000)], new()[-2:])
            pg.uncheck("#fPin"); pg.focus("#fPrice"); K.press("Escape"); pg.wait_for_timeout(200)
            # 연속 입력
            pg.check("#fCont"); pg.fill("#fName", "박손님"); pg.fill("#fPrice", "4000"); pg.press("#fPrice", "Enter"); pg.wait_for_timeout(700)
            check("연속 입력: 고객명이 남고 수량칸으로", pg.input_value("#fName") == "박손님" and foc(pg) == "fQty")
            pg.uncheck("#fCont"); pg.focus("#fPrice"); K.press("Escape"); pg.wait_for_timeout(200)
            # 이름 비우면 앞 고객
            pg.fill("#fPrice", "1000"); pg.press("#fPrice", "Enter"); pg.wait_for_timeout(700)
            check("이름 비우고 넣으면 바로 앞 고객", new()[-1]["customer_name"] == "박손님", new()[-1])
            # 단축키 표
            pg.click("#qeKeys"); pg.wait_for_selector(".qe-keys"); t = pg.inner_text(".modal"); check("단축키 표에 상품 이야기 없음", "상품" not in t and "사이즈" not in t and "Shift" in t, t); K.press("Escape"); pg.wait_for_timeout(200)
            # 합계: 5000+30000+20000+7000+3000+3000+4000+1000 = 73,000 / 입금 25,000 / 미입금 48,000
            mt = pg.inner_text("#metrics"); check("숫자 3개 (73,000 / 25,000 / 48,000)", all(x in mt for x in ("73,000", "25,000", "48,000")), mt)
            p3 = pg.inner_text("#panels3"); check("고객별 구매·입금 + 미입금 + 차액 칸", all(x in p3 for x in ("고객별 구매·입금", "고객별 미입금", "입금 차액 고객")))
            pg.locator('[data-act="unpaidall"]').first.click(); pg.wait_for_timeout(400)
            check("미입금 「한 번에」 창", vis(".modal") and "김손님" in pg.inner_text(".modal")); K.press("Escape"); pg.wait_for_timeout(300)
            pg.locator('[data-act="unpaidcopy"][data-name="김손님"]').click(); pg.wait_for_timeout(400); clip = pg.evaluate("navigator.clipboard.readText()")
            check("미입금 안내 문구: 단가 ×수량 = 금액", "· 15,000원 ×2 = 30,000원" in clip and "37,000원" in clip and "상품 ×" not in clip, clip)
            pg.locator('[data-act="depamt"][data-name="김손님"]').click(); pg.wait_for_selector("#depIn"); pg.fill("#depIn", "30000"); pg.wait_for_timeout(100); pg.click("#mOk"); pg.wait_for_timeout(900)
            dif = pg.inner_text(".fl-dif"); check("입금 차액 고객: 김손님 7,000원 부족", "김손님" in dif and "7,000" in dif and "부족" in dif, dif)
            pg.locator('#panels3 [data-act="cust"][data-name="김손님"]').first.click(); pg.wait_for_selector("#cuMemo"); t = pg.inner_text(".modal")
            check("고객 정보 창 (최근 주문은 단가 ×수량)", "15,000원 ×2" in t, t); K.press("Escape"); pg.wait_for_timeout(300)
            # 목록
            head_ = pg.inner_text("#tableWrap thead"); ncell = pg.locator("#tableWrap thead th").count()
            check("주문 목록: 고객명 있고 상품·사이즈 칸 없음 (칸 수 맞음)", "고객명" in head_ and "상품" not in head_ and "사이즈" not in head_ and ncell == 9 == pg.locator("#tableWrap tbody tr:has([data-act=edit])").first.locator("td").count(), (head_, ncell))
            pg.fill("#search", OLD); pg.wait_for_timeout(300)
            check("고객 검색", pg.locator("#tableWrap tbody tr:has([data-act=edit])").count() == 1 and "모자 / L" in pg.inner_text("#tableWrap tbody"), pg.inner_text("#tableWrap tbody"))
            pg.locator("#tableWrap [data-act=edit]").first.click(); pg.wait_for_timeout(200)
            check("수정 줄 칸 수 맞음 · 고객명칸 커서", pg.locator("#tableWrap tbody tr:has([data-edit]) td").count() == 9 and pg.evaluate("document.activeElement.dataset.edit") == "customerName")
            pg.fill("[data-edit=quantity]", "2"); pg.fill("[data-edit=unitPrice]", "2500"); pg.click("[data-act=save]"); pg.wait_for_timeout(700)
            old = [x for x in DB["orders"] if x.get("customer_name") == OLD]
            check("수정해도 예전 상품·사이즈 보존", len(old) == 1 and (old[0].get("quantity"), old[0].get("product_number"), old[0].get("size")) == (2, "모자", "L"), old)
            pg.fill("#search", ""); pg.wait_for_timeout(300)
            # 엑셀
            def xl():
                with pg.expect_download() as d: pg.click("#bExcel")
                f = d.value.path(); return pg.evaluate("(b)=>JSON.stringify(XLSX.utils.sheet_to_json(XLSX.read(b,{type:'base64'}).Sheets['주문']||Object.values(XLSX.read(b,{type:'base64'}).Sheets)[0],{header:1})[0])", __import__("base64").b64encode(open(f, "rb").read()).decode())
            pg.wait_for_function("window.XLSX", timeout=15000)
            x1 = xl(); main_ = pg; old_ = DB["orders"].pop(0)   # 예전 주문이 없는 가게로 새 창에서 한 번 더
            pg = ctx.new_page(); pg.goto(ORIGIN + "index.html"); pg.wait_for_selector("#ckTabs", state="visible", timeout=8000); pg.wait_for_timeout(1500); x2 = xl(); pg.close(); pg = main_
            check("엑셀: 고객명은 늘, 상품·사이즈 칸은 예전 것이 있을 때만", all(w in x1 for w in ("고객명", "상품/품목", "사이즈")) and "고객명" in x2 and "상품" not in x2 and "사이즈" not in x2, (x1, x2))
            DB["orders"].insert(0, old_)
            # 반품·교환
            pg.locator("#tableWrap [data-rxo]").first.click(); pg.wait_for_selector("#rxN")
            check("반품·교환 등록: 고객 이름 채워짐, 상품 칸 없음", pg.input_value("#rxN") != "" and not pg.is_visible("#rxP")); pg.click("#mOk"); pg.wait_for_timeout(700)
            check("반품·교환 저장", any("rx" in json.dumps(list(r.get("data", {}).keys())) for r in DB["shop_config"]), DB["shop_config"])
            # 방송 마감
            pg.click("#lcBtn"); pg.wait_for_selector(".lc-sum"); t = pg.inner_text("#modalRoot")
            check("방송 마감: 고객 수·미입금 안내 있고 많이 팔린 상품 없음", "고객" in t and "미입금 안내 한꺼번에" in t and "상품" not in t, t); K.press("Escape"); pg.wait_for_timeout(300)
            pg.click("#bSettings"); pg.wait_for_selector("#sBank")
            check("설정: 계좌·차액·문구 있고 사이즈 버튼만 없음", all(pg.is_visible(s) for s in ("#sName", "#sBank", "#sAcc", "#sDepOn", "#sTpl")) and not any(pg.is_visible(s) for s in ("#sQeSizes", "#sRate", "#sFx", "#sTplYear")))
            pg.fill("#sName", "제로가게"); pg.click("#mOk"); pg.wait_for_timeout(800)
            check("설정 저장", "제로가게" in pg.inner_text("#brandName") and "ZERO" in pg.inner_text("#brandName"))
            check("화면 아래 버전 「오더 ZERO 1.5」", "오더 ZERO 1.5" in pg.inner_text("#appVer"))
        else:
            n0 = len(DB["orders"]); pg.fill("#fName", "폰손님"); pg.fill("#fPrice", "9000"); pg.click("#fSubmit"); pg.wait_for_timeout(700)
            check("폰: 주문 추가", len(DB["orders"]) == n0 + 1 and "9,000원" in pg.text_content("#tableWrap") and "폰손님" in pg.text_content("#tableWrap"), (n0, len(DB["orders"])))   # 화면 밖 카드는 inner_text 에 안 잡혀요(content-visibility)
            pg.locator('.ocard:has([data-name="폰손님"]) [data-act=medit]').click(); pg.wait_for_selector("#e_quantity")
            check("폰 수정 창: 고객명 있고 상품·사이즈 칸 없음", pg.input_value("#e_customerName") == "폰손님" and pg.locator("#e_productNumber, #e_size").count() == 0)
            pg.fill("#e_quantity", "3"); pg.click("#mOk"); pg.wait_for_timeout(700)
            check("폰 수정 저장", any(x.get("quantity") == 3 and x["customer_name"] == "폰손님" for x in DB["orders"]))
            check("폰 폭에서 가로 넘침 없음", pg.evaluate("document.documentElement.scrollWidth") <= 392)
        if os.environ.get("ZSHOT"): pg.evaluate("scrollTo(0,0)"); pg.wait_for_timeout(300); pg.screenshot(path=f"{os.environ['ZSHOT']}/zero-{'pc' if label == '컴퓨터' else 'phone'}.png", full_page=True)
        pg.click("#bUpg"); pg.wait_for_timeout(300); body = pg.inner_text(".modal")
        check("업그레이드 창 (SIMPLE·BASIC·PRO)", all(x in body for x in ("오더 ZERO", "오더 SIMPLE", "월 4,900원", "오더 BASIC", "월 9,900원", "오더 PRO", "월 14,900원")))
        pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
        pg.click("#bHelp"); pg.wait_for_selector("#helpTabs"); pg.click('#helpTabs [data-help="during"]'); pg.wait_for_timeout(150)
        hb = pg.inner_text("#helpBody"); check("사용법: 고객명 → 수량 → 단가", "고객명 → 수량 → 단가" in hb and "연속 입력" in hb and "사이즈" not in hb and "상품" not in hb, hb)
        pg.keyboard.press("Escape")
        ctx.close()
    b.close()

errs = [e for e in LOG["errors"] if "favicon" not in e and "/realtime/v1/websocket" not in e]
check("콘솔 오류 없음", not errs)
for e in errs[:5]: print("    오류:", e[:200])
print(f"\n결과: 통과 {len(OK)} · 실패 {len(FAIL)}")
sys.exit(1 if FAIL else 0)
