#!/usr/bin/env python3
"""오더 basics 판매용 틀(template-basics/) → 오더 SIMPLE 판매용 틀(template-simple/)

SIMPLE = basics 에서 라방에 꼭 필요한 것만 남긴 가장 가벼운 판 (월 4,900원 — 2026-12-16 혜 요금 변경, 2026-12-09 혜 결정: C안 + 차액)
 남기는 것: 주문 입력(상품·가격 고정 포함) · 주문 목록·수정·삭제·휴지통 · 입금/카드 체크 · 전체 입금 · 전체 삭제(엑셀 백업 후)
           당일 숫자 3개(판매총액·입금·미입금) · 당일 고객별 구매·입금 · 고객별 미입금 + 입금 안내 문구 복사
           ₩ 입금액 차액 + 「입금 차액 고객」 칸·차액 안내 문구 · 상품/품목별 수량 · 엑셀 저장 · 메모 · 고객 검색·고객 정보
           오더혜 문의·송금 · 사용법 · 비밀번호 변경 · 밝게/어둡게 · PC·태블릿·폰
 숨기는 것: 월 숫자·순이익(원가표) · 고객 정산서 · 누적 미입금(거파)·월/총 누적 합계 · 매출 그래프 · 즐겨찾기 · 달러
           포장 완료 체크 · 엑셀 불러오기 · 백업 · 월초기화·매출초기화·초기화 · 브랜드 색 · 저장 공간 표시
 서버·데이터는 basics 와 똑같아요 → SIMPLE ↔ basics ↔ PRO 로 바꿔도 주문·고객·아이디 그대로

사용: python3 scripts/build_simple.py [template-basics] [template-simple]
basics 틀을 다시 뽑으면(build_basics.py) 이것도 다시 돌려요. 바꿀 자리 개수가 다르면 멈추고 어디인지 알려 줘요.
"""
import os, re, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "template-basics")
dst = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "template-simple")
SIMPLE_VER = "1.4"
BASICS_DEMO = "https://orderhye.github.io/app/?s=demo-basics"
PRO_DEMO = "https://orderhye.github.io/app/?s=demo"


def rep(h, old, new, count=1, f="index.html"):
    n = h.count(old)
    if n != count:
        sys.exit(f"[실패] {f}: {count}번 있어야 하는데 {n}번: {old[:90]!r}")
    return h.replace(old, new)


def cut(h, start, end, new, f="index.html"):
    """start 부터 end 앞까지를 new 로 (start·end 는 한 번씩만 있어야 해요)"""
    a = h.find(start)
    if a < 0 or h.count(start) != 1: sys.exit(f"[실패] {f}: 시작 자리 {start[:70]!r}")
    b = h.find(end, a)
    if b < 0: sys.exit(f"[실패] {f}: 끝 자리 {end[:70]!r}")
    return h[:a] + new + h[b:]


os.makedirs(dst, exist_ok=True)
f = "index.html"
h = open(os.path.join(src, f), encoding="utf-8").read()

# ── 이름·첫 화면 ──
h = rep(h, '<span class="ed">BASIC</span>', '<span class="ed">SIMPLE</span>', 5)
h = rep(h, "라방 주문 입력부터 입금 확인, 고객 정산서까지<br>오늘 장부를 한 화면에서 정리해요.",
        "주문 받고, 입금 확인하고, 안내 문구 복사까지<br>꼭 필요한 것만 한 화면에 담았어요.")
h = rep(h, "처음이시네요! <b>업체명</b>과 <b>브랜드 색</b>을 먼저 정해 주세요.",
        "처음이시네요! <b>업체명</b>과 <b>입금 계좌</b>를 먼저 넣어 주세요.")
h = rep(h, 'const BASICS_VER = "1.5"', f'const BASICS_VER = "{SIMPLE_VER}"')
h = rep(h, "`오더 BASIC ${BASICS_VER}", "`오더 SIMPLE ${BASICS_VER}")
h = rep(h, '<meta name="viewport"', '<meta name="app-edition" content="simple">\n<meta name="viewport"')

# ── 위쪽 버튼: 업그레이드(basics·PRO 안내) ──
h = rep(h, 'title="PRO 업그레이드 안내"><svg', 'title="BASIC·PRO 업그레이드 안내"><svg')
h = rep(h, '<b>PRO</b><span class="lbl">업그레이드</span></button>', '<b class="upS">UP</b><span class="lbl">업그레이드</span></button>')   # 폰은 「UP」 (한 줄에 들어가게)
# 폰 「⋯ 더보기」: 비밀번호 변경·로그아웃만
h, n = re.subn(r'const items = \[\["bBackup", .*?\], \["bReset", [^\]]*\], (\["bPw")', r'const items = [\1', h, count=1)
if n != 1: sys.exit("[실패] 더보기 목록")
# 불러오기 기간 고르기는 숨김(최근 3개월 기본 그대로)
h = rep(h, '<label class="row muted" style="gap:4px;font-size:12px" title="주문이 많을 때',
        '<label class="row muted sx-cut" style="gap:4px;font-size:12px" title="주문이 많을 때')

# ── 숨기는 칸 (버튼 연결 코드는 그대로 두고 화면에서만 빼요) ──
CSS = ('<style id="simple-cut">/* 오더 SIMPLE: basics 에서 숨긴 것 (scripts/build_simple.py) */'
       '#bBackup,#bImport,#bMonth,#bSales,#bReset,#favBar,#usdIn,#fTotalUsd,#ring,#usageTxt,#statement,#panels2,#costPanel,#chartPanel,.sx-cut{display:none!important}'
       '@media (min-width:701px){#bUpg .upS{display:none}}</style>\n</head>')
h = rep(h, "</head>", CSS)

# ── 그리기: 정산서·원가표·그래프·누적 칸 안 그림 ──
h = rep(h, "renderStatement(); renderPanels(D); renderProducts(D); renderCosts(D); renderChart();", "renderPanels(D); renderProducts(D);")
h = rep(h, '${card("월 판매총액", m.mTotal, "c-primary", "", "", "", " mo")}${card("월 순매출(입금)", m.mPaid, "c-success", "", "", "", " mo")}${card("월 순이익(추정)", m.mProfit, "c-primary", "", pSub, pTip, " mo")}', "")
h = rep(h, '<div class="metrics m6">', '<div class="metrics">')
h, n = re.subn(r'\n    \+ panel\("yearunpaid", .*?\n', "\n", h, count=1)
if n != 1: sys.exit("[실패] 누적 미입금 칸")
h, n = re.subn(r'\n  setHTML\(\$\("#panels2"\), panel\("monthly".*?\n', "\n", h, count=1)
if n != 1: sys.exit("[실패] 월/총 누적 칸")
h = rep(h, '<input type="checkbox" data-act="pcheck" data-key="${key}" data-name="${esc(d.customerName)}" ${on ? "checked" : ""} title="포장 완료 표시">', "")
# 달러는 SIMPLE 에서 쓰지 않아요 (설정에 남아 있어도 꺼진 것으로)
h = rep(h, "const fxOn = () => !!(S.config.usdOn && Number(S.config.fxRate) > 0);", "const fxOn = () => false;")

# ── ⚙ 설정: 업체명·입금 계좌·입금액 차액·미입금 안내 문구만 보이게 ──
h = rep(h, '<div class="field"><label>브랜드 색</label>', '<div class="field" hidden><label>브랜드 색</label>')
h = rep(h, '    ${sec("💰 순이익 계산")}', '    <div hidden>${sec("💰 순이익 계산")}')
h = rep(h, '    ${sec("🏦 입금 계좌', '    </div>${sec("🏦 입금 계좌')
h = rep(h, '    ${sec("💵 달러·환율', '    <div hidden>${sec("💵 달러·환율')
h = rep(h, '    ${sec("₩ 입금액 차액")}', '    </div>${sec("₩ 입금액 차액")}')
h = rep(h, '    ${sec("📌 누적 미입금(거파) 안내 문구")}', '    <div hidden>${sec("📌 누적 미입금(거파) 안내 문구")}')
h, n = re.subn(r'(기본 문구로 되돌리기</span></button></div>\n)(    </div>`;\n  const ok = await modal\(\{\n    title: "⚙ 업체 설정")',
               r'\1    </div>\n\2', h, count=1)
if n != 1: sys.exit("[실패] 설정 끝 자리")
h = rep(h, "(미입금 안내·정산서 문구에 들어가요)", "(미입금·차액 안내 문구에 들어가요)")

# ── 업그레이드 안내 창: basics · PRO ──
UPG = '''const UPG_PLANS = [
  ["basics", "오더 BASIC", "월 9,900원 (하루 330원)", "${BASICS_DEMO}", ["월 판매총액·순이익(원가표)", "고객 정산서(카톡 복사·엑셀)", "누적 미입금·월/총 누적 합계·VIP", "매출 그래프", "상품 즐겨찾기·방송 세트", "달러·해외 고객 정산서", "엑셀 불러오기·백업·월초기화"]],
  ["pro", "오더 PRO", "월 14,900원 (하루 497원)", "${PRO_DEMO}", ["BASIC 기능 모두", "플랫폼별 수익 · 손익관리", "택배센터 (LoIS 엑셀·송장·주소록)", "가계부", "킵·주의 고객", "할인/쿠폰 · 택배비 자동", "출고 방법 · 판매채널 · TOP 10"]],
];
function openUpgrade() {
  modal({ title: "⭐ 업그레이드 안내", okText: "닫기", cancelText: null,
    bodyHTML: `<p class="muted" style="margin:0 0 8px;font-size:13px;line-height:1.55">지금 쓰는 건 <b style="color:var(--text)">오더 SIMPLE</b>이에요. 올려도 업그레이드 비용·설치비는 따로 없어요. 더 필요하면 언제든 올릴 수 있어요.</p>
      ${UPG_PLANS.map(([k, t, p, demo, fs]) => `<div class="upgi" style="display:block;border:1px solid var(--border);border-radius:12px;padding:12px 14px;margin-top:8px"><div class="row between"><b style="font-size:15px">${t}</b><span class="muted" style="font-size:12.5px">${p}</span></div><ul style="margin:8px 0 8px;padding-left:18px;font-size:12.5px;line-height:1.6">${fs.map((x) => `<li>${x}</li>`).join("")}</ul><a class="btn sm always" href="${demo}" target="_blank" rel="noopener">${t} 데모 보기</a></div>`).join("")}
      <div class="upgnote" style="margin-top:10px">✔ 바꿔도 지금까지 넣은 주문·고객과 아이디·비밀번호는 그대로예요.<br>✔ 업체전용(독립 데이터·전용 계정·별도 환경)·맞춤개발(추가 기능·별도 화면·업무방식 변경)은 상담 후 견적이에요.</div>
      <div class="upgbtns"><a class="btn ask always" href="${KAKAO_URL}" target="_blank" rel="noopener">💬 업그레이드 문의</a></div>`,
    onMount: (r) => { r.querySelector(".modal").style.maxWidth = "520px"; } });
}
'''.replace("${BASICS_DEMO}", BASICS_DEMO).replace("${PRO_DEMO}", PRO_DEMO)
h = cut(h, "const PRO_DEMO_URL = ", "function openHelp(", UPG)

# ── 사용법 (🆕 업데이트 탭은 news.py 가 그대로 관리) ──
HELP = '''  { id: "before", tab: "라방 전", steps: [
    ["앱 열기", "컴퓨터·태블릿·폰에서 앱을 열고 아이디·비밀번호로 로그인해요. 위쪽에 「● 실시간 동기화」가 보이면 모든 기기가 같은 주문을 봐요."],
    ["처음 한 번: 설정", "위쪽 ⚙ 설정에서 업체명과 입금 계좌(은행·예금주·계좌번호)를 넣어요. 계좌는 미입금·차액 안내 문구에 자동으로 들어가요."],
    ["날짜 확인", "「주문 입력」 옆 날짜가 오늘인지 봐요. 달력에서 굵은 날짜는 주문이 있는 날이에요."],
    ["오늘 메모", "오른쪽 「메모」에 오늘 라방 상품·공지를 적어 두면 모든 기기에서 같이 보여요."],
  ] },
  { id: "during", tab: "라방 중", steps: [
    ["주문 받기", "고객명 → 상품 → 사이즈 → 수량 → 단가 순서로 쓰고 엔터를 누르면 다음 칸으로, 마지막 칸에서 엔터를 누르면 주문이 들어가요. 폰에서는 「주문 추가」 버튼을 눌러요."],
    ["🔁 연속 입력", "한 고객이 여러 개 살 때 「주문 입력」 옆 「연속 입력」을 켜요. 주문을 넣어도 고객명이 남고 상품칸으로 바로 가요. 다음 고객은 고객명만 고쳐 쓰면 돼요(끄기 전까지 유지). 컴퓨터에선 단가칸 Shift+Enter 로 한 번만 남길 수도 있어요."],
    ["📌 상품·가격 고정", "한 상품을 여러 고객이 살 때 「상품·가격 고정」을 켜면 상품·사이즈·단가가 그대로 남아요. 그다음부터는 고객명만 쓰고 엔터."],
    ["입금·카드", "주문할 때 「입금」에 체크하거나, 목록에서 입금 칸을 눌러요. 카드 결제는 「카드」에 체크해요(카드도 입금된 것으로 쳐요)."],
    ["여러 명이 같이 입력", "한 사람은 폰, 한 사람은 컴퓨터로 입력해도 같은 목록에 바로 쌓여요."],
    ["잘못 넣었을 때", "목록의 연필 버튼으로 고치고, 체크해서 「선택 삭제」로 지워요. 지운 주문은 「휴지통」에 30일 남아서 되돌릴 수 있어요."],
  ] },
  { id: "after", tab: "라방 후", steps: [
    ["숫자 3개", "맨 위는 그날 판매총액(흰 글씨) · 입금(초록) · 미입금(빨강)이에요."],
    ["미입금 안내", "「고객별 미입금」에서 고객 옆 복사 버튼을 누르면 주문 내역 + 금액 + 계좌가 담긴 문구가 복사돼요. 「○명 한 번에」로 모두에게 차례로 복사할 수도 있어요. 문구는 ⚙ 설정에서 바꿔요."],
    ["₩ 입금액 차액", "고객이 상품액과 다른 금액을 보냈으면 「당일 고객별 구매·입금」에서 이름 옆 「₩ 입금액」을 눌러 실제 들어온 금액을 적어요. 부족(빨강)·더 받음(파랑)·일치(✓)가 바로 보여요. 「입금 체크도 같이 하기」를 켜 두면 입금 체크까지 한 번에 돼요."],
    ["₩ 입금 차액 고객", "차액이 남은 고객은 「₩ 입금 차액 고객」 칸에 모여요. 복사 버튼으로 차액 안내 문구(부족하면 남은 금액 입금 부탁, 더 받았으면 환불·차감 안내)를 보내면 「📨 안내함」, 이틀이 지나도 그대로면 「⏰ 다시 안내」로 바뀌어요. ✓로 해결 표시."],
    ["상품별 수량", "「상품/품목별 수량」에서 오늘 나간 상품 개수를 봐요. 포장·주문 넣을 때 써요."],
    ["엑셀", "위쪽 「엑셀」로 주문을 엑셀 파일로 받아요. 하루 한 번 받아 두면 안심이에요."],
    ["하루 정리", "주문을 다 정리했으면 목록 위 「전체 삭제」를 눌러요. 먼저 엑셀로 저장한 뒤 지워요."],
  ] },
  { id: "device", tab: "기기별 팁", steps: [
    ["컴퓨터", "키보드 엔터로 빠르게 입력할 수 있어 라방 중 메인 입력용으로 좋아요."],
    ["태블릿", "가로로 두면 컴퓨터처럼 표로, 세로로 두면 폰처럼 카드로 보여요."],
    ["휴대폰", "주문이 카드 모양으로 보여요. 「입금 | 카드」 버튼으로 켜고 끄고, 연필 버튼으로 고쳐요. 공유 → 「홈 화면에 추가」 하면 앱처럼 열려요. 비밀번호 변경·로그아웃은 ⋯ 안에 있어요."],
    ["버전 확인", "화면 맨 아래 「오더 SIMPLE 1.4 · 빌드 ○○」가 지금 버전이에요. 문의할 때 같이 알려 주면 더 빨리 도와드려요."],
  ] },
  { id: "ask", tab: "문의·업그레이드", steps: [
    ["앱 주소·로그인", "주소 orderhye.github.io/app/ 에서 오더혜가 보내 준 아이디·비밀번호로 로그인하면 우리 가게가 바로 열려요. 컴퓨터·태블릿·폰 모두 같은 주소예요."],
    ["오더혜 문의", "위쪽 노란 「오더혜 문의」(폰은 「문의」)를 누르면 오더혜 카카오톡 채널이 열려요. 궁금한 점이나 오류가 있으면 편하게 물어봐요."],
    ["오더혜 송금", "위쪽 초록 「오더혜 송금」(폰은 「송금」)에서 이용료(월정액, 처음 한 번 설치비 5,000원)를 체크하고 보내요."],
    ["업그레이드", "위쪽 보라색 「업그레이드」를 누르면 BASIC·PRO에 더 있는 기능과 데모를 볼 수 있어요. 바꿔도 주문·고객·아이디는 그대로예요. 신청은 「업그레이드 문의」로 해요."],
  ] },
];
'''
h = cut(h, '  { id: "before", tab: "라방 전", steps: [\n', "const KAKAO_URL = ", HELP)

# ── 남으면 안 되는 것 ──
for bad in ("PRO_DEMO_URL", "PRO_FEATURES", "오더 BASIC ${", "고객 정산서까지"):
    if bad in h: sys.exit(f"[실패] SIMPLE 틀에 {bad!r} 가 남았어요")
for k in ("__SHOP_NAME__", "__SUPABASE_REF__", "__SUPABASE_KEY__", "__AUTH_KEY__"):
    if k not in h: sys.exit(f"[실패] 자리표시 {k} 가 없어요")
if not re.search(r"</html>\s*$", h): sys.exit("[실패] 파일 끝")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from qty_unit import apply as qtyunit   # 🔢 수량 단위 (사용법 줄까지)
h = qtyunit(h)
from fast_table import apply as fasttable   # ⚡ 주문 표 칸 너비를 이 판의 칸에 맞춰 다시
h = fasttable(h)
open(os.path.join(dst, "index.html"), "w", encoding="utf-8").write(h)

# ── privacy.html: basics 와 같아요 ──
p = open(os.path.join(src, "privacy.html"), encoding="utf-8").read()
open(os.path.join(dst, "privacy.html"), "w", encoding="utf-8").write(p)
print(f"완료: {dst}/index.html, privacy.html (오더 SIMPLE 판매용 틀)")
