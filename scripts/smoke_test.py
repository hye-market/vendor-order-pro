#!/usr/bin/env python3
"""타업체 오더 PRO 틀 화면 시험 (가짜 Supabase 서버 + 실제 CDN 파일)
사용: python3 smoke_test.py <업체 폴더(index.html)> <npm 자료 폴더>
"""
import json, os, re, sys, time, uuid
from urllib.parse import urlparse, parse_qs, unquote
from playwright.sync_api import sync_playwright

SHOP_DIR, ASSETS = sys.argv[1], sys.argv[2]
REF = re.search(r"https://([a-z0-9]{20})\.supabase\.co", open(f"{SHOP_DIR}/index.html", encoding="utf-8").read()).group(1)
SUPA = f"https://{REF}.supabase.co"
ORIGIN = "https://shop.test/"
UID = str(uuid.uuid4())
PW_OK = "lo-1234-pin"          # 사장님 4자리 PIN 1234 → 서버로는 이렇게 가야 함
DB = {t: [] for t in ["orders", "trash", "customers", "customer_totals", "memos", "product_costs", "sales_archive", "shop_config", "parcel_customers"]}
LOG = {"auth": [], "rest": [], "external": []}
USER = {"id": UID, "email": "boss@liveorder.local", "user_metadata": {}, "aud": "authenticated", "role": "authenticated"}

def session():
    return {"access_token": "tok", "token_type": "bearer", "expires_in": 3600, "expires_at": int(time.time()) + 3600, "refresh_token": "r", "user": USER}

def fulfill_json(route, body, status=200, headers=None):
    h = {"content-type": "application/json", "access-control-allow-origin": "*", "access-control-allow-headers": "*", "access-control-allow-methods": "*", "access-control-expose-headers": "content-range"}
    h.update(headers or {})
    route.fulfill(status=status, headers=h, body=json.dumps(body))

def match(row, qs):
    for k, v in qs.items():
        if k in ("select", "order", "limit", "offset", "on_conflict", "columns"): continue
        v = v[0]; op, _, val = v.partition(".")
        cell = row.get(k)
        if op == "eq" and str(cell).lower() != val.lower() and str(cell) != val: return False
        if op == "in" and str(cell) not in [x.strip('"') for x in val.strip("()").split(",")]: return False
        if op == "neq" and str(cell) == val: return False
        if op == "gte" and not (str(cell) >= val): return False
        if op == "lt" and not (str(cell) < val): return False
    return True

def supa(route, req):
    u = urlparse(req.url); path = u.path; qs = parse_qs(u.query); m = req.method
    if m == "OPTIONS": return fulfill_json(route, {})
    if path.startswith("/auth/v1/token"):
        b = json.loads(req.post_data or "{}"); LOG["auth"].append(b.get("password"))
        if b.get("password") == PW_OK or b.get("password") == "NewPass99":
            return fulfill_json(route, session())
        return fulfill_json(route, {"error": "invalid_grant", "error_description": "Invalid login credentials", "msg": "Invalid login credentials", "code": "invalid_credentials"}, 400)
    if path.startswith("/auth/v1/user"):
        if m == "PUT":
            b = json.loads(req.post_data or "{}"); USER["user_metadata"].update(b.get("data") or {}); LOG["auth"].append("UPDATE:" + str(b.get("password")))
        return fulfill_json(route, USER)
    if path.startswith("/auth/v1/logout"): return route.fulfill(status=204, headers={"access-control-allow-origin": "*"})
    if path.startswith("/rest/v1/rpc/"):
        fn = path.rsplit("/", 1)[1]; LOG["rest"].append("rpc:" + fn)
        if fn == "storage_usage": return fulfill_json(route, {"db_bytes": 1000000, "orders": len(DB["orders"]), "trash": 0})
        return fulfill_json(route, [])
    t = path.rsplit("/", 1)[1]; LOG["rest"].append(f"{m}:{t}")
    single = "vnd.pgrst.object" in (req.headers.get("accept") or "")
    if t == "members":
        row = {"shop_id": "ztest", "role": "owner", "login_id": "boss"}
        return fulfill_json(route, row if single else [row])
    if t == "shops":
        return fulfill_json(route, [{"id": "ztest", "name": "테스트상점"}])
    rows = DB.setdefault(t, [])
    if m == "GET":
        res = [r for r in rows if match(r, qs)]
        if single: return fulfill_json(route, res[0] if res else None) if res else fulfill_json(route, {"code": "PGRST116", "message": "0 rows"}, 406)
        return fulfill_json(route, res, headers={"content-range": f"0-{max(len(res)-1,0)}/{len(res)}"})
    if m == "POST":
        b = json.loads(req.post_data or "[]"); b = b if isinstance(b, list) else [b]
        pk = {"customers": "name", "customer_totals": "customer_name", "memos": "date", "product_costs": "product", "shop_config": "shop_id"}.get(t, "id")
        out = []
        for r in b:
            r = dict(r); r.setdefault("shop_id", "ztest")
            if pk == "id" and not r.get("id"): r["id"] = str(uuid.uuid4())
            ex = next((x for x in rows if x.get(pk) == r.get(pk)), None)
            if ex: ex.update(r); out.append(ex)
            else: rows.append(r); out.append(r)
        return fulfill_json(route, out, 201)
    if m == "PATCH":
        b = json.loads(req.post_data or "{}"); out = []
        for r in rows:
            if match(r, qs): r.update(b); out.append(r)
        return fulfill_json(route, out)
    if m == "DELETE":
        keep = [r for r in rows if not match(r, qs)]; gone = [r for r in rows if match(r, qs)]; DB[t] = keep
        return fulfill_json(route, gone)
    return fulfill_json(route, [])

CT = {".html": "text/html; charset=utf-8", ".js": "application/javascript", ".css": "text/css", ".woff2": "font/woff2"}
def static(route, path):
    route.fulfill(status=200, headers={"content-type": CT.get(os.path.splitext(path)[1], "application/octet-stream"), "access-control-allow-origin": "*"}, body=open(path, "rb").read())

def router(route):
    req = route.request; url = req.url
    if url.startswith(ORIGIN):
        p = urlparse(url).path.lstrip("/") or "index.html"
        f = os.path.join(SHOP_DIR, p)
        return static(route, f) if os.path.exists(f) else route.fulfill(status=404)
    if url.startswith(SUPA): return supa(route, req)
    if "supabase-js@2.119.2/dist/umd/supabase.js" in url: return static(route, f"{ASSETS}/supabase-supabase-js-2.119.2/package/dist/umd/supabase.js")
    if "xlsx/0.18.5/xlsx.full.min.js" in url: return static(route, f"{ASSETS}/xlsx-0.18.5/package/dist/xlsx.full.min.js")
    if "pretendard@1.3.9/dist/web/variable/" in url:
        return static(route, f"{ASSETS}/pretendard/package/dist/web/variable/" + url.split("/dist/web/variable/")[1])
    LOG["external"].append(url); route.abort()

results = []
def check(name, ok, detail=""):
    results.append((name, bool(ok))); print(("✅" if ok else "❌"), name, detail if not ok else "")

with sync_playwright() as p:
    b = p.chromium.launch()
    for vp, label in [({"width": 1366, "height": 900}, "PC"), ({"width": 390, "height": 844}, "폰")]:
        LOG["auth"].clear(); USER["user_metadata"] = {}
        ctx = b.new_context(viewport=vp, service_workers="block"); page = ctx.new_page()
        console = []; page.on("console", lambda m: console.append(m.type + ": " + m.text)); page.on("pageerror", lambda e: console.append("PAGEERROR: " + str(e)))
        page.route("**/*", router)
        page.goto(ORIGIN); page.wait_for_selector("#lgForm", state="visible")
        if label == "PC":
            check("로그인 제목 = 업체명 오더 PRO", "테스트상점" in page.title() and "PRO" in page.title(), page.title())
            check("로그인 화면 by 혜랑이", page.locator("#lgForm .madeby").inner_text().strip() == "by 혜랑이")
            check("개인정보 링크 = 업체 privacy.html", page.locator("#lgForm .lgpv").get_attribute("href") == "./privacy.html")
            check("폰트 SRI 통과(글꼴 로드)", page.evaluate("document.fonts.check('16px \"Pretendard Variable\"')") or page.evaluate("[...document.styleSheets].some(s=>s.href&&s.href.includes('pretendard'))"))
            # 틀린 비밀번호 5번 → 잠금
            for i in range(5):
                page.fill("#lgId", "boss"); page.fill("#lgPw", "9999"); page.click("#lgBtn"); page.wait_for_timeout(250)
            page.fill("#lgPw", "1234"); page.click("#lgBtn"); page.wait_for_timeout(300)
            check("5번 틀리면 잠금", "잠시 막아" in page.inner_text("#lgErr"), page.inner_text("#lgErr"))
            check("4자리 PIN → lo-9999-pin 으로 전송", LOG["auth"][:1] == ["lo-9999-pin"], LOG["auth"][:2])
            page.evaluate("localStorage.removeItem('lo-login-fail')")
        page.fill("#lgId", "boss"); page.fill("#lgPw", "1234"); page.click("#lgBtn")
        page.wait_for_selector("#app:not(.hide)", timeout=15000); page.wait_for_timeout(1200)
        check(f"[{label}] 로그인 성공·앱 표시", page.is_visible("#app"))
        check(f"[{label}] 비밀번호 안내 띠", page.is_visible("#pwWarn"))
        a = page.locator("#bAsk")
        check(f"[{label}] 혜랑이 문의 버튼(오픈카톡)", a.is_visible() and a.get_attribute("href") == "https://open.kakao.com/o/sGXX5AWi" and a.get_attribute("target") == "_blank" and "문의" in (a.inner_text() or "") )
        check(f"[{label}] 가계부·세무 버튼 없음", page.locator("#bBooks").count() == 0)
        check(f"[{label}] 앱 하단 by 혜랑이", page.locator("footer.pvfoot .madeby").inner_text().strip() == "by 혜랑이")
        check(f"[{label}] 공구 필터 없음", page.locator("#payFilter option[value=group]").count() == 0)
        # 주문 넣기
        if label == "PC":
            page.fill("#fName", "김민수"); page.fill("#fProd", "원피스"); page.fill("#fQty", "2"); page.fill("#fPrice", "15000"); page.press("#fPrice", "Enter")
        else:
            page.fill("#fName", "이영희"); page.fill("#fProd", "가디건"); page.fill("#fPrice", "20000")
            page.click("#fSubmit")
        page.wait_for_timeout(1200)
        check(f"[{label}] 주문 저장", any(o.get("customer_name") == ("김민수" if label == "PC" else "이영희") for o in DB["orders"]), DB["orders"][-1:] )
        body = page.inner_text("#app")
        check(f"[{label}] 주문이 화면에 보임", ("김민수" if label == "PC" else "이영희") in body)
        check(f"[{label}] 묶음 줄에 공구 버튼 없음", page.locator("[data-act=ggroup]").count() == 0)
        check(f"[{label}] 킵 버튼 있음", page.locator("[data-act=gkeep], [data-act=keep]").count() > 0 or "킵" in body)
        check(f"[{label}] 공구 고객 칸 없음", page.locator(".fl-group").count() == 0)
        # 사용법
        page.click("#bHelp"); page.wait_for_timeout(300)
        txt = ""
        for tab in page.locator("[data-help]").all():
            tab.click(); page.wait_for_timeout(80); txt += page.inner_text(".modal")
        check(f"[{label}] 사용법에 공구·가계부·혜마켓 없음", not re.search("공구|가계부|혜마켓|러버블", txt), re.findall(".{0,20}(?:공구|가계부|혜마켓|러버블).{0,20}", txt)[:3])
        check(f"[{label}] 사용법에 비밀번호 안내", "8자 이상" in txt)
        page.keyboard.press("Escape"); page.locator("#mOk").first.click() if page.locator("#mOk").count() else None; page.wait_for_timeout(200)
        if label == "PC":
            # 고객 창: 공구 체크 없음
            page.locator("[data-act=cust]").first.click(); page.wait_for_timeout(300)
            check("고객 창에 공구 체크 없음", page.locator("#cuGroup").count() == 0 and page.locator("#cuKeep").count() == 1)
            page.locator("#mCancel, #mOk").first.click(); page.wait_for_timeout(200)
            # 택배센터
            page.evaluate("document.querySelector('#bParcel').classList.remove('hide')"); page.click("#bParcel"); page.wait_for_timeout(600)
            check("택배센터 열림", "LoIS" in page.inner_text("body") or "송장" in page.inner_text("body"))
            check("택배센터에 혜마켓 문구 없음", "혜마켓" not in page.inner_text("body"))
            page.locator("[data-pact=close]").first.click(); page.wait_for_timeout(200)
            # 비밀번호 변경
            page.click("#bPw"); page.wait_for_timeout(200)
            page.fill("#pwCur", "1234"); page.fill("#pwNew", "short"); page.click("#mOk"); page.wait_for_timeout(150)
            check("짧은 비밀번호 거절", "8자" in page.inner_text("#pwErr"))
            page.fill("#pwNew", "NewPass99"); page.fill("#pwNew2", "NewPass99"); page.click("#mOk"); page.wait_for_timeout(800)
            check("비밀번호 변경 → 서버 반영·띠 사라짐", "UPDATE:NewPass99" in LOG["auth"] and page.locator("#pwWarn").count() == 0, LOG["auth"])
            # 설정 열기
            page.click("#bSettings"); page.wait_for_timeout(300)
            check("설정 창 열림", page.locator("#sName").count() == 1)
            page.keyboard.press("Escape"); page.wait_for_timeout(150)
        else:
            page.click("#bMore"); page.wait_for_timeout(200)
            check("[폰] 더보기에 비밀번호 변경", page.locator("[data-go=bPw]").count() == 1)
        errs = [c for c in console if c.startswith(("error", "PAGEERROR")) and "WebSocket" not in c and "realtime" not in c.lower() and "ERR_FAILED" not in c and not (label == "PC" and "status of 400" in c)]
        csp = [c for c in console if "Content Security Policy" in c and "wss://" not in c]
        check(f"[{label}] 화면 오류 없음", not errs, errs[:5])
        check(f"[{label}] CSP 차단 없음", not csp, csp[:3])
        page.screenshot(path=f"/tmp/shot_{label}.png", full_page=False)
        ctx.close()
    b.close()

ext = sorted(set(u for u in LOG["external"] if "supabase.co" not in u))
check("바깥 주소 호출 없음(가계부 등)", not ext, ext[:5])
print(f"\n통과 {sum(ok for _, ok in results)}/{len(results)}")
sys.exit(0 if all(ok for _, ok in results) else 1)
