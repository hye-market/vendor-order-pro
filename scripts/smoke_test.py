#!/usr/bin/env python3
"""타업체 오더 PRO 틀 화면 시험 (가짜 Supabase 서버 + 실제 CDN 파일)
사용: python3 smoke_test.py <업체 폴더(index.html)> <npm 자료 폴더>
"""
import json, os, re, sys, time, uuid
from urllib.parse import urlparse, parse_qs, unquote
from playwright.sync_api import sync_playwright
from qe_smoke import quick_checks   # ⚡ 빠른 입력 · ⏹ 방송 마감 (2026-12-16)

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
        if op == "lte" and not (str(cell) <= val): return False
        if op == "gt" and not (float(cell or 0) > float(val)): return False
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
        if fn in ("ledger_order_sales", "ledger_order_unpaid"):
            b = json.loads(req.post_data or "{}"); agg = {}; unpaid = 0
            for o in DB["orders"]:
                d = "20" + o.get("date", ""); 
                if not (b["p_from"] <= d <= b["p_to"]): continue
                v = int(o.get("quantity") or 1) * int(o.get("unit_price") or 0)
                if o.get("is_paid") or o.get("is_card"):
                    k = (d, "카드" if o.get("is_card") else "계좌이체"); a = agg.setdefault(k, [0, 0]); a[0] += v; a[1] += 1
                else: unpaid += v
            if fn == "ledger_order_unpaid": return fulfill_json(route, unpaid)
            return fulfill_json(route, [{"d": k[0], "pay": k[1], "amount": v[0], "n": v[1]} for k, v in sorted(agg.items())])
        if fn == "storage_usage": return fulfill_json(route, {"db_bytes": 1000000, "orders": len(DB["orders"]), "trash": 0})
        return fulfill_json(route, [])
    t = path.rsplit("/", 1)[1]; LOG["rest"].append(f"{m}:{t}" + (":delta" if "updated_at" in qs else "") + (":ids" if qs.get("select") == ["id"] and m == "GET" else ""))
    single = "vnd.pgrst.object" in (req.headers.get("accept") or "")
    if t == "members":
        row = {"shop_id": "ztest", "role": "owner", "login_id": "boss"}
        return fulfill_json(route, row if single else [row])
    if t == "shops":
        return fulfill_json(route, [{"id": "ztest", "name": "테스트상점"}])
    rows = DB.setdefault(t, [])
    if m == "HEAD":   # 개수만 (바뀐 주문만 받기 — 지운 주문 확인)
        n = len([r for r in rows if match(r, qs)])
        return route.fulfill(status=200, headers={"content-range": f"*/{n}", "access-control-allow-origin": "*", "access-control-expose-headers": "content-range"}, body="")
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
            if t == "orders": r["updated_at"] = int(time.time() * 1000)
            if pk == "id" and not r.get("id"): r["id"] = str(uuid.uuid4())
            ex = next((x for x in rows if x.get(pk) == r.get(pk)), None)
            if ex: ex.update(r); out.append(ex)
            else: rows.append(r); out.append(r)
        return fulfill_json(route, out[0] if single and out else out, 201)
    if m == "PATCH":
        b = json.loads(req.post_data or "{}"); out = []
        for r in rows:
            if match(r, qs):
                r.update(b); out.append(r)
                if t == "orders": r["updated_at"] = int(time.time() * 1000)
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
        if p.startswith("icons/") and not os.path.exists(f):   # 로고 그림 — 실제로는 app/icons/ (입구와 같은 주소)
            f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app", p)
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
        ctx.route("**/*", router)
        page.goto(ORIGIN); page.wait_for_selector("#lgForm", state="visible")
        if label == "PC":
            check("로그인 제목 = 업체명 오더 PRO", "상점" in page.title() and "PRO" in page.title(), page.title())
            check("로그인 화면 by 오더혜", page.locator("#lgForm .madeby").inner_text().strip() == "by 오더혜")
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
        if True:   # 폰·태블릿·컴퓨터 첫 화면 = 📊 현황판 → 「✏️ 주문 작업」 (12-15 혜 요청)
            check(f"[{label}] 첫 화면은 현황판 (주문 입력 숨김)", page.is_visible("#ckTabs") and page.is_visible("#metrics .ck-flow") and not page.is_visible("#formCard"))
            page.click("#metrics [data-v=unpaid]"); page.wait_for_timeout(500)
            check(f"[{label}] 현황판 칸 → 주문 작업 화면 + 그 고객만", page.is_visible("#formCard") and page.evaluate("document.body.classList.contains('ck-work')") and page.locator("#metrics .ck-st.on").count() == 1)
            page.select_option("#payFilter", ""); page.wait_for_timeout(300)
            if label == "PC":   # ↩ 반품·교환·불량 판 · 주문 현황 최근 30일 (12-15 혜 요청)
                page.click("#ckTabs [data-ckv=home]"); page.wait_for_timeout(300)
                check("[PC] 현황판에 ↩ 반품·교환·불량 판", page.is_visible("#ckRx .rx-card"))
                page.click("#metrics [data-act=ckrange][data-v='30']"); page.wait_for_timeout(500)
                check("[PC] 주문 현황 최근 30일 칸", page.is_visible("#metrics .pb-grid") and page.locator("#metrics .pb-it").count() >= 8)
                page.click("#metrics [data-act=ckrange][data-v=today]"); page.wait_for_timeout(300)
                page.click("#ckTabs [data-ckv=work]"); page.wait_for_timeout(300)
        if True:   # 📒 손익관리 (12-15 혜 결정 「업체 PRO에도 같이」)
            page.click("#bPl"); page.wait_for_timeout(600)
            ok = page.is_visible("#plRoot") and "예상 영업이익" in page.inner_text("#plBody")
            if ok:
                page.click("#plRoot [data-plt=margin]"); page.wait_for_timeout(300); ok = "업체(매입처) 기본 마진" in page.inner_text("#plBody")
                page.click("#plRoot [data-plt=settle]"); page.wait_for_timeout(300); ok = ok and "채널별 정산 상태" in page.inner_text("#plBody")
                ok = ok and page.evaluate("document.querySelector('#plRoot').scrollWidth <= innerWidth + 2") and page.evaluate("getComputedStyle(document.querySelector('#plRoot')).position") == "fixed"
                page.click("#plRoot [data-pl=close]"); page.wait_for_timeout(200)
            check(f"[{label}] 📒 손익관리 열림 (대시보드·마진·정산 탭, 화면 덮기)", ok and not page.is_visible("#plRoot"))
        check(f"[{label}] 비밀번호 안내 띠", page.is_visible("#pwWarn"))
        a = page.locator("#bAsk")
        check(f"[{label}] 오더혜 문의 버튼(카카오톡 채널)", a.is_visible() and a.get_attribute("href") == "https://pf.kakao.com/_xnwteX" and a.get_attribute("target") == "_blank" and "문의" in (a.inner_text() or "") )
        check(f"[{label}] 가계부·세무 버튼 없음", page.locator("#bBooks").count() == 0)
        check(f"[{label}] 앱 하단 by 오더혜", page.locator("footer.pvfoot .madeby").inner_text().strip() == "by 오더혜")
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
        if label == "PC":
            # 바뀐 주문만 받기: 다른 기기에서 넣고·고치고·지운 주문이 「바뀐 것만」 받아서 맞춰져요
            back = """() => { Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'hidden' }); document.dispatchEvent(new Event('visibilitychange'));
              const real = Date.now; Date.now = () => real() + 120000;
              Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'visible' }); document.dispatchEvent(new Event('visibilitychange'));
              setTimeout(() => { Date.now = real; }, 3000); }"""
            today = DB["orders"][-1]["date"]
            DB["orders"].append({"id": str(uuid.uuid4()), "shop_id": "ztest", "date": today, "customer_name": "다른기기손님", "product_number": "니트", "size": "", "quantity": 1,
                                 "unit_price": 9000, "is_paid": False, "is_card": False, "created_at": int(time.time() * 1000), "channel": "", "ship": 0, "updated_at": int(time.time() * 1000)})
            n0 = len(LOG["rest"]); page.evaluate(back); page.wait_for_timeout(1500)
            got = LOG["rest"][n0:]
            check("바뀐 주문만 받기: 다른 기기 주문이 보임", "다른기기손님" in page.inner_text("#app"), got)
            check("바뀐 주문만 받기: 전체가 아니라 바뀐 것만 요청", "GET:orders:delta" in got and "GET:orders" not in got, got)
            DB["orders"] = [o for o in DB["orders"] if o["customer_name"] != "다른기기손님"]
            n0 = len(LOG["rest"]); page.evaluate(back); page.wait_for_timeout(1500)
            got = LOG["rest"][n0:]
            check("바뀐 주문만 받기: 다른 기기에서 지운 주문이 사라짐", "다른기기손님" not in page.inner_text("#app") and "GET:orders:ids" in got, got)
            # 고객 정산서 「카톡용 복사」 = 보고 있는 날짜 주문만 (같은 달 다른 날 주문은 빠짐, 2026-12-11)
            other = today[:-2] + ("02" if today[-2:] == "01" else "01")
            DB["orders"].append({"id": str(uuid.uuid4()), "shop_id": "ztest", "date": other, "customer_name": "김민수", "product_number": "지난날상품", "size": "", "quantity": 1,
                                 "unit_price": 7000, "is_paid": False, "is_card": False, "created_at": int(time.time() * 1000), "channel": "", "ship": 0, "updated_at": int(time.time() * 1000)})
            page.evaluate(back); page.wait_for_timeout(1500)
            page.evaluate("() => { window.__clip = ''; navigator.clipboard.writeText = (t) => { window.__clip = t; return Promise.resolve(); }; }")
            page.select_option("#stSel", "김민수"); page.wait_for_timeout(300)
            page.click("[data-act=stcopy]"); page.wait_for_timeout(300)
            clip = page.evaluate("window.__clip")
            check("고객 정산서 카톡용 복사: 그날 주문만", "원피스" in clip and "지난날상품" not in clip and today in clip, clip)
            check("고객 정산서: 제목 옆 「📅 날짜 주문만」", f"{today} 주문만" in page.inner_text("#statement"), page.inner_text("#statement"))
            page.click("#bAllDates"); page.wait_for_timeout(400)
            page.click("[data-act=stcopy]"); page.wait_for_timeout(300)
            clip = page.evaluate("window.__clip")
            check("고객 정산서: 「전체 날짜」면 다른 날 주문도", "원피스" in clip and "지난날상품" in clip, clip)
            page.click("#bAllDates"); page.wait_for_timeout(300)
            DB["orders"] = [o for o in DB["orders"] if o["product_number"] != "지난날상품"]
            page.evaluate(back); page.wait_for_timeout(1500)
        check(f"[{label}] 묶음 줄에 공구 버튼 없음", page.locator("[data-act=ggroup]").count() == 0)
        check(f"[{label}] 킵 버튼 있음", page.locator("[data-act=gkeep], [data-act=keep]").count() > 0 or "킵" in body)
        check(f"[{label}] 공구 고객 칸 없음", page.locator(".fl-group").count() == 0)
        dif = page.locator(".fl-dif")
        check(f"[{label}] 입금 차액 고객 칸: 비어도 「데이터 없음」 표시", dif.count() == 1 and "데이터 없음" in dif.text_content(), dif.all_text_contents())
        check(f"[{label}] 출고 필터에 📦 보관 있음", page.locator("#payFilter option[value=hold]").count() == 1)
        check(f"[{label}] 하단 버전 「오더 PRO」 표시", "오더 PRO" in page.locator("footer.pvfoot").inner_text())
        check(f"[{label}] 체험(데모) 문구 없음", "체험" not in page.inner_text("body"))
        if label == "PC": page.wait_for_timeout(2500); quick_checks(page, check, DB, "[PC]", parcel=True)   # 위 「바뀐 주문만 받기」 시험이 시계를 잠깐 2분 앞당겨 둬서 끝나길 기다려요
        # 사용법
        page.click("#bHelp"); page.wait_for_timeout(300)
        txt = ""
        for tab in page.locator("[data-help]").all():
            tab.click(); page.wait_for_timeout(80); txt += page.inner_text(".modal")
        check(f"[{label}] 사용법에 공구·혜마켓·세무 없음", not re.search("공구|혜마켓|러버블|판매허브|세무", txt), re.findall(".{0,20}(?:공구|혜마켓|러버블|판매허브|세무).{0,20}", txt)[:3])
        check(f"[{label}] 사용법에 비밀번호 안내", "8자 이상" in txt)
        check(f"[{label}] 사용법에 보관 출고·버전 안내", "보관" in txt and "버전 번호" in txt)
        page.keyboard.press("Escape"); page.locator("#mOk").first.click() if page.locator("#mOk").count() else None; page.wait_for_timeout(200)
        if label == "PC":
            # 고객 창: 공구 체크 없음
            page.locator("[data-act=cust]").first.click(); page.wait_for_timeout(300)
            check("고객 창에 공구 체크 없음", page.locator("#cuGroup").count() == 0 and page.locator("#cuKeep").count() == 1)
            page.locator("#mCancel, #mOk").first.click(); page.wait_for_timeout(200)
            # ⚙ 설정: 「공구 문구」 탭 없음, 「킵 기한 문구」 미리보기 있음
            page.click("#bSettings"); page.wait_for_timeout(400)
            nav = page.inner_text(".setnav") if page.locator(".setnav").count() else ""
            check("설정에 공구 문구 탭 없음·킵 문구 있음", "공구" not in nav and "킵 기한 문구" in nav, nav)
            check("설정 공구 입력칸은 숨김", page.locator("#sTplGroup").count() == 1 and not page.is_visible("#sTplGroup"))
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
            # 가계부: 오더 입금 체크 → 가계부가 오더 화면 안에서(로그인 없이) → 오더 매출 자동
            for o in DB["orders"]:
                if o.get("customer_name") == "김민수": o["is_paid"] = True
            n_console = len(console)
            page.click("#bLedger"); page.wait_for_selector("#ledgerLayer iframe", timeout=5000)
            lp = page.frame_locator("#ledgerLayer iframe").locator("html").element_handle().owner_frame()
            lp.wait_for_selector("#app", state="visible", timeout=15000); lp.wait_for_timeout(800)
            check("가계부: 오더 화면 안에서 로그인 없이 바로 열림", lp.is_visible("#app") and not lp.is_visible("#login") and not lp.is_visible("#lload"), lp.title())
            check("가계부: 제목 = 업체명 가계부", "테스트상점 가계부" in lp.title())
            check("가계부: 이번 달 매출에 오더 매출 30,000원", "30,000" in lp.inner_text("#k_in"), lp.inner_text("#k_in"))
            lp.click("#t_entry"); lp.wait_for_timeout(300)
            check("가계부: 내역에 「오더 자동」", "오더 자동" in lp.inner_text("#list"))
            lp.click("#s_out"); lp.fill("#f_amt", "12000"); lp.fill("#f_memo", "원피스 사입"); lp.click("#f_btn"); lp.wait_for_timeout(800)
            check("가계부: 지출 저장", any(r.get("amount") == 12000 and r.get("kind") == "out" for r in DB.get("ledger", [])), DB.get("ledger"))
            lp.click("#t_month"); lp.wait_for_timeout(400)
            check("가계부: 순수익 18,000원", "18,000" in lp.inner_text("#k_net"), lp.inner_text("#k_net"))
            lp.click("#t_guide"); lp.wait_for_timeout(200)
            g = lp.inner_text("#v_guide")
            check("가계부: 사용법에 혜마켓·판매허브·세무 연동 없음", not re.search("혜마켓|판매허브|30분", g))
            check("가계부: 오더혜 문의·오더 PRO 버튼", lp.locator("header a.ask").get_attribute("href") == "https://pf.kakao.com/_xnwteX" and lp.locator("header a.out").get_attribute("href") == "./")
            check("가계부: 하단 by 오더혜", "by 오더혜" in lp.inner_text("footer.madeby"))
            le = [c for c in console[n_console:] if (c.startswith(("error", "PAGEERROR")) and "WebSocket" not in c and "realtime" not in c.lower() and "ERR_FAILED" not in c) or ("Content Security Policy" in c and "wss://" not in c)]
            check("가계부: 오류·CSP 차단 없음", not le, le[:4])
            page.screenshot(path="/tmp/shot_ledger.png", full_page=False)
            lp.click("header a.out"); page.wait_for_timeout(400)
            check("가계부: 「← 오더 PRO」로 닫힘", page.locator("#ledgerLayer").count() == 0 and page.is_visible("#bLedger"))
            # 설정 열기
            page.click("#bSettings"); page.wait_for_timeout(300)
            check("설정 창 열림", page.locator("#sName").count() == 1)
            page.keyboard.press("Escape"); page.wait_for_timeout(150)
        else:
            check("[폰] 위쪽 버튼은 글씨로만 (그림 숨김 · 12-15 혜 요청)", not page.is_visible("#bHelp svg") and "사용법" in page.inner_text("#bHelp") and "더보기" in page.evaluate("getComputedStyle(document.querySelector('#bMore'),'::after').content"))
            page.click("#bMore"); page.wait_for_timeout(200)
            check("[폰] 더보기에 비밀번호 변경", page.locator("[data-go=bPw]").count() == 1)
        errs = [c for c in console if c.startswith(("error", "PAGEERROR")) and "WebSocket" not in c and "realtime" not in c.lower() and "ERR_FAILED" not in c and not (label == "PC" and "status of 400" in c)]
        csp = [c for c in console if "Content Security Policy" in c and "wss://" not in c]
        check(f"[{label}] 화면 오류 없음", not errs, errs[:5])
        check(f"[{label}] CSP 차단 없음", not csp, csp[:3])
        page.screenshot(path=f"/tmp/shot_{label}.png", full_page=False)
        ctx.close()
    # 태블릿 폭: 글자가 한 글자 폭으로 눌려 세로로 보이는 곳이 없는지
    SCAN = """() => { const out = []; for (const el of document.querySelectorAll('body *')) {
      if (!el.offsetParent || el.closest('.hide,[hidden]')) continue;
      const tn = [...el.childNodes].filter(n => n.nodeType === 3 && n.textContent.trim().length >= 2); if (!tn.length) continue;
      const r = el.getBoundingClientRect(), fs = parseFloat(getComputedStyle(el).fontSize); if (r.width < 1) continue;
      if (r.height > fs * 4 && r.width < fs * 2.2) out.push((el.id ? '#' + el.id : el.className || el.tagName) + ': ' + tn[0].textContent.trim().slice(0, 12)); }
      return out; }"""
    DB["shop_config"][:] = [{"shop_id": "ztest", "data": {"storeName": "테스트상점", "cautionNames": ["새벽별", "교환많은고객님"], "cautionMemo": {"새벽별": "교환 잦음"}, "avoidNames": ["보리차"]}}]
    for w, hh in [(744, 1133), (800, 1280), (820, 1180), (834, 1194), (1024, 768), (1180, 820)]:
        ctx = b.new_context(viewport={"width": w, "height": hh}, has_touch=True, service_workers="block"); pg = ctx.new_page(); ctx.route("**/*", router)
        cons = []; pg.on("console", lambda m: cons.append(m.text)); pg.on("pageerror", lambda e: cons.append("PAGEERROR " + str(e)))
        pg.goto(ORIGIN); pg.wait_for_selector("#lgForm", state="visible"); pg.wait_for_timeout(200)   # 로그인 칸이 준비된 뒤 입력 (빨리 넣으면 가끔 빈칸으로 눌림)
        pg.fill("#lgId", "boss"); pg.fill("#lgPw", "1234"); pg.click("#lgBtn")
        try: pg.wait_for_selector("#app:not(.hide)", timeout=15000)
        except Exception: print("DEBUG", pg.inner_text("#lgErr") if pg.locator("#lgErr").count() else "", cons[-8:]); raise
        pg.wait_for_timeout(900)
        bad = pg.evaluate(SCAN)
        check(f"[태블릿 {w}px] 세로로 눌린 글자 없음", not bad, bad[:3])
        ctx.close()
    b.close()

ext = sorted(set(u for u in LOG["external"] if "supabase.co" not in u))
check("바깥 주소 호출 없음(가계부 등)", not ext, ext[:5])
print(f"\n통과 {sum(ok for _, ok in results)}/{len(results)}")
sys.exit(0 if all(ok for _, ok in results) else 1)
