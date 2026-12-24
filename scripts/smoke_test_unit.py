#!/usr/bin/env python3
"""🔢 수량 단위 「개·장·세트」 시험 (가짜 서버) — 판마다 PC·폰, 서버에 칸이 있을 때와 없을 때
사용: python3 scripts/smoke_test_unit.py <npm 자료 폴더> <화면 폴더> [<화면 폴더> ...]     (혜마켓 오더는 ../order)
"""
import datetime, json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); ASSETS, APPS = sys.argv[1], sys.argv[2:]
LIB = open(os.path.join(HERE, "smoke_test.py"), encoding="utf-8").read().split("results = []")[0]
SD = os.environ.get("SHOT_DIR")
from playwright.sync_api import sync_playwright
ok = []
def chk(n, c, d=""): ok.append(bool(c)); print(("✅" if c else "❌"), n, "" if c else d)

def lib(app):
    sys.argv = ["x", app, ASSETS]; g = {"__name__": "lib", "__file__": os.path.join(HERE, "smoke_test.py")}; exec(LIB, g)
    h = open(os.path.join(app, "index.html"), encoding="utf-8").read()
    ed = "zero" if 'content="zero"' in h else "simple" if 'content="simple"' in h else "order" if "혜마켓 오더 \" + APP_VER" in h else "pro" if "async function openDeposit" in h and 'id="fCh"' in h else "basic"
    if ed == "order": g["PW_OK"] = "1234"
    r0 = g["router"]
    def router(route):
        u = route.request.url
        if "cdn.jsdelivr.net/npm/@supabase/supabase-js@2" in u: return g["static"](route, f"{ASSETS}/supabase-supabase-js-2.119.2/package/dist/umd/supabase.js")
        if "gh/orioncactus/pretendard@v1.3.9/dist/web/variable/" in u: return g["static"](route, f"{ASSETS}/pretendard/package/dist/web/variable/" + u.split("/dist/web/variable/")[1].replace(".min.css", ".css"))
        return r0(route)
    return g, ed, router

def row(i, name, p, q, pr, has, **k):
    r = {"id": f"00000000-0000-0000-0000-{i:012d}", "shop_id": "ztest", "date": datetime.date.today().strftime("%y-%m-%d"), "customer_name": name, "product_number": p, "size": "", "quantity": q, "unit_price": pr,
         "is_paid": False, "is_card": False, "created_at": int(time.time() * 1000) - 9999000 + i, "channel": "", "ship": 0, "updated_at": 1, **k}
    if has: r.setdefault("unit", "")
    return r

with sync_playwright() as p:
    b = p.chromium.launch()
    for app in APPS:
        for has in (True, False):
            for w in ((1366, 390) if has else (1366,)):
                g, ed, router = lib(app); DB = g["DB"]; T = f"[{ed} {w}px{'' if has else ' · 칸 없는 서버'}]"
                DB["orders"][:] = [row(1, "예전손님", "예전니트", 2, 10000, has), row(2, "세트손님", "양말", 1, 5000, has, **({"unit": "세트"} if has else {}))]
                ctx = b.new_context(viewport={"width": w, "height": 900}, service_workers="block"); ctx.add_init_script("try{sessionStorage.setItem('ck-view','work')}catch(e){}")
                pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); ctx.route("**/*", router)
                pg.goto(g["ORIGIN"]); pg.wait_for_selector("#lgForm", state="visible"); pg.wait_for_timeout(300)
                pg.fill("#lgId", "boss"); pg.fill("#lgPw", g["PW_OK"] if "PW_OK" in g else "1234"); pg.click("#lgBtn")
                pg.wait_for_selector("#app:not(.hide)", timeout=15000); pg.wait_for_timeout(3000)
                if pg.locator("#ckTabs [data-ckv=work]").count(): pg.click("#ckTabs [data-ckv=work]"); pg.wait_for_timeout(300)
                txt = lambda: pg.text_content("#tableWrap") or ""
                z = ed == "zero"
                if not has:
                    chk(f"{T} 단위 칸이 안 보임", not pg.is_visible("#fUnit"))
                    pg.fill("#fName", "새손님")
                    if not z: pg.fill("#fProd", "니트")
                    pg.fill("#fQty", "3"); pg.fill("#fPrice", "7000"); pg.press("#fPrice", "Enter"); pg.wait_for_timeout(900)
                    o = DB["orders"][-1]; chk(f"{T} 주문은 예전처럼 저장 (unit 안 보냄)", len(DB["orders"]) == 3 and o["quantity"] == 3 and "unit" not in o, o)
                    chk(f"{T} 화면 오류 없음", not errs, errs[:3]); ctx.close(); continue
                chk(f"{T} 단위 고르는 칸 보임 (처음은 개)", pg.is_visible("#fUnit") and pg.input_value("#fUnit") == "개")
                bx = [pg.locator(s).bounding_box() for s in ("#fQty", "#fUnit", "#fPrice")]
                chk(f"{T} 수량 숫자·단위 칸이 잘 보임, 겹침 없음", bx[0]["width"] >= 34 and bx[1]["width"] >= 50 and bx[1]["x"] >= bx[0]["x"] + bx[0]["width"] - 1 and pg.evaluate("document.documentElement.scrollWidth") <= w + 1, bx)
                if not z:
                    pg.fill("#fName", "세트이"); pg.fill("#fProd", "양말"); pg.wait_for_timeout(200)
                    chk(f"{T} 상품을 쓰면 그 상품 단위로 (양말 → 세트)", pg.input_value("#fUnit") == "세트")
                    pg.fill("#fName", "장손님"); pg.fill("#fProd", "니트"); pg.wait_for_timeout(200)
                    chk(f"{T} 처음 상품은 기본 단위로", pg.input_value("#fUnit") == "개")
                else: pg.fill("#fName", "장손님")
                pg.select_option("#fUnit", "장"); pg.fill("#fQty", "2"); pg.fill("#fPrice", "7000")
                if SD: pg.screenshot(path=os.path.join(SD, f"unit-{ed}-{w}-in.png"))
                pg.press("#fPrice", "Enter"); pg.wait_for_timeout(1000)
                o = DB["orders"][-1]
                chk(f"{T} 2장 저장 · 금액은 수량 × 단가", o["quantity"] == 2 and o.get("unit") == "장" and o["unit_price"] == 7000 and "14,000원" in txt(), o)
                chk(f"{T} 주문 줄에 2장 · 1세트, 예전 주문은 숫자만", "2장" in txt() and "1세트" in txt() and "2개개" not in txt() and (z or "예전니트" in txt()), txt()[:600])
                chk(f"{T} 고른 단위가 다음 주문에도 남음", pg.input_value("#fUnit") == "장")
                if SD: pg.locator("#tableWrap").scroll_into_view_if_needed(); pg.screenshot(path=os.path.join(SD, f"unit-{ed}-{w}-list.png"))
                # 고치기
                ids = o["id"]
                if w > 1000:
                    pg.locator(f"#tableWrap [data-act=edit][data-id='{ids}']").first.click(); pg.wait_for_timeout(300)
                    if SD: pg.screenshot(path=os.path.join(SD, f"unit-{ed}-{w}-edit.png"))
                    pg.select_option("#tableWrap [data-edit=unit]", "세트"); pg.click("#tableWrap [data-act=save]")
                else:
                    pg.locator(f"#tableWrap [data-act=medit][data-id='{ids}']").first.click(); pg.wait_for_selector("#e_unit")
                    if SD: pg.screenshot(path=os.path.join(SD, f"unit-{ed}-{w}-edit.png"))
                    pg.select_option("#e_unit", "세트"); pg.click("#mOk")
                pg.wait_for_timeout(800); o = next(x for x in DB["orders"] if x["id"] == ids)
                chk(f"{T} 고치기 → 2세트", o["unit"] == "세트" and o["quantity"] == 2 and "2세트" in txt(), o)
                # 상품별 합계·엑셀·문구 (화면 함수 결과)
                if pg.locator("#productPanel").count() and not z:
                    chk(f"{T} 상품/품목별 수량도 단위로", "2세트" in (pg.text_content("#productPanel") or "") and "1세트" in (pg.text_content("#productPanel") or ""), (pg.text_content("#productPanel") or "")[:300])
                pg.click("#lcBtn"); pg.wait_for_selector(".lc-sum"); m = pg.inner_text("#modalRoot")
                chk(f"{T} 방송 마감 열림" + ("" if z else " · 많이 팔린 상품 2세트"), z or "2세트" in m, m[:400]); pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
                pg.click("#bHelp"); pg.wait_for_selector("#helpTabs"); pg.click('#helpTabs [data-help="during"]'); pg.wait_for_timeout(150)
                chk(f"{T} 사용법에 단위 설명", "수량 단위 (개·장·세트)" in pg.inner_text("#helpBody")); pg.keyboard.press("Escape")
                chk(f"{T} 화면 오류 없음", not errs, errs[:3]); ctx.close()
    b.close()
print(f"결과: 통과 {sum(ok)} · 실패 {len(ok)-sum(ok)}"); sys.exit(0 if all(ok) else 1)
