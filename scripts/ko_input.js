/* 가 한글 기본 입력 (scripts/ko_input.py 가 화면마다 넣어요 — 여기만 고쳐요)
   컴퓨터 자판이 영문(A) 상태여도 입력칸에 치면 두벌식 한글로 들어가요. 웹 화면은 한/영 상태를 직접 못 바꿔서 글자를 바꿔 넣는 방식.
   - 윈도우·맥 자판이 이미 한글이면 아무것도 안 해요 (원래 한글 입력 그대로)
   - 폰·태블릿은 화면 자판에 보이는 글자와 어긋나므로 켜지 않아요
   - 영어로: 대문자(Shift·Caps Lock) 두 글자 이상은 그대로 · F2 또는 칸 위 「한 | 영」 · 그 칸에 한글 자판으로 쓰다가 한/영으로 바꾼 뒤
   - 한/영 키를 눌렀다는 것만으로는 끄지 않아요 (칸을 누른 뒤 영문으로 바꿔도 한글로 — 2026-12-24 고침) */
(function () {
  "use strict";
  var D = document, N = navigator, root = D.documentElement;
  if (root.hasAttribute("data-koi")) return;
  if (/Android|iPhone|iPad|iPod|Mobile/i.test(N.userAgent) || (/Macintosh/.test(N.userAgent) && N.maxTouchPoints > 1)) return;
  root.setAttribute("data-koi", "1");

  // ── 두벌식 조합 ──
  var CK = "rRseEfaqQtTdwWczxvg", VK = "koiOjpuPhynbml", VAT = [0, 1, 2, 3, 4, 5, 6, 7, 8, 12, 13, 17, 18, 20];
  var CJ = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ", VJ = "ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ";
  var V2 = { hk: 9, ho: 10, hl: 11, nj: 14, np: 15, nl: 16, ml: 19 };
  var FIN = ["", "r", "R", "rt", "s", "sw", "sg", "e", "f", "fr", "fa", "fq", "ft", "fx", "fv", "fg", "a", "q", "qt", "t", "T", "d", "w", "c", "z", "x", "v", "g"];
  function syl(c) {
    var v = c.v.length === 2 ? V2[c.v] : c.v ? VAT[VK.indexOf(c.v)] : -1;
    if (!c.c) return VJ[v];
    if (v < 0) return CJ[CK.indexOf(c.c)];
    return String.fromCharCode(0xac00 + (CK.indexOf(c.c) * 21 + v) * 28 + FIN.indexOf(c.f));
  }
  function compose(ks) {   // → [{ t: 글자, n: 누른 키 수 }]
    var out = [], c = null;
    function push() { if (c) out.push({ t: syl(c), n: c.n }); c = null; }
    ks.forEach(function (k) {
      var j = k.j; if (!/[QWERTOP]/.test(j)) j = j.toLowerCase();
      if (VK.indexOf(j) < 0) {
        if (c && c.c && c.v && FIN.indexOf(c.f + j) > 0) { c.f += j; c.n++; }
        else { push(); c = { c: j, v: "", f: "", n: 1 }; }
      } else if (c && c.f) {
        var x = c.f.slice(-1); c.f = c.f.slice(0, -1); c.n--; push(); c = { c: x, v: j, f: "", n: 2 };
      } else if (c && !c.v) { c.v = j; c.n++; }
      else if (c && c.v.length === 1 && V2[c.v + j]) { c.v += j; c.n++; }
      else { push(); c = { c: "", v: j, f: "", n: 1 }; }
    });
    push(); return out;
  }
  function text(a) { return a.map(function (x) { return x.t; }).join(""); }
  function rawOf(ks) { return ks.map(function (k) { return k.c; }).join(""); }

  // ── 어느 칸에 적용할지 (아이디·비밀번호·숫자·전화·이메일·주소 링크 칸은 빼요) ──
  function ok(el) {
    if (!el || el.readOnly || el.disabled) return false;
    if (el.tagName === "INPUT") { if (!/^(text|search)$/.test(el.type)) return false; } else if (el.tagName !== "TEXTAREA") return false;
    var a = function (n) { return el.getAttribute(n) || ""; };
    return !(/^(numeric|decimal|tel|email|url|none)$/.test(a("inputmode")) || /^(none|off)$/.test(a("autocapitalize"))
      || /username|password|email|url|tel|one-time/.test(a("autocomplete")) || /link|url|email|token|apikey/i.test(el.id + " " + el.name) || /(Id|Url|Key)$|^(admId|lid|ilid|hbId)$/.test(el.id) || el.hasAttribute("data-lk") || /https?:|@/.test(a("placeholder")) || /^https?:/.test(el.value) || a("data-koi") === "off");
  }
  function isSize(el) { return /size/i.test(el.id + " " + el.name + " " + (el.getAttribute("data-edit") || "")) || /사이즈/.test(el.placeholder) && el.placeholder.length < 8; }
  // 이 글자 묶음은 영어 그대로 두기: XL·FREE 같은 대문자, 사이즈 칸의 s·m·l·xl·free
  function keepEn(el, s) { return /^[A-Z]{2,}$/.test(s) || /^[ASDFGHJKLZXCVBNMYUI]$/.test(s) || isSize(el) && /^(x{0,4}[sl]|m|f|free(size)?)$/i.test(s); }
  function view(el, ks) {
    var s = rawOf(ks); if (keepEn(el, s)) return s;
    var m = /^(X{1,4}L|XS|FREE)(?=[a-z])/.exec(s), n = m ? m[0].length : 0;   // 「XL블랙」처럼 바로 이어 쓴 경우
    return s.slice(0, n) + text(compose(ks.slice(n)));
  }

  // ── 지금 치는 낱말 ──
  var run = null, fld = { key: null, en: false, native: false }, outAt = 0, busy = false, caps = false, shift = false;
  function off() { try { return localStorage.getItem("ohye-koi") === "en"; } catch (e) { return false; } }   // 이 기기에서 영문 기본으로 바꿔 둔 경우
  function keyOf(el) { return el.id || el.name || el.getAttribute("data-edit") || el.placeholder || el; }
  function live() {   // 커서가 아직 그 낱말 끝에 있나 (화면이 다시 그려져 칸이 새로 생겨도 이어 써요)
    var el = D.activeElement; if (!run || !el || !ok(el) || keyOf(el) !== run.key) return false;
    var e = run.start + run.text.length;
    return el.selectionStart === e && el.selectionEnd === e && el.value.slice(run.start, e) === run.text;
  }
  function put(el, from, to, t) {
    var old = el.value.slice(from, to), p = 0;
    if (old === t) { el.setSelectionRange(to, to); return; }
    while (p < old.length && p < t.length && old[p] === t[p]) p++;   // 바뀐 글자만
    from += p; t = t.slice(p); busy = true;
    try {
      el.setSelectionRange(from, to); var before = el.value;
      var done = false; try { done = D.execCommand(t ? "insertText" : "delete", false, t); } catch (e) {}
      if (!done && el.value === before) { el.setRangeText(t, from, to, "end"); el.dispatchEvent(new InputEvent("input", { bubbles: true, inputType: "insertText", data: t })); }
    } finally { busy = false; }
  }
  function draw(el, ks, open) { var t = view(el, ks), s = run.start, e = s + run.text.length; run = ks.length ? { key: run.key, start: s, ks: ks, text: t, open: open } : null; put(el, s, e, t); }

  function key(ch) { return { c: ch, j: caps ? (shift ? ch.toUpperCase() : ch.toLowerCase()) : ch }; }
  function english(el) {   // 영어로 두기로 한 칸인가
    if (!el.value) fld.native = false;   // 칸이 비었으면 다시 한글 기본부터
    if (fld.native && !fld.en) { fld.en = true; tip(el); }   // 한글 자판으로 쓰다가 한/영으로 바꿔 친 영어 = 일부러
    return fld.en;
  }
  function midWord(head) { return /[A-Za-z][A-Za-z0-9_.-]*$/.test(head) || /[@/]\S*$/.test(head); }   // 이미 영어로 쓴 낱말·@아이디를 이어 쓰는 중
  var decided = false;
  D.addEventListener("beforeinput", function (e) {
    if (root !== D.documentElement) return;   // 앱 입구가 화면을 통째로 바꿔 그린 뒤 남은 예전 코드
    var el = e.target; if (busy) return; decided = false;
    if (e.isComposing || e.inputType !== "insertText" || !e.data || e.data.length !== 1 || !ok(el)) return;
    var ch = e.data;
    if (english(el)) { decided = true; return; }
    if (!/[A-Za-z]/.test(ch)) {
      // 「a1」 같은 상품 코드: 글자가 안 된 자음·모음 뒤에 숫자가 오면 영어로 되돌려요 (ㅋㅋ·ㅠㅠ 는 그대로)
      if (/[0-9-]/.test(ch) && live() && run.ks.length < 3 && /^[ㄱ-ㅣ]+$/.test(run.text) && !/^(.)\1$/.test(run.text) && e.cancelable) {
        e.preventDefault(); var r = run; run = null; put(el, r.start, r.start + r.text.length, rawOf(r.ks) + ch);
      } else run = null;
      return;
    }
    if (!e.cancelable) return;   // 막을 수 없으면 들어간 뒤 바꿔요 (아래 late)
    decided = true;
    if (!live()) {
      var a = el.selectionStart, b = el.selectionEnd;
      if (midWord(el.value.slice(0, a))) { run = null; return; }
      e.preventDefault(); var t = view(el, [key(ch)]);
      run = { key: keyOf(el), start: a, ks: [key(ch)], text: t, open: true }; put(el, a, b, t);
    } else { e.preventDefault(); draw(el, run.ks.concat(key(ch)), true); }
    tip(el);
  }, true);
  // 윈도우 자판 프로그램에 따라 영문이 「조합」으로 들어와 미리 막을 수 없는 경우: 들어간 글자를 바로 바꿔요
  function late(el, ch) {
    if (!ok(el) || english(el)) return;
    var p = el.selectionStart; if (p !== el.selectionEnd || el.value[p - 1] !== ch) return;
    var s = p - 1, ks = [key(ch)];
    if (run && run.key === keyOf(el) && run.start + run.text.length === s && el.value.slice(run.start, s) === run.text) { ks = run.ks.concat(ks); s = run.start; }
    else if (midWord(el.value.slice(0, s))) { run = null; return; }
    run = { key: keyOf(el), start: s, ks: ks, text: el.value.slice(s, p), open: true }; draw(el, ks, true); tip(el);
  }
  D.addEventListener("input", function (e) {
    if (busy || decided || root !== D.documentElement || !e.isTrusted || e.isComposing || e.inputType !== "insertText" || !/^[A-Za-z]$/.test(e.data || "")) return;
    late(e.target, e.data);
  }, true);

  addEventListener("keydown", function (e) {
    caps = !!(e.getModifierState && e.getModifierState("CapsLock")); shift = e.shiftKey;
    var el = e.target;
    if (root !== D.documentElement || e.isComposing || !ok(el)) return;
    if (e.key === "F2" && !e.ctrlKey && !e.altKey && !e.metaKey) { e.preventDefault(); toggle(el); return; }
    if (e.key === "Backspace" && !e.ctrlKey && !e.altKey && !e.metaKey && live() && run.text !== rawOf(run.ks)) {   // 자음·모음 하나씩, 끝난 글자는 한 글자씩
      var a = compose(run.ks), last = a[a.length - 1]; e.preventDefault();
      var one = run.open && last.n > 1; draw(el, run.ks.slice(0, one ? -1 : -last.n), one);
    }
  }, true);
  D.addEventListener("compositionupdate", function (e) {   // 자판이 진짜 한글 → 원래 한글 입력에 맡겨요
    if (root !== D.documentElement || !ok(e.target) || !/[ㄱ-ㅣ가-힣]/.test(e.data || "")) return;
    fld.native = true; run = null; if (fld.en) { fld.en = false; tip(e.target); }
  }, true);
  D.addEventListener("compositionend", function (e) {
    var el = e.target, ch = e.data || ""; if (root !== D.documentElement || !/^[A-Za-z]$/.test(ch) || !ok(el)) return;
    setTimeout(function () { if (D.activeElement === el) late(el, ch); }, 0);
  }, true);
  D.addEventListener("focusin", function (e) {
    var el = e.target; if (root !== D.documentElement) return; if (!ok(el)) { hide(); return; }
    if (keyOf(el) !== fld.key || Date.now() - outAt > 150) { fld = { key: keyOf(el), en: off(), native: false }; run = null; }
    tip(el);   // 칸을 누르면 바로 「한 | 영」 표시
  }, true);
  D.addEventListener("focusout", function () { outAt = Date.now(); hide(); }, true);

  // ── 한 | 영 바꾸기 ──
  function toggle(el) {
    var on = !fld.en;
    if (on) { if (live()) { var r = run; run = null; put(el, r.start, r.start + r.text.length, rawOf(r.ks)); } fld.en = true; }
    else {
      fld.en = fld.native = false; var p = el.selectionStart, m = /[A-Za-z]+$/.exec(el.value.slice(0, p));
      if (m && p === el.selectionEnd) {
        var ks = m[0].split("").map(function (c) { return { c: c, j: c }; });
        run = { key: keyOf(el), start: p - m[0].length, ks: ks, text: m[0], open: true }; draw(el, ks, true);
      }
    }
    tip(el);
  }
  var box = null;
  function hide() { if (box) box.style.display = "none"; }
  function tip(el) {
    if (!D.body) return;
    if (!box) {
      box = D.createElement("button"); box.type = "button"; box.id = "koiTip"; box.tabIndex = -1; box.title = "이 칸을 한글 / 영어로 (F2)"; box.setAttribute("aria-label", "한글 영어 바꾸기");
      box.style.cssText = "position:fixed;z-index:2147483000;display:none;align-items:center;padding:2px;border:1px solid #cfccc6;border-radius:7px;background:#fff;font:700 11px/18px Pretendard,system-ui,sans-serif;cursor:pointer;box-shadow:0 2px 8px rgba(0,0,0,.12)";
      box.innerHTML = "<span>한</span><span>영</span>";
      box.addEventListener("pointerdown", function (e) { e.preventDefault(); });
      box.addEventListener("mousedown", function (e) { e.preventDefault(); });
      box.addEventListener("click", function (e) { e.stopPropagation(); var a = D.activeElement; if (ok(a)) toggle(a); });
    }
    if (!box.isConnected) D.body.appendChild(box);
    seg(box, fld.en);
    if (D.activeElement !== el) el = D.activeElement;
    if (!ok(el)) { hide(); return; }
    var r = el.getBoundingClientRect(); box.style.display = "flex";
    box.style.left = Math.max(4, Math.min(innerWidth, r.right) - box.offsetWidth) + "px"; box.style.top = (r.top > 30 ? r.top - 27 : r.bottom + 4) + "px";
  }
  function seg(b, en) { [].forEach.call(b.children, function (s, i) { var sel = (i === 1) === en; s.style.cssText = "padding:0 6px;border-radius:5px;line-height:18px;background:" + (sel ? "#2a2826" : "transparent") + ";color:" + (sel ? "#fff" : "#8b8780"); }); }
  function again() { var a = D.activeElement; if (box && box.style.display !== "none") { if (ok(a)) tip(a); else hide(); } }
  addEventListener("scroll", again, true); addEventListener("resize", again);

  // ── 「주문 입력」 제목 줄에 늘 보이는 「한 | 영」 = 이 기기의 기본 입력 ──
  var tries = 0, iv = setInterval(function () {
    if (root !== D.documentElement || ++tries > 600) { clearInterval(iv); return; }
    var at = D.getElementById("lcBtn"); if (!at || D.getElementById("koiBase")) return;
    clearInterval(iv);
    var b = D.createElement("button"); b.type = "button"; b.id = "koiBase"; b.className = "btn sm"; b.style.cssText = "gap:0;padding:0 4px";
    b.innerHTML = "<span>한</span><span>영</span>";
    function paint() { var en = off(); seg(b, en); b.title = "입력칸 기본: " + (en ? "영어 — 누르면 한글로" : "한글 (자판이 영문이어도 한글로) — 누르면 영어로"); b.setAttribute("aria-label", b.title); }
    b.addEventListener("click", function () { try { localStorage.setItem("ohye-koi", off() ? "ko" : "en"); } catch (e) {} fld.en = off(); run = null; paint(); });
    paint(); at.insertAdjacentElement("afterend", b);
  }, 300);
})();
