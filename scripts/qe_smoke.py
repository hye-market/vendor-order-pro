"""⚡ 빠른 입력 · ⏹ 방송 마감 공통 시험 (basics·SIMPLE·PRO 시험이 불러써요)

  from qe_smoke import quick_checks
  quick_checks(pg, check, DB, "basics", parcel=False)

혜마켓 오더는 smoke_test_order.py 에 더 자세한 시험이 있어요. 여기는 업체 판에서 같은 기능이 도는지 확인해요.
"""


def han_key(pg, sel):
    """한/영 키: 윈도우 자판이 한글로 넘어가도 「영」이면 영어, 한 번 더 누르면 한글 (자판 신호를 흉내)"""
    c = pg.context.new_cdp_session(pg); pg.fill(sel, ""); pg.evaluate("document.activeElement.blur()"); pg.wait_for_timeout(400); pg.focus(sel)
    def key(k): c.send("Input.dispatchKeyEvent", {"type": "rawKeyDown", **k}); c.send("Input.dispatchKeyEvent", {"type": "keyUp", **k})
    H = {"key": "HangulMode", "code": "Lang1", "windowsVirtualKeyCode": 21}; key(H)
    for x in "ㅗㅛㄷ": c.send("Input.imeSetComposition", {"text": x, "selectionStart": 1, "selectionEnd": 1}); pg.wait_for_timeout(350)
    a = pg.input_value(sel); key(H); pg.keyboard.type("gP"); b = pg.input_value(sel); pg.wait_for_timeout(300); pg.fill(sel, ""); c.detach(); return [a, b]


def koi_checks(pg, check, DB, tag):
    """가 자판이 영문이어도 한글로 (ko_input.js) — 진짜로 한 글자씩 쳐서 주문까지. 규칙 시험은 smoke_test_ko.py"""
    def ty(sel, keys): pg.fill(sel, ""); pg.evaluate("document.activeElement.blur()"); pg.wait_for_timeout(170); pg.focus(sel); pg.keyboard.type(keys); return pg.input_value(sel)
    if pg.viewport_size["width"] >= 1100 or pg.locator("#koiBase").count(): check(f"{tag} 제목 줄에 「한|영」 늘 보임", pg.is_visible("#koiBase"))
    h = han_key(pg, "#fName"); check(f"{tag} 한/영 키 → 영어, 한 번 더 → 한글", h == ["hye", "hye혜"], h)
    h = han_key(pg, "#search"); check(f"{tag} 검색 칸 한/영 키", h == ["hye", "hye혜"], h)
    got = [ty("#fName", "gksrmfthssla"), ty("#fProd", "b3 qmffor slxm"), ty("#fSize", "free"), ty("#fPrice", "5000").replace(",", "")]
    check(f"{tag} 영문 자판으로 쳐도 한글 (이름·상품·사이즈·단가)", got == ["한글손님", "b3 블랙 니트", "free", "5000"], got)
    import os
    if os.environ.get("KOI_DIR"): ty("#fName", "gksrmfthssla"); pg.screenshot(path=os.path.join(os.environ["KOI_DIR"], f"koi-{tag}-{pg.viewport_size['width']}.png")); pg.focus("#fPrice")
    pg.press("#fPrice", "Enter"); pg.wait_for_timeout(800)
    check(f"{tag} 한글로 친 주문이 저장됨", any(o.get("customer_name") == "한글손님" and o.get("product_number") == "b3 블랙 니트" for o in DB["orders"]))
    ty("#search", "gksrmf"); pg.wait_for_timeout(500)
    check(f"{tag} 검색 칸도 한글", pg.input_value("#search") == "한글", pg.input_value("#search")); pg.fill("#search", ""); pg.wait_for_timeout(400)


def quick_checks(pg, check, DB, tag, parcel=False, settings=True):
    def cnt(n, p=None):
        return sum(1 for o in DB["orders"] if o.get("customer_name") == n and (p is None or o.get("product_number") == p))

    def enter():
        pg.press("#fPrice", "Enter"); pg.wait_for_timeout(700)

    pg.fill("#fName", "빠른손님"); pg.fill("#fProd", "a7 꽈배기"); pg.fill("#fSize", "블랙"); pg.fill("#fPrice", "12000"); enter()
    check(f"{tag} 빠른 입력: 최근 고객 버튼", pg.is_visible("#qeRecent [data-qen='빠른손님']"))
    check(f"{tag} 이름 칸에 「비우면 ○○」", "빠른손님" in (pg.get_attribute("#fName", "placeholder") or ""))
    # 이름 비우고 넣기 = 바로 앞 고객
    n0 = cnt("빠른손님")
    pg.fill("#fName", ""); pg.fill("#fProd", "양말"); pg.fill("#fPrice", "3000"); enter()
    check(f"{tag} 이름 비우고 넣으면 바로 앞 고객", cnt("빠른손님") == n0 + 1 and not any(o.get("customer_name") == "(미입력)" for o in DB["orders"]))
    # 30초 안 같은 주문 경고
    n1 = cnt("빠른손님")
    pg.fill("#fName", "빠른손님"); pg.fill("#fProd", "양말"); pg.fill("#fPrice", "3000"); pg.press("#fPrice", "Enter"); pg.wait_for_timeout(400)
    check(f"{tag} 30초 안 같은 주문 → 확인창", "방금 같은 주문" in pg.inner_text("#modalRoot"))
    pg.keyboard.press("Escape"); pg.wait_for_timeout(400)
    check(f"{tag} 확인창 Esc → 안 들어감", cnt("빠른손님") == n1 and pg.input_value("#fProd") == "양말")
    # a1 코드 + 사이즈 버튼
    pg.fill("#fName", ""); pg.fill("#fProd", "a7"); pg.fill("#fPrice", ""); pg.press("#fProd", "Enter"); pg.wait_for_timeout(300)
    check(f"{tag} 상품 칸 a7 + Enter → 상품·단가", pg.input_value("#fProd") == "a7 꽈배기" and pg.input_value("#fPrice").replace(",", "") == "12000",
          (pg.input_value("#fProd"), pg.input_value("#fPrice")))
    pg.wait_for_timeout(300)
    check(f"{tag} 사이즈 버튼 (그 상품에 쓴 사이즈)", pg.is_visible("#qeSizes [data-qes='블랙']"))
    pg.click("#qeSizes [data-qes='블랙']"); check(f"{tag} 사이즈 버튼 누르면 채움", pg.input_value("#fSize") == "블랙")
    pg.focus("#fName"); pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
    check(f"{tag} Esc → 입력칸 비움", pg.input_value("#fName") == "" and pg.input_value("#fProd") == "")
    if settings:
        pg.click("#bSettings"); pg.wait_for_selector("#sQeSizes"); pg.fill("#sQeSizes", "230, 235, 240"); pg.click("#mOk"); pg.wait_for_timeout(900)
        pg.fill("#fProd", "구두"); pg.wait_for_timeout(300)
        got = pg.locator("#qeSizes [data-qes]").all_inner_texts()
        check(f"{tag} 설정 「주문 입력 사이즈 버튼」 순서대로", got[:3] == ["230", "235", "240"], got)
        pg.fill("#fProd", "")
    # 방송 마감
    pg.click("#lcBtn"); pg.wait_for_selector(".lc-sum"); t = pg.inner_text("#modalRoot")
    check(f"{tag} 마감 화면: 결과 한 장", "방송 마감" in t and "미입금" in t and "많이 팔린 상품" in t, t[:200])
    check(f"{tag} 택배센터 버튼 {'있음' if parcel else '없음(택배센터 없는 판)'}", pg.locator("[data-lc=parcel]").count() == (1 if parcel else 0))
    pg.click("#mOk"); pg.wait_for_timeout(700)
    check(f"{tag} 마감하기 → 기록", "회차 마감" in pg.inner_text("body"))
    pg.fill("#fName", "2회손님"); pg.fill("#fProd", "99"); pg.fill("#fPrice", "7000"); enter()
    pg.click("#lcBtn"); pg.wait_for_selector(".lc-sum"); t = pg.inner_text("#modalRoot")
    check(f"{tag} 같은 날 다시 → 다음 회차만 따로", "회차" in t and "1건" in t and "오늘 전체" in t, t[:200])
    pg.click("[data-lc=unpaid]"); pg.wait_for_timeout(500)
    check(f"{tag} 미입금 안내 한꺼번에 창", "2회손님" in pg.inner_text("#modalRoot"))
    pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
    koi_checks(pg, check, DB, tag)
