#!/usr/bin/env python3
"""출시: 틀(template/·template-basics/·template-simple/·template-zero/) → release/ (업체 앱이 실제로 불러오는 곳)

  python3 scripts/release.py --assets <npm 자료 폴더> [--chrome <크롬 경로>]   시험 통과해야 출시
  python3 scripts/release.py --rollback                                       바로 전 출시로 되돌리기
  python3 scripts/release.py --status                                         지금 출시 버전 보기

순서: 지금 release/ 보관 → 새 틀을 release/에 놓기 → 시험(앱·basics·SIMPLE·ZERO·PRO) → 하나라도 실패하면 원래대로 되돌리고 멈춤
통과하면 이전 버전은 release/previous/ 에 남아서 --rollback 한 번으로 되돌릴 수 있어요.
출시 후 커밋·푸시해야 업체에 나가요 (1~2분).
"""
import datetime, json, os, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
REL = os.path.join(ROOT, "release")
PREV = os.path.join(REL, "previous")
FILES = {"pro": ("template", ["index.html", "ledger.html", "privacy.html"]),
         "basics": ("template-basics", ["index.html", "privacy.html"]),
         "simple": ("template-simple", ["index.html", "privacy.html"]),
         "zero": ("template-zero", ["index.html", "privacy.html"])}
args = sys.argv[1:]


def opt(name):
    return args[args.index(name) + 1] if name in args and args.index(name) + 1 < len(args) else None


def snapshot(dst):
    os.makedirs(dst, exist_ok=True)
    for ed in FILES:
        if os.path.isdir(os.path.join(REL, ed)):
            shutil.copytree(os.path.join(REL, ed), os.path.join(dst, ed), dirs_exist_ok=True)
    v = os.path.join(REL, "VERSION.json")
    if os.path.exists(v): shutil.copy(v, os.path.join(dst, "VERSION.json"))


def restore(src):
    for ed in FILES:
        shutil.rmtree(os.path.join(REL, ed), ignore_errors=True)
        if os.path.isdir(os.path.join(src, ed)):
            shutil.copytree(os.path.join(src, ed), os.path.join(REL, ed))
    if os.path.exists(os.path.join(src, "VERSION.json")): shutil.copy(os.path.join(src, "VERSION.json"), os.path.join(REL, "VERSION.json"))


def version():
    try: return json.load(open(os.path.join(REL, "VERSION.json"), encoding="utf-8"))
    except Exception: return None


if "--status" in args:
    print("지금 출시:", json.dumps(version(), ensure_ascii=False))
    try: print("이전 출시:", json.dumps(json.load(open(os.path.join(PREV, "VERSION.json"), encoding="utf-8")), ensure_ascii=False))
    except Exception: print("이전 출시: 없음")
    sys.exit(0)

if "--rollback" in args:
    if not os.path.isdir(os.path.join(PREV, "pro")): sys.exit("되돌릴 이전 출시가 없어요")
    tmp = tempfile.mkdtemp(); snapshot(tmp)
    restore(PREV)
    shutil.rmtree(PREV); snapshot_dst = PREV
    os.makedirs(PREV); [shutil.copytree(os.path.join(tmp, ed), os.path.join(PREV, ed)) for ed in FILES if os.path.isdir(os.path.join(tmp, ed))]
    if os.path.exists(os.path.join(tmp, "VERSION.json")): shutil.copy(os.path.join(tmp, "VERSION.json"), os.path.join(PREV, "VERSION.json"))
    print("되돌렸어요 →", json.dumps(version(), ensure_ascii=False), "\n커밋·푸시하면 업체에 반영돼요")
    sys.exit(0)

assets = opt("--assets")
if not assets: sys.exit(__doc__)
chrome = opt("--chrome")

# 0) 틀 기본 점검 (자리표시·완전한 파일)
for ed, (src, names) in FILES.items():
    for n in names:
        t = open(os.path.join(ROOT, src, n), encoding="utf-8").read()
        if not re.search(r"</html>\s*$", t, re.I): sys.exit(f"[멈춤] {src}/{n} 파일이 온전하지 않아요")
        if n == "index.html" and not all(k in t for k in ("__SHOP_NAME__", "__SUPABASE_REF__", "__SUPABASE_KEY__")):
            sys.exit(f"[멈춤] {src}/{n} 자리표시가 빠졌어요")
        if "demo-vendor" in t or "pderfthftwkemhyxwrzx" in t: sys.exit(f"[멈춤] {src}/{n} 에 체험 서버 정보가 남았어요")

# 1) 지금 출시본 보관 → 새 틀 놓기
backup = tempfile.mkdtemp(); snapshot(backup)
for ed, (src, names) in FILES.items():
    d = os.path.join(REL, ed); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    for n in names: shutil.copy(os.path.join(ROOT, src, n), os.path.join(d, n))

# 2) 시험
py = sys.executable; S = os.path.join(ROOT, "scripts")
tmp = tempfile.mkdtemp()
def run(name, cmd):
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=900)
    lines = r.stdout.strip().splitlines(); last = (lines or ["(출력 없음)"])[-1]; print(f"── 시험: {name}\n   ", last)
    if r.returncode:   # 실패하면 어느 시험이 왜 떨어졌는지 같이 보여 줘요
        for l in [l for l in lines if ("✘" in l or "❌" in l or "오류:" in l or "viewport:" in l)][:15]: print("   ", l.strip())
        if r.stderr.strip(): print("   ", r.stderr.strip().splitlines()[-1])
    return r.returncode == 0
mk = lambda out, *x: subprocess.run([py, f"{S}/make_shop.py", "테스트상점", "abcdefghijklmnopqrst", "sb_publishable_TEST", out, *x], cwd=ROOT, capture_output=True, check=True)
mk(f"{tmp}/p"); mk(f"{tmp}/b", "--basics"); mk(f"{tmp}/s", "--simple"); mk(f"{tmp}/z", "--zero")
ch = [chrome] if chrome else []
JOBS = [("앱(업체 코드·basics·PRO·가계부·정지·폰)", [py, f"{S}/smoke_test_app.py", assets] + ch),
        ("basics", [py, f"{S}/smoke_test_basics.py", f"{tmp}/b", assets] + ch),
        ("SIMPLE", [py, f"{S}/smoke_test_simple.py", f"{tmp}/s", assets] + ch),
        ("ZERO", [py, f"{S}/smoke_test_zero.py", f"{tmp}/z", assets] + ch),
        ("PRO", [py, f"{S}/smoke_test.py", f"{tmp}/p", assets]),
        ("한글 기본 입력", [py, f"{S}/smoke_test_ko.py"]),
        ("카드 문자 읽기", ["node", f"{S}/test_card_sms.js"]), ("가계부 카드 문자 화면", [py, f"{S}/smoke_test_card.py", assets, f"{tmp}/p/ledger.html"]),
        ("수량 단위 PRO", [py, f"{S}/smoke_test_unit.py", assets, f"{tmp}/p"]), ("수량 단위 basics", [py, f"{S}/smoke_test_unit.py", assets, f"{tmp}/b"]),
        ("수량 단위 SIMPLE", [py, f"{S}/smoke_test_unit.py", assets, f"{tmp}/s"]), ("수량 단위 ZERO", [py, f"{S}/smoke_test_unit.py", assets, f"{tmp}/z"]),
        ("주문 표 빠르기", [py, f"{S}/smoke_test_fast.py", assets, f"{tmp}/p", f"{tmp}/b", f"{tmp}/s", f"{tmp}/z"])]
with ThreadPoolExecutor(max(1, min(len(JOBS), (os.cpu_count() or 2) // 2))) as ex:   # 서로 따로 도는 시험이라 한꺼번에 (컴퓨터 여유만큼)
    ok = all(list(ex.map(lambda j: run(*j), JOBS)))
if not ok:
    restore(backup)
    sys.exit("[출시 취소] 시험에 실패해서 release/는 원래대로 두었어요. 업체 화면은 바뀌지 않아요")

# 3) 통과 → 이전 출시본 보관, 버전 기록
if os.path.isdir(os.path.join(backup, "pro")):
    shutil.rmtree(PREV, ignore_errors=True); os.makedirs(PREV)
    for ed in FILES:
        if os.path.isdir(os.path.join(backup, ed)): shutil.copytree(os.path.join(backup, ed), os.path.join(PREV, ed))
    if os.path.exists(os.path.join(backup, "VERSION.json")): shutil.copy(os.path.join(backup, "VERSION.json"), os.path.join(PREV, "VERSION.json"))
pro = open(os.path.join(REL, "pro", "index.html"), encoding="utf-8").read()
build = (re.search(r'name="app-build" content="([^"]+)"', pro) or [None, ""])[1]
commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
json.dump({"released": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), "git": commit, "pro_build": build},
          open(os.path.join(REL, "VERSION.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("\n출시 준비 완료:", json.dumps(version(), ensure_ascii=False), "\n커밋·푸시하면 1~2분 뒤 모든 업체에 반영돼요. 문제가 생기면 --rollback")
