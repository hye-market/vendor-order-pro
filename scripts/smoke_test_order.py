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
        if True:   # 📒 손익관리 (12-15 혜 명세서) — 마진·새 주문부터·수수료·비용·정산 확정·중복 막기·엑셀 정산
            def plo():
                pg.click("#bPl"); pg.wait_for_selector("#plRoot:not(.hide)"); pg.wait_for_timeout(300)
            def plt(t): pg.click(f"#plRoot [data-plt={t}]"); pg.wait_for_timeout(300)
            def plmodal(): pg.wait_for_selector("#mOk"); pg.wait_for_timeout(120)
            plo(); chk(f"{tag} 📒 손익 화면 열림 (대시보드 숫자)", "예상 영업이익" in pg.inner_text("#plBody") and "예상 순이익" in pg.inner_text("#plBody"))
            pw = pg.evaluate("document.querySelector('#plRoot').scrollWidth <= innerWidth + 2")
            chk(f"{tag} 손익 화면이 옆으로 넘치지 않음", pw)
            if vp["width"] >= 1100:
                plt("margin"); pg.click("#plRoot [data-pl=supAdd]"); plmodal(); pg.fill("#plSN", "가나상회"); pg.fill("#plSR", "30"); pg.click("#mOk"); pg.wait_for_timeout(500)
                chk("업체 기본 마진 추가", "가나상회" in pg.inner_text("#plBody"))
                pg.fill("#plQ", "77"); pg.wait_for_timeout(500); pg.select_option("#plRoot tr[data-k='77'] [data-f=s]", "가나상회"); pg.click("#plRoot [data-pl=saveProd]"); pg.wait_for_timeout(600)
                plt("orders"); pg.fill("#plOQ", "77"); pg.wait_for_timeout(500)
                chk("상품 업체 정하기 → 업체 마진 30%로 매입가 계산", "업체 가나상회 마진 30%" in pg.inner_text("#plBody"), pg.inner_text("#plBody")[:400])
                plt("margin"); pg.click("#plRoot [data-pl=supEdit]"); plmodal(); pg.fill("#plSR", "40"); pg.click("#mOk"); pg.wait_for_timeout(500)
                pg.click("#plRoot [data-pl=close]"); pg.wait_for_timeout(200)
                pg.fill("#fName", "새손님2"); pg.fill("#fProd", "77"); pg.fill("#fPrice", "10000"); pg.press("#fPrice", "Enter"); pg.wait_for_timeout(700)
                plo(); plt("orders"); pg.fill("#plOQ", "77"); pg.wait_for_timeout(500); t = pg.inner_text("#plBody")
                chk("마진 바꾸면 새 주문만 40% · 지난 주문은 30% 그대로", "마진 40%" in t and "마진 30%" in t and "6,000원" in t, t[:500])
                plt("cost"); pg.click("#plRoot [data-pl=ruleAdd]"); plmodal(); pg.fill("#plRC", "라방"); pg.fill("#plRR", "5"); pg.click("#mOk"); pg.wait_for_timeout(500)
                chk("채널 수수료 추가 (적용 중)", "적용 중" in pg.inner_text("#plBody"))
                pg.click("#plRoot [data-pl=expAdd]"); plmodal(); pg.fill("#plEA", "50000"); pg.fill("#plEM", "광고"); pg.click("#mOk"); pg.wait_for_timeout(500)
                plt("orders"); pg.fill("#plOQ", "77"); pg.wait_for_timeout(400)
                chk("주문별 근거에 채널 수수료", "라방 수수료 5%" in pg.inner_text("#plBody"))
                plt("dash"); chk("광고비가 대시보드 판매비에 들어감", "광고 등 50,000원" in pg.inner_text("#plBody"))
                plt("settle"); pg.click("#plRoot [data-pl=stAdd]"); plmodal(); pg.fill("#plTN", "123456"); pg.click("#mOk"); pg.wait_for_timeout(600)
                chk("정산 입력 → 확정 목록에 차액·확정 영업이익", "123,456원" in pg.inner_text("#plBody") and "직접 입력" in pg.inner_text("#plBody"))
                pg.click("#plRoot [data-pl=stAdd]"); plmodal(); pg.click("#mOk"); pg.wait_for_timeout(500)
                chk("같은 채널·같은 기간 두 번 정산 막기", pg.is_visible("#mOk") and "이미 정산" in pg.inner_text("body"))
                pg.click("#mNo"); pg.wait_for_timeout(200)
                plt("orders"); chk("확정된 주문은 🔒 잠김", "🔒 확정" in pg.inner_text("#plBody"))
                plt("dash"); chk("대시보드 확정 영업이익", "정산 끝난 매출" in pg.inner_text("#plBody"))
                import tempfile, os as _os
                csvp = _os.path.join(tempfile.mkdtemp(), "정산.csv"); d0 = today.strftime("%Y-%m-%d")
                open(csvp, "w", encoding="utf-8").write(f"정산일,주문번호,상품명,판매금액,수수료,정산금액\n{d0},A1,니트,10000,600,9400\n{d0},A2,바지,20000,1200,18800\n")
                plt("settle"); pg.evaluate("window.ohXLSX && ohXLSX()"); pg.wait_for_function("!!window.XLSX", timeout=15000); print("XLSX ok"); pg.click("#plRoot [data-pl=stXlsx]"); pg.wait_for_timeout(500)
                if not pg.is_visible("#plXC"): pg.click("#plRoot [data-pl=stXlsx]")
                plmodal(); pg.fill("#plXC", "스마트스토어")
                with pg.expect_file_chooser() as fc: pg.click("#mOk")
                fc.value.set_files(csvp); pg.wait_for_selector("#mOk"); pg.wait_for_timeout(300)
                chk("정산 엑셀 읽기 (2줄 · 정산금액 합계)", "28,200원" in pg.inner_text("#modalRoot") and "2줄" in pg.inner_text("#modalRoot"), pg.inner_text("#modalRoot")[:300])
                pg.click("#mOk"); pg.wait_for_timeout(600)
                chk("엑셀 정산 확정", "엑셀:" in pg.inner_text("#plBody"))
                pg.click("#plRoot [data-pl=stXlsx]"); plmodal(); pg.fill("#plXC", "스마트스토어")
                with pg.expect_file_chooser() as fc: pg.click("#mOk")
                fc.value.set_files(csvp); pg.wait_for_timeout(700)
                chk("같은 엑셀 다시 올리면 막힘 (이미 정산)", "이미 정산" in pg.inner_text("body") and not pg.is_visible("#modalRoot .pl-expbox"))
                plt("log"); chk("수정 이력에 남음", "정산 확정" in pg.inner_text("#plBody") and "가나상회" in pg.inner_text("#plBody"))
                pg.screenshot(path="/tmp/claude-0/pl-log.png")
                for t in ("dash", "margin", "cost", "settle"):
                    plt(t); pg.screenshot(path=f"/tmp/claude-0/pl-{t}-pc.png", full_page=False)
                pg.click("#plRoot [data-pl=help]"); pg.wait_for_timeout(500)
                chk("손익 사용법 탭이 열림", "업체·상품 마진" in pg.inner_text("body") and not pg.is_visible("#plRoot"))
                pg.keyboard.press("Escape"); pg.wait_for_timeout(300); plo()
            else:
                for t in ("dash", "margin", "settle"):
                    plt(t); pg.screenshot(path=f"/tmp/claude-0/pl-{t}-phone.png")
            pg.click("#plRoot [data-pl=close]"); pg.wait_for_timeout(200)
        if vp["width"] > 1000:
            pg.click("#ckTabs [data-ckv=home]"); pg.set_viewport_size({"width": 700, "height": 900}); pg.wait_for_timeout(900)   # 현황판(그래프) 화면에서 창 줄이기
            sw2 = pg.evaluate("()=>{const s=document.querySelector('#chartPanel svg');const p=document.querySelector('#chartPanel');return s?[+s.getAttribute('viewBox').split(' ')[2],p.clientWidth]:null}")
            chk(f"창 줄이면 그래프도 맞춰짐", sw2 and abs(sw2[0] - max(280, min(900, sw2[1]-36))) <= 4 and sw2 != sw, (sw, sw2))
        chk(f"{tag} 화면 오류 없음", not errs, errs[:3])
        ctx.close()
    b.close()
print(f"결과: 통과 {sum(ok)} · 실패 {len(ok)-sum(ok)}")
