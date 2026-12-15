#!/usr/bin/env python3
"""혜마켓 오더(hye-market/order) 화면 시험: 로그인·그래프 너비·주문 입력·창 크기·오류 (가짜 서버)
사용: python3 scripts/smoke_test_order.py <order 폴더> <npm 자료 폴더>
"""
import sys, time, json, datetime
APP, ASSETS = sys.argv[1], sys.argv[2]
src = open(__import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "smoke_test.py"), encoding="utf-8").read().split("results = []")[0]
sys.argv = ["x", APP, ASSETS]; g = {"__name__": "lib"}; exec(src, g); g["PW_OK"] = "1234"
DB = g["DB"]; today = datetime.date.today()
for i in range(60):
    d = today - datetime.timedelta(days=i % 20)
    DB["orders"].append({"id": f"00000000-0000-0000-0000-{i:012d}", "shop_id": "ztest", "date": d.strftime("%y-%m-%d"), "customer_name": f"고객{i%15}", "product_number": str(i % 9), "size": "", "quantity": 1, "unit_price": 10000 + i * 100, "is_paid": i % 3 > 0, "is_card": False, "created_at": int(time.time()*1000) - i*1000, "channel": "", "ship": 0, "updated_at": 0})
r0 = g["router"]
def router(route):
    u = route.request.url
    if "cdn.jsdelivr.net/npm/@supabase/supabase-js@2" in u: return g["static"](route, f"{ASSETS}/supabase-supabase-js-2.119.2/package/dist/umd/supabase.js")
    if "gh/orioncactus/pretendard@v1.3.9/dist/web/variable/" in u: return g["static"](route, f"{ASSETS}/pretendard/package/dist/web/variable/" + u.split("/dist/web/variable/")[1].replace(".min.css", ".css"))
    return r0(route)
from playwright.sync_api import sync_playwright
ok = []; 
def chk(n, c, d=""): ok.append(bool(c)); print(("✅" if c else "❌"), n, "" if c else d)
with sync_playwright() as p:
    b = p.chromium.launch()
    for vp in [{"width": 1366, "height": 900}, {"width": 390, "height": 844}]:
        ctx = b.new_context(viewport=vp, service_workers="block"); pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e))); ctx.route("**/*", router)
        pg.goto(g["ORIGIN"]); pg.fill("#lgId", "boss"); pg.fill("#lgPw", "1234"); pg.click("#lgBtn")
        pg.wait_for_selector("#app:not(.hide)"); pg.wait_for_timeout(3500)
        tag = f'{vp["width"]}px'
        if vp["width"] < 1100:   # 폰·태블릿: 첫 화면 = 📊 현황판(매출 그래프 포함) → 「✏️ 주문 작업」 (12-15 혜 요청)
            chk(f"{tag} 첫 화면은 현황판 (그래프 보임 · 주문 입력 숨김)", pg.is_visible("#ckTabs") and pg.is_visible("#metrics") and pg.is_visible("#chartPanel") and not pg.is_visible("#formCard"))
        chk(f"{tag} 로그인 → 주문 화면", pg.is_visible("#tableCard") if vp["width"] >= 1100 else pg.is_visible("#metrics"))
        sw = pg.evaluate("()=>{const s=document.querySelector('#chartPanel svg');const p=document.querySelector('#chartPanel');return s?[+s.getAttribute('viewBox').split(' ')[2],p.clientWidth]:null}")
        chk(f"{tag} 일별 매출 그래프 너비가 칸에 맞음", sw and abs(sw[0] - max(280, min(900, sw[1]-36))) <= 4, sw)
        if vp["width"] < 1100: pg.click("#ckTabs [data-ckv=work]"); pg.wait_for_timeout(500)
        n0 = pg.evaluate("document.querySelectorAll('#tableCard tbody tr').length")
        pg.fill("#fName", "새손님"); pg.fill("#fProd", "77"); pg.fill("#fPrice", "12000"); pg.press("#fPrice", "Enter"); pg.wait_for_timeout(600)
        chk(f"{tag} 주문 입력 → 표에 바로 보임", "새손님" in pg.inner_text("#tableCard"))
        if vp["width"] > 1000:
            pg.set_viewport_size({"width": 1000, "height": 900}); pg.wait_for_timeout(900)
            sw2 = pg.evaluate("()=>{const s=document.querySelector('#chartPanel svg');const p=document.querySelector('#chartPanel');return s?[+s.getAttribute('viewBox').split(' ')[2],p.clientWidth]:null}")
            chk(f"창 줄이면 그래프도 맞춰짐", sw2 and abs(sw2[0] - max(280, min(900, sw2[1]-36))) <= 4 and sw2 != sw, (sw, sw2))
        chk(f"{tag} 화면 오류 없음", not errs, errs[:3])
        ctx.close()
    b.close()
print(f"결과: 통과 {sum(ok)} · 실패 {len(ok)-sum(ok)}")
