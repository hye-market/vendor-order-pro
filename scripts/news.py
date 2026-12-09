#!/usr/bin/env python3
"""🆕 업데이트 소식 넣기 (여러 번 돌려도 같은 결과)

  python3 scripts/news.py <파일> [<파일> ...]

- 사용법 창 맨 앞에 「🆕 업데이트」 탭: 최근 바뀐 것을 날짜와 함께 쉬운 말로
- 업데이트가 새로 나오면(NEWS_ID 가 바뀌면) 주문 화면이 뜬 뒤 아래쪽에 한 번 알림
  「🆕 업데이트 · (첫 줄 제목)  [자세히] [닫기]」 → 「자세히」 = 사용법 「🆕 업데이트」 탭. 한 번 보거나 닫으면 그 기기에선 다시 안 떠요.
- 새 업데이트를 알릴 때: 아래 NEWS 맨 앞에 한 줄 넣고 NEWS_ID 를 바꾼 뒤 틀 빌드(brand_ohye.py 가 자동으로 불러요)
  혜마켓 오더(hye-market/order)는 이 스크립트를 index.html 에 직접 한 번 돌려요.
- 줄마다 조건(need)이 있으면 그 기능이 있는 화면에만 들어가요 (예: 라방 댓글은 혜마켓 오더만)
"""
import json, re, sys

NEWS_ID = "2612095"
# (제목, 설명, 이 글자가 화면 코드에 있어야만 넣기)
NEWS = [
    ("12월 9일 · 틱톡 최근 아이디 지우기",
     "💬 댓글 화면의 틱톡 「최근 아이디」 옆 ✕로 필요 없는 아이디를 지울 수 있어요. 틱톡 주소를 붙여 넣어도 @아이디로 깔끔하게 정리돼서 같은 아이디가 겹치지 않아요.", "cm-rx"),
    ("12월 9일 · 🛍 쇼핑몰 주소·QR",
     "위쪽 🛍 쇼핑몰에서 미니몰(라이브 주문 페이지) 주소와 방송 주소를 QR과 함께 보고, 복사·QR 저장·QR 인쇄를 할 수 있어요. 미니몰 주문은 「오더혜로 가져오기」 한 번이면 주문과 고객 연락처·주소가 들어와요. 미니몰 서버의 손님 주소는 48시간 뒤 자동으로 지워져요.", "id=\"bMall\""),
    ("12월 9일 · 틱톡 댓글 | 유튜브 댓글 나눠 보기",
     "둘 다 연결하면 댓글이 틱톡 칸과 유튜브 칸으로 나뉘어 따로 쌓여요. 목록 위 버튼으로 틱톡만 · 유튜브만 · 섞어 보기도 돼요.", "cm-split"),
    ("12월 9일 · 틱톡·유튜브 동시 라방 댓글",
     "💬 댓글 화면에 틱톡 칸과 유튜브 칸이 따로 생겼어요. 둘 다 「연결」하면 두 곳 댓글이 한 목록에 섞여 올라오고, 줄마다 틱톡/유튜브 표시가 붙어요. 라벨에도 작게 찍혀요.", "cm-both"),
    ("12월 9일 · 로그인이 빨라졌어요",
     "로그인하거나 앱을 다시 열면 주문 화면이 더 빨리 떠요. 가게 확인과 주문·고객 불러오기를 한꺼번에 하고, 주문이 많아도 나눠서 동시에 받아요. "
     "폰 신호가 약할 때 「서버 연결 도구를 불러오지 못했어요」가 뜨던 것도 막았어요. 화면·데이터는 그대로예요.", None),
    ("12월 9일 · 엑셀 도구는 화면이 뜬 뒤에",
     "엑셀 도구는 주문 화면이 뜬 다음에 받아요(그만큼 로그인이 빨라요). 앱을 열자마자 엑셀 버튼을 누르면 「준비하고 있어요」가 뜰 수 있는데 2~3초 뒤 다시 누르면 돼요.", None),
    ("12월 9일 · 새 버전 확인이 가벼워졌어요",
     "새 버전이 나왔는지 볼 때 파일 앞부분만 확인해요. 라방 중 카톡에 다녀올 때마다 쓰던 데이터(약 0.5MB)가 거의 없어졌어요. 새 버전이 나오면 아래쪽에 「새로고침」 알림이 떠요.", "async function verHead("),
    ("12월 9일 · 라방 댓글 바로 연결",
     "댓글 기능을 쓰는 가게는 앱을 열 때 댓글 서버를 미리 깨워 둬요. 「연결」을 누르면 바로 붙어요(예전엔 처음에 30초쯤 걸릴 수 있었어요).", "/health\", { mode: \"no-cors\""),
    ("12월 9일 · 입금 차액 고객 칸",
     "「₩ 입금 차액 고객」 칸이 비어 있어도 다른 칸처럼 「데이터 없음」으로 보여요.", "₩ 입금 차액 고객"),
    ("12월 9일 · 폰·태블릿 입력칸 확대 막기",
     "아이폰·아이패드에서 이름·상품·가격 칸을 눌러도 화면이 저절로 커지지 않아요. 두 손가락으로 크게 보기는 그대로 돼요.", "data-nozoom"),
]
LINE_MARK = "/*ohye-news*/"
BAR_START, BAR_END = "// ohye-news-bar", "// ohye-news-bar-end"


def _bar(title):
    t = json.dumps("🆕 업데이트 · " + title, ensure_ascii=False)
    return (BAR_START + " — 새 업데이트가 있으면 주문 화면이 뜬 뒤 한 번 알려 줘요 (scripts/news.py)\n"
            "(function () {\n"
            "  const ID = \"" + NEWS_ID + "\", K = \"ohye-news\";\n"
            "  const seen = () => { try { return localStorage.getItem(K) === ID; } catch (e) { return true; } };\n"
            "  const done = () => { try { localStorage.setItem(K, ID); } catch (e) {} const b = document.getElementById(\"ohNews\"); if (b) b.remove(); };\n"
            "  let n = 0; const iv = setInterval(() => {\n"
            "    if (++n > 180 || seen()) { clearInterval(iv); return; }\n"
            "    const app = document.getElementById(\"app\"); if (!app || app.classList.contains(\"hide\") || document.getElementById(\"ohNews\")) return;\n"
            "    clearInterval(iv);\n"
            "    const b = document.createElement(\"div\"); b.id = \"ohNews\";\n"
            "    b.style.cssText = \"position:fixed;left:50%;bottom:62px;transform:translateX(-50%);z-index:290;display:flex;align-items:center;gap:8px;max-width:94vw;box-sizing:border-box;padding:9px 10px 9px 14px;border-radius:14px;background:#2b2236;color:#fff;font:600 13px/1.35 Pretendard,system-ui,sans-serif;box-shadow:0 10px 28px rgba(0,0,0,.28)\";\n"
            "    b.innerHTML = `<span style=\"overflow:hidden;text-overflow:ellipsis;white-space:nowrap\"></span><button type=\"button\" data-n=\"go\" style=\"flex:none;border:0;border-radius:9px;padding:6px 10px;background:#e9789a;color:#fff;font-weight:800;cursor:pointer\">자세히</button><button type=\"button\" data-n=\"x\" aria-label=\"닫기\" style=\"flex:none;border:0;background:none;color:#cfc6dc;font-size:16px;cursor:pointer\">✕</button>`;\n"
            "    b.firstChild.textContent = " + t + ";\n"
            "    b.addEventListener(\"click\", (e) => { const x = e.target.closest(\"[data-n]\"); if (!x) return; done(); if (x.dataset.n === \"go\") openHelp(\"news\"); });\n"
            "    document.body.appendChild(b);\n"
            "  }, 1000);\n"
            "})();\n" + BAR_END + "\n")


def news(s):
    if "const HELP = [\n" not in s or "\nboot();\n" not in s or "function openHelp(" not in s:
        return s   # 사용법 창이 없는 파일(가계부 등)은 그대로
    base = re.sub(r"  \{ id: \"news\".*?" + re.escape(LINE_MARK) + r"\n", "", s, count=1)   # 조건은 소식 줄을 뺀 화면 코드로 봐요
    items = [(t, d) for t, d, need in NEWS if not need or need in base]
    line = "  { id: \"news\", tab: \"🆕 업데이트\", steps: " + json.dumps([list(x) for x in items], ensure_ascii=False) + " },   " + LINE_MARK + "\n"
    if LINE_MARK in s:
        s = re.sub(r"  \{ id: \"news\".*?" + re.escape(LINE_MARK) + r"\n", lambda m: line, s, count=1)
    else:
        s = s.replace("const HELP = [\n", "const HELP = [\n" + line, 1)
    # 사용법 창을 「🆕 업데이트」 탭으로 바로 열 수 있게
    s = s.replace('function openHelp() {\n  let cur = "during";',
                  'function openHelp(tab) {\n  let cur = typeof tab === "string" && HELP.some((h) => h.id === tab) ? tab : "during";', 1)
    bar = _bar(items[0][0])
    if BAR_START in s:
        s = re.sub(re.escape(BAR_START) + r".*?" + re.escape(BAR_END) + r"\n", lambda m: bar, s, count=1, flags=re.S)
    else:
        s = s.replace("\nboot();\n", "\n" + bar + "boot();\n", 1)
    return s


if __name__ == "__main__":
    for f in sys.argv[1:]:
        t = open(f, encoding="utf-8").read()
        n = news(t)
        if n != t:
            open(f, "w", encoding="utf-8").write(n)
            print("업데이트 소식 적용:", f)
