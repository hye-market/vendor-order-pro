#!/usr/bin/env python3
"""오더혜 앱(app/)에 업체 등록 · 판 바꾸기 · 정지/다시 열기

  새 업체:   python3 add_shop.py <업체코드> <업체명> <Supabase ref> <publishable 키> [--pro] [--auth-key=이름]
  PRO로:     python3 add_shop.py <업체코드> --pro
  basics로:  python3 add_shop.py <업체코드> --basics
  SIMPLE로:  python3 add_shop.py <업체코드> --simple   (데이터·로그인 그대로, 화면만 SIMPLE)
  ZERO로:    python3 add_shop.py <업체코드> --zero     (SIMPLE 에서 닉네임·상품·사이즈 입력을 뺀 화면, 데이터·로그인 그대로)
  정지:      python3 add_shop.py <업체코드> --pause      (이용료 미납 등 — 데이터는 그대로)
  다시 열기: python3 add_shop.py <업체코드> --resume
  요금:      python3 add_shop.py <업체코드> --free      (월정액 없이 무료 — 기존 3업체 basics)
             python3 add_shop.py <업체코드> --monthly   (월정액: ZERO 월 1,900원 · SIMPLE 월 4,900원 · BASIC 월 9,900원 · PRO 월 14,900원 — 2026-12-16 새 요금, 설치비 5,000원 별도, 새 업체 기본값)
  목록:      python3 add_shop.py --list

업체 주소(신규): https://orderhye.github.io/app/?s=<업체코드>  · 기존 3업체: https://hye-market.github.io/vendor-order-pro/app/?s=<코드>
"""
import glob, json, os, re, sys

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app", "s")
APP = "https://orderhye.github.io/app/?s="          # 신규 업체 주소 (오더혜)
OLD_APP = "https://hye-market.github.io/vendor-order-pro/app/?s="   # 기존 3업체 주소 (그대로 써도 돼요)
args = [a for a in sys.argv[1:] if not a.startswith("--")]
flags = {a.split("=", 1)[0]: (a.split("=", 1)[1] if "=" in a else True) for a in sys.argv[1:] if a.startswith("--")}

if "--list" in flags:
    for f in sorted(glob.glob(os.path.join(HERE, "*.json"))):
        d = json.load(open(f, encoding="utf-8"))
        fee = "무료" if d.get("billing") == "free" else "월정액"
        print(f"{os.path.basename(f)[:-5]:16} {d['edition']:7} {fee:4} {'⏸ 정지' if d.get('paused') else '●  사용'}  {d['name']}  {d['ref']}")
    sys.exit(0)

if not args:
    sys.exit(__doc__)
code = args[0]
if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,29}", code):
    sys.exit("업체코드는 영문 소문자·숫자·- 로 2~30자예요 (예: tomato)")
path = os.path.join(HERE, code + ".json")
d = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else None

if len(args) >= 4:
    name, ref, key = args[1], args[2], args[3]
    if any(c in name for c in '<>"&`$\\') or not (0 < len(name) <= 30):
        sys.exit("업체명은 30자 이내, < > \" & ` $ \\ 는 쓸 수 없어요")
    if not re.fullmatch(r"[a-z0-9]{20}", ref):
        sys.exit("Supabase ref는 영문 소문자·숫자 20자예요")
    if not re.fullmatch(r"sb_publishable_[A-Za-z0-9_-]+|eyJ[A-Za-z0-9._-]+", key) or "service_role" in key or key.startswith("sb_secret_"):
        sys.exit("공개 키(sb_publishable_…)만 넣어요. 비밀 키는 절대 넣지 않아요")
    if d and d.get("ref") != ref:
        sys.exit(f"이미 다른 서버로 등록된 코드예요 ({d['ref']}). 다른 코드를 쓰세요")
    old = d or {}
    d = dict(old, name=name, ref=ref, key=key, edition=old.get("edition", "basics"), billing=old.get("billing", "monthly"))
elif d is None:
    sys.exit("없는 업체코드예요. 새 업체는 업체명·ref·키까지 넣어요")

if "--pro" in flags: d["edition"] = "pro"
if "--basics" in flags: d["edition"] = "basics"
if "--simple" in flags: d["edition"] = "simple"
if "--zero" in flags: d["edition"] = "zero"
if "--pause" in flags: d["paused"] = True
if "--resume" in flags: d.pop("paused", None)
if "--free" in flags: d["billing"] = "free"
if "--monthly" in flags: d["billing"] = "monthly"
d.setdefault("billing", "monthly")
if "--pro" in flags and d["billing"] == "free" and "--free" not in flags:
    print("참고: 무료 업체를 PRO로 바꿨어요. PRO 월정액(월 14,900원)을 받으려면 --monthly 도 같이 해 주세요")
if d.get("paused") and d["billing"] == "free" and "--pause" in flags:
    print("참고: 무료 업체를 정지했어요 (이용료와 상관없는 정지)")
if "--auth-key" in flags:
    if not re.fullmatch(r"[A-Za-z0-9_-]{3,80}", str(flags["--auth-key"])): sys.exit("--auth-key 형식이 맞지 않아요")
    d["authKey"] = flags["--auth-key"]

order = ["name", "ref", "key", "edition", "billing", "authKey", "paused"]
d = {k: d[k] for k in order if k in d}
os.makedirs(HERE, exist_ok=True)
open(path, "w", encoding="utf-8").write(json.dumps(d, ensure_ascii=False, indent=2) + "\n")
fee = "무료" if d["billing"] == "free" else {"pro": "월 14,900원", "simple": "월 4,900원", "zero": "월 1,900원"}.get(d["edition"], "월 9,900원")
print(f"저장: app/s/{code}.json  ({d['edition']} · {fee}{', 정지' if d.get('paused') else ''})\n업체 주소: {OLD_APP if code in ('tomato','jjinune','loveyourlook') else APP}{code}")
