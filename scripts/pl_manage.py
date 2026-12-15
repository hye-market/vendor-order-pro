#!/usr/bin/env python3
"""📒 손익관리 넣기 (혜 요청 2026-12-15 「오더프로그램 손익관리 기능 개발 명세서」) — 여러 번 돌려도 같은 결과

  python3 scripts/pl_manage.py ../order/index.html        # 혜마켓 오더
  업체 PRO 틀은 brand_ohye.py 가 board_more 다음에 자동으로 불러요 (basics·SIMPLE 은 안 넣음, 2026-12-15 혜 결정 「업체 PRO에도 같이」)

넣는 것
- 위쪽(컴퓨터는 왼쪽 남색 메뉴) 「📒 손익」 버튼 + 주소 끝 #손익 → 손익관리 화면 (사장님 계정만)
  📊 손익 대시보드 · 🏷 업체·상품 마진 · 💳 비용·수수료 · ✅ 정산·확정 손익 · 🔎 주문별 근거 · 🕘 수정 이력
- 코드 본체는 scripts/pl_manage.js (이 스크립트가 그대로 끼워 넣어요)
- 저장은 업체 설정 shop_config.data.pl — 표를 새로 만들지 않아요 (SQL·백업 목록 고칠 것 없음)
- 사용법 「📒 손익관리」 탭
"""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
START, END = "/* 📒 손익관리 (scripts/pl_manage.py)", "/* 📒 손익관리 끝 */"
ANCHOR = "// ===== 👥 고객관리 · 🤖 AI 경영비서 끝 =====\n"
BTN_AFTER = 'id="bAi" title="AI 경영비서 — 오늘의 브리핑·상품 추천·고객 챙기기·물어보기"><span class="always" style="display:inline">🤖</span><span class="lbl">비서</span></button>'
BTN_BEFORE = '<button class="btn" id="bTheme"'
BTN = '\n      <button class="btn" id="bPl" title="손익관리 — 업체·상품 마진 · 비용 · 예상/확정 손익 · 대시보드"><span class="always" style="display:inline">📒</span><span class="lbl">손익</span></button>'

HELP = '''  { id: "pl", tab: "📒 손익관리", steps: [
    ["여는 법", "위쪽(컴퓨터는 왼쪽 메뉴) 「📒 손익」 버튼이나 주소 끝에 #손익. 사장님 계정에서만 열려요(마진·매입가가 담겨 있어요). ✕ 닫기나 Esc로 주문 화면에 돌아와요. 주문을 넣는 순간 손익이 자동으로 계산돼요."],
    ["① 업체·상품 마진", "「🏷 업체·상품 마진」 → 「+ 업체 추가」로 매입처와 기본 마진율을 넣어요. 기준은 두 가지: 판매가 기준 마진(30% = 1만원에 팔면 매입가 7천원) · 매입가 기준 가산(30% = 매입가에 30% 붙여 팜). 아래 상품 표에서 상품마다 업체를 고르고(체크 후 「한 번에 정하기」도 돼요), 다르게 받는 상품만 「개별 마진 %」를 넣어요. 실제 매입가를 알면 「매입가」 칸에 넣어요(원가표와 같아요). 「💾 바꾼 것 저장」."],
    ["계산 순서", "직접 고친 값 → 원가표 매입가 → 상품 개별 마진 → 업체 기본 마진 → 기본 순이익 비율(설정, 추정) 순서로 써요. 마진·매입가·업체·수수료를 바꾸면 지금부터 들어오는 주문에만 적용되고 지난 주문은 그때 값 그대로예요(처음 넣는 값만 지난 주문에도 적용)."],
    ["② 비용·수수료", "「💳 비용·수수료」: 카드 수수료 %·택배비·포장비(같은 날 같은 고객·같은 채널 = 택배 1건) · 채널별 수수료(수수료율 %, 건당 고정, 결제 조건 전체/카드만/계좌만, 시작~종료일) · 광고비·배송비·포장비·기타 비용 직접 넣기(채널 고르면 그 채널에서 빠짐). 쓰던 수수료를 바꾸면 어제까지 예전 비율·오늘부터 새 비율로 자동으로 나눠요. 채널 수수료가 있는 채널은 카드 수수료가 그 안에 들어 있다고 봐요."],
    ["③ 예상 손익", "「📊 손익 대시보드」: 기간(오늘·7일·30일·이번 달·지난달·90일·올해·직접)과 채널을 골라요. 매출 → 매출총이익(매출−매입원가) → 예상 영업이익(−수수료·택배·포장·광고비 등) → 예상 순이익(−기타 비용·환불)과 수익률. 일별·주별·월별 흐름, 업체별·채널별·상품별 수익(이익 큰 순·손해 큰 순 등). 「추정」 표시 = 매입가·마진이 없어 기본 비율로 계산한 상품."],
    ["④ 정산·확정 손익", "「✅ 정산·확정 손익」: 채널별 예상 정산금액(매출+받은 택배비−할인−예상 수수료)과 상태(정산 전/일부/확정). 「정산 입력」에 실제 판매금액·수수료·환불(부분 환불 포함)·통장에 들어온 정산금액을 넣거나 「📤 정산 엑셀 올리기」로 오픈마켓 정산서를 그대로 올려요(열을 알아서 찾아요). 확정하면 차액과 확정 영업이익(예상+차액)이 남고 그 기간 손익이 잠겨요. 같은 채널·같은 기간, 이미 올린 엑셀 줄은 다시 정산되지 않아요. 잘못 넣으면 「확정 취소」."],
    ["🔎 근거·🕘 이력", "「🔎 주문별 근거」: 주문 한 줄마다 매입원가·수수료를 무엇으로 계산했는지 보여요. 실제 값이 다르면 ✏로 그 주문만 고쳐요(정산 확정된 주문은 🔒). 「🕘 수정 이력」에 바꾼 때·사람·내용이 모두 남아요. 「📥 엑셀」은 보고 있는 기간의 요약·일별·업체별·채널별·상품별·주문별 근거·정산을 한 파일로 받아요."],
  ] },
'''


def is_pro(s):   # 오더 PRO(혜마켓 오더·업체 PRO 틀)만 — basics·SIMPLE 은 채널·원가 구조가 달라 넣지 않아요
    return "const chList" in s and "async setCosts(" in s and "async function patchConfig(" in s


def apply(s):
    if not is_pro(s):
        return s
    js = open(os.path.join(HERE, "pl_manage.js"), encoding="utf-8").read().rstrip() + "\n"
    if START in s:
        i, j = s.index(START), s.index(END) + len(END) + 1
        s = s[:i] + js + s[j:]
    elif s.count(ANCHOR) == 1:   # 혜마켓 오더: AI 경영비서 뒤
        s = s.replace(ANCHOR, ANCHOR + js, 1)
    else:   # 업체 PRO 틀: 앱 시작(boot) 바로 앞
        k = s.rfind("\nboot();\n})();")
        if k < 0:
            raise SystemExit("pl_manage: 손익관리 넣을 자리를 못 찾았어요")
        s = s[:k + 1] + js + s[k + 1:]
    if 'id="bPl"' not in s:
        if s.count(BTN_AFTER) == 1:
            s = s.replace(BTN_AFTER, BTN_AFTER + BTN, 1)
        elif s.count(BTN_BEFORE) == 1:
            s = s.replace(BTN_BEFORE, BTN.strip() + "\n      " + BTN_BEFORE, 1)
        else:
            raise SystemExit("pl_manage: 📒 버튼 자리를 못 찾았어요")
    s = re.sub(r'  \{ id: "pl", tab: "📒 손익관리", steps: \[\n.*?\n  \] \},\n', '', s, count=1, flags=re.S)
    for a in ('  { id: "ai", tab: "🤖 AI 비서", steps: [', '  { id: "before", tab: "라방 전", steps: ['):
        if s.count(a) == 1:
            return s.replace(a, HELP + a, 1)
    raise SystemExit("pl_manage: 사용법 넣을 자리를 못 찾았어요")


if __name__ == "__main__":
    for f in sys.argv[1:]:
        s = open(f, encoding="utf-8").read()
        n = apply(s)
        if n != s:
            open(f, "w", encoding="utf-8").write(n)
            print("📒 손익관리:", f)
        else:
            print("그대로:", f)
