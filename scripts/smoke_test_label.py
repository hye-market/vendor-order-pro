#!/usr/bin/env python3
"""🖨 라벨기 연결 + 💬 라방 댓글 시험 (PRO): 라벨 버튼·닉네임 버튼·출력 화면(#printer)·인쇄 호출·자동 출력·라벨 모양 (가짜 Supabase 서버)
사용: python3 smoke_test_label.py <업체 폴더(index.html)> <npm 자료 폴더>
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
        if fn == "live_sync_order_app": return fulfill_json(route, 2)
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
        return fulfill_json(route, out, 201)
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

QRJS = os.environ.get("QRJS", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "order", "qrcode.js"))
def router(route):
    req = route.request; url = req.url
    if url.split("?")[0].endswith("/qrcode.js") and os.path.exists(QRJS): return static(route, QRJS)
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

import datetime
TD = datetime.date.today().strftime("%y-%m-%d")
def seed():
    DB["orders"].clear(); DB["shop_config"].clear()
    rows = [("모모", "꽈배기 니트", "아이보리", 1, 29000, True), ("모모", "기모 맨투맨", "L", 2, 19000, True), ("콘칩", "후드티", "", 1, 31000, False)]
    for i, (n, p_, s_, q_, u_, pd) in enumerate(rows):
        DB["orders"].append({"id": str(uuid.uuid4()), "shop_id": "s1", "date": TD, "customer_name": n, "product_number": p_, "size": s_, "quantity": q_, "unit_price": u_, "is_paid": pd, "is_card": False, "created_at": int(time.time()*1000) - (10-i)*1000, "channel": "", "ship": 0, "updated_at": int(time.time()*1000)})
STUB = """(() => { try { localStorage.setItem('ohye-news', 'x'); } catch (e) {} setInterval(() => { const nb = document.getElementById('ohNews'); if (nb) nb.remove(); }, 200); })();
(() => { const orig = Node.prototype.appendChild; Node.prototype.appendChild = function (c) { const r = orig.call(this, c); if (c && c.tagName === 'IFRAME') { try { c.contentWindow.print = () => { (window.__prints = window.__prints || []).push(c.contentDocument.body.innerText); }; } catch (e) {} } return r; }; })();"""
OUT = os.environ.get("LBL_SHOTS", "/tmp/lbl-shots"); os.makedirs(OUT, exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch()
    for vp, label in [({"width": 1366, "height": 900}, "PC"), ({"width": 390, "height": 844}, "폰")]:
        seed()
        ctx = b.new_context(viewport=vp, service_workers="block", device_scale_factor=2 if label == "PC" else 1); page = ctx.new_page(); page.add_init_script(STUB)
        errs = []; page.on("pageerror", lambda e: errs.append(str(e)))
        ctx.route("**/*", router)
        page.goto(ORIGIN); page.fill("#lgId", "boss"); page.fill("#lgPw", "1234"); page.click("#lgBtn")
        page.wait_for_selector("#app:not(.hide)"); page.wait_for_timeout(800)
        check(f"[{label}] 🖨 라벨 버튼 보임", page.locator("#bLbl").is_visible())
        check(f"[{label}] 열쇠 없으면 고객 줄 🖨 숨김", page.locator(".lp-gb").count() > 0 and not page.locator(".lp-gb").first.is_visible())
        page.click("#bLbl"); page.wait_for_selector("#modalRoot .lp-chips")
        chips = page.locator("[data-lpn]").all_inner_texts()
        check(f"[{label}] 오늘 고객 닉네임 버튼 2명", len(chips) == 2 and any("모모" in c for c in chips), chips)
        check(f"[{label}] 출력 PC 없음 안내", "아직 출력 PC가 없어요" in page.locator("#modalRoot").inner_text())
        page.locator("[data-lpn='콘칩']").click(); page.wait_for_timeout(200)
        check(f"[{label}] 출력 PC 없을 때 누르면 안내 토스트", "출력 PC가 없어요" in page.locator("#toasts").inner_text())
        if label == "PC": page.screenshot(path=f"{OUT}/panel-pc.png")
        page.click("#lpMake"); page.wait_for_selector("#lpRoot:not(.hide)"); page.wait_for_timeout(500)
        cfgrow = (DB["shop_config"] or [{}])[0].get("data", {})
        check(f"[{label}] 출력 PC 켜면 비밀 열쇠 저장", len(cfgrow.get("printKey", "")) >= 16, cfgrow)
        check(f"[{label}] 출력 화면만 보이고 주문 화면 숨김", page.locator("#lpRoot").is_visible() and not page.locator("#app").is_visible() and "#printer" in page.url)
        pv = page.frame_locator("#lpPrev").locator(".n").inner_text()
        check(f"[{label}] 라벨 미리보기 (닉네임님)", pv.startswith("단골고객님") and "님" in pv, pv)
        pt = page.frame_locator("#lpPrev").locator("body").inner_text()
        check(f"[{label}] 라벨: 주문번호·N번째·수량", "#017" in pt and "3번째 주문" in pt and "2개" in pt, pt)
        page.click("[data-lps=test]"); page.wait_for_timeout(1500)
        pr = page.evaluate("window.__prints || []")
        check(f"[{label}] 테스트 출력 → 인쇄 호출", len(pr) == 1 and "단골고객님" in pr[0], pr)
        check(f"[{label}] 최근 출력 기록", page.locator(".lp-log").count() == 1)
        page.click("[data-lpsz='60x40']"); page.wait_for_timeout(200)
        check(f"[{label}] 라벨 크기 바꾸기 저장", page.evaluate("JSON.parse(localStorage.getItem('ho-lbp')).w") == 60)
        if label == "PC": page.frame_locator("#lpPrev").locator("body").screenshot(path=f"{OUT}/prev-60x40.png")
        page.click("[data-lpsz='70x50']"); page.wait_for_timeout(200)
        pt = page.frame_locator("#lpPrev").locator("body").inner_text()
        check(f"[{label}] 70×50 라벨: 소중한 고객님·감사 인사", "소중한 고객님" in pt and "고마워요" in pt, pt)
        check(f"[{label}] 크기 버튼 15가지", page.locator("[data-lpsz]").count() == 15)
        if label == "PC": page.frame_locator("#lpPrev").locator("body").screenshot(path=f"{OUT}/prev-70x50.png")
        page.screenshot(path=f"{OUT}/station-{label}.png", full_page=True)
        ow = page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
        check(f"[{label}] 출력 화면 가로 넘침 없음", ow)
        page.click("[data-lps=close]"); page.wait_for_timeout(500)
        check(f"[{label}] 주문 화면으로 돌아옴", page.locator("#app").is_visible() and "#printer" not in page.url)
        gb = page.locator(".lp-gb:visible")
        check(f"[{label}] 열쇠 생기면 고객 줄 🖨 보임", gb.count() >= 2, gb.count())
        page.evaluate("window.__prints = []")
        gb.first.click(); page.wait_for_timeout(300)
        t = page.locator("#toasts").inner_text()
        check(f"[{label}] 출력 PC 꺼짐 안내 + 이 기기로 인쇄", "꺼져 있어요" in t and page.locator("#toasts .tact").count() > 0, t)
        page.locator("#toasts .tact").first.click(); page.wait_for_timeout(1200)
        pr = page.evaluate("window.__prints || []")
        check(f"[{label}] 이 기기로 인쇄 → 고객 상품 모두", len(pr) == 1 and "기모 맨투맨" in pr[0] and "꽈배기 니트" in pr[0] and "2개" in pr[0] and ("번째" in pr[0] or "첫 주문" in pr[0]), pr)
        # 자동 출력 켜고 주문 넣기
        page.evaluate("localStorage.setItem('ho-lbp', JSON.stringify({...JSON.parse(localStorage.getItem('ho-lbp')||'{}'), auto: true}))")
        page.evaluate("document.querySelectorAll('#toasts .toast').forEach(t=>t.remove())")
        page.fill("#fName", "새고객"); page.fill("#fProd", "니트 조끼"); page.fill("#fPrice", "15000"); page.press("#fPrice", "Enter"); page.wait_for_timeout(1200)
        check(f"[{label}] 자동 출력 켜면 주문 넣을 때 출력 시도", "꺼져 있어요" in page.locator("#toasts").inner_text(), page.locator("#toasts").inner_text())
        if label == "PC": page.screenshot(path=f"{OUT}/orders-pc.png")
        # 주소로 바로 출력 화면
        page.goto(ORIGIN + "#printer"); page.wait_for_selector("#lpRoot:not(.hide)", timeout=15000)
        check(f"[{label}] #printer 주소로 열면 바로 출력 화면", page.locator("#lpRoot").is_visible() and not page.locator("header").is_visible())
        check(f"[{label}] 화면 오류 없음", not errs, errs)
        ctx.close()
    # 💬 라방 댓글
    CM = []
    def cmsrv(route):
        req = route.request; path = urlparse(req.url).path; b = json.loads(req.post_data or "{}") if req.method == "POST" else {}
        CM.append((path, b))
        body = {"ok": True, "name": "오더혜 댓글 서버"} if path in ("/health", "/") else {"ok": True, "on": False, "state": "off"} if path == "/ping" else {"ok": True}
        route.fulfill(status=200, headers={"content-type": "application/json", "access-control-allow-origin": "*"}, body=json.dumps(body))
    for vp, label in [({"width": 1366, "height": 900}, "PC"), ({"width": 390, "height": 844}, "폰")]:
        seed(); CM.clear()
        if label == "PC": DB["shop_config"][:] = [{"shop_id": "ztest", "data": {"cmtTt": ["old_live", "https://www.tiktok.com/@hye_market1?_r=1&_t=x", "https://www.tiktok.com/@hye_market1", "tv_asahi_news"]}, "updated_at": 1}]
        ctx = b.new_context(viewport=vp, service_workers="block", device_scale_factor=2 if label == "폰" else 1); page = ctx.new_page(); page.add_init_script(STUB)
        errs = []; page.on("pageerror", lambda e: errs.append(str(e)))
        ctx.route("**/*", router); ctx.route("https://*.onrender.com/**", cmsrv)
        page.goto(ORIGIN); page.fill("#lgId", "boss"); page.fill("#lgPw", "1234"); page.click("#lgBtn")
        page.wait_for_selector("#app:not(.hide)"); page.wait_for_timeout(600)
        check(f"[{label}] 💬 댓글 버튼 보임", page.locator("#bCmt").is_visible())
        page.click("#bCmt"); page.wait_for_selector("#cmRoot:not(.hide)")
        check(f"[{label}] 댓글 화면 + 안내", "「연결」" in page.locator("#cmList").inner_text())
        if label == "PC":
            chips = page.locator(".cm-rc").all_inner_texts()
            check("[PC] 최근 아이디: 주소도 @아이디로 정리·겹침 없음", chips == ["@old_live", "@hye_market1", "@tv_asahi_news"], chips)
            page.click("[data-cmdel='@tv_asahi_news']"); page.wait_for_timeout(500)
            chips = page.locator(".cm-rc").all_inner_texts()
            check("[PC] 최근 아이디 ✕ 지우기", chips == ["@old_live", "@hye_market1"] and DB["shop_config"][0]["data"].get("cmtTt") == ["@old_live", "@hye_market1"], (chips, DB["shop_config"][0]["data"].get("cmtTt")))
        page.fill("#cmId-tiktok", "@hyemarket_live"); page.click("[data-cma=start][data-src=tiktok]"); page.wait_for_timeout(800)
        st = [x for x in CM if x[0] == "/start"]
        check(f"[{label}] 연결 요청: 업체 서버·공개 키·로그인 토큰·비밀 방", len(st) == 1 and st[0][1].get("src") == "tiktok" and st[0][1].get("id") == "@hyemarket_live" and st[0][1].get("key", "").startswith("sb_publishable_") and st[0][1].get("token") and len(st[0][1].get("room", "")) >= 16, st)
        cfgrow = (DB["shop_config"] or [{}])[0].get("data", {})
        check(f"[{label}] 틱톡 아이디 기억·방 이름 저장", cfgrow.get("cmtTt", [None])[0] == "@hyemarket_live" and cfgrow.get("cmtKey") == st[0][1].get("room"), cfgrow)
        check(f"[{label}] 연결됨 표시 + 끊기 버튼", "댓글 받는 중" in page.locator(".cm-conn.cm-tiktok").inner_text() and page.locator("[data-cma=stop][data-src=tiktok]").is_visible())
        # 틱톡·유튜브 동시: 유튜브 칸도 연결 → 틱톡은 그대로
        page.fill("#cmId-youtube", "@hyemarket"); page.press("#cmId-youtube", "Enter"); page.wait_for_timeout(800)
        st2 = [x for x in CM if x[0] == "/start"]
        check(f"[{label}] 유튜브도 연결 (엔터) → 두 곳 동시 연결", len(st2) == 2 and st2[1][1].get("src") == "youtube" and st2[1][1].get("id") == "@hyemarket" and "댓글 받는 중" in page.locator(".cm-conn.cm-tiktok").inner_text() and "댓글 받는 중" in page.locator(".cm-conn.cm-youtube").inner_text(), [x[1].get("src") for x in st2])
        check(f"[{label}] 유튜브 채널 기억", (DB["shop_config"] or [{}])[0].get("data", {}).get("cmtYt") == "@hyemarket")
        lts = page.locator("#cmLights").inner_text()
        check(f"[{label}] 불빛 틱톡·유튜브 따로", "틱톡" in lts and "유튜브" in lts, lts)
        page.evaluate("([n,t]) => CMT._inject({n, t, u: 'UC1', src: 'youtube'})", ["유튭손님", "M 1개요"]); page.wait_for_timeout(150)
        page.evaluate("([n,t]) => CMT._inject({n, t, u: n + '_id', src: 'tiktok'})", ["틱손님", "L 1개"]); page.wait_for_timeout(150)
        check(f"[{label}] 나눠 보기: 틱톡 칸 | 유튜브 칸 따로", page.locator(".cm-col.youtube .cm-nick", has_text="유튭손님").count() == 1 and page.locator(".cm-col.tiktok .cm-nick", has_text="틱손님").count() == 1 and page.locator(".cm-col.tiktok .cm-nick", has_text="유튭손님").count() == 0)
        page.click("[data-cmv=youtube]"); page.wait_for_timeout(100)
        check(f"[{label}] 유튜브만 보기", page.locator(".cm-nick", has_text="유튭손님").count() == 1 and page.locator(".cm-nick", has_text="틱손님").count() == 0)
        page.click("[data-cmv=all]"); page.wait_for_timeout(100)
        yb = page.locator(".cm-row", has_text="유튭손님").locator(".cm-sb").inner_text() if page.locator(".cm-row", has_text="유튭손님").count() else ""
        check(f"[{label}] 섞어 보기: 한 목록 + 「유튜브」 표시", yb == "유튜브" and page.locator(".cm-col").count() == 0, yb)
        page.click("[data-cmv=split]"); page.wait_for_timeout(100)
        if label == "폰":
            for n_, t_, sr in [("모모", "블랙 L 2개요", "tiktok"), ("콩이맘", "2번 주세요", "youtube"), ("콘칩", "저도요!", "tiktok")]: page.evaluate("([n,t,s]) => CMT._inject({n, t, u: n + '_id', src: s})", [n_, t_, sr])
            page.wait_for_timeout(200); page.screenshot(path=f"{OUT}/comments-both-phone.png")
        if label == "PC": page.screenshot(path=f"{OUT}/comments-both-pc.png")
        page.click("[data-cma=stop][data-src=youtube]"); page.wait_for_timeout(400)
        sp = [x for x in CM if x[0] == "/stop"]
        check(f"[{label}] 유튜브만 끊기 → 틱톡은 계속", sp and sp[-1][1].get("src") == "youtube" and "댓글 받는 중" in page.locator(".cm-conn.cm-tiktok").inner_text() and "댓글 받는 중" not in page.locator(".cm-conn.cm-youtube").inner_text(), sp[-1:])
        page.click("[data-cma=clear]"); page.wait_for_timeout(100)
        page.fill("#cmP", "꽈배기 니트"); page.fill("#cmS", "아이보리"); page.fill("#cmPr", "29000")
        for n_, t_ in [("모모", "아이보리 주세요"), ("콘칩", "저도요!"), ("새손님", "1번")]: page.evaluate("([n,t]) => CMT._inject({n, t, u: n + '_id'})", [n_, t_])
        page.wait_for_timeout(200)
        rc = page.evaluate("[CMT.readCmt('블랙 L 2개 29,000원'), CMT.readCmt('250k 화이트 m'), CMT.readCmt('2.5만원이요')]")
        check(f"[{label}] 댓글 읽기: 색·사이즈·수량·가격(원·k·만)", rc[0]["c"] == "블랙" and rc[0]["s"] == "L" and rc[0]["q"] == 2 and rc[0]["pr"] == 29000 and rc[1]["pr"] == 250000 and rc[1]["c"] == "화이트" and rc[1]["s"] == "M" and rc[2]["pr"] == 25000, rc)
        bd = page.locator(".cm-row", has_text="새손님").locator(".cm-bd").all_inner_texts()
        check(f"[{label}] 처음 손님 NEW 배지", "NEW" in bd, bd)
        check(f"[{label}] 댓글 닉네임 버튼 3개 (새 댓글 위)", page.locator(".cm-nick").count() == 3 and page.locator(".cm-nick").first.inner_text().startswith("새손님"))
        before = len(DB["orders"])
        page.locator(".cm-nick", has_text="모모").click(); page.wait_for_timeout(900)
        new = [o for o in DB["orders"] if o.get("product_number") == "꽈배기 니트"]
        check(f"[{label}] 닉네임 누르면 주문 들어감", len(DB["orders"]) >= before + 1 and new and new[-1]["customer_name"] == "모모" and new[-1]["unit_price"] == 29000 and new[-1]["size"] == "아이보리", new[-1:] )
        check(f"[{label}] 누른 줄 ✓ 표시", "✓" in page.locator(".cm-row.done .cm-nick").first.inner_text())
        page.evaluate("([n,t]) => CMT._inject({n, t, u: n + '_id'})", ["라벨손님", "L 2개 주세요"]); page.wait_for_timeout(150)
        det = page.locator(".cm-row", has_text="라벨손님").locator(".cm-det").inner_text() if page.locator(".cm-row", has_text="라벨손님").locator(".cm-det").count() else ""
        check(f"[{label}] 댓글 속 사이즈·수량 읽어 표시", det == "L · 2개", det)
        check(f"[{label}] 상단 댓글·라벨 불빛", "틱톡" in page.locator("#cmLights").inner_text(), page.locator("#cmLights").inner_text())
        page.click("[data-cmm=order]"); page.locator(".cm-nick", has_text="라벨손님").click(); page.wait_for_timeout(900)
        ln = [o for o in DB["orders"] if o.get("customer_name") == "라벨손님"]
        check(f"[{label}] 댓글 사이즈·수량으로 주문 (아이보리 L · 2개)", ln and ln[-1]["size"] == "아이보리 L" and ln[-1]["quantity"] == 2 and ln[-1]["product_number"] == "꽈배기 니트", ln[-1:])
        page.click("#cmOnly"); page.wait_for_timeout(100)
        vis = page.locator(".cm-nick").all_inner_texts()
        check(f"[{label}] 주문 댓글만 → 「저도요!」 숨김", not any(v.startswith("콘칩") for v in vis) and any(v.startswith("라벨손님") for v in vis), vis)
        page.click("#cmOnly"); page.wait_for_timeout(100)
        page.click("#cmNameU"); page.wait_for_timeout(100)
        check(f"[{label}] 틱톡 @아이디로 이름 바꾸기", page.locator(".cm-nick", has_text="새손님_id").count() == 1 and page.locator(".cm-nick", has_text="라벨손님_id").count() == 1)
        page.click("#cmNameU")
        page.click("[data-cmm=label]"); page.evaluate("window.__prints=[]; window.__s0 = LBP.send; LBP.send = (j) => { window.__job = j; return window.__s0(j); }"); page.locator(".cm-nick", has_text="콘칩").click(); page.wait_for_timeout(300)
        check(f"[{label}] 라벨만 모드 → 주문 안 늘고 출력 시도", len([o for o in DB["orders"] if o.get("product_number") == "꽈배기 니트" and o.get("customer_name") != "라벨손님"]) == len(new) and "출력 PC" in page.locator("#toasts").inner_text())
        lt = page.evaluate("(() => { const d = document.createElement('div'); d.innerHTML = LBP.labelHTML(window.__job, { w: 40, h: 30 }).replace(/<script[\\s\\S]*?<\\/script>/, ''); return d.innerText; })()")
        check(f"[{label}] 라벨만 → 닉네임·상품·사이즈·수량 모두 라벨에", all(x in lt for x in ["콘칩", "꽈배기 니트", "아이보리", "1개"]), lt)
        check(f"[{label}] 라벨에 어디서 온 주문인지(틱톡) 표시", (window_job := page.evaluate("window.__job.via")) == "틱톡" and "틱톡" in lt, window_job)
        page.evaluate("LBP.send = window.__s0")
        page.click("[data-cmm=order]"); page.fill("#cmP", ""); page.locator(".cm-nick", has_text="새손님").first.click(); page.wait_for_timeout(200)
        check(f"[{label}] 상품 없으면 안내", "상품을 먼저" in page.locator("#toasts").inner_text())
        if label == "폰": page.fill("#cmP", "꽈배기 니트"); page.screenshot(path=f"{OUT}/comments-phone.png")
        else: page.screenshot(path=f"{OUT}/comments-pc.png")
        # 🛍 쇼핑몰 · QR (라이브 주문 페이지 = 미니몰) — 혜마켓만 켜져 있어서 시험은 mallUrl 로 켜요
        if label == "PC":
            page.click("[data-cma=close]"); page.wait_for_timeout(200)
            check("[PC] 쇼핑몰 버튼: 주소 없는 가게는 숨김", not page.locator("#bMall").is_visible())
            DB["shop_config"][0]["data"]["mallUrl"] = "https://hye-market.github.io/live/"
            DB["live_rooms"] = [{"id": "r-live-1", "shop_id": "ztest", "title": "겨울 니트 라방", "status": "live", "created_at": "2026-12-09T05:00:00Z"}]
            DB["live_orders"] = [{"id": "o1", "shop_id": "ztest", "status": "pending"}, {"id": "o2", "shop_id": "ztest", "status": "paid"}]
            page.reload(); page.wait_for_selector("#app:not(.hide)"); page.wait_for_timeout(600)
            check("[PC] 🛍 쇼핑몰 버튼 보임", page.locator("#bMall").is_visible())
            page.click("#bMall"); page.wait_for_selector(".ml", timeout=8000); page.wait_for_timeout(300)
            mt = page.locator(".ml").inner_text()
            check("[PC] 쇼핑몰 주소 + 방송 주소", "https://hye-market.github.io/live/" in mt and "#/live/r-live-1" in mt and "겨울 니트 라방" in mt, mt[:300])
            check("[PC] QR 그림 2개 (쇼핑몰·방송)", page.locator(".ml-qr").count() == 2 and page.evaluate("document.querySelector('.ml-qr').naturalWidth") > 200)
            check("[PC] 안 가져온 미니몰 주문 수", "미니몰 주문 2건" in mt, mt)
            check("[PC] 48시간 자동 삭제 안내", "48시간 뒤 자동으로 지워져요" in mt)
            with page.expect_download() as dl: page.locator("[data-ml=save]").first.click()
            check("[PC] QR 저장 = PNG 그림", dl.value.suggested_filename.endswith(".png"), dl.value.suggested_filename)
            n0 = len([x for x in LOG["rest"] if x == "rpc:live_sync_order_app"])
            page.click("[data-ml=pull]"); page.wait_for_timeout(500)
            check("[PC] 오더혜로 가져오기 → 방송별 가져오기 요청", len([x for x in LOG["rest"] if x == "rpc:live_sync_order_app"]) == n0 + 1 and "2건을 오더혜로" in page.locator("#toasts").inner_text(), page.locator("#toasts").inner_text())
            page.screenshot(path=f"{OUT}/mall-pc.png")
            page.click("#mOk"); page.click("#bCmt"); page.wait_for_selector("#cmRoot:not(.hide)"); page.evaluate("CMT._st({ src: 'tiktok', state: 'connected', id: '@hyemarket_live' })")
        check(f"[{label}] 댓글 화면 가로 넘침 없음", page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"))
        page.click("[data-cma=help]"); page.wait_for_timeout(200)
        ht = page.locator("#modalRoot").inner_text()
        check(f"[{label}] 댓글 사용법 = 💬 라방 댓글 탭 (라벨기 탭도)", "댓글을 알아서 읽어요" in ht and "🖨 라벨기" in ht, ht[:200])
        page.locator("#helpTabs [data-help=label]").click(); page.wait_for_timeout(100)
        check(f"[{label}] 라벨기 사용법: 준비물·안 나올 때", "준비물" in page.locator("#helpBody").inner_text() and "안 나올 때" in page.locator("#helpBody").inner_text())
        page.locator("#mOk").click(); page.wait_for_timeout(100)
        page.click("[data-cma=stop][data-src=tiktok]"); page.wait_for_timeout(400)
        check(f"[{label}] 끊기", any(x[0] == "/stop" for x in CM) and page.locator("[data-cma=start][data-src=tiktok]").is_visible())
        page.click("[data-cma=close]"); page.wait_for_timeout(200)
        check(f"[{label}] 주문 화면으로", page.locator("#app").is_visible() and not page.locator("#cmRoot").is_visible())
        page.goto(ORIGIN + "#댓글"); page.wait_for_selector("#cmRoot:not(.hide)", timeout=15000)
        check(f"[{label}] #댓글 주소로 바로 열림", page.locator("#cmRoot").is_visible())
        check(f"[{label}] 댓글 화면 오류 없음", not errs, errs)
        ctx.close()
    # 라벨 모양 (긴 닉네임·여러 상품)
    ctx = b.new_context(device_scale_factor=3); page = ctx.new_page(); ctx.route("**/*", router)
    page.goto(ORIGIN); page.wait_for_function("window.LBP")
    for (w, h) in [(40, 30), (60, 40)]:
        html = page.evaluate("""([w,h]) => LBP.labelHTML({name:'아주아주긴닉네임고객님123', date:'26-12-08', paid:true, total:154000, items:[{p:'꽈배기 니트',s:'아이보리',q:1,a:29000},{p:'기모 맨투맨',s:'L',q:2,a:38000},{p:'후드티',s:'',q:1,a:31000},{p:'롱 패딩',s:'블랙',q:1,a:56000}]}, {w,h,fs:100,price:true,items:true})""", [w, h])
        lp = ctx.new_page(); lp.set_viewport_size({"width": int(w*3.78)+2, "height": int(h*3.78)+2}); lp.set_content(html); lp.wait_for_timeout(300)
        fit = lp.evaluate("(() => { const n = document.querySelector('.n'); return n.scrollWidth <= n.clientWidth + 1; })()")
        check(f"라벨 {w}×{h} 긴 닉네임 한 줄에 들어감", fit)
        lp.screenshot(path=f"{OUT}/label-{w}x{h}.png"); lp.close()
    # 한 가지 상품 라벨 (가게 띠·주문번호·고객 표시·큰 주문 칸·감사 인사)
    for (w, h) in [(40, 30), (60, 40), (70, 50), (80, 80)]:
        html = page.evaluate("""([w,h]) => LBP.labelHTML({name:'하늘맘', date:'26-12-09', paid:false, total:58000, no:17, at:Date.now(), tier:{n:3,vip:false,vvip:false}, tag:'3번째 주문', items:[{p:'a1 꽈배기 니트',s:'아이보리 L',q:2,a:58000}]}, {w, h})""", [w, h])
        lp = ctx.new_page(); lp.set_viewport_size({"width": int(w*3.78)+2, "height": int(h*3.78)+2}); lp.set_content(html); lp.wait_for_timeout(300)
        txt = lp.inner_text("body"); over = lp.evaluate("(() => { const l = document.querySelector('.l'); return l.scrollHeight <= l.clientHeight + 2; })()")
        check(f"한 상품 라벨 {w}×{h}: 닉네임·상품·사이즈·수량 + 넘침 없음", all(x in txt for x in ["하늘맘", "꽈배기", "아이보리 L", "2개"]) and over, txt.replace(chr(10), " / "))
        if h >= 50: check(f"한 상품 라벨 {w}×{h}: 감사 인사·3번째 주문", "고마워요" in txt and "3번째 주문" in txt, txt.replace(chr(10), " / "))
        lp.screenshot(path=f"{OUT}/one-{w}x{h}.png"); lp.close()
    b.close()
ok = sum(1 for _, x in results if x); print(f"\n통과 {ok}/{len(results)}"); sys.exit(0 if ok == len(results) else 1)
