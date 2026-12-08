#!/usr/bin/env python3
"""체험상점 basics(demo-basics/) → 타업체 오더 basics 판매용 틀(template-basics/)

바꾸는 것
 - 업체명 「체험상점」 → __SHOP_NAME__
 - 체험 서버 주소·공개 키 → __SUPABASE_REF__ · __SUPABASE_KEY__
 - 체험 로그인 보관 이름 → __AUTH_KEY__ (make_shop.py 기본값 sb-<ref>-auth-token = 기존 업체 로그인 그대로)
 - 「PRO 체험해 보기」 링크 ../demo/ → 전체 주소 (업체 저장소에서도 열리게)
 그대로 두는 것: 「혜랑이 문의」 노란 버튼, 「PRO 업그레이드」 보라 버튼·안내 창, 사용법 「문의·PRO」 탭

사용: python3 build_basics.py <demo-basics 폴더> <출력 폴더>
바꿀 자리 개수가 예상과 다르면 멈추고 어디인지 알려 줍니다.
"""
import os, re, sys

src, dst = sys.argv[1], sys.argv[2]
DEMO_REF = "pderfthftwkemhyxwrzx"
DEMO_KEY = "sb_publishable_fhfbUFfz6MUVbF2yGutuIw_mPk9eSlu"
PRO_DEMO = "https://hye-market.github.io/vendor-order-pro/demo/"


def rep(h, old, new, count, f):
    n = h.count(old)
    if n != count:
        sys.exit(f"[실패] {f}: {count}번 있어야 하는데 {n}번: {old[:80]!r}")
    return h.replace(old, new)


os.makedirs(dst, exist_ok=True)

# ── index.html ──
f = "index.html"
h = open(os.path.join(src, f), encoding="utf-8").read()
h = re.sub(r'<script>/\*ohye-demo-redirect\*/.*?</script>\n', '', h, count=1)   # 예전 데모 주소 → 새 데모(24시간) 이동 줄은 판매본에 넣지 않아요
h = rep(h, "<title>체험상점 오더</title>", "<title>__SHOP_NAME__ 오더</title>", 1, f)
h = rep(h, 'title: "체험상점",', 'title: "__SHOP_NAME__",', 1, f)
h = rep(h, 'placeholder="예: 체험상점"', 'placeholder="예: 우리가게"', 1, f)
h = rep(h, DEMO_REF, "__SUPABASE_REF__", 3, f)          # 보안 머리말(CSP https·wss) + 설정 칸
h = rep(h, DEMO_KEY, "__SUPABASE_KEY__", 1, f)
h = rep(h, 'storageKey: "demo-vendor-basic-auth"', 'storageKey: "__AUTH_KEY__"', 1, f)
h = rep(h, 'const PRO_DEMO_URL = "../demo/";', f'const PRO_DEMO_URL = "{PRO_DEMO}";', 1, f)
# 사용법 「문의·PRO」 탭 맨 앞에: 앱 주소·로그인 (판매본만 — 새 업체는 app/ 에서 아이디로, 기존 업체는 app/?s=코드)
h = rep(h, '  { id: "ask", tab: "문의·PRO", steps: [\n',
        '  { id: "ask", tab: "문의·PRO", steps: [\n'
        '    ["앱 주소·로그인", "오더혜는 모든 업체가 같은 앱을 써요. 주소 orderhye.github.io/app/ 에서 오더혜가 보내 준 아이디·비밀번호로 로그인하면 우리 가게가 바로 열려요 (업체 코드 없어도 돼요). 폰은 주소를 연 뒤 공유 → 「홈 화면에 추가」 하면 앱처럼 열려요. 컴퓨터·태블릿도 같은 주소예요. 예전부터 「?s=업체코드」 주소로 쓰던 업체는 그 주소 그대로 쓰면 돼요."],\n', 1, f)
# 남아도 되는 곳: PRO 안내 창의 「PRO 체험상점」 설명뿐
bad = [line for line in h.splitlines() if "체험상점" in line and "PRO 체험상점" not in line]
if bad:
    sys.exit(f"[실패] {f}: 체험상점 글자가 남았어요: {bad[0][:120]!r}")
if "demo-vendor" in h or DEMO_REF in h or DEMO_KEY in h:
    sys.exit(f"[실패] {f}: 체험 서버 정보가 남았어요")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from brand_ohye import brand   # 오더혜 로고·서명·문의(카카오톡 채널)
import datetime as _dt   # 🏷 화면 맨 아래 「오더 basics 1.1 · 빌드 ○○」 빌드 번호
h = rep(h, 'BASICS_BUILD = "__BUILD__"', 'BASICS_BUILD = "' + _dt.datetime.now(_dt.timezone(_dt.timedelta(hours=9))).strftime("%y%m%d%H%M") + '"', 1, f)
h = brand(h, True)
open(os.path.join(dst, f), "w", encoding="utf-8").write(h)

# ── privacy.html ──
f = "privacy.html"
p = open(os.path.join(src, f), encoding="utf-8").read()
if p.count("체험상점") < 5:
    sys.exit(f"[실패] {f}: 체험상점 자리가 예상보다 적어요")
p = p.replace("체험상점", "__SHOP_NAME__")
if "체험" in p or DEMO_REF in p:
    sys.exit(f"[실패] {f}: 체험 글자·서버 정보가 남았어요")
p = brand(p, True)
open(os.path.join(dst, f), "w", encoding="utf-8").write(p)

print(f"완료: {dst}/index.html, privacy.html (basics 판매용 틀)")
