#!/usr/bin/env python3
"""📲 오더혜 앱 설치 시험 (홈 화면 앱·앱 받기 페이지)

  python3 scripts/smoke_test_pwa.py [크롬 경로]

저장소를 http://localhost:<빈 포트>/ 로 진짜로 띄워서 (service worker 는 가짜 주소에서 안 돌아요) 확인해요
 - 앱 정보(manifest)가 맞고 크롬이 「설치 가능」으로 보는지 (설치 막는 문제 0개)
 - 빠른 시작 파일(sw.js)이 등록·작동하고, 인터넷이 끊겨도 앱 입구가 열리는지
 - ?install=1 설치 안내 화면 · 로그인 화면 「📲 앱으로 설치」 · 아이폰 안내
 - 앱 받기 페이지(download/)가 갤럭시·아이폰·컴퓨터·카톡 안을 알아서 구분하는지
"""
import functools, http.server, os, socketserver, sys, threading
from playwright.sync_api import sync_playwright

CHROME = sys.argv[1] if len(sys.argv) > 1 else None
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OK, FAIL = [], []
def check(name, cond, extra=""):
    (OK if cond else FAIL).append(name)
    print(("  ✓ " if cond else "  ✗ ") + name + (("  — " + str(extra)) if extra and not cond else ""))

class Quiet(http.server.SimpleHTTPRequestHandler):
    extensions_map = dict(http.server.SimpleHTTPRequestHandler.extensions_map, **{".webmanifest": "application/manifest+json", ".js": "text/javascript", ".svg": "image/svg+xml"})
    def log_message(self, *a): pass
srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=ROOT))
srv.daemon_threads = True
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f"http://localhost:{srv.server_address[1]}/"
APP = BASE + "app/"
DL = BASE + "download/"
SUPA = "https://pderfthftwkemhyxwrzx.supabase.co"

ANDROID = "Mozilla/5.0 (Linux; Android 14; SM-S921N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36"
IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1"
KAKAO = ANDROID + " KAKAOTALK 10.8.0"

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME) if CHROME else p.chromium.launch()

    # 1) 설치 가능 · service worker · 끊김 대비
    print("■ 설치 가능·빠른 시작")
    ctx = b.new_context(viewport={"width": 1280, "height": 900})
    ctx.route(SUPA + "/**", lambda r: r.abort())    # 서버는 안 씀 (로그인 화면까지만)
    ctx.route("https://cdn.jsdelivr.net/**", lambda r: r.abort())
    pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(APP, wait_until="load")
    pg.wait_for_selector("#wcLogin", timeout=10000)
    check("처음 열면 첫 화면 (로그인·무료체험·데모)", pg.locator("text=라방 주문을 한 화면에서").count() == 1 and pg.locator("a[href='./?plans=1']").count() == 1 and all(pg.locator(f"#wcDemos a[href='./?s={c}']").count() == 1 for c in ("demo-zero", "demo-simple", "demo-basics", "demo")) and pg.locator("a.hm-sales[href='https://orderhye.github.io/']").count() == 1)
    if os.environ.get("SHOT_DIR"): pg.set_viewport_size({"width": 390, "height": 844}); pg.screenshot(path=os.path.join(os.environ["SHOT_DIR"], "welcome.png")); pg.set_viewport_size({"width": 1280, "height": 900})
    check("첫 화면 주소 = ?home=1 (뒤로가기 자리)", pg.url.endswith("?home=1"))
    pg.click("#wcDemos a[href='./?s=demo-basics']"); pg.wait_for_url("**?s=demo-basics**", timeout=10000); pg.wait_for_timeout(600)
    pg.go_back(); pg.wait_for_selector("#wcLogin", timeout=10000)
    check("데모에서 뒤로가기 → 「라방 주문을 한 화면에서」 첫 화면 다시", pg.locator("text=라방 주문을 한 화면에서").count() == 1)
    pg.goto(APP, wait_until="load"); pg.wait_for_selector("#hbForm, #wcLogin", timeout=10000)
    check("데모를 열었어도 다음에 앱 주소로 열면 데모 로그인이 아님", pg.locator("#lgForm").count() == 0)
    pg.goto(APP + "?home=1", wait_until="load"); pg.wait_for_selector("#wcLogin", timeout=10000)
    pg.click("#wcLogin"); pg.wait_for_selector("#hbForm", timeout=10000)
    check("첫 화면 「로그인」 → 로그인 화면", pg.locator("#hbForm").count() == 1)
    check("로그인 화면 「카카오톡으로 아이디 받기」 = 오더혜 채널 대화창", pg.locator("a[href='https://pf.kakao.com/_xnwteX/chat']").count() == 1)
    check("로그인 화면 「요금 안내 · 3일 무료체험」", pg.locator("a[href='./?plans=1']").count() == 1)
    pg.goto(APP, wait_until="load"); pg.wait_for_selector("#wcLogin", timeout=10000)
    check("로그인 전이면 PC에서도 다시 열 때 첫 화면 「라방 주문을 한 화면에서」", pg.locator("#wcLogin").count() == 1)
    pg.goto(APP + "?login=1", wait_until="load"); pg.wait_for_selector("#hbForm", timeout=10000)
    check("로그인 화면이 떠요", pg.locator("#hbForm").count() == 1)
    check("로그인 화면에 「앱으로 설치」 버튼(로고 아이콘)", pg.locator("#hmInst").is_visible() and pg.evaluate("document.querySelector('#hmInst img').naturalWidth > 0"))
    if os.environ.get("SHOT_DIR"): pg.screenshot(path=os.path.join(os.environ["SHOT_DIR"], "login-install.png"))
    pg.wait_for_function("navigator.serviceWorker.controller || navigator.serviceWorker.ready.then(()=>true)", timeout=10000)
    pg.evaluate("navigator.serviceWorker.ready")
    cdp = ctx.new_cdp_session(pg)
    man = cdp.send("Page.getAppManifest")
    check("앱 정보 파일을 찾아요", man.get("url", "").endswith("/app/manifest.webmanifest"), man.get("url"))
    check("앱 정보 파일 오류 없음", not man.get("errors"), man.get("errors"))
    import json
    m = json.loads(man.get("data") or "{}")
    check("앱 이름 = 오더혜", m.get("name") == "오더혜" and m.get("short_name") == "오더혜", m.get("name"))
    check("주소창 없는 화면(standalone)", m.get("display") == "standalone")
    for ic in m.get("icons", []):
        r = ctx.request.get(APP + ic["src"])
        check(f"아이콘 {ic['src']} 받아짐", r.ok and r.headers.get("content-type", "").startswith("image/png"), r.status)
    # 크롬이 보는 「설치 막는 문제」 (0개여야 설치 버튼·「앱 설치」 메뉴가 나와요)
    pg.reload(wait_until="load"); pg.wait_for_selector("#hbForm, #wcLogin", timeout=10000)
    ctl = pg.evaluate("!!navigator.serviceWorker.controller")
    check("새로 열면 빠른 시작 파일이 화면을 맡아요", ctl)
    inst = cdp.send("Page.getInstallabilityErrors").get("installabilityErrors", [])
    check("크롬 기준 설치 가능 (막는 문제 0개)", not inst, inst)
    # 끊김: 인터넷이 없어도 앱 입구 + loader 가 열려요
    ctx.set_offline(True)
    pg.reload(wait_until="load")
    try: pg.wait_for_selector("#hbForm, #wcLogin", timeout=10000); off = True
    except Exception: off = False
    check("인터넷이 끊겨도 앱 아이콘을 누르면 열려요 (입구·loader 보관본)", off)
    ctx.set_offline(False)
    check("화면 오류 없음", not errs, errs[:3])
    ctx.close()

    # 1-2) 요금 안내 · 데모 고르기 · 아이폰 스토어 앱은 가격 숨김
    print("■ 요금 안내·데모")
    for name, ua in (("웹", None), ("아이폰 스토어 앱", IPHONE + " OrderHye-iOS/1.0")):
        kw = {"viewport": {"width": 390, "height": 844}, "service_workers": "block"}
        if ua: kw.update(user_agent=ua, is_mobile=True, has_touch=True)
        c = b.new_context(**kw); sent = []
        c.route(SUPA + "/**", lambda r: r.abort())
        c.route("https://qiftxoamhjptmxrhnqnd.supabase.co/rest/v1/rpc/crm_apply", lambda r: (sent.append(r.request.post_data_json), r.fulfill(status=200, content_type="application/json", body='{"ok":true}')))
        pg = c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(APP + "?plans=1"); pg.wait_for_selector(".hm-plan", timeout=10000)
        check(f"{name}: 카드 5장 (ZERO·SIMPLE·BASIC·PRO·송금링크)", pg.locator(".hm-plan").count() == 5 and "송금링크" in pg.locator(".hm-plans").inner_text())
        txt = pg.locator("main").inner_text()
        if ua: check("아이폰 스토어 앱: 가격·설치비 숨김 (애플 규칙)", "원" not in pg.locator(".hm-plans").inner_text() and "5,000" not in txt and pg.locator("#hmPay").count() == 0 )
        else: check("웹: 월 1,900·4,900·9,900·14,900원 + 설치비 + 업체전용·맞춤개발 (오픈 특가 없음)", all(x in txt for x in ("월 1,900원", "월 4,900원", "월 9,900원", "월 14,900원", "5,000원", "BASIC", "업체전용", "맞춤개발", "송금링크", "설치비 5,000원", "실시간 이체")) and "특가" not in txt and "2,900" not in txt and (pg.get_attribute("#hmPay", "href") or "").endswith("../pay/"))
        f = pg.locator("#hmApply form")
        f.locator("input[name=shop]").fill("시험가게"); f.locator("input[name=name]").fill("홍길동"); f.locator("input[name=phone]").fill("01012345678"); f.locator("input[name=ok]").check()
        f.locator("button[type=submit]").click(); pg.wait_for_timeout(600)
        check(f"{name}: 3일 무료체험 신청서 접수 (기본 PRO)", sent and sent[0].get("p_plan") == "pro" and "app-plans" in sent[0].get("p_page", ""), sent)
        if os.environ.get("SHOT_DIR") and not ua: pg.goto(APP + "?plans=1"); pg.wait_for_selector(".hm-plan"); pg.screenshot(path=os.path.join(os.environ["SHOT_DIR"], "plans.png"), full_page=True)
        pg.goto(APP + "?demo=1"); pg.wait_for_selector("a[href='./?s=demo']", timeout=10000)
        check(f"{name}: 데모 고르기 4개", pg.locator("a[href^='./?s=demo']").count() == 4)
        check(f"{name}: 오류 없음", not errs, errs[:3])
        c.close()

    # 2) 설치 안내 화면 (?install=1) · 아이폰 안내
    print("■ 설치 안내 화면")
    for name, ua, mobile in (("갤럭시", ANDROID, True), ("아이폰", IPHONE, True), ("컴퓨터", None, False)):
        kw = {"viewport": {"width": 390, "height": 844} if mobile else {"width": 1280, "height": 900}, "service_workers": "block"}
        if ua: kw.update(user_agent=ua, is_mobile=True, has_touch=True)
        c = b.new_context(**kw); c.route(SUPA + "/**", lambda r: r.abort()); pg = c.new_page()
        pg.goto(APP + "?install=1"); pg.wait_for_selector("#hmInstBig", timeout=10000)
        check(f"{name}: 「지금 설치하기」 화면", pg.locator("text=오더혜 앱 설치").count() == 1)
        check(f"{name}: Order Hye 로고 그림", pg.evaluate("document.querySelector('.hm-mark').naturalWidth > 0"))
        if os.environ.get("SHOT_DIR"): pg.screenshot(path=os.path.join(os.environ["SHOT_DIR"], f"install-{name}.png"))
        check(f"{name}: 로그인 없이도 안내가 떠요 (로그인 버튼 링크)", pg.locator("a[href='./']").count() == 1)
        pg.click("#hmInstBig")
        tip = pg.locator("#hmInstTip").inner_text(timeout=3000)
        if name == "아이폰": check("아이폰: 공유 → 「홈 화면에 추가」 안내", "홈 화면에 추가" in tip and "사파리" in tip, tip[:60])
        else: check(f"{name}: 메뉴 → 「앱 설치」 안내", "앱 설치" in tip, tip[:60])
        check(f"{name}: 그림 안내(download) 링크", pg.locator("#hmInstTip a[href*='/download/']").count() == 1)
        c.close()

    # 3) 앱 받기 페이지 — 기기 알아서 구분
    print("■ 앱 받기 페이지")
    for name, ua, want, href in (("갤럭시", ANDROID, "갤럭시 · 안드로이드", "../app/?install=1"), ("아이폰", IPHONE, "아이폰 · 아이패드", "../app/"), ("컴퓨터", None, "컴퓨터", "../app/?install=1"), ("카톡 안", KAKAO, "갤럭시 · 안드로이드", "../app/?install=1")):
        kw = {"viewport": {"width": 390, "height": 844}, "service_workers": "block"}
        if ua: kw.update(user_agent=ua, is_mobile=True, has_touch=True)
        c = b.new_context(**kw); pg = c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(DL, wait_until="load")
        dev = pg.locator("#main .dev").inner_text()
        check(f"{name}: 「이 기기: {want}」", want in dev, dev)
        check(f"{name}: 이모지 없음 (고급스러운 화면)", not any(ord(ch) > 0x1F000 for ch in pg.locator("main").inner_text()))
        check(f"{name}: Order Hye 로고 그림", pg.evaluate("document.querySelector('.hero img').naturalWidth > 0"))
        check(f"{name}: 큰 버튼 → {href}", pg.locator("#main a.btn").first.get_attribute("href") == href, pg.locator("#main a.btn").first.get_attribute("href"))
        check(f"{name}: 다른 기기 방법 2개", pg.locator("#all section").count() == 2)
        check(f"{name}: QR 그림", pg.evaluate("document.querySelector('.qr img').naturalWidth > 0"))
        if name == "카톡 안":
            check("카톡 안: 「다른 브라우저로 열기」 (kakaotalk 외부 열기)", pg.locator("#inapp").is_visible() and pg.locator("#ext").get_attribute("href").startswith("kakaotalk://web/openExternal?url="))
        else:
            check(f"{name}: 카톡 안내 숨김", not pg.locator("#inapp").is_visible())
        check(f"{name}: 오류 없음", not errs, errs[:3])
        if os.environ.get("SHOT_DIR"): pg.screenshot(path=os.path.join(os.environ["SHOT_DIR"], f"download-{name}.png"), full_page=True)
        c.close()
    b.close()
srv.shutdown()
print(f"\n통과 {len(OK)} · 실패 {len(FAIL)}")
if FAIL:
    print("실패:", *FAIL, sep="\n - "); sys.exit(1)
