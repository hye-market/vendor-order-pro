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
        if True:   # 폰·태블릿·컴퓨터: 첫 화면 = 📊 현황판(매출 그래프 포함) → 「✏️ 주문 작업」 (12-15 혜 요청)
            chk(f"{tag} 첫 화면은 현황판 (그래프 보임 · 주문 입력 숨김)", pg.is_visible("#ckTabs") and pg.is_visible("#metrics") and pg.is_visible("#chartPanel") and not pg.is_visible("#formCard"))
        chk(f"{tag} 로그인 → 주문 화면", pg.is_visible("#metrics"))
        if vp["width"] >= 1100:   # ↩ 반품·교환·불량 판 + 컴퓨터 처음 화면 고르기 + 최근 30일 (12-15 혜 요청)
            chk("컴퓨터 「주문 작업부터 열기」 칸", pg.is_visible(".ck-start input"))
            pg.click("#ckRx [data-rx=add]"); pg.wait_for_selector("#rxN"); pg.select_option("#rxT", "반품"); pg.fill("#rxN", "반품손님"); pg.fill("#rxP", "니트"); pg.click("#mOk"); pg.wait_for_timeout(700)
            chk("반품 등록 → 판에 보임(접수)", "반품손님" in pg.inner_text("#ckRx") and pg.locator("#ckRx .rx-st.s0").count() == 1)
            pg.click("#ckRx [data-rx=next]"); pg.wait_for_timeout(500)
            chk("단계 버튼 → 회수 중", pg.locator("#ckRx .rx-st.s1").count() == 1)
            pg.click("#ckRx [data-rx=next]"); pg.wait_for_selector("#rxAmt"); pg.fill("#rxAmt", "15000"); pg.click("#mOk"); pg.wait_for_timeout(500)
            chk("완료 때 환불 금액 → 이번 달 환불 합계", "15,000원" in pg.inner_text("#ckRx .rx-won"))
            chk("환불이 이번 달 순이익(추정)에서 빠짐", "환불 −15,000원" in pg.inner_text("#metrics"))
            pg.click("#ckRx [data-rx=add]"); pg.wait_for_selector("#rxN"); pg.wait_for_timeout(100); pg.fill("#rxN", "늦은손님"); pg.click("#mOk"); pg.wait_for_timeout(600)
            pg.locator("#ckRx .rx-row", has_text="늦은손님").locator("[data-rx=next]").click(); pg.wait_for_timeout(500)
            pg.evaluate("Date._n=Date.now;Date.now=()=>Date._n()+5*864e5"); pg.click("#ckRx [data-rx=all]"); pg.wait_for_timeout(300); pg.click("#ckRx [data-rx=all]"); pg.wait_for_timeout(300)   # 5일 뒤
            chk("회수 중 3일 넘으면 ⏰", pg.locator("#ckRx .rx-row.late").count() == 1 and "⏰" in pg.inner_text("#ckRx .rx-k.late"), pg.inner_text("#ckRx")[:300])
            pg.evaluate("Date.now=Date._n")
            pg.click("#ckRx [data-rx=late]"); pg.wait_for_selector("#rxLateIn"); pg.fill("#rxLateIn", "7"); pg.click("#mOk"); pg.wait_for_timeout(400)
            chk("⏰ 기준 날 수 바꾸기 (7일 → ⏰ 사라짐)", "⏰ 7일 기준" in pg.inner_text("#ckRx") and pg.locator("#ckRx .rx-row.late").count() == 0)
            for nm in ("반품손님", "반품손님"):
                pg.click("#ckRx [data-rx=add]"); pg.wait_for_selector("#rxN"); pg.wait_for_timeout(100); pg.select_option("#rxT", "불량"); pg.fill("#rxN", nm); pg.click("#mOk"); pg.wait_for_timeout(500)
            chk("반품·불량 잦은 고객 → 주의 고객 추천", "반품손님" in pg.inner_text("#ckRx .rx-warn"))
            pg.click("#ckRx .rx-warn [data-rx=warnadd]"); pg.wait_for_timeout(500)
            chk("「주의에 넣기」 → 주의 고객 + 추천에서 빠짐", pg.locator("#ckRx .rx-warn").count() == 0)
            pg.click("#ckRx [data-rx=trend]"); pg.wait_for_timeout(300)
            chk("📈 월별 보기 그래프", pg.is_visible("#ckRx .rx-trend svg") and pg.locator("#ckRx .rx-trend rect").count() >= 1)
            pg.click("#ckRx [data-rx=trend]"); pg.wait_for_timeout(200)
            pg.click("#ckRx [data-rx=all]"); pg.wait_for_timeout(300); pg.click("#ckRx [data-rx=msg]"); pg.wait_for_timeout(400)
            chk("📋 안내 문구 복사", "복사" in pg.inner_text("body"))
            pg.click("#ckRx [data-rx=all]"); pg.wait_for_timeout(300)
            pg.click("#metrics [data-act=ckrange][data-v='30']"); pg.wait_for_timeout(500)
            chk("주문 현황 최근 30일 칸", pg.is_visible("#metrics .pb-grid"))
            pg.click("#metrics [data-act=ckrange][data-v=today]"); pg.wait_for_timeout(400)
        sw = pg.evaluate("()=>{const s=document.querySelector('#chartPanel svg');const p=document.querySelector('#chartPanel');return s?[+s.getAttribute('viewBox').split(' ')[2],p.clientWidth]:null}")
        chk(f"{tag} 일별 매출 그래프 너비가 칸에 맞음", sw and abs(sw[0] - max(280, min(900, sw[1]-36))) <= 4, sw)
        pg.click("#ckTabs [data-ckv=work]"); pg.wait_for_timeout(500)
        n0 = pg.evaluate("document.querySelectorAll('#tableCard tbody tr').length")
        pg.fill("#fName", "새손님"); pg.fill("#fProd", "77"); pg.fill("#fPrice", "12000"); pg.press("#fPrice", "Enter"); pg.wait_for_timeout(600)
        chk(f"{tag} 주문 입력 → 표에 바로 보임", "새손님" in pg.inner_text("#tableCard"))
        if vp["width"] >= 1100:   # 주문 줄 ↩ → 고객·상품 채워진 등록 창 · 불량 많은 상품 · 엑셀 (12-15 혜 요청)
            pg.locator("#tableCard tr:has-text('새손님') [data-rxo]").first.click(); pg.wait_for_selector("#rxN")
            chk("주문 줄 ↩ → 고객·상품 채워진 등록 창", pg.input_value("#rxN") == "새손님" and "77" in pg.input_value("#rxP"))
            pg.select_option("#rxT", "불량"); pg.click("#mOk"); pg.wait_for_timeout(600); pg.click("#ckTabs [data-ckv=home]"); pg.wait_for_timeout(300)
            chk("불량 많은 상품 칸 + 엑셀 버튼", pg.is_visible("#ckRx .rx-bp") and pg.is_visible("#ckRx [data-rx=xlsx]"))
            pg.click("#ckTabs [data-ckv=work]"); pg.wait_for_timeout(300); pg.locator("#tableCard [data-act=cust][data-name='새손님']").first.click(); pg.wait_for_selector("#cuPhone")
            chk("👤 고객 창에 반품·교환·불량 기록", pg.is_visible("#modalRoot .rx-cu") and "불량" in pg.inner_text("#modalRoot .rx-cu"))
            pg.click("#mNo"); pg.wait_for_timeout(200)
            pg.click("#ckTabs [data-ckv=work]"); pg.wait_for_timeout(300)
        if vp["width"] > 1000:
            pg.click("#ckTabs [data-ckv=home]"); pg.set_viewport_size({"width": 700, "height": 900}); pg.wait_for_timeout(900)   # 현황판(그래프) 화면에서 창 줄이기
            sw2 = pg.evaluate("()=>{const s=document.querySelector('#chartPanel svg');const p=document.querySelector('#chartPanel');return s?[+s.getAttribute('viewBox').split(' ')[2],p.clientWidth]:null}")
            chk(f"창 줄이면 그래프도 맞춰짐", sw2 and abs(sw2[0] - max(280, min(900, sw2[1]-36))) <= 4 and sw2 != sw, (sw, sw2))
        chk(f"{tag} 화면 오류 없음", not errs, errs[:3])
        ctx.close()
    b.close()
print(f"결과: 통과 {sum(ok)} · 실패 {len(ok)-sum(ok)}")
