#!/usr/bin/env python3
"""오더 SIMPLE 판매본 화면 시험 (가짜 Supabase 서버 + npm 자료)
사용: python3 smoke_test_simple.py <make_shop.py --simple 로 만든 폴더> <npm 자료 폴더> [크롬 경로]
확인: 로그인 → 주문·카드·입금 → 숫자 3개 → 숨긴 칸(정산서·원가·그래프·누적·즐겨찾기·포장·백업 등) 안 보임
      → 미입금 복사·상품별 수량·₩ 입금액 차액 → 설정(계좌만) → 업그레이드 창(basics·PRO) → 사용법 → 폰 폭·더보기 → 콘솔 오류 없음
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
        for r in b:   # upsert(진짜 서버처럼 같은 키면 바꿔 쓰기)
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



HIDDEN = ["#statement", "#costPanel", "#chartPanel", "#panels2", "#bImport", "#bMonth", "#bSales", "#bReset", "#bBackup", "#favBar", "#usdIn", "#ring", "#loadRange"]

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME) if CHROME else p.chromium.launch()
    for label, vp in (("컴퓨터", {"width": 1280, "height": 900}), ("폰", {"width": 390, "height": 844})):
        print(f"[{label}]")
        ctx = b.new_context(viewport=vp)
        ctx.grant_permissions(["clipboard-read", "clipboard-write"], origin=ORIGIN)
        ctx.route("**/*", handler)
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: LOG["errors"].append(str(e)))
        pg.on("console", lambda m: m.type == "error" and LOG["errors"].append(m.text))
        pg.goto(ORIGIN + "index.html")
        pg.wait_for_selector("#lgId")
        check("로그인 화면: 업체명 + SIMPLE", NAME in pg.inner_text("#lgTitle") and "SIMPLE" in pg.inner_text("#lgTitle"))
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
        try: pg.wait_for_selector("#fName", state="visible", timeout=8000)
        except Exception: print("    오류:", [e[:300] for e in LOG["errors"] if "WebSocket" not in e][-4:])
        check("로그인 후 주문 화면", pg.is_visible("#orderForm"))
        pg.wait_for_timeout(500)
        check("숨긴 칸·버튼이 안 보임", all(not pg.is_visible(s) for s in HIDDEN))
        if label == "컴퓨터":
            n0 = sum(1 for x in LOG["rest"] if x == "POST:orders")
            def add(nm, prod, q, pr, card=False):
                pg.fill("#fName", nm); pg.fill("#fProd", prod); pg.fill("#fQty", str(q)); pg.fill("#fPrice", str(pr))
                if card: pg.check("#fCard")
                pg.click("#fSubmit"); pg.wait_for_timeout(700)
            add("김손님", "니트", 2, 15000); add("이손님", "니트", 1, 15000, card=True); add("박손님", "바지", 1, 20000)
            check("주문 3건 → 서버 저장", sum(1 for x in LOG["rest"] if x == "POST:orders") == n0 + 3
                  and any(o.get("customer_name") == "김손님" and o.get("shop_id") == "shop1" for o in DB["orders"]))
            check("카드 주문 저장(is_card)", any(o.get("customer_name") == "이손님" and o.get("is_card") for o in DB["orders"]))
            met = pg.locator("#metrics .metric")
            mt = pg.inner_text("#metrics")
            check("숫자 칸 3개 (판매총액·입금·미입금)", met.count() == 3 and "65,000" in mt and "15,000" in mt and "50,000" in mt)
            check("월 숫자·순이익 없음", "순이익" not in mt and "월 판매총액" not in mt)
            prod = pg.inner_text("#productPanel")
            check("상품/품목별 수량 (니트 3개·바지 1개)", "니트" in prod and "3개" in prod and "바지" in prod)
            p3 = pg.inner_text("#panels3")
            check("고객별 구매·입금 + 고객별 미입금 + 입금 차액 칸", "고객별 구매·입금" in p3 and "고객별 미입금" in p3 and "입금 차액 고객" in p3)
            check("포장 완료 체크 없음", pg.locator('[data-act="pcheck"]').count() == 0)
            check("누적 미입금(거파) 칸 없음", "누적 미입금" not in p3)
            # 미입금 안내 문구 복사
            pg.locator('[data-act="unpaidall"]').first.click(); pg.wait_for_timeout(400)
            check("미입금 「한 번에」 창 (김손님·박손님)", pg.is_visible(".modal") and "김손님" in pg.inner_text(".modal") and "박손님" in pg.inner_text(".modal"))
            pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
            # ₩ 입금액 차액: 김손님 30,000원 중 25,000원 입금
            pg.locator('[data-act="depamt"][data-name="김손님"]').click(); pg.wait_for_selector("#depIn")
            pg.fill("#depIn", "25000"); pg.wait_for_timeout(100); pg.click("#mOk"); pg.wait_for_timeout(900)
            dif = pg.inner_text(".fl-dif")
            check("입금 차액 고객: 김손님 5,000원 부족", "김손님" in dif and "5,000" in dif and "부족" in dif)
            cfg = [r for r in DB["shop_config"] if r.get("shop_id") == "shop1"]
            check("차액 기록 서버 저장 (shop_config.depAmt)", any("25000" in json.dumps(r.get("data", {})) for r in cfg))
            pg.locator('[data-act="difcopy"]').first.click(); pg.wait_for_timeout(400)
            clip = pg.evaluate("navigator.clipboard.readText()")
            check("차액 안내 문구 복사", "김손님" in clip and "5,000" in clip)
            # 설정: 계좌·문구만
            pg.click("#bSettings"); pg.wait_for_selector("#sBank")
            check("설정: 입금 계좌 보임", pg.is_visible("#sBank") and pg.is_visible("#sAcc") and pg.is_visible("#sTpl") and pg.is_visible("#sDepOn"))
            check("설정: 브랜드 색·순이익·달러·거파 숨김", not pg.is_visible("#sSw") and not pg.is_visible("#sRate") and not pg.is_visible("#sFx") and not pg.is_visible("#sTplYear"))
            pg.fill("#sBank", "오더은행"); pg.click("#mOk"); pg.wait_for_timeout(800)
            check("설정 저장", any("오더은행" in json.dumps(r.get("data", {}), ensure_ascii=False) for r in DB["shop_config"]))
            check("화면 아래 버전 「오더 SIMPLE 1.0」", "오더 SIMPLE 1.0" in pg.inner_text("#appVer"))
            quick_checks(pg, check, DB, "SIMPLE", parcel=False)
        check("상단 「오더혜 문의」 주소", pg.get_attribute("#bAsk", "href") == "https://pf.kakao.com/_xnwteX")
        pg.click("#bUpg"); pg.wait_for_timeout(300)
        body = pg.inner_text(".modal")
        hrefs = [pg.locator(".modal a").nth(i).get_attribute("href") for i in range(pg.locator(".modal a").count())]
        check("업그레이드 창 (BASICS·PRO·새 요금·데모 주소)", "오더 BASICS" in body and "오더 PRO" in body and "월 9,900원" in body and "월 14,900원" in body and "오픈 특가" not in body and "업체전용" in body
              and "https://orderhye.github.io/app/?s=demo-basics" in hrefs and "https://orderhye.github.io/app/?s=demo" in hrefs)
        pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
        pg.click("#bHelp"); pg.wait_for_selector("#helpTabs")
        ht = pg.inner_text("#helpTabs")
        check("새 업데이트 24시간 안 = 사용법이 🆕 업데이트 탭부터", "24시간" in pg.inner_text("#helpBody"))
        pg.click('#helpTabs [data-help="during"]'); pg.wait_for_timeout(150)
        hb = pg.inner_text("#helpBody")
        check("사용법 (라방 중·문의·업그레이드 탭)", "라방 중" in ht and "문의·업그레이드" in ht and "주문 받기" in hb and "월초기화" not in hb)
        pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
        if label == "폰":
            w = pg.evaluate("document.documentElement.scrollWidth")
            check("폰 폭에서 가로 넘침 없음", w <= 392)
            pg.click("#bMore"); pg.wait_for_timeout(300)
            gos = pg.locator(".modal [data-go]").count()
            check("폰 ⋯ 더보기 = 비밀번호 변경·로그아웃 2개", gos == 2)
            pg.keyboard.press("Escape")
        ctx.close()
    b.close()

errs = [e for e in LOG["errors"] if "favicon" not in e and "status of 400" not in e and "/realtime/v1/websocket" not in e]
check("콘솔 오류 없음", not errs)
for e in errs[:5]: print("    오류:", e[:200])
print(f"\n결과: 통과 {len(OK)} · 실패 {len(FAIL)}")
sys.exit(1 if FAIL else 0)
