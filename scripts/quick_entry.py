#!/usr/bin/env python3
"""⚡ 빠른 입력 넣기 (혜 결정 2026-12-16 「빠른 입력 A~F」) — 여러 번 돌려도 같은 결과

  python3 scripts/quick_entry.py ../order/index.html     # 혜마켓 오더 (먼저 써 보고 업체 판에)

넣는 것 (서버·표 변경 없음)
- A 입력칸 아래 「최근 고객」 버튼 5개 (지금 날짜 방송에서 최근 주문한 순) → 누르면 고객명 채움
- B 상품 칸에 「a1」 + Enter/Tab → 이름이 「a1 …」인 상품(즐겨찾기 먼저, 없으면 최근 상품)과 단가
- C 「사이즈」 버튼 (그 상품에 쓴 사이즈 많은 순, 처음 상품이면 FREE·S·M·L·XL)
- D 같은 고객·상품·사이즈가 30초 안에 또 들어오면 확인창 (Enter 그래도 넣기 / Esc 취소)
- E 「단축키」 버튼·? 키 = 단축키 표, 입력칸에서 Esc = 비우기
- F 첫 글자 ~ 주문 추가 시간을 이 기기에만 모아 단축키 표에 평균·처음 대비 % 표시
- 사용법 「빠른 입력」 탭
코드 본체는 scripts/quick_entry.js
"""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
START, END = "/* ⚡ 빠른 입력 (scripts/quick_entry.py)", "/* ⚡ 빠른 입력 끝 */"

HELP = '''  { id: "quick", tab: "빠른 입력", steps: [
    ["한 줄 흐름", "고객 → 상품 → 사이즈 → 수량 → Enter. 엔터만 눌러 다음 칸으로 가고, 단가 칸에서 엔터를 누르면 주문이 들어가요. 컴퓨터는 「주문 입력」 제목 옆 「단축키」(또는 ? 키)로 단축키 표를 열어요."],
    ["최근 고객 버튼", "입력칸 아래 「최근 고객」에 지금 날짜(이 방송)에서 방금 주문한 고객 5명이 버튼으로 떠요. 같은 고객이 하나 더 사면 이름을 다시 쓰지 말고 버튼을 누르세요. 「상품·가격 고정」을 켜 둔 상태면 버튼 → Enter 로 바로 들어가요."],
    ["상품 코드 (a1)", "상품 이름 앞에 짧은 코드를 붙여 두세요(예: 「a1 꽈배기 니트」, 영문 1~2자+숫자). 상품 칸에 「a1」만 쓰고 Enter(또는 Tab)를 누르면 그 상품 이름과 단가가 채워져요. 즐겨찾기에 있는 상품이 먼저, 없으면 최근에 판 상품에서 찾아요. 라방 댓글 「a1 블랙 L」도 같은 코드로 읽어요."],
    ["사이즈 버튼", "입력칸 아래 「사이즈」 버튼을 누르면 사이즈가 들어가고 수량 칸으로 가요. 버튼 목록은 「설정 → 주문 입력 사이즈 버튼」에서 쉼표로 적어 정해요(예: 230, 235, 240 / 블랙, 아이보리). 적은 순서대로 나오고, 그 상품에 따로 쓴 사이즈가 있으면 뒤에 몇 개 더 붙어요. 비워 두면 그 상품에 자주 쓴 사이즈 순서, 처음 상품은 FREE·S·M·L·XL 이에요."],
    ["이름 비우고 넣기", "같은 고객이 하나 더 사면 고객명 칸을 비운 채 상품만 쓰고 Enter 하세요. 바로 앞에 넣은 고객(같은 날짜)의 주문으로 들어가요. 고객명 칸에 「비우면 ○○」로 누구로 들어갈지 보여요. 엑셀로 받으면 같은 날 같은 고객이 이어지는 줄은 고객명이 첫 줄에만 나와요(그 엑셀을 다시 불러와도 빈 칸은 위 고객으로 읽어요)."],
    ["같은 주문 경고", "같은 고객·같은 상품·같은 사이즈가 30초 안에 또 들어오면 「방금 같은 주문이 있어요」 창이 떠요. 정말 하나 더면 Enter(그래도 넣기), 실수면 Esc(취소). 막지는 않아요."],
    ["Esc 비우기", "입력칸에서 Esc 를 누르면 고객명·수량이 비워지고 고객명 칸으로 가요. 「상품·가격 고정」이 켜져 있으면 상품·사이즈·단가는 남아요."],
    ["입력 시간 재기", "첫 글자부터 주문 추가까지 걸린 시간을 이 기기에만 모아요(서버로 안 가요). 「단축키」 표 아래에 최근 20건 평균과, 40건이 넘으면 처음 20건보다 몇 % 빨라졌는지 보여요. 「기록 지우기」로 처음부터 다시 잴 수 있어요."],
  ] },
'''

# 업체 화면 본체에 직접 넣는 것 (혜 요청 2026-12-16 저녁) — 이미 있으면 건너뜀
CORE = [
    # 설정 「주문 입력 사이즈 버튼」 칸
    ('    ${sec("순이익 계산", "순이익")}',
     '    ${sec("주문 입력 사이즈 버튼", "사이즈")}/*qe-sz*/\n'
     '    <div class="field"><label>사이즈 버튼 (쉼표로 구분 · 적은 순서대로 버튼이 나와요)</label><input class="inp" id="sQeSizes" maxlength="200" value="${esc((Array.isArray(c.qeSizes) ? c.qeSizes : []).join(", "))}" placeholder="FREE, S, M, L, XL"></div>\n'
     '    <div class="muted" style="font-size:11px;margin-top:6px">주문 입력칸 아래 「사이즈」 버튼이 이 순서로 나와요. 그 상품에 따로 쓴 사이즈가 있으면 뒤에 몇 개 더 붙어요. 비우면 기본(FREE·S·M·L·XL)이에요. 예: 230, 235, 240, 245, 250 / 블랙, 아이보리</div>\n'
     '    ${sec("순이익 계산", "순이익")}', "/*qe-sz*/"),
    ('return { usdOn: $("#sUsdOn").checked, ',
     'return { qeSizes: $("#sQeSizes") ? [...new Set($("#sQeSizes").value.split(/[,\\n]/).map((x) => x.trim()).filter(Boolean))].slice(0, 20) : (c.qeSizes || []), usdOn: $("#sUsdOn").checked, ', "qeSizes: $(\"#sQeSizes\")"),
    # 엑셀: 같은 날 같은 고객이 이어지면 고객명은 첫 줄에만
    ('  const data = list.map((o) => ({ 날짜: o.date, 고객명: o.customerName,',
     '  const data = list.map((o, i) => ({ 날짜: o.date, 고객명: i && list[i - 1].customerName === o.customerName && list[i - 1].date === o.date ? "" : o.customerName,', "고객명: i && list[i - 1].customerName"),
    # 엑셀 불러오기: 고객명이 빈 줄 = 바로 위 고객 (위 엑셀을 다시 불러와도 그대로)
    ('    const name = String(pick(r, "고객명", "고객", "이름", "customer_name")).trim();\n    if (!name) return; // 정산 요약 줄 등',
     '    let name = String(pick(r, "고객명", "고객", "이름", "customer_name")).trim();\n    if (!name && lastNm && normDate(pick(r, "날짜", "주문일", "일자", "date"))) name = lastNm; // 이름 칸이 비면 바로 위 고객\n    if (!name) return; // 정산 요약 줄 등\n    lastNm = name;', "lastNm = name;"),
    ('  const parsed = [], bad = [];\n  rows.forEach((r, i) => {\n    let name',
     '  const parsed = [], bad = []; let lastNm = "";\n  rows.forEach((r, i) => {\n    let name', 'let lastNm = "";'),
]


# basics·SIMPLE 설정 화면은 sec(제목) 하나만 받아요 → 같은 칸을 「💰 순이익 계산」 앞에
_SZ_FIELD = CORE[0][1].split("\n", 1)[1].rsplit("\n", 1)[0]
CORE.insert(1, ('    ${sec("💰 순이익 계산")}',
                '    ${sec("주문 입력 사이즈 버튼")}/*qe-sz*/\n' + _SZ_FIELD + '\n    ${sec("💰 순이익 계산")}', "/*qe-sz*/"))


def core(s):
    for old, new, mark in CORE:
        if mark in s:
            continue
        if s.count(old) != 1:
            if any(m == mark and o != old and s.count(o) == 1 for o, _, m in CORE):
                continue   # 다른 판의 자리 (PRO ↔ basics) — 그쪽 줄이 넣어요
            raise SystemExit("quick_entry: 본체 고칠 자리를 못 찾았어요 — " + old[:40])
        s = s.replace(old, new, 1)
    return s


def apply(s):
    if 'id="orderForm"' not in s or "async function addOrder(" not in s:
        return s
    s = core(s)
    js = open(os.path.join(HERE, "quick_entry.js"), encoding="utf-8").read().rstrip() + "\n"
    if START in s:
        i, j = s.index(START), s.index(END) + len(END) + 1
        s = s[:i] + js + s[j:]
    else:
        k = s.rfind("\nboot();\n")
        if k < 0:
            raise SystemExit("quick_entry: 넣을 자리(boot 앞)를 못 찾았어요")
        s = s[:k + 1] + js + s[k + 1:]
    s = re.sub(r'  \{ id: "quick", tab: "빠른 입력", steps: \[\n.*?\n  \] \},\n', '', s, count=1, flags=re.S)
    a = '  { id: "during", tab: "라방 중", steps: ['
    if s.count(a) != 1:
        raise SystemExit("quick_entry: 사용법 넣을 자리를 못 찾았어요")
    h = HELP if "라방 댓글 사용법" in s else HELP.replace(" 라방 댓글 「a1 블랙 L」도 같은 코드로 읽어요.", "")   # 댓글 기능 없는 판
    return s.replace(a, h + a, 1)


if __name__ == "__main__":
    for f in sys.argv[1:]:
        t = open(f, encoding="utf-8").read()
        n = apply(t)
        if n != t:
            open(f, "w", encoding="utf-8").write(n)
            print("⚡ 빠른 입력:", f)
        else:
            print("그대로:", f)
