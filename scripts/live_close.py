#!/usr/bin/env python3
"""⏹ 방송 마감 버튼 넣기 (혜 요청 2026-12-16) — 여러 번 돌려도 같은 결과

  python3 scripts/live_close.py ../order/index.html     # 혜마켓 오더 (quick_entry.py 다음에)

넣는 것 (표·칸 추가 없음)
- 「주문 입력」 제목 옆 「마감」 버튼 → 한 화면: 방송 결과 한 장(주문·고객·새 고객·판매·입금·미입금·많이 팔린 상품·채널·방송 시간)
  + 「미입금 안내 한꺼번에」(기존 한 번에 창) + 「택배센터로 넘기기」(그 날짜 방송 주문) + 「결과 복사」 + 「마감하기」
- 마감하기 = 업체 설정 shop_config.data.liveClose {날짜: [마감 시각]} 기록 → 같은 날 다시 방송하면 마감 뒤 주문을 다음 회차로 따로 봄
- 사용법 「방송 마감」 탭
코드 본체는 scripts/live_close.js
"""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
START, END = "/* ⏹ 방송 마감 (scripts/live_close.py)", "/* ⏹ 방송 마감 끝 */"

HELP = '''  { id: "close", tab: "방송 마감", steps: [
    ["여는 법", "방송이 끝나면 「주문 입력」 제목 옆 「마감」을 눌러요. 지금 입력하는 날짜(달력 날짜)의 방송을 한 화면에 보여 줘요."],
    ["방송 결과 한 장", "주문 건수·개수, 고객 수(처음 산 새 고객), 방송 시간(첫 주문~마지막 주문), 판매·입금(카드 포함)·미입금 금액과 미입금 고객 수, 많이 팔린 상품, 채널별 판매가 보여요. 「결과 복사」로 카톡이나 기록용 메모에 붙여 넣어요."],
    ["미입금 안내 한꺼번에", "「미입금 안내 한꺼번에」를 누르면 그 날짜 미입금 고객의 안내 문구 창이 열려요. 고객마다 「복사」해서 카톡에 보내고, 보낸 고객은 ✓ 표시가 남아요(예전 「한 번에」 창과 같아요)."],
    ["택배센터로 넘기기", "「택배센터로 넘기기」를 누르면 택배센터가 그 날짜 「방송 주문」 화면으로 열려요. 주소 확인·송장·LoIS 엑셀은 택배센터에서 하던 대로 해요."],
    ["마감하기 · 회차", "「마감하기」를 누르면 지금 시각이 기록돼요(모든 기기 같이). 같은 날 또 방송하면 다음 「마감」에서 마감 뒤 주문만 「2회차」로 따로 보여 주고, 「오늘 전체」로 바꿔 볼 수도 있어요. 마감해도 주문은 막히지 않아요."],
  ] },
'''


def apply(s):
    if 'id="orderForm"' not in s or "async function addOrder(" not in s:
        return s
    js = open(os.path.join(HERE, "live_close.js"), encoding="utf-8").read().rstrip() + "\n"
    pc = 'closest("[data-pc-open],[data-pc-sel]")' in s   # 택배센터가 있는 판(PRO·혜마켓 오더)만 「택배센터로 넘기기」
    if not pc:
        js = js.replace("const HAS_PC = true; /*lc-pc*/", "const HAS_PC = false; /*lc-pc*/")
    if START in s:
        i, j = s.index(START), s.index(END) + len(END) + 1
        s = s[:i] + js + s[j:]
    else:
        k = s.rfind("\nboot();\n")
        if k < 0:
            raise SystemExit("live_close: 넣을 자리(boot 앞)를 못 찾았어요")
        s = s[:k + 1] + js + s[k + 1:]
    s = re.sub(r'  \{ id: "close", tab: "방송 마감", steps: \[\n.*?\n  \] \},\n', '', s, count=1, flags=re.S)
    a = '  { id: "after", tab: "라방 후", steps: ['
    if s.count(a) != 1:
        raise SystemExit("live_close: 사용법 넣을 자리를 못 찾았어요")
    h = HELP if pc else re.sub(r'    \["택배센터로 넘기기".*?\n', '', HELP).replace("+ 택배센터로 넘기기 ", "").replace(" + 「택배센터로 넘기기」", "")
    return s.replace(a, h + a, 1)


if __name__ == "__main__":
    for f in sys.argv[1:]:
        t = open(f, encoding="utf-8").read()
        n = apply(t)
        if n != t:
            open(f, "w", encoding="utf-8").write(n)
            print("⏹ 방송 마감:", f)
        else:
            print("그대로:", f)
