#!/usr/bin/env python3
"""한글 기본 입력(ko_input.js) 시험 — python3 scripts/smoke_test_ko.py  (화면 파일 없이 코드만, 10초)"""
import os, sys
from playwright.sync_api import sync_playwright
js = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ko_input.js"), encoding="utf-8").read()
H = ('<!doctype html><meta charset=utf-8><body style="padding:60px"><input id=n><input id=fSize placeholder=FREE><textarea id=t></textarea>'
     '<input id=lg autocomplete=username autocapitalize=none><input id=pw type=password><input id=pr inputmode=numeric><input id=sPayLink><input id=mx maxlength=3>'
     '<div id=w><input id=re></div><script>window.ev=0;n.addEventListener("input",()=>ev++);'
     'w.addEventListener("input",()=>{const v=re.value,p=re.selectionStart;w.innerHTML="<input id=re>";re.value=v;re.focus();re.setSelectionRange(p,p)})</script><script>' + js + '</script>')
bad = 0
def chk(name, got, want):
    global bad; ok = got == want; bad += not ok; print("✔" if ok else "✘", name, "" if ok else f"→ {got!r} (기대 {want!r})")
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.set_content(H)
    def ty(sel, keys, clear=True):
        pg.evaluate("document.activeElement.blur()"); pg.wait_for_timeout(170)
        if clear: pg.fill(sel, "")
        pg.evaluate("document.activeElement.blur()"); pg.wait_for_timeout(170); pg.focus(sel)
        for k in keys if isinstance(keys, list) else [keys]:
            pg.keyboard.press(k[1:]) if k.startswith("!") else pg.keyboard.type(k)
        return pg.input_value(sel)
    for k, w in [("dkssud", "안녕"), ("rlaalstn", "김민수"), ("qmffor slxm", "블랙 니트"), ("rkqtdl", "값이"), ("dkswdk", "앉아"), ("dkswk", "안자"), ("dhksfy", "완료"), ("Qkdwlq", "빵집"), ("dml", "의"), ("ekfr", "닭"),
                 ("ekfrdms", "닭은"), ("zzz", "ㅋㅋㅋ"), ("znzl 2ro", "쿠키 2개"), ("dnpqTkdlxm", "웹싸이트"), ("rhoscksgdk", "괜찮아"),
                 ("XL", "XL"), ("FREE qmffor", "FREE 블랙"), ("XLqmffor", "XL블랙"), ("M", "M"), ("a1", "a1"), ("a1 Rhkqorl", "a1 꽈배기"), ("b12", "b12"), ("zz2", "ㅋㅋ2"), ("@hye_shop", "@hye_shop"), ("QKd", "빵")]:
        chk(f"이름칸 {k}", ty("#n", k), w)
    for k, w in [("xl", "xl"), ("free", "free"), ("s", "s"), ("2xl", "2xl"), ("qmffor", "블랙"), ("fpem", "레드"), ("spdlql", "네이비"), ("tlfqj", "실버"), ("XL", "XL"), ("m", "m")]:
        chk(f"사이즈칸 {k}", ty("#fSize", k), w)
    chk("지우기: 자모 하나씩", ty("#n", ["ekfr", "!Backspace"]), "달")
    chk("지우기 뒤 이어 쓰기", ty("#n", ["dkssud", "!Backspace", "!Backspace", "!Backspace", "sud"]), "안녕")
    chk("지우기: 끝난 글자는 통째로", ty("#n", ["dkssud", "!Backspace", "!Backspace", "!Backspace", "!Backspace"]), "")
    chk("F2 → 영어로 되돌리고 계속 영어", ty("#n", ["hye", "!F2", "shop"]), "hyeshop")
    chk("F2 두 번 → 다시 한글", ty("#n", ["dkssud", "!F2", "!F2", " gkdl"]), "안녕 하이")
    chk("다시 들어오면 한글 기본", ty("#n", "gP"), "혜")
    chk("가운데 끼워 넣기", ty("#n", ["dkssud", "!ArrowLeft", "gP"]), "안혜녕")
    chk("선택한 글자 바꾸기", ty("#n", ["dkssud", "!Control+a", "gP"]), "혜")
    pg.keyboard.press("Control+z"); chk("되돌리기(Ctrl+Z) 오류 없음", bool(errs), False)
    chk("여러 줄 칸", ty("#t", ["dkssud", "!Enter", "qksrkqtmqslek"]), "안녕\n반갑습니다")
    chk("칸 버튼(한|영)으로 바꾸기", (ty("#n", "abc"), pg.click("#koiTip"), pg.input_value("#n"))[2], "abc")
    chk("버튼 눌러도 칸에 커서 그대로", pg.evaluate("document.activeElement.id"), "n")
    for s, k in [("#lg", "hye"), ("#pw", "pass"), ("#sPayLink", "https"), ("#pr", "123")]: chk(f"빼는 칸 {s}", ty(s, k), k)
    chk("글자 수 제한 칸", ty("#mx", "rkskekfk"), "가나다")
    chk("치는 중 다시 그려지는 칸", ty("#re", "dkssud"), "안녕")
    pg.evaluate("ev=0"); ty("#n", "gP"); chk("input 신호가 앱에 전달", pg.evaluate("ev") >= 2, True)
    # 진짜 한글 자판(IME)일 때는 손대지 않기 → 그 뒤 영문으로 바꾸면 영문 그대로
    pg.fill("#n", ""); pg.evaluate("document.activeElement.blur()"); pg.wait_for_timeout(170); pg.focus("#n"); c = pg.context.new_cdp_session(pg)
    c.send("Input.imeSetComposition", {"text": "혜", "selectionStart": 1, "selectionEnd": 1}); c.send("Input.insertText", {"text": "혜"}); pg.keyboard.type("abc")
    chk("한글 자판 → 영문 전환은 그대로", pg.input_value("#n"), "혜abc")
    # 한/영 키: 누를 때마다 한글 ↔ 영어. 윈도우 자판이 어느 쪽이든 「한 | 영」 표시대로 들어가야 해요
    def fresh(sel="#n"): pg.fill(sel, ""); pg.evaluate("document.activeElement.blur()"); pg.wait_for_timeout(170); pg.focus(sel)
    def han(prm, down=True):
        if down: c.send("Input.dispatchKeyEvent", {"type": "rawKeyDown", **prm})
        c.send("Input.dispatchKeyEvent", {"type": "keyUp", **prm})
    def ime(seq, gap=20):   # 윈도우 한글 자판 흉내: (조합 중 글자들, 확정 글자)
        for steps, done in seq:
            for x in steps: c.send("Input.imeSetComposition", {"text": x, "selectionStart": len(x), "selectionEnd": len(x)}); pg.wait_for_timeout(gap) if gap else 0
            if done: c.send("Input.insertText", {"text": done}); pg.wait_for_timeout(gap) if gap else 0
        pg.wait_for_timeout(40)
    seg = lambda: pg.evaluate("[...koiTip.children].findIndex(x=>x.style.color==='rgb(255, 255, 255)')")
    HAN = {"key": "HangulMode", "code": "Lang1", "windowsVirtualKeyCode": 21}
    for nm, prm in [("한/영 키", HAN), ("오른쪽 Alt 한/영", {"key": "Process", "code": "AltRight", "windowsVirtualKeyCode": 229})]:
        fresh(); han(prm); pg.keyboard.type("hye"); chk(f"{nm} → 영어", (pg.input_value("#n"), seg()), ("hye", 1))
        han(prm); pg.keyboard.type(" gP"); chk(f"{nm} 한 번 더 → 한글", (pg.input_value("#n"), seg()), ("hye 혜", 0))
    fresh(); han(HAN, False); pg.keyboard.type("abc"); chk("누름 신호 없이 뗌만 오는 자판", pg.input_value("#n"), "abc")
    fresh(); pg.keyboard.type("gP"); han(HAN); ime([("ㅗ", ""), ("ㅛ", ""), ("ㄷ", "")]); chk("자판 영문에서 한/영 → 윈도우는 한글이어도 영어로", (pg.input_value("#n"), seg()), ("혜hye", 1))
    han(HAN); pg.keyboard.type("gP"); chk("다시 한/영 → 한글", (pg.input_value("#n"), seg()), ("혜hye혜", 0))
    fresh(); han(HAN)
    def fast(seq):   # 쉬지 않고 이어 치기: (글쇠, 먼저 확정할 글자, 조합 중 글자)
        for k, done, x in seq:
            c.send("Input.dispatchKeyEvent", {"type": "rawKeyDown", "key": "Process", "code": "Key" + k.upper(), "windowsVirtualKeyCode": 229, "modifiers": 8 if k.isupper() else 0})
            if done: c.send("Input.insertText", {"text": done})
            c.send("Input.imeSetComposition", {"text": x, "selectionStart": 1, "selectionEnd": 1})
    fast([("g", "", "ㅎ"), ("H", "", "호"), ("g", "", "홓")])
    pg.wait_for_timeout(60); chk("빠르게 쳐서 한 글자로 뭉쳐도 (대문자 포함)", pg.input_value("#n"), "gHg")
    fresh(); han(HAN); fast([("a", "", "ㅁ"), ("b", "", "뮤"), ("c", "뮤", "ㅊ")]); pg.wait_for_timeout(60); pg.keyboard.type(" "); chk("조합이 저절로 끝나도", pg.input_value("#n"), "abc ")
    fresh(); han(HAN); ime([(["ㄳ"], ""), (["뷁"], ""), (["ㅘ"], "")]); chk("겹받침·겹모음", pg.input_value("#n"), "rtqnpfrhk")
    fresh(); ime([(["ㅎ", "혜"], "혜")]); han(HAN); pg.keyboard.type("abc"); han(HAN); ime([(["ㅎ", "혜"], "혜")]); chk("자판 한글에서 시작 → 영어 → 한글", (pg.input_value("#n"), seg()), ("혜abc혜", 0))
    fresh(); ime([(["ㅎ", "혜"], "")]); han(HAN); c.send("Input.insertText", {"text": "혜"}); pg.keyboard.type("a"); chk("조합 중에 한/영을 눌러도 쓰던 한글은 그대로", pg.input_value("#n"), "혜a")
    fresh(); pg.keyboard.press("F2"); ime([("ㅁ", ""), ("ㅠ", "")]); chk("F2 로 바꿔도 같게", pg.input_value("#n"), "ab")
    pg.evaluate("window.bl=0;['blur','focus','change'].forEach(k=>n.addEventListener(k,()=>bl++))"); pg.fill("#n", ""); pg.evaluate("bl=0"); ime([("ㅁ", ""), ("ㅠ", "")]); chk("앱에는 칸을 나갔다고 알리지 않음", (pg.evaluate("bl"), pg.input_value("#n")), (0, "ab"))
    pg.evaluate("document.activeElement.blur()"); chk("진짜 나갈 때는 한 번 알림 (저장)", pg.evaluate("bl"), 2)
    pg.wait_for_timeout(170); pg.focus("#t"); pg.keyboard.type("gP"); chk("다음 칸은 다시 한글", (pg.input_value("#t")[-1:], seg()), ("혜", 0)); pg.focus("#n")
    pg.fill("#n", ""); c.send("Input.imeSetComposition", {"text": "혜", "selectionStart": 1, "selectionEnd": 1}); c.send("Input.insertText", {"text": "혜"}); pg.keyboard.press("Backspace"); pg.keyboard.type("gP")
    chk("한글 자판으로 쓴 걸 다 지우고 영문으로 치면 다시 한글", pg.input_value("#n"), "혜")
    # 영문이 「조합」으로 들어오는 자판 프로그램
    pg.fill("#n", ""); pg.evaluate("document.activeElement.blur()"); pg.wait_for_timeout(170); pg.focus("#n")
    for x in "dkssud": c.send("Input.imeSetComposition", {"text": x, "selectionStart": 1, "selectionEnd": 1}); c.send("Input.insertText", {"text": x}); pg.wait_for_timeout(30)
    chk("영문이 조합으로 들어와도 한글", pg.input_value("#n"), "안녕")
    pg.evaluate("document.activeElement.blur()"); pg.wait_for_timeout(170); pg.focus("#t"); chk("칸을 누르면 바로 「한|영」 표시", pg.is_visible("#koiTip"), True)
    pg.evaluate("n.insertAdjacentHTML('beforebegin','<button id=lcBtn>마감</button>')"); pg.wait_for_selector("#koiBase"); pg.click("#koiBase"); 
    ph = b.new_context(**p.devices["Galaxy S9+"]).new_page(); ph.set_content(H); ph.focus("#n"); ph.keyboard.type("abc"); chk("폰은 켜지 않음", ph.input_value("#n"), "abc")
    chk("화면 오류 없음", errs, []); b.close()
print("한글 입력 시험", "모두 통과" if not bad else f"{bad}개 실패"); sys.exit(1 if bad else 0)
