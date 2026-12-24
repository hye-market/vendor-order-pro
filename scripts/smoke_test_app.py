#!/usr/bin/env python3
"""오더혜 앱(app/) 시험 — 업체 코드로 basics·PRO 연결 (가짜 Supabase + npm 자료)
사용: python3 smoke_test_app.py <npm 자료 폴더> [크롬 경로]
저장소 전체를 https://hm.test/vendor-order-pro/ 로 띄우고 app/s/*.json 의 실제 등록 정보를 그대로 써요.
"""
import json, os, re, sys, time, uuid
SHOT = os.environ.get("SHOT_DIR")
def shot(pg, name):
    if SHOT: pg.screenshot(path=os.path.join(SHOT, name + ".png"))
from urllib.parse import urlparse, parse_qs
from playwright.sync_api import sync_playwright

ASSETS = sys.argv[1]
CHROME = sys.argv[2] if len(sys.argv) > 2 else None
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
BASE = "https://hm.test/vendor-order-pro/"
APP = BASE + "app/"
UID = str(uuid.uuid4())
USER = {"id": UID, "email": "boss@liveorder.local", "user_metadata": {"pw_ok": True}, "aud": "authenticated", "role": "authenticated"}
DB = {}          # (ref, 표) → 행
REQ = []         # 요청 기록
ERRS = []
OK, FAIL = [], []
SHOPS = {os.path.basename(f)[:-5]: json.load(open(os.path.join(ROOT, "app", "s", f), encoding="utf-8"))
         for f in os.listdir(os.path.join(ROOT, "app", "s")) if f.endswith(".json")}
EXTRA = {"paused-test": dict(SHOPS["tomato"], name="정지시험", paused=True)}
DOWN = {"on": False}   # True면 GitHub(화면 파일·업체 정보)가 끊긴 것처럼
HUB_REF = "pderfthftwkemhyxwrzx"   # 셀러헬퍼식 공용 서버 (loader.js HUB)
HUB_SHOPS = [{"id": "gana", "name": "가나상회", "edition": "pro", "billing": "monthly", "paused": False, "note": None, "paid_until": None,
              "created_at": "2026-12-04T00:00:00Z", "demo": False, "logins": "gana", "last_login": None, "orders": 120, "orders_30d": 40, "last_order_ms": None},
             {"id": "demo-p01", "name": "체험상점", "edition": "pro", "billing": "free", "paused": False, "note": "체험", "paid_until": None,
              "created_at": "2026-12-03T00:00:00Z", "demo": True, "logins": "pro01", "last_login": None, "orders": 72, "orders_30d": 0, "last_order_ms": None}]
ADMIN_CALLS = []
BOOKS = {"rows": []}   # 오더혜 가계부로 보낸 입금
def _adm(name, fn):
    def h(route, body): ADMIN_CALLS.append((name, body)); return jf(route, fn(body))
    return h
def _add(b):
    HUB_SHOPS.insert(0, {"id": b["p_id"], "name": b["p_name"], "edition": b["p_edition"], "billing": b["p_billing"], "paused": False, "note": None,
                         "paid_until": None, "created_at": "2026-12-04T01:00:00Z", "demo": False, "logins": b["p_login"], "last_login": None,
                         "orders": 0, "orders_30d": 0, "last_order_ms": None})
    return {"shop": b["p_id"], "login": b["p_login"]}
def _set(b):
    for x in HUB_SHOPS:
        if x["id"] == b["p_id"]:
            x.update({k: v for k, v in (("name", b.get("p_name")), ("edition", b.get("p_edition")), ("billing", b.get("p_billing")), ("paused", b.get("p_paused")), ("note", b.get("p_note"))) if v is not None})
    return {}
ADMIN_FN = {
    "hub_shops": _adm("hub_shops", lambda b: HUB_SHOPS),
    "hub_usage": _adm("hub_usage", lambda b: {"db_bytes": 20_000_000, "limit_bytes": 524288000, "orders_all": 3000, "orders_hub": 120,
                                              "shops_hub": sum(1 for x in HUB_SHOPS if not x["demo"]), "shops_paused": sum(1 for x in HUB_SHOPS if not x["demo"] and x["paused"]),
                                              "monthly_due": 9900, "last_backup": None}),
    "hub_audit": _adm("hub_audit", lambda b: {"ok": True, "problems": []}),
    "hub_add_shop": _adm("hub_add_shop", _add),
    "hub_set_shop": _adm("hub_set_shop", _set),
    "hub_set_pin": _adm("hub_set_pin", lambda b: "gana"),
    "hub_export": _adm("hub_export", lambda b: {"orders": []}),
}
DEMO = {"ok": True, "exempt": False, "calls": 0, "dev_hdr": set(), "no_hdr": 0}
CRM_CALLS = []
EXEMPT = []   # 데모(홍보용) 24시간: 서버 흉내
DEMO_STATS = [{"id": "basic", "name": "체험상점", "hours": 24, "devices": 5, "active": 3, "today": 2, "last_at": "2026-12-05T08:00:00Z"},
              {"id": "demo", "name": "체험상점", "hours": 24, "devices": 9, "active": 4, "today": 1, "last_at": "2026-12-05T08:00:00Z"}]
ADMIN_FN["hub_demo_stats"] = _adm("hub_demo_stats", lambda b: DEMO_STATS)
ADMIN_FN["hub_demo_set"] = _adm("hub_demo_set", lambda b: DEMO_STATS)
def _ex(b):
    if b.get("p_device"):
        EXEMPT[:] = [x for x in EXEMPT if x["device"] != b["p_device"]]
        if b.get("p_on"): EXEMPT.append({"device": b["p_device"], "label": b.get("p_label") or "", "created_at": "2026-12-05T10:00:00Z"})
    return EXEMPT
ADMIN_FN["hub_demo_exempt"] = _adm("hub_demo_exempt", _ex)
ADMIN_FN["hub_set_trial"] = _adm("hub_set_trial", lambda b: {"id": b["p_id"], "trial_until": b["p_until"]})
DEMO_GET = [{"id": "demo", "name": "체험상점", "kind": "demo", "edition": "pro", "hours": 24, "trial_until": None, "paused": False, "logins": "demo", "orders": 204,
             "cfg": {"storeName": "체험상점", "bank": "토스뱅크", "holder": "누군가", "account": "1002-0000-0000", "shipFee": 0, "template": "{고객}님", "color": "mint"}},
            {"id": "basic", "name": "체험상점", "kind": "demo", "edition": "basics", "hours": 24, "trial_until": None, "paused": False, "logins": "basic", "orders": 72,
             "cfg": {"storeName": "체험상점", "bank": "체험은행", "holder": "체험상점", "account": "123-456-789012", "shipFee": 4000, "template": "{고객}님", "color": "green"}},
            {"id": "demo-p01", "name": "체험상점", "kind": "trial", "edition": "pro", "hours": None, "trial_until": None, "paused": False, "logins": "pro01", "orders": 72, "cfg": {}},
            {"id": "demo-b01", "name": "체험상점", "kind": "trial", "edition": "basics", "hours": None, "trial_until": None, "paused": False, "logins": "basic01", "orders": 75, "cfg": {}}]
ADMIN_FN["hub_demo_get"] = _adm("hub_demo_get", lambda b: DEMO_GET)
ADMIN_FN["hub_demo_cfg"] = _adm("hub_demo_cfg", lambda b: {"changed": len(b["p_ids"])})
ADMIN_FN["hub_demo_reset"] = _adm("hub_demo_reset", lambda b: b["p_id"] + " 초기화 완료")
def _del(b):
    HUB_SHOPS[:] = [x for x in HUB_SHOPS if x["id"] != b["p_id"]]; return {"deleted": b["p_id"]}
ADMIN_FN["hub_delete_shop"] = _adm("hub_delete_shop", _del)
HUBME = {"v": {"shop": "gana", "name": "가나상회", "edition": "pro", "hub": True, "paused": False, "admin": False}}


def check(name, cond):
    (OK if cond else FAIL).append(name); print(("  ✔ " if cond else "  ✘ ") + name)


def jf(route, body, status=200):
    route.fulfill(status=status, headers={"content-type": "application/json", "access-control-allow-origin": "*",
                  "access-control-allow-headers": "*", "access-control-allow-methods": "*",
                  "access-control-expose-headers": "content-range"}, body=json.dumps(body))


def supa(route, req, ref):
    u = urlparse(req.url); path = u.path; qs = parse_qs(u.query); m = req.method
    if m == "OPTIONS": return jf(route, {})
    REQ.append(f"{ref} {m} {path}")
    if path.startswith("/auth/v1/token"):
        pw = json.loads(req.post_data or "{}").get("password")
        if pw in ("goodpass1", "lo-1234-pin", SHOPS["demo-simple"]["open"]["pw"], SHOPS["demo-zero"]["open"]["pw"]):
            return jf(route, {"access_token": "tok", "token_type": "bearer", "expires_in": 3600, "expires_at": int(time.time()) + 3600, "refresh_token": "r", "user": USER})
        return jf(route, {"error": "invalid_grant", "msg": "Invalid login credentials", "code": "invalid_credentials"}, 400)
    if path.startswith("/auth/v1/user"): return jf(route, USER)
    if path.startswith("/auth/v1/logout"): return route.fulfill(status=204, headers={"access-control-allow-origin": "*"})
    if path.startswith("/rest/v1/rpc/"):
        fn = path.rsplit("/", 1)[1]
        if fn == "storage_usage": return jf(route, {"db_bytes": 9_000_000, "orders": 0, "trash": 0})
        if fn == "hub_me": return jf(route, HUBME["v"])
        if fn == "demo_enter":
            DEMO["calls"] += 1; dv = req.headers.get("x-ohye-device")
            if dv: DEMO["dev_hdr"].add(dv)
            if DEMO["exempt"]: return jf(route, {"demo": True, "ok": True, "exempt": True, "hours": 24})
            return jf(route, {"demo": True, "ok": DEMO["ok"], "hours": 24, "left_min": 1385 if DEMO["ok"] else 0})
        if fn == "crm_apply":
            CRM_CALLS.append((ref, json.loads(req.post_data or "{}"))); return jf(route, {"ok": True})
        if fn in ADMIN_FN: return ADMIN_FN[fn](route, json.loads(req.post_data or "{}"))
        if fn == "ohye_books_sync":
            rows = json.loads(req.post_data or "{}").get("p_rows") or []; BOOKS["rows"] = rows
            return jf(route, {"ok": True, "rows": len(rows), "total": sum(r["amount"] for r in rows), "unpaid": 0})
        return jf(route, [] if fn not in ("my_shop", "my_role") else "shop1")
    if ref == HUB_REF and "/rest/v1/" in path and not req.headers.get("x-ohye-device"): DEMO["no_hdr"] += 1
    t = path.split("/rest/v1/")[1]
    rows = DB.setdefault((ref, t), [{"user_id": UID, "shop_id": "shop1", "role": "owner", "login_id": "boss"}] if t == "members" else [])
    single = "vnd.pgrst.object" in (req.headers.get("accept") or "")
    if m in ("GET", "HEAD"):
        out = [r for r in rows if all(str(r.get(k)) == v[0].split(".", 1)[1] for k, v in qs.items() if v[0].startswith("eq.") and k in r)]
        if single: return jf(route, out[0]) if out else jf(route, {"code": "PGRST116"}, 406)
        return jf(route, out)
    if m == "POST":
        b = json.loads(req.post_data or "[]"); b = b if isinstance(b, list) else [b]
        for r in b: r.setdefault("id", str(uuid.uuid4())); rows.append(r)
        return jf(route, b[0] if single else b, 201)
    if m == "PATCH": return jf(route, rows)
    return jf(route, [])


def static(route, f, ctype):
    route.fulfill(status=200, headers={"content-type": ctype, "access-control-allow-origin": "*", "cache-control": "no-cache"}, body=open(f, "rb").read())


def handler(route, req):
    url = req.url; u = urlparse(url)
    m = re.match(r"https://([a-z0-9]{20})\.supabase\.co", url)
    if m: return supa(route, req, m.group(1))
    if url.startswith(OH):
        p = u.path.lstrip("/") or "index.html"
        if p.endswith("/"): p += "index.html"
        f = os.path.join(OH_DIR, p)
        if not os.path.isfile(f): return route.fulfill(status=404, body="")
        return static(route, f, "text/html; charset=utf-8")
    if url.startswith(BASE):
        REQ.append("GET " + u.path)
        if DOWN["on"] and ("/release/" in u.path or "/app/s/" in u.path): return route.abort("internetdisconnected")
        p = u.path[len("/vendor-order-pro/"):] or "index.html"
        if p.endswith("/"): p += "index.html"
        code = re.fullmatch(r"app/s/([a-z0-9-]+)\.json", p)
        if code and code.group(1) in EXTRA: return jf(route, EXTRA[code.group(1)])
        f = os.path.join(ROOT, p)
        if not os.path.isfile(f): return route.fulfill(status=404, body="not found")
        ct = "application/json" if f.endswith(".json") else "application/javascript" if f.endswith(".js") else "text/html; charset=utf-8"
        return static(route, f, ct)
    if "supabase-js@2.119.2/dist/umd/supabase.js" in url:
        return static(route, f"{ASSETS}/supabase-supabase-js-2.119.2/package/dist/umd/supabase.js", "application/javascript")
    if "xlsx/0.18.5/xlsx.full.min.js" in url:
        return static(route, f"{ASSETS}/xlsx-0.18.5/package/dist/xlsx.full.min.js", "application/javascript")
    if "pretendard@1.3.9/dist/web/variable/" in url:
        f = f"{ASSETS}/pretendard/package/dist/web/variable/" + url.split("/dist/web/variable/")[1]
        return static(route, f, "text/css" if f.endswith(".css") else "font/woff2")
    return route.fulfill(status=200, headers={"content-type": "text/css"}, body="")


OH = "https://orderhye.test/"
OH_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_orderhye_test")


def page(ctx):
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: ERRS.append(str(e)))
    pg.on("console", lambda m: m.type == "error" and ERRS.append(m.text))
    return pg


def login(pg):
    pg.wait_for_selector("#lgForm", state="visible", timeout=15000)
    pg.fill("#lgId", "boss"); pg.fill("#lgPw", "goodpass1"); pg.click("#lgBtn")


T = SHOPS["tomato"]; D = SHOPS["demo"]
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME) if CHROME else p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1280, "height": 900}, service_workers="block"); ctx.route("**/*", handler); ctx.add_init_script("try{localStorage.setItem('hm-welcomed','1')}catch(e){}"); ctx.add_init_script("try{sessionStorage.setItem('ck-view','work')}catch(e){}")  # 주문 작업 화면부터 (현황판 첫 화면은 폰 시험에서 확인)

    print("[셀러헬퍼식: 아이디로 로그인 → 업체 자동 연결]")
    pg = page(ctx); pg.goto(APP + "?login=1"); pg.wait_for_selector("#hbForm")
    check("코드 없으면 오더혜 로그인 화면", pg.title() == "오더혜" and pg.is_visible("#hbId"))
    check("📲 로그인 화면 「앱으로 설치」 버튼 + 앱 정보(manifest)", pg.is_visible("#hmInst") and pg.locator("link[rel=manifest]").count() == 1)
    pg.click(".hm-help summary"); pg.wait_for_timeout(150)
    check("로그인 화면 「사용법」 펼치기", "홈 화면에 추가" in pg.inner_text(".hm-help"))
    kd = pg.inner_text(".hm-kind")
    check("로그인 화면: 체험용·데모용 구분 표시", "체험용" in kd and "데모용" in kd and "1시간" in kd)
    pg.goto(APP + "?trial=pro&id=pro03"); pg.wait_for_selector("#hbForm")
    check("체험용 링크(?trial=pro) → 「오더 PRO 체험 로그인」 + 아이디 미리 채움", "체험 로그인" in pg.inner_text(".hm-h") and "PRO" in pg.inner_text(".hm-h") and pg.input_value("#hbId") == "pro03")
    pg.goto(APP + "?login=1"); pg.wait_for_selector("#hbForm")
    check("로그인 화면: 데모 PRO·basics·SIMPLE·ZERO 바로가기", pg.get_attribute(".hm-demo a:nth-child(4)", "href") == "./?s=demo-zero" and pg.get_attribute(".hm-demo a:nth-child(1)", "href") == "./?s=demo" and pg.get_attribute(".hm-demo a:nth-child(2)", "href") == "./?s=demo-basics" and pg.get_attribute(".hm-demo a:nth-child(3)", "href") == "./?s=demo-simple")
    pg.fill("#hbId", "gana"); pg.fill("#hbPw", "9999"); pg.click("#hbBtn"); pg.wait_for_timeout(600)
    check("틀린 비밀번호 안내", "맞지 않아요" in pg.inner_text("#hbErr"))
    pg.fill("#hbPw", "1234"); pg.click("#hbBtn")
    pg.wait_for_selector("#app:not(.hide)", timeout=20000); pg.wait_for_timeout(500)
    pg.focus("#fName"); pg.keyboard.type("dkssud"); check("앱 주소로 열어도 영문 자판 → 한글", pg.input_value("#fName") == "안녕"); pg.fill("#fName", "")
    check("로그인 → 서버가 알려 준 업체·PRO 화면", "가나상회" in pg.title() and "PRO" in pg.title() and not pg.is_visible("#login"))
    # 🆕 업데이트 소식: 24시간 동안 주문 화면이 뜰 때마다 알림 + 사용법 NEW 표시 → 「자세히」 = 사용법 「🆕 업데이트」 탭
    try: pg.wait_for_selector("#ohNews", state="visible", timeout=6000); nb = True
    except Exception: nb = False
    check("🆕 업데이트 알림이 뜸", nb and "업데이트" in pg.inner_text("#ohNews"))
    check("24시간 동안 사용법 버튼에 NEW 표시", pg.locator("#bHelp #ohNewsDot").count() == 1)
    if nb:
        pg.click("#ohNews [data-n=go]"); pg.wait_for_selector("#helpBody", timeout=5000)
        check("「자세히」 → 사용법 「🆕 업데이트」 탭 (24시간 표시 소식)", "24시간" in pg.inner_text("#helpBody") and "🆕 업데이트" in pg.inner_text("#helpTabs"))
        pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
        if pg.locator(".modal").count() and pg.is_visible(".modal"):
            pg.locator(".modal button", has_text="닫기").first.click()
    pg.reload(); pg.wait_for_selector("#app:not(.hide)", timeout=20000); pg.wait_for_timeout(2500)
    check("닫은 알림은 이번엔 다시 안 뜸(같은 창)", pg.locator("#ohNews").count() == 0 and pg.locator("#ohNewsDot").count() == 1)
    pgn = page(ctx); pgn.goto(APP); pgn.wait_for_selector("#app:not(.hide)", timeout=20000)
    try: pgn.wait_for_selector("#ohNews", state="visible", timeout=6000); again = True
    except Exception: again = False
    check("24시간 안에 앱을 새로 열면 알림이 또 뜸", again)
    pgn.evaluate("(() => { const v = JSON.parse(localStorage.getItem('ohye-news-at')); v.at = Date.now() - 25 * 3600000; localStorage.setItem('ohye-news-at', JSON.stringify(v)); })()")
    pgn.close(); pgn = page(ctx); pgn.goto(APP); pgn.wait_for_selector("#app:not(.hide)", timeout=20000); pgn.wait_for_timeout(2500)
    check("24시간이 지나면 알림·NEW 표시 없음", pgn.locator("#ohNews").count() == 0 and pgn.locator("#ohNewsDot").count() == 0)
    pgn.close()
    check("주소에 업체 코드 없음", pg.url.rstrip("/").endswith("/app"))
    check("공용 서버로만 연결", any(x.startswith(HUB_REF + " POST /rest/v1/rpc/hub_me") for x in REQ))
    check("가계부 버튼 주소 그대로(코드 없음)", (pg.get_attribute("#bLedger", "href") or "").endswith("ledger.html"))
    pg.reload(); pg.wait_for_selector("#app:not(.hide)", timeout=20000)
    check("다시 열면 로그인 없이 바로 우리 가게", "가나상회" in pg.title() and not pg.is_visible("#hbForm"))
    shot(pg, "pro_main")
    check("📲 업체 화면에도 앱 정보·아이폰 아이콘 (홈 화면 추가 = 오더혜 아이콘)", pg.locator("link[rel=manifest][href='./manifest.webmanifest']").count() == 1 and pg.locator("link[rel=apple-touch-icon]").count() >= 1)
    check("실제 업체에는 체험·데모 표시 없음", pg.locator("#ohTrial, #ohDemo").count() == 0)
    HUBME["v"] = dict(HUBME["v"], shop="demo-p01", name="체험상점")
    pg.reload(); pg.wait_for_selector("#app:not(.hide)", timeout=20000); pg.wait_for_timeout(1800)
    shot(pg, "trial")
    check("체험용 계정(pro01) → 「체험용」 띠, 24시간 제한 없음", "체험용" in (pg.text_content("#ohTrial") or "") and pg.locator("#ohDemo, #ohEnd").count() == 0)
    import datetime as _dt
    _u = (_dt.date.today() + _dt.timedelta(days=9)).isoformat()
    HUBME["v"] = dict(HUBME["v"], trial=True, trial_until=_u, trial_over=False)
    pg.reload(); pg.wait_for_selector("#app:not(.hide)", timeout=20000); pg.wait_for_timeout(1800)
    check("체험용: 끝나는 날·D-day 표시", f"{int(_u[5:7])}월 {int(_u[8:])}일까지" in (pg.text_content("#ohTrial") or "") and "D-9" in (pg.text_content("#ohTrial") or ""))
    HUBME["v"] = dict(HUBME["v"], trial_until="2026-12-01", trial_over=True)
    pg.reload(); pg.wait_for_selector(".hm-h", timeout=15000)
    shot(pg, "trial_over")
    check("체험 기간 끝 → 「체험 기간이 끝났어요」 + 정식 신청서(데이터 그대로)", "체험 기간이 끝났어요" in pg.inner_text(".hm-h") and "그대로" in pg.inner_text(".hm-card") and pg.is_visible("#hmApply form"))
    pg.fill("#hmApply [name=shop]", "가나상회"); pg.fill("#hmApply [name=name]", "김사장"); pg.fill("#hmApply [name=phone]", "01012345678"); pg.check("#hmApply [name=ok]")
    pg.click("#hmApply button[type=submit]"); pg.wait_for_selector("#hmApply :text('접수됐어요')", timeout=8000)
    c = CRM_CALLS[-1][1] if CRM_CALLS else {}
    check("체험 끝 신청서 → 앱주문관리 신청(정식 PRO·체험 계정 표시)", c.get("p_plan") == "pro" and "demo-p01" in c.get("p_message", "") and c.get("p_phone") == "01012345678")
    HUBME["v"] = dict(HUBME["v"], shop="gana", name="가나상회", trial=False, trial_until=None, trial_over=False)
    pg.reload(); pg.wait_for_selector("#app:not(.hide)", timeout=20000)
    pg2 = page(ctx); pg2.goto(APP + "ledger.html"); pg2.wait_for_timeout(2500)
    check("가계부 주소 직접 → 같은 업체·로그인 유지", "가계부" in pg2.title() and "가나상회" in pg2.title() and pg2.is_visible("#app")); pg2.close()
    HUBME["v"] = dict(HUBME["v"], edition="basics", name="가나상회")
    pg.reload(); pg.wait_for_selector("#fName", state="visible", timeout=20000)
    check("관리자가 basics로 바꾸면 다음 열 때 basics 화면", "가나상회" in pg.title() and "PRO" not in pg.title())
    HUBME["v"] = dict(HUBME["v"], paused=True)
    pg.reload(); pg.wait_for_selector(".hm-h", timeout=15000)
    check("정지하면 「잠시 멈춰 있어요」", "멈춰" in pg.inner_text(".hm-h"))
    HUBME["v"] = dict(HUBME["v"], paused=False, edition="pro")
    pg.evaluate("localStorage.removeItem('orderhye-hub-auth')"); pg.goto(APP + "?login=1"); pg.wait_for_selector("#hbForm")
    check("로그아웃(로그인 기록 없음) → 오더혜 로그인 화면", pg.is_visible("#hbId"))
    HUBME["v"] = {"shop": "hyemarket", "name": "혜마켓", "edition": None, "hub": False, "paused": False, "admin": True}
    pg.fill("#hbId", "hye-market@naver.com"); pg.fill("#hbPw", "1234"); pg.click("#hbBtn"); pg.wait_for_selector(".hm-h")
    check("관리자 계정 → 「관리자 화면 열기」", "관리자" in pg.inner_text(".hm-h") and pg.get_attribute(".hm-btn", "href") == "./admin.html")

    print("[오더혜 관리 (주문관리 + 관리 한 프로그램)]")
    def crm_rows(): return [r.get("data") or {} for r in DB.get(("qiftxoamhjptmxrhnqnd", "crm_customers"), [])]
    def dlg(val=None, yes=True):
        pg2.wait_for_selector("#dlg.on", timeout=5000)
        if val is not None: pg2.fill("#dlgIn", val)
        pg2.click("#dlgYes" if yes else "#dlgNo"); pg2.wait_for_timeout(500)
    pg2 = page(ctx); pg2.goto(APP + "admin.html"); pg2.wait_for_selector("#side", timeout=15000); pg2.wait_for_selector("[data-shop]", timeout=15000)
    check("관리: 앱 로그인 그대로 바로 열림 · 왼쪽 메뉴(주문관리·관리)", "가나상회" in pg2.inner_text("#main") and all(x in pg2.inner_text("#side") for x in ("대시보드", "고객", "앱 업체", "체험상점")))
    check("관리: 메뉴 이름 앞 등록 순서 (1 앱 업체 · 2 고객 · 3 체험상점)", pg2.evaluate("[...document.querySelectorAll('#nav .stp')].map(e=>e.parentElement.dataset.r+e.textContent).sort().join()") == "cust2,shops1,trial3")
    check("관리: 서버 공간·이용료 표시", "3.8%" in pg2.inner_text("#main") and "9,900원" in pg2.inner_text("#main"))
    check("관리: 체험용 계정은 앱 업체 목록에 안 나옴", "pro01" not in pg2.inner_text("#main"))
    # 🆕 새로 바뀐 점: 처음 한 번 아래 알림줄 → 「자세히」 = 사용법 맨 위 → 다시 열면 안 떠요
    check("관리: 새로 바뀐 점 알림줄 한 번 뜸", pg2.is_visible("#newsBar") and "오더혜 관리 3." in pg2.inner_text("#newsBar"))
    pg2.click("#newsMore"); pg2.wait_for_timeout(400)
    check("「자세히」 → 사용법 맨 위 「🆕 새로 바뀐 점」", "새로 바뀐 점" in pg2.inner_text("#main .news") and "AI직원" in pg2.inner_text("#main .news"))
    check("메뉴 「사용법」 옆 NEW (24시간)", "NEW" in pg2.inner_text('#nav a[data-r="help"]'))
    pg2.reload(); pg2.wait_for_selector("#side", timeout=15000); pg2.wait_for_timeout(800)
    check("✕·자세히 누른 뒤 같은 창에선 다시 안 뜸", pg2.query_selector("#newsBar") is None)
    # 24시간 표시: 새 창(같은 기기)에서도 24시간 안에는 다시 보이고, 24시간이 지나면(이미 본 기기) 안 보임
    pgn = page(ctx); pgn.goto(APP + "admin.html"); pgn.wait_for_selector("#side", timeout=15000); pgn.wait_for_timeout(800)
    check("업데이트 24시간 안 새 창: 알림줄 다시 보임", pgn.is_visible("#newsBar") and "시간 표시" in pgn.inner_text("#newsBar")); pgn.close()
    def _old_news(route):
        body = open(os.path.join(ROOT, "app/admin.html"), encoding="utf-8").read()
        body = re.sub(r"ADMIN_NEWS_AT=Date\.parse\('[^']+'\)", "ADMIN_NEWS_AT=Date.now()-25*3600e3", body)
        route.fulfill(status=200, content_type="text/html; charset=utf-8", body=body)
    pgn = page(ctx); pgn.route("**/app/admin.html", _old_news); pgn.goto(APP + "admin.html"); pgn.wait_for_selector("#side", timeout=15000); pgn.wait_for_timeout(800)
    check("업데이트 25시간 뒤 (이미 본 기기): 알림줄·NEW 없음", pgn.query_selector("#newsBar") is None and "NEW" not in pgn.inner_text("#nav")); pgn.close()
    pg2.goto(APP + "admin.html#srv"); pg2.wait_for_timeout(400)
    check("서버·백업: 보안 점검 통과", "보안 점검 통과" in pg2.inner_text("#main"))
    pg2.goto(APP + "admin.html#dash"); pg2.wait_for_selector("#ilf")
    check("주문관리는 따로 로그인 칸 (관리는 그대로)", "주문관리 로그인" in pg2.inner_text("#main"))
    pg2.fill("#ilid", "hye-market"); pg2.fill("#ilpw", "goodpass1"); pg2.click("#ilf button"); pg2.wait_for_selector(".cards", timeout=15000); pg2.wait_for_timeout(1500)
    dash = pg2.inner_text("#main")
    check("사용현황: 앱 아이디 업체 + 예전 주소 업체 함께 (업체 목록 없음 ✕)", "가나상회" in dash and "토마토" in dash and "앱 아이디" in dash and "예전 주소" in dash and "없는 코드" not in dash and "불러오지 못했어요" not in dash)
    check("🧭 현황판: 고객 진행·결제 단계별 건수", pg2.locator(".ckf").count() == 2 and all(x in dash for x in ("고객 진행 현황", "결제 현황", "운영중", "미입금", "결제 지남")))
    shot(pg2, "admin_dash_board")
    pg2.click('[data-ck="status"][data-v="운영중"]'); pg2.wait_for_timeout(500)
    check("🧭 현황판 「운영중」 → 고객 목록이 운영중만", "#cust" in pg2.url and pg2.eval_on_selector("#fs", "e => e.value") == "운영중")
    pg2.goto(APP + "admin.html#dash"); pg2.wait_for_selector(".cards"); pg2.wait_for_timeout(300)
    pg2.click("#helpBtn"); pg2.wait_for_timeout(300)
    check("위쪽 「사용법」 → 합친 사용법", all(x in pg2.inner_text("#main") for x in ("자동 맞추기", "업체 삭제", "체험상점")))
    # 돈 관리: 판매허브 가계부·세무 (같은 주소 iframe · 주문관리 로그인 그대로)
    DB[("qiftxoamhjptmxrhnqnd", "hub_members")] = [{"user_id": UID, "role": "owner", "login_id": "hye-market", "name": "혜", "menus": None}]
    check("왼쪽 메뉴 「오더혜 장부」 가계부·세무", all(x in pg2.inner_text("#side") for x in ("오더혜 장부", "가계부", "세무")))
    sy = [r for r in REQ if r.endswith("/rpc/ohye_books_sync")]
    check("주문관리 입금 → 오더혜 가계부 매출 자동 반영(서버 함수)", len(sy) >= 1)
    br = pg2.evaluate("""(()=>{const c={id:'t9',company:'시험상회',payments:[{id:'p1',date:'2026-12-01',kind:'월정액',method:'계좌이체',amount:9900},{id:'p2',date:'2026-12-02',kind:'월정액',method:'예치금',amount:9900},{id:'p3',date:'2026-12-03',kind:'기본',method:'카드',amount:5000}],deposits:[{id:'d1',date:'2026-11-30',amount:30000},{id:'d2',date:'2026-12-02',amount:-9900}]};return window.ohyeBookRows([c])})()""")
    check("가계부 매출 = 실제 받은 돈만 (예치금 차감 빼고 · 충전은 넣고 · 설치비/카드 구분)", sorted((r["cat"], r["amount"], r["pay"]) for r in br) == sorted([("오더혜 이용료", 9900, "계좌이체"), ("설치비", 5000, "카드"), ("예치금 입금", 30000, "계좌이체")]))
    pg2.click('#nav a[data-r="books"]'); fb = pg2.frame_locator('#emb iframe[data-r="books"]')
    fb.locator("#app:not(.hide)").wait_for(timeout=15000)
    check("가계부: 관리 안에서 로그인 없이 바로 열림", pg2.is_visible('#emb iframe[data-r="books"]') and not pg2.is_visible("#main") and "혜" in fb.locator("#who").inner_text() and "hide" in (fb.locator("#login").get_attribute("class") or ""))
    check("가계부: 안쪽 로그아웃 숨김 (관리 로그아웃 하나)", not fb.locator("header .out").is_visible()); shot(pg2, "admin_books")
    q = [r for r in REQ if r.startswith("qiftxoamhjptmxrhnqnd GET /rest/v1/")]
    check("가계부: 오더혜 전용 장부만 읽음 (혜마켓 ledger·hub_docs 안 읽음)", any("/ohye_ledger" in r for r in q) and not any(r.endswith(("/ledger", "/ledger_fixed", "/hub_docs")) for r in q))
    check("가계부: 오더혜 판매 항목·이름", "오더혜 가계부" in fb.locator("header").inner_text() and "혜마켓" not in fb.locator("body").inner_text())
    n0 = len([r for r in REQ if r.endswith("/rpc/ohye_books_sync")])
    next(f for f in pg2.frames if "hub-books" in f.url).evaluate("go('entry')"); fb.locator('button:has-text("관리 입금 반영")').click(); fb.locator("text=지금 바로 맞추기").click(); pg2.wait_for_timeout(800)
    check("가계부 「관리 입금 반영」 → 관리가 바로 맞춤", len([r for r in REQ if r.endswith("/rpc/ohye_books_sync")]) > n0 and "반영했어요" in fb.locator("#o_body").inner_text())
    pg2.click('#nav a[data-r="tax"]'); ft = pg2.frame_locator('#emb iframe[data-r="tax"]')
    ft.locator("#userBox.userbox").wait_for(timeout=15000)
    check("세무: 관리 안에서 로그인 없이 바로 열림 (관리자)", "관리자" in ft.locator("#userBox").inner_text() and "on" not in (ft.locator("#login").get_attribute("class") or "") and not pg2.is_visible('#emb iframe[data-r="books"]'))
    check("세무: 안쪽 로그아웃 숨김", not ft.locator('#userBox button[onclick="logout()"]').is_visible()); shot(pg2, "admin_tax")
    q = [r for r in REQ if r.startswith("qiftxoamhjptmxrhnqnd GET /rest/v1/")]
    check("세무: 오더혜 전용 장부(ohye_docs)", any("/ohye_docs" in r for r in q) and not any(r.endswith("/hub_docs") for r in q) and "혜마켓" not in ft.locator("body").inner_text())
    ft.locator('a.modebtn[href="./hub-books.html"]').click(); pg2.wait_for_timeout(500)
    check("세무 「📒 가계부 열기」 → 관리의 가계부 메뉴 (다시 안 불러옴)", pg2.url.endswith("#books") and pg2.is_visible('#emb iframe[data-r="books"]') and pg2.locator("#emb iframe").count() == 2)
    pg2.click('#nav a[data-r="dash"]'); pg2.wait_for_timeout(300)
    check("다른 메뉴로 가면 가계부·세무는 숨기고 원래 화면", pg2.is_visible("#main") and not pg2.is_visible("#emb"))
    pb = page(ctx); pb.goto(APP + "hub-books.html"); pb.wait_for_selector("#app:not(.hide)", timeout=15000)
    check("가계부 주소를 바로 열어도 (같은 기기) 로그인 그대로 · 로그아웃 보임", pb.is_visible("header .out")); pb.close()
    pg2.set_viewport_size({"width": 390, "height": 800}); pg2.click('#menuB'); pg2.click('#nav a[data-r="tax"]'); pg2.wait_for_timeout(500)
    bx = pg2.locator("#emb").bounding_box()
    check("폰: 세무가 화면 폭에 맞게 (가로 넘침 없음)", bx and bx["width"] <= 390 and pg2.evaluate("document.documentElement.scrollWidth") <= 390); shot(pg2, "admin_tax_phone")
    pg2.set_viewport_size({"width": 1280, "height": 900})
    pg2.goto(APP + "admin.html#shops"); pg2.wait_for_selector("#af")
    pg2.fill("#aName", "다라옷장"); pg2.fill("#aId", "Dara!"); pg2.click("#aBtn"); pg2.wait_for_timeout(200)
    check("잘못된 업체 코드 거절", "영문 소문자" in pg2.inner_text("#aErr"))
    pg2.fill("#aId", "dara"); pg2.fill("#aPin", "4321"); pg2.click('[data-seg="aEd"] [data-v="pro"]'); pg2.fill("#aPerson", "김다라"); pg2.fill("#aPhone", "01012345678")
    pg2.click("#aBtn"); pg2.wait_for_selector("#addMsg", timeout=8000); pg2.wait_for_timeout(600)
    add = [b for n, b in ADMIN_CALLS if n == "hub_add_shop"]
    check("업체 추가 → 서버에 PRO·월정액·아이디=코드", add and add[-1] == {"p_id": "dara", "p_name": "다라옷장", "p_login": "dara", "p_pin": "4321", "p_edition": "pro", "p_billing": "monthly"})
    check("업체 추가 → 카톡 안내 문구(앱 주소·아이디·비밀번호)", all(x in pg2.inner_text("#addMsg") for x in ("orderhye.github.io/app/", "dara", "4321")))
    dr = [r for r in crm_rows() if r.get("shopCode") == "dara"]
    check("업체 추가 → 주문관리 고객 자동 생성(담당자·전화·PRO 새 요금 14,900원)", dr and dr[-1].get("name") == "김다라" and dr[-1].get("phone") == "010-1234-5678" and dr[-1]["billing"].get("amount") == 14900 and dr[-1].get("edition") == "pro")
    pg2.click("#bMore"); pg2.fill("#aName", "제로가게"); pg2.fill("#aId", "zeroshop"); pg2.fill("#aPin", "4321"); pg2.click('[data-seg="aEd"] [data-v="zero"]'); pg2.click("#aBtn"); pg2.wait_for_timeout(1500)
    add = [b for n, b in ADMIN_CALLS if n == "hub_add_shop"]; zr = [r for r in crm_rows() if r.get("shopCode") == "zeroshop"]
    check("업체 추가: ZERO → 서버 판 zero · 고객 월 1,900원 · 상품 「오더 ZERO」", add[-1].get("p_edition") == "zero" and zr and zr[-1]["billing"].get("amount") == 1900 and zr[-1].get("products") == ["오더 ZERO"] and "ZERO" in pg2.inner_text('[data-shop="zeroshop"]'))
    pg2.click('[data-shop="gana"]'); pg2.wait_for_selector('[data-edit="gana"]'); pg2.click('[data-edit="gana"] [data-seg="pause"] [data-v="true"]')
    pg2.click('[data-edit="gana"] [data-act="save"]'); pg2.wait_for_timeout(900)
    st = [b for n, b in ADMIN_CALLS if n == "hub_set_shop"]
    check("관리 저장 → 서버에 정지", st and st[-1]["p_id"] == "gana" and st[-1]["p_paused"] is True)
    check("목록에 「정지」 표시", "정지" in pg2.inner_text('[data-shop="gana"]'))
    pg2.click('[data-shop="dara"] [data-opencust]'); pg2.wait_for_selector("#mask.on")
    check("고객 창: 앱 상태(관리)·앱 정지 버튼", "앱 정지" in pg2.inner_text("#modal") and "PRO" in pg2.inner_text("#modal"))
    pg2.select_option('#modal [data-f="edition"]', "basics"); pg2.fill('#modal [data-f="company"]', "다라옷장2"); pg2.click("#msv"); pg2.wait_for_timeout(1200)
    st = [b for n, b in ADMIN_CALLS if n == "hub_set_shop" and b.get("p_id") == "dara"]
    check("주문관리에서 판·업체명 바꿈 → 관리(앱 업체)에 자동 반영", st and st[-1].get("p_edition") == "basics" and st[-1].get("p_name") == "다라옷장2")
    def crm_set(): return ((DB.get(("qiftxoamhjptmxrhnqnd", "crm_settings")) or [{}])[-1].get("data") or {})
    pg2.goto(APP + "admin.html#cal"); pg2.wait_for_selector("#calAdd")
    pg2.fill("#caD", "2026-12-20"); pg2.fill("#caT", "세무사 미팅"); pg2.click("#calAdd button"); pg2.wait_for_timeout(700)
    check("캘린더: 내 일정 추가 → 서버(설정)", any(x.get("title") == "세무사 미팅" and x.get("date") == "2026-12-20" for x in crm_set().get("events", [])) and "세무사 미팅" in pg2.inner_text("#main"))
    pg2.fill("#caT", "다라옷장 교육"); pg2.select_option("#caC", label="다라옷장2"); pg2.click("#calAdd button"); pg2.wait_for_timeout(700)
    dr = [r for r in crm_rows() if r.get("shopCode") == "dara"]
    check("캘린더: 고객 일정 추가 → 고객 일정에 저장", dr and any(x.get("title") == "다라옷장 교육" for x in dr[-1].get("schedules", [])))
    pg2.click('tr:has-text("세무사 미팅") [data-evdel]'); dlg(yes=False)
    check("캘린더: 삭제는 한 번 더 확인 (취소하면 그대로)", any(x.get("title") == "세무사 미팅" for x in crm_set().get("events", [])))
    pg2.click('tr:has-text("세무사 미팅") [data-evdel]'); dlg(); pg2.wait_for_timeout(400)
    check("캘린더: 내 일정 삭제", not any(x.get("title") == "세무사 미팅" for x in crm_set().get("events", [])) and "세무사 미팅" not in pg2.inner_text("#main"))
    pg2.click('tr:has-text("다라옷장 교육") [data-evdone]'); pg2.wait_for_timeout(700)
    dr = [r for r in crm_rows() if r.get("shopCode") == "dara"]
    check("캘린더: 고객 일정 완료 표시", any(x.get("title") == "다라옷장 교육" and x.get("done") for x in dr[-1].get("schedules", [])) and "다라옷장 교육" not in pg2.inner_text("#main"))
    shot(pg2, "admin_calendar")
    pg2.goto(APP + "admin.html#trial"); pg2.wait_for_selector('[data-demo="demo"]')
    dc = pg2.inner_text("#main")
    check("체험상점: 데모용 사용 중·끝난 기기", "데모용 PRO" in dc and "데모용 BASIC" in dc and "사용 중 4대" in dc and "끝남 5대" in dc)
    check("체험상점: 데모에 진짜 계좌 → 빨간 안내", "확인 필요" in dc)
    pg2.click('[data-demo="demo"] [data-dact="clear"]'); pg2.wait_for_timeout(150)
    check("기기 기록 지우기는 한 번 더 눌러야", not any(n == "hub_demo_set" for n, _ in ADMIN_CALLS))
    pg2.click('[data-demo="demo"] [data-dact="clear"]'); pg2.wait_for_timeout(600)
    check("기기 기록 지우기 → 서버", any(n == "hub_demo_set" and b.get("p_clear") is True and b.get("p_id") == "demo" for n, b in ADMIN_CALLS))
    pg2.fill('[data-demo="basic"] [data-dh]', "48"); pg2.click('[data-demo="basic"] [data-dact="hours"]'); pg2.wait_for_timeout(600)
    check("데모 시간 바꾸기 → 서버", any(n == "hub_demo_set" and b.get("p_hours") == 48 and b.get("p_id") == "basic" for n, b in ADMIN_CALLS))
    pg2.click('[data-cfgfake="demo"]'); pg2.wait_for_timeout(600)
    cf = [b for n, b in ADMIN_CALLS if n == "hub_demo_cfg"]
    check("체험상점 설정: 「체험용 가짜 계좌로」 → 서버", cf and cf[-1] == {"p_ids": ["demo"], "p_patch": {"bank": "체험은행", "holder": "체험상점", "account": "123-456-789012"}})
    pg2.evaluate("document.querySelector('[data-demo=basic] details').open=true"); pg2.fill('[data-cfg="basic"] [data-c="storeName"]', "봄날상점"); pg2.fill('[data-cfg="basic"] [data-c="shipFee"]', "3500")
    pg2.click('[data-cfgsave="basic"]'); pg2.wait_for_timeout(600)
    cf = [b for n, b in ADMIN_CALLS if n == "hub_demo_cfg"]
    check("체험상점 설정: 상점 이름·택배비 저장", cf and cf[-1]["p_ids"] == ["basic"] and cf[-1]["p_patch"].get("storeName") == "봄날상점" and cf[-1]["p_patch"].get("shipFee") == 3500)
    pg2.fill('#bulk [data-c="account"]', "111-222-333"); pg2.select_option("#bkT", "pro"); pg2.click("#bkGo"); dlg()
    cf = [b for n, b in ADMIN_CALLS if n == "hub_demo_cfg"]
    check("체험용 계정 한 번에 바꾸기(PRO만·계좌만)", cf and cf[-1] == {"p_ids": ["demo-p01"], "p_patch": {"account": "111-222-333"}})
    pg2.click('[data-tr="demo-p01"] [data-tadd="14"]'); tv = pg2.input_value('[data-tr="demo-p01"] [data-tu]')
    pg2.click('[data-tr="demo-p01"] [data-tsave]'); pg2.wait_for_timeout(700)
    tr = [b for n, b in ADMIN_CALLS if n == "hub_set_trial"]
    check("체험용 끝나는 날 「+14일」 → 저장", tr and tr[-1] == {"p_id": "demo-p01", "p_until": tv} and len(tv) == 10)
    pg2.click('[data-tr="demo-b01"] [data-reset]'); dlg()
    check("체험 계정 「초기화」 버튼 → 서버 (명령 복사 없이)", any(n == "hub_demo_reset" and b == {"p_id": "demo-b01"} for n, b in ADMIN_CALLS))
    pg2.click("#bExOn"); pg2.wait_for_timeout(600)
    ex = [b for n, b in ADMIN_CALLS if n == "hub_demo_exempt" and b.get("p_on")]
    check("「이 기기 제한 없이」 → 서버에 이 기기 등록", ex and ex[-1]["p_device"] == pg2.evaluate("localStorage.getItem('ohye-dv')") and "(이 기기)" in pg2.inner_text("#main"))
    check("보낼 링크(제로·베이직·프로 데모/체험용)", all(x in pg2.inner_text("#main") for x in ("?s=demo-zero", "?trial=zero", "?s=demo-basics", "?s=demo", "?trial=basics", "?trial=pro")))
    shot(pg2, "admin_trial")
    # 체험 계정 고르기 → 유형 무료체험 → 체험상점에 이름 (2026-12-24 혜: 「무료」인 채로 zero01 을 줘서 안 나오던 문제)
    def dara(): return [r for r in crm_rows() if r.get("shopCode") == "dara"][-1]
    def reseed(**k):   # 서버에 이미 저장된 고객처럼 바꿔 놓고 다시 열기
        dara().update(k); pg2.reload(); pg2.wait_for_selector('[data-tr="demo-b01"]', timeout=15000); pg2.wait_for_timeout(500)
    def open_dara():
        pg2.goto(APP + "admin.html#cust"); pg2.wait_for_selector("#main [data-open]"); pg2.click('#main tr:has-text("다라옷장2")'); pg2.wait_for_selector("#mask.on")
    def to_trial(): pg2.goto(APP + "admin.html#trial"); pg2.wait_for_selector('[data-tr="demo-b01"]')
    bill = dict(dara()["billing"]); reseed(type="무료", billing=dict(bill, cycle="none")); open_dara()
    pg2.select_option('#modal [data-f="trialAccount"]', "basic01"); pg2.wait_for_timeout(200)
    check("고객 창: 체험 계정 고르면 유형이 무료체험·기간 채움", pg2.input_value('#modal [data-f="type"]') == "무료체험" and len(pg2.input_value('#modal [data-t="end"]')) == 10)
    te = pg2.input_value('#modal [data-t="end"]'); pg2.click("#msv"); pg2.wait_for_timeout(1000); to_trial()
    check("체험상점: 저장하면 그 계정 줄에 고객·끝나는 날", "다라옷장2" in pg2.inner_text('[data-tr="demo-b01"]') and "사용 중" in pg2.inner_text('[data-tr="demo-b01"]') and pg2.input_value('[data-tr="demo-b01"] [data-tu]') == te and dara().get("type") == "무료체험")
    reseed(type="무료", status="운영중")
    check("체험상점: 유형이 「무료」인 채 계정을 준 고객도 알려 줌", "고객 유형이 「무료」" in pg2.inner_text('[data-tr="demo-b01"]')); shot(pg2, "admin_trial_wait")
    pg2.click('[data-tr="demo-b01"] [data-totrial]'); pg2.wait_for_timeout(1000)
    check("체험상점: 「무료체험으로 바꾸기」 한 번 → 사용 중", "사용 중" in pg2.inner_text('[data-tr="demo-b01"]') and dara().get("type") == "무료체험" and dara().get("status") == "체험")
    reseed(type="유료", status="운영중", trialAccount="", billing=bill); open_dara()
    pg2.select_option('#modal [data-f="trialAccount"]', "basic01"); dlg(yes=False); pg2.wait_for_timeout(200)
    check("유료 고객에게 체험 계정: 한 번 확인 (취소하면 유료 그대로)", pg2.input_value('#modal [data-f="type"]') == "유료" and pg2.input_value('#modal [data-f="trialAccount"]') == "")
    pg2.click("#msv"); pg2.wait_for_timeout(900)
    pg2.goto(APP + "admin.html#shops"); pg2.wait_for_selector('[data-shop="dara"]'); pg2.click('[data-shop="dara"]'); pg2.wait_for_selector('[data-edit="dara"]')
    pg2.click('[data-edit="dara"] [data-act="del"]'); dlg("darx")
    check("업체 삭제: 코드가 다르면 안 지움", not any(n == "hub_delete_shop" for n, _ in ADMIN_CALLS))
    if not pg2.is_visible('[data-edit="dara"]'): pg2.click('[data-shop="dara"]')
    pg2.wait_for_selector('[data-edit="dara"]'); pg2.click('[data-edit="dara"] [data-act="del"]')
    with pg2.expect_download() as dl: dlg("dara")
    check("업체 삭제: 지우기 전 데이터 파일 내려받기", "dara" in dl.value.suggested_filename)
    dlg(yes=False); pg2.wait_for_timeout(800)
    check("업체 삭제 → 서버 (코드 확인)", any(n == "hub_delete_shop" and b == {"p_id": "dara", "p_confirm": "dara"} for n, b in ADMIN_CALLS))
    dr = [r for r in crm_rows() if r.get("shopCode") == "dara"]
    check("업체 삭제 → 「남기기」면 주문관리 고객은 해지로", dr and dr[-1].get("status") == "해지" and "dara" not in pg2.inner_text("#main"))
    pg2.goto(APP + "admin.html#cust"); pg2.wait_for_timeout(500)
    pg2.wait_for_timeout(500)
    if pg2.locator("#fq").count():
        from qe_smoke import han_key; h = han_key(pg2, "#fq"); check(f"관리 검색 칸 한/영 키 → 영어, 한 번 더 → 한글 {h}", h == ["hye", "hye혜"])
    if pg2.locator("#fq").count(): pg2.focus("#fq"); pg2.keyboard.type("dkssud"); check("관리 검색 칸도 영문 자판 → 한글", pg2.input_value("#fq") == "안녕"); pg2.fill("#fq", "")
    else: check("관리 검색 칸 찾음", False)
    pg2.set_viewport_size({"width": 390, "height": 800}); pg2.goto(APP + "admin.html#dash"); pg2.wait_for_selector(".cards"); pg2.wait_for_timeout(500)
    check("폰: 메뉴 숨김 → ☰ 로 열림, 가로 넘침 없음", not pg2.is_visible("#side .grp") or pg2.evaluate("document.documentElement.scrollWidth") <= 391)
    pg2.click("#menuB"); pg2.wait_for_timeout(350)
    check("폰: ☰ 메뉴 열림", pg2.is_visible('#side a[data-r="trial"]') and pg2.evaluate("document.documentElement.scrollWidth") <= 391)
    shot(pg2, "admin_phone_menu")
    pg2.goto(APP + "admin.html#shops"); pg2.wait_for_timeout(500)
    check("폰: 앱 업체 화면 넘침 없음", pg2.evaluate("document.documentElement.scrollWidth") <= 391)
    pg2.close()
    pg3 = page(ctx); pg3.goto(BASE + "admin/#pay"); pg3.wait_for_timeout(1500)
    check("예전 앱주문관리 주소 → 합친 관리로 넘어감(#pay 유지)", pg3.url.endswith("/app/admin.html#pay")); pg3.close()
    HUBME["v"] = {"shop": "gana", "name": "가나상회", "edition": "pro", "hub": True, "paused": False, "admin": False}
    pg.click("#hbOut"); pg.wait_for_selector("#hbForm")
    pg.click("a.hm-link"); pg.wait_for_selector("#hmCode")
    check("「업체 코드로 들어가기」 → 기존 업체 코드 화면", pg.is_visible("#hmCode"))

    print("[업체 코드 넣기]")
    check("코드 화면", pg.title() == "오더혜")
    pg.fill("#hmCode", "NO SUCH"); pg.click(".hm-btn"); pg.wait_for_timeout(200)
    check("모양이 틀린 코드 거절", "영문 소문자" in pg.inner_text(".hm-err"))
    pg.fill("#hmCode", "nosuchshop"); pg.click(".hm-btn"); pg.wait_for_selector(".hm-err")
    check("없는 코드 안내", "없어요" in pg.inner_text(".hm-err"))
    pg.fill("#hmCode", "Tomato "); pg.click(".hm-btn")

    print("[ZERO 업체: tomato]")
    n0 = len(REQ)
    pg.wait_for_selector("#lgForm", state="visible", timeout=15000)
    check("ZERO 화면·업체명", "토마토" in pg.title())
    check("주소에 ?s=tomato", pg.url.endswith("/app/?s=tomato"))
    check("「업체 코드 바꾸기」(지금: tomato)", "tomato" in (pg.text_content("#hmSwitch") or ""))
    shot(pg, "vendor_login")
    check("CSP가 업체 서버만 허용", T["ref"] in (pg.get_attribute('meta[http-equiv="Content-Security-Policy"]', "content") or ""))
    login(pg); pg.wait_for_selector("#fQty", state="visible", timeout=15000)
    check("토마토: 고객명 칸 있고 상품·사이즈 칸만 없음 (ZERO)", pg.is_visible("#fName") and not any(pg.is_visible(x) for x in ("#fProd", "#fSize")))
    pg.fill("#fName", "토마토손님"); pg.fill("#fQty", "2"); pg.fill("#fPrice", "15000"); pg.click("#fSubmit"); pg.wait_for_timeout(800)
    check("주문이 토마토 서버에 저장", any(r.get("customer_name") == "토마토손님" and r.get("quantity") == 2 and r.get("unit_price") == 15000 for r in DB.get((T["ref"], "orders"), [])))
    check("다른 업체 서버로는 요청 없음", not any(x.split()[0] not in (T["ref"],) and "/rest/" in x for x in REQ[n0:] if re.match(r"[a-z0-9]{20} ", x)))
    check("로그인 보관 이름 = 예전 주소와 같음", pg.evaluate(f"!!localStorage.getItem('sb-{T['ref']}-auth-token')"))
    check("PRO 안내 창에 새 가격 (월 14,900원 · 오픈 특가 없음)", (pg.click("#bUpg"), pg.wait_for_timeout(300), "월 14,900원" in pg.inner_text(".modal") and "특가" not in pg.inner_text(".modal"))[2])
    pg.keyboard.press("Escape")
    pg2 = page(ctx); pg2.goto(APP + "ledger.html"); pg2.wait_for_selector(".hm-h")
    check("basics 가계부 → 「PRO 기능」 안내", "PRO" in pg2.inner_text(".hm-h")); pg2.close()
    pg2 = page(ctx); pg2.goto(APP + "privacy.html"); pg2.wait_for_load_state("networkidle")
    check("개인정보 안내 = 토마토", "토마토" in pg2.inner_text("body")); pg2.close()
    pg.reload(); pg.wait_for_selector("#fQty", state="visible", timeout=15000)
    check("새로고침해도 로그인·업체 유지", "토마토" in pg.title())
    DOWN["on"] = True; pg.reload(); pg.wait_for_selector("#fQty", state="visible", timeout=20000)
    check("GitHub가 끊겨도 기기 보관본으로 열림", "토마토" in pg.title())
    DOWN["on"] = False

    print("[PRO 업체: demo]")
    pg.goto(APP + "?s=demo"); pg.wait_for_selector("#lgForm", state="visible", timeout=15000); pg.wait_for_timeout(400)
    shot(pg, "demo_login")
    check("데모 로그인 화면: 「데모용」 표시(1시간)", "데모용" in (pg.text_content("#ohLgDemo") or "") and "1시간" in (pg.text_content("#ohLgDemo") or ""))
    login(pg)
    pg.wait_for_selector("#app:not(.hide)", timeout=20000); pg.wait_for_timeout(800)
    check("데모: 로그인 뒤 서버에 기기 등록(demo_enter, 기기 번호 함께)", DEMO["calls"] >= 1 and len(DEMO["dev_hdr"]) == 1)
    check("데모: 남은 시간 띠 「데모용 · 23시간 5분」", "데모용" in (pg.text_content("#ohDemo") or "") and "23시간" in (pg.text_content("#ohDemo") or ""))
    nh = DEMO["no_hdr"]; shot(pg, "demo_pill")
    check("PRO 화면·업체명", "체험상점" in pg.title() and "PRO" in pg.title())
    check("PRO 가계부 버튼", pg.is_visible("#bLedger"))
    check("PRO 로그인 보관 이름(체험 전용)", pg.evaluate("!!localStorage.getItem('demo-vendor-pro-auth')"))
    pg2 = page(ctx); pg2.goto(APP + "ledger.html"); pg2.wait_for_timeout(2500)
    check("가계부 새 창(주소 직접)도 같은 로그인 · 로그인 칸 안 보임", "가계부" in pg2.title() and "체험상점" in pg2.title() and not pg2.is_visible("#hmCode") and not pg2.is_visible("#login") and pg2.is_visible("#app")); pg2.close()
    check("가계부 버튼 주소에 업체 코드", (pg.get_attribute("#bLedger", "href") or "").endswith("ledger.html?s=demo"))
    pg.click("#bLedger"); pg.wait_for_selector("#ledgerLayer iframe", timeout=5000)
    fr = pg.frame_locator("#ledgerLayer iframe"); fr.locator("#app").wait_for(state="visible", timeout=15000)
    check("가계부 버튼 → 오더 화면 안에서 바로 열림(로그인 칸 없음)", fr.locator("#app").is_visible() and not fr.locator("#login").is_visible())
    fr.locator("a.out").click(); pg.wait_for_timeout(500)
    check("「← 오더 PRO」 → 가계부 닫힘, 오더 그대로", pg.locator("#ledgerLayer").count() == 0 and pg.is_visible("#bLedger"))
    pg.click("#bLedger"); pg.wait_for_selector("#ledgerLayer iframe"); pg.go_back(); pg.wait_for_timeout(500)
    check("폰 뒤로가기 → 가계부 닫힘", pg.locator("#ledgerLayer").count() == 0 and "?s=demo" in pg.url)
    pg3 = page(ctx); pg3.goto(BASE + "index.html"); pg3.wait_for_timeout(300); pg3.close()
    n = len(REQ); pg.evaluate("document.dispatchEvent(new Event('visibilitychange'))"); pg.wait_for_timeout(9500)
    check("새 버전 확인 = 실제 PRO 틀과 비교", any("/vendor-order-pro/release/pro/index.html" in x for x in REQ[n - 50:]))
    check("PRO 사용법에 「앱 주소·로그인」", "앱 주소·로그인" in pg.content())
    check("데모: 서버 요청마다 같은 기기 번호", DEMO["no_hdr"] == nh and len(DEMO["dev_hdr"]) == 1)
    DEMO["ok"] = False; pg.reload(); pg.wait_for_selector("#lgForm, #app", timeout=20000); pg.wait_for_timeout(2500)
    check("데모 24시간 끝 → 「데모 시간이 끝났어요」 + 무료체험 신청·문의", pg.is_visible("#ohEnd") and "끝났어요" in pg.inner_text("#ohEnd") and "무료체험 신청" in pg.inner_text("#ohEnd"))
    shot(pg, "demo_end")
    check("데모 끝 화면 안에 바로 체험 신청서", pg.is_visible("#ohEnd form") and "무료체험" in pg.inner_text("#ohEnd"))
    pg.fill("#ohEnd [name=shop]", "다나옷장"); pg.fill("#ohEnd [name=name]", "이사장"); pg.fill("#ohEnd [name=phone]", "010-2222-3333"); pg.check("#ohEnd [name=ok]")
    pg.click("#ohEnd button[type=submit]"); pg.wait_for_timeout(1500)
    c = CRM_CALLS[-1] if CRM_CALLS else (None, {})
    check("데모 끝 신청서 → 앱주문관리(무료체험, PRO 데모 끝 표시)", c[0] == "qiftxoamhjptmxrhnqnd" and c[1].get("p_plan") == "trial" and "app-demo-end:pro" == c[1].get("p_page") and "접수됐어요" in pg.inner_text("#ohEnd"))
    pg.click("#ohOut"); pg.wait_for_selector("#lgForm", state="visible", timeout=15000)
    login(pg); pg.wait_for_timeout(2500)
    check("다시 로그인해도 데모는 계속 막힘", pg.is_visible("#ohEnd") and len(DEMO["dev_hdr"]) == 1)
    DEMO["ok"] = True
    DEMO["exempt"] = True; pg.reload(); pg.wait_for_timeout(2500)
    if pg.is_visible("#lgForm"): login(pg)   # 데모가 끝난 동안 앱이 로그인을 풀어 둬요
    pg.wait_for_selector("#app:not(.hide)", timeout=20000); pg.wait_for_timeout(1500)
    check("혜 기기(제한 없음) → 「관리자 기기 · 시간 제한 없음」", "관리자 기기" in (pg.text_content("#ohDemo") or "") and not pg.is_visible("#ohEnd"))
    DEMO["exempt"] = False
    pg.click("#ohPillApply"); pg.wait_for_selector("#ohPf form")
    check("데모 띠 「무료체험 신청」 → 그 자리에서 신청서", pg.is_visible("#ohPf form")); pg.click("#ohPfX")

    print("[basics 데모]")
    pg.goto(APP + "?s=demo-basics"); pg.wait_for_selector("#lgForm", state="visible", timeout=15000); pg.wait_for_timeout(400)
    check("basics 데모 로그인 화면: 「데모용」 표시", "데모용" in (pg.text_content("#ohLgDemo") or ""))
    login(pg); pg.wait_for_selector("#fName", state="visible", timeout=15000); pg.wait_for_timeout(1200)
    check("basics 데모: 남은 시간 띠", "데모용" in (pg.text_content("#ohDemo") or ""))

    print("[SIMPLE 데모]")
    pg.goto(APP + "?s=demo-simple"); pg.wait_for_selector("#fName", state="visible", timeout=15000); pg.wait_for_timeout(1200)
    check("SIMPLE 데모: 로그인 없이 바로 주문 화면 (데모 아이디 자동)", pg.is_visible("#fName") and not pg.is_visible("#lgForm"))
    check("SIMPLE 데모: SIMPLE 화면(release/simple) + 남은 시간 띠", "SIMPLE" in pg.inner_text("#brandName") and "데모용" in (pg.text_content("#ohDemo") or "")
          and not pg.is_visible("#statement") and not pg.is_visible("#costPanel"))

    print("[ZERO 데모]")
    pg.goto(APP + "?s=demo-zero"); pg.wait_for_selector("#app:not(.hide) #fQty", state="visible", timeout=15000); pg.wait_for_timeout(1200)
    check("ZERO 데모: 로그인 없이 바로 · 상품·사이즈 칸만 없는 화면(release/zero) + 남은 시간 띠", "ZERO" in pg.inner_text("#brandName") and pg.is_visible("#fName") and not any(pg.is_visible(x) for x in ("#fProd", "#fSize")) and "데모용" in (pg.text_content("#ohDemo") or ""))
    pg.click("#ohPillApply"); pg.wait_for_selector("#ohPf form")
    check("ZERO 데모 신청서: 무료체험 · 바로 정식 ZERO", "바로 정식 ZERO" in pg.inner_text("#ohPf form")); pg.click("#ohPfX")

    check("ZERO 데모는 SIMPLE 데모와 다른 아이디·로그인 자리 (주문이 섞이지 않게)", SHOPS["demo-zero"]["open"]["id"] != SHOPS["demo-simple"]["open"]["id"] and SHOPS["demo-zero"]["authKey"] != SHOPS["demo-simple"]["authKey"])

    print("[정지 · 업체 바꾸기]")
    pg.goto(APP + "?s=paused-test"); pg.wait_for_selector(".hm-h")
    check("정지 업체 → 「잠시 멈춰 있어요」", "멈춰" in pg.inner_text(".hm-h"))
    pg.click(".hm-link"); pg.wait_for_selector("#hmCode")
    check("업체 코드 바꾸기 → 코드 화면", pg.is_visible("#hmCode"))
    ctx.close()

    print("[새 주소 orderhye]")
    import subprocess
    subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "build_orderhye.py"), OH_DIR, "--base=" + BASE], check=True, capture_output=True)
    ctx = b.new_context(viewport={"width": 1280, "height": 900}, service_workers="block"); ctx.route("**/*", handler); ctx.add_init_script("try{localStorage.setItem('hm-welcomed','1')}catch(e){}"); ctx.add_init_script("try{sessionStorage.setItem('ck-view','work')}catch(e){}")  # 주문 작업 화면부터 (현황판 첫 화면은 폰 시험에서 확인)
    pg = page(ctx); pg.goto(OH + "?s=loveyourlook")
    pg.wait_for_selector("#lgForm", state="visible", timeout=15000)
    check("새 주소 첫 화면 → 앱(?s= 유지)", pg.url.startswith(OH + "app/") and "러브유어룩" in pg.title())
    login(pg); pg.wait_for_selector("#fName", state="visible", timeout=15000)
    L = SHOPS["loveyourlook"]["ref"]
    pg.fill("#fName", "새주소손님"); pg.fill("#fProd", "가방"); pg.fill("#fPrice", "9000"); pg.click("#fSubmit"); pg.wait_for_timeout(800)
    check("새 주소에서 주문 저장(업체 서버)", any(r.get("customer_name") == "새주소손님" for r in DB.get((L, "orders"), [])))
    pg.goto(OH + "app/?s=demo"); login(pg); pg.wait_for_selector("#app:not(.hide)", timeout=20000)
    n = len(REQ); pg.evaluate("document.dispatchEvent(new Event('visibilitychange'))"); pg.wait_for_timeout(9500)
    check("새 주소 PRO 새 버전 확인(다른 주소 허용)", any("/vendor-order-pro/release/pro/index.html" in x for x in REQ[n:]))
    pg2 = page(ctx); pg2.goto(OH + "app/ledger.html?s=demo"); pg2.wait_for_timeout(2500)
    check("새 주소 가계부", "가계부" in pg2.title()); pg2.close()
    ctx.close()
    import shutil; shutil.rmtree(OH_DIR, ignore_errors=True)

    print("[폰]")
    ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, service_workers="block"); ctx.route("**/*", handler); ctx.add_init_script("try{localStorage.setItem('hm-welcomed','1')}catch(e){}")
    pg = page(ctx); pg.goto(APP + "?login=1"); pg.wait_for_selector("#hbForm")
    shot(pg, "hub_login_phone")
    check("폰 로그인 화면 가로 넘침 없음", pg.evaluate("document.documentElement.scrollWidth") <= 391)
    pg.goto(APP + "?code=1"); pg.wait_for_selector("#hmCode")
    check("폰 코드 화면 가로 넘침 없음", pg.evaluate("document.documentElement.scrollWidth") <= 391)
    pg.goto(APP + "?s=jjinune"); login(pg); pg.wait_for_selector("#ckBoard .ck-flow", state="visible", timeout=15000)
    check("폰 basics 첫 화면 = 📊 현황판 (주문 입력은 「✏️ 주문 작업」 뒤)", pg.is_visible("#ckTabs") and not pg.is_visible("#fName"))
    pg.click("#ckTabs [data-ckv=work]"); pg.wait_for_selector("#fName", state="visible", timeout=5000)
    check("폰 basics(찌누네) 열림", "찌누네" in pg.title() and pg.evaluate("document.documentElement.scrollWidth") <= 391); shot(pg, "basics_phone")
    ctx.close()

    # 입력칸 누를 때 저절로 확대 막기: 아이폰·아이패드만 maximum-scale=1, 안드로이드는 손가락 확대 그대로
    VP = "document.querySelector('meta[name=viewport]').content"
    for kind, ua, touch, want in (
            ("아이폰", "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1", True, True),
            ("아이패드", "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Safari/605.1.15", True, True),
            ("맥 컴퓨터", "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Safari/605.1.15", False, False),
            ("안드로이드", "Mozilla/5.0 (Linux; Android 14; SM-S921N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36", True, False)):
        ctx = b.new_context(viewport={"width": 820 if kind == "아이패드" else 390, "height": 1000}, user_agent=ua, is_mobile=kind != "아이패드", has_touch=touch, service_workers="block"); ctx.route("**/*", handler); ctx.add_init_script("try{localStorage.setItem('hm-welcomed','1')}catch(e){}")
        if touch: ctx.add_init_script("Object.defineProperty(Navigator.prototype,'maxTouchPoints',{get:()=>5})")   # 실제 아이폰·아이패드 = 손가락 5개
        pg = page(ctx); pg.goto(APP + "?login=1"); pg.wait_for_selector("#hbForm")
        a = pg.evaluate(VP)
        pg.goto(APP + "?s=jjinune"); login(pg); pg.wait_for_selector("#metrics .metric", state="visible", timeout=15000)
        c = pg.evaluate(VP)
        if kind == "아이폰":   # 엑셀 도구는 주문 화면이 뜬 뒤 받아도 업체 주소(loader)로 열면 잘 들어와야 해요
            # (wait_for_function 은 화면 보안 규칙(CSP)에 막혀 바로 실패해요 → 0.25초마다 직접 확인, 최대 8초)
            xl = False
            for _ in range(32):
                if pg.evaluate("!!(window.XLSX && window.XLSX.utils)"): xl = True; break
                pg.wait_for_timeout(250)
            check("엑셀 도구 나중에 받기(주문 화면 뜬 뒤) → 업체 주소에서도 준비됨", xl)
        got = ("maximum-scale=1" in a) and ("maximum-scale=1" in c)
        none = ("maximum-scale" not in a) and ("maximum-scale" not in c)
        check(f"{kind}: 입력칸 저절로 확대 {'막음' if want else '원래 없음(손가락 확대 그대로)'}", got if want else none)
        if not (got if want else none): print("    viewport:", a, "/", c)
        ctx.close()
    b.close()

errs = [e for e in ERRS if "status of 400" not in e and "/realtime/v1/websocket" not in e and "favicon" not in e and "status of 404" not in e and "ERR_INTERNET_DISCONNECTED" not in e]
CSP = [e for e in ERRS if "Content Security Policy" in e]
check("보안 규칙(CSP) 위반 없음", not CSP)
check("콘솔 오류 없음", not errs)
for e in errs[:6]: print("    오류:", e[:220])
print(f"\n결과: 통과 {len(OK)} · 실패 {len(FAIL)}")
sys.exit(1 if FAIL else 0)
