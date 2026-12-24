#!/usr/bin/env python3
"""타업체 오더 틀 → 업체별 앱 파일

사용: python3 make_shop.py <업체명> <Supabase 프로젝트 ref> <publishable 키> <출력 폴더> [--basics|--simple|--zero] [--auth-key=로그인보관이름]
  PRO(기본값) : index.html + ledger.html(가계부) + privacy.html
  --basics    : index.html + privacy.html  (basics, 「PRO 업그레이드」 안내 포함)
  --simple    : index.html + privacy.html  (가장 가벼운 SIMPLE, 「업그레이드」 안내 = basics·PRO)
  --zero      : index.html + privacy.html  (SIMPLE 에서 상품·사이즈만 뺀 ZERO)
  네 판 모두 같은 설치 SQL(sql/new-shop-setup-pro.sql)을 써요 → basics → PRO는 파일만 바꾸면 돼요
예:   python3 make_shop.py 토마토 djfeavsjnknxetighrlp sb_publishable_xxx out/tomato
      python3 make_shop.py 토마토 djfeavsjnknxetighrlp sb_publishable_xxx out/tomato --basics
"""
import os, re, sys

args = [a for a in sys.argv[1:] if not a.startswith("--")]
simple = "--simple" in sys.argv[1:]
zero = "--zero" in sys.argv[1:]
basics = "--basics" in sys.argv[1:] or simple or zero
opt = [a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--auth-key=")]
name, ref, key, out = args[:4]
if not re.fullmatch(r"[a-z0-9]{20}", ref):
    sys.exit("Supabase ref는 영문 소문자·숫자 20자예요")
if not re.fullmatch(r"sb_publishable_[A-Za-z0-9_-]+|eyJ[A-Za-z0-9._-]+", key) or "service_role" in key or key.startswith("sb_secret_"):
    sys.exit("공개 키(sb_publishable_…)만 넣어요. 비밀 키는 절대 넣지 않아요")
if any(c in name for c in '<>"&`$\\'):
    sys.exit("업체명에 특수문자 < > \" & ` $ \\ 는 쓸 수 없어요")

here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "template-zero" if zero else "template-simple" if simple else "template-basics" if basics else "template")
files = ("index.html", "privacy.html") if basics else ("index.html", "ledger.html", "privacy.html")
os.makedirs(out, exist_ok=True)
auth_key = opt[0] if opt else f"sb-{ref}-auth-token"   # Supabase 기본값과 같음 (기존 로그인 유지)
for f in files:
    s = open(os.path.join(here, f), encoding="utf-8").read()
    s = s.replace("__SHOP_NAME__", name).replace("__SUPABASE_REF__", ref).replace("__SUPABASE_KEY__", key).replace("__AUTH_KEY__", auth_key)
    if "__" in re.sub(r"__proto__|__esModule", "", s) and re.search(r"__[A-Z_]+__", s):
        sys.exit(f"{f}: 바꾸지 못한 자리표시가 남았어요: {re.findall(r'__[A-Z_]+__', s)[:3]}")
    open(os.path.join(out, f), "w", encoding="utf-8").write(s)
# 수파베이스 무료 플랜 7일 정지 방지 (3일마다 DB 깨우기) — 업체 저장소에 그대로 올려요
wf = os.path.join(out, ".github", "workflows"); os.makedirs(wf, exist_ok=True)
open(os.path.join(wf, "keepalive.yml"), "w", encoding="utf-8").write(f"""# 수파베이스 무료 플랜 7일 정지 방지: 3일마다 DB에 짧은 신호를 보냅니다.
name: keepalive
on:
  schedule:
    - cron: "17 3 */3 * *"
  workflow_dispatch:
jobs:
  ping:
    runs-on: ubuntu-latest
    steps:
      - name: ping supabase
        run: |
          curl -fsS "https://{ref}.supabase.co/rest/v1/shops?select=id&limit=1" \\
            -H "apikey: {key}" -o /dev/null -w "%{{http_code}}\\n"
""")
print(f"완료({'ZERO' if zero else 'SIMPLE' if simple else 'basics' if basics else 'PRO'}): {out}/{', '.join(files)}, .github/workflows/keepalive.yml ({name})")
