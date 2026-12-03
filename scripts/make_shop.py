#!/usr/bin/env python3
"""타업체 오더 PRO 틀 → 업체별 index.html + privacy.html

사용: python3 make_shop.py <업체명> <Supabase 프로젝트 ref> <publishable 키> <출력 폴더>
예:   python3 make_shop.py 토마토 djfeavsjnknxetighrlp sb_publishable_xxx out/tomato
"""
import os, re, sys

name, ref, key, out = sys.argv[1:5]
if not re.fullmatch(r"[a-z0-9]{20}", ref):
    sys.exit("Supabase ref는 영문 소문자·숫자 20자예요")
if not re.fullmatch(r"sb_publishable_[A-Za-z0-9_-]+|eyJ[A-Za-z0-9._-]+", key) or "service_role" in key or key.startswith("sb_secret_"):
    sys.exit("공개 키(sb_publishable_…)만 넣어요. 비밀 키는 절대 넣지 않아요")
if any(c in name for c in '<>"&`$\\'):
    sys.exit("업체명에 특수문자 < > \" & ` $ \\ 는 쓸 수 없어요")

here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "template")
os.makedirs(out, exist_ok=True)
for f in ("index.html", "privacy.html"):
    s = open(os.path.join(here, f), encoding="utf-8").read()
    s = s.replace("__SHOP_NAME__", name).replace("__SUPABASE_REF__", ref).replace("__SUPABASE_KEY__", key)
    if "__" in re.sub(r"__proto__|__esModule", "", s) and re.search(r"__[A-Z_]+__", s):
        sys.exit(f"{f}: 바꾸지 못한 자리표시가 남았어요: {re.findall(r'__[A-Z_]+__', s)[:3]}")
    open(os.path.join(out, f), "w", encoding="utf-8").write(s)
print(f"완료: {out}/index.html, privacy.html ({name})")
