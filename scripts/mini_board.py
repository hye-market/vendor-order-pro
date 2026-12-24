#!/usr/bin/env python3
"""▣ 미니 현황창 넣기 (혜 요청 2026-12-16 「혜마켓오더/오더혜 위젯」) — 여러 번 돌려도 같은 결과

  python3 scripts/mini_board.py ../order/index.html     # 혜마켓 오더
  업체 틀(PRO·basics·SIMPLE)은 brand_ohye.py 가 자동으로 불러요 (이미 만든 틀에 바로 돌려도 돼요)

넣는 것 (표·칸 추가 없음, 읽기만)
- 위쪽 탭 줄(현황판 · 주문 작업) 끝 「현황창」 버튼
  → 컴퓨터(크롬·엣지): 다른 프로그램(방송 화면) 위에 늘 떠 있는 작은 창
  → 폰·태블릿: 앱 화면 위에 떠 있는 작은 카드(끌어서 옮기기 · 접기 · 다시 열어도 그대로)
- 보여 주는 것: 주문 입력 날짜의 주문 건수·개수, 고객 수, 판매, 입금·카드, 미입금(명·금액), 최근 주문 4건
- 주소 끝 #mini = 현황창 열기, #work = 주문 작업 화면 (설치한 앱 아이콘 길게 누르기 메뉴)
- 사용법 「현황창」 탭
코드 본체는 scripts/mini_board.js
"""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
START, END = "/* ▣ 미니 현황창 (scripts/mini_board.py)", "/* ▣ 미니 현황창 끝 */"

HELP = '''  { id: "mini", tab: "현황창", steps: [
    ["여는 법", "위쪽 「현황판 · 주문 작업」 줄 끝의 「현황창」을 눌러요. 다시 누르거나 창의 ×를 누르면 닫혀요."],
    ["보이는 것", "주문 입력 날짜(보통 오늘)의 주문 건수·개수, 고객 수, 판매 금액, 입금·카드, 미입금 고객 수와 금액, 방금 들어온 주문 4건이 작게 보여요. 혜마켓 PRO는 현황판의 출고 지연·주문 재확인(최근 30일) 건수도 함께 보여요. 주문·입금 표시가 바뀌면 1~2초 안에 저절로 바뀌어요(다른 기기에서 넣은 주문도)."],
    ["컴퓨터에서", "크롬·엣지에서는 현황창이 따로 떠서 방송 프로그램·다른 창 위에 늘 보여요. 창 모서리를 끌면 크기가 바뀌고, 크게 늘리면 숫자도 커져요. 앱 탭을 닫으면 같이 닫혀요."],
    ["폰·태블릿에서", "앱 화면 위에 작은 카드로 떠요. 제목 줄을 끌어 원하는 곳에 두고, 「–」로 접어 둘 수 있어요. 앱을 다시 열어도 그 자리에 그대로 떠 있어요."],
    ["앱 아이콘에서 바로", "앱으로 설치했다면 홈 화면·바탕화면의 앱 아이콘을 길게 누르거나(폰) 오른쪽 클릭(컴퓨터)해서 「현황창」「주문 작업」을 고르면 그 화면으로 바로 열려요."],
  ] },
'''


def apply(s):
    if 'id="ckTabs"' not in s or "\nboot();\n" not in s or "const HELP = [\n" not in s:
        return s
    js = open(os.path.join(HERE, "mini_board.js"), encoding="utf-8").read().rstrip() + "\n"
    if START in s:
        i, j = s.index(START), s.index(END) + len(END) + 1
        s = s[:i] + js + s[j:]
    else:
        k = s.rfind("\nboot();\n")
        s = s[:k + 1] + js + s[k + 1:]
    s = re.sub(r'  \{ id: "mini", tab: "현황창", steps: \[\n.*?\n  \] \},\n', '', s, count=1, flags=re.S)
    a = '  { id: "after", tab: "라방 후", steps: ['
    if s.count(a) != 1:
        raise SystemExit("mini_board: 사용법 넣을 자리를 못 찾았어요")
    h = HELP.replace("혜마켓 PRO는 현황판의", "PRO는 현황판의") if "__SUPABASE_REF__" in s else HELP   # 업체 틀에는 혜마켓 이름을 안 넣어요
    return s.replace(a, h + a, 1)


if __name__ == "__main__":
    for f in sys.argv[1:]:
        t = open(f, encoding="utf-8").read()
        n = apply(t)
        if n != t:
            open(f, "w", encoding="utf-8").write(n)
            print("▣ 미니 현황창:", f)
        else:
            print("그대로:", f)
