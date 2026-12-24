#!/usr/bin/env python3
"""신규 업체용 새 주소 orderhye.github.io 입구 만들기

  python3 scripts/build_orderhye.py <orderhye.github.io 저장소 폴더> [--base=https://hye-market.github.io/vendor-order-pro/]

새 주소에는 「입구」만 있어요: app/index.html·ledger.html·privacy.html + 앱 설치 파일(manifest·sw.js·icons/) + 첫 화면(판매 안내)·홍보 이미지·서버 만들기 안내(setup/)·앱 받기(download/)
화면(release/)·업체 목록(app/s/)·loader.js 는 이 저장소(vendor-order-pro)에서 그대로 불러와요
→ 업체 등록·출시·되돌리기는 지금처럼 이 저장소에서 한 번만 하면 두 주소 모두 반영돼요
"""
import os, re, shutil, sys

out = [a for a in sys.argv[1:] if not a.startswith("--")][0]
base = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--base=")), "https://hye-market.github.io/vendor-order-pro/")
if not re.fullmatch(r"https://[a-z0-9.-]+(:\d+)?/[A-Za-z0-9_./-]*/", base):
    sys.exit("--base 는 https://…/ 로 끝나야 해요")
src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app")
os.makedirs(os.path.join(out, "app"), exist_ok=True)

for f in ("index.html", "ledger.html", "privacy.html"):
    h = open(os.path.join(src, f), encoding="utf-8").read()
    old = re.search(r'<script src="\./loader\.js" data-page="([a-z]+)"></script>', h)
    if not old: sys.exit(f"[멈춤] app/{f} 의 loader 줄을 못 찾았어요")
    h = h.replace(old.group(0), f'<script src="{base}app/loader.js" data-page="{old.group(1)}" data-base="{base}"></script>')
    h = h.replace("<head>", '<head>\n<!-- 오더혜 새 주소 입구: 화면·업체 목록은 ' + base + ' 에서 불러와요 (자동 생성 — scripts/build_orderhye.py) -->', 1)
    open(os.path.join(out, "app", f), "w", encoding="utf-8").write(h)

# 혜 관리자 화면: 혼자 서는 페이지라 그대로 복사 (공용 서버에 직접 연결)
shutil.copy(os.path.join(src, "admin.html"), os.path.join(out, "app", "admin.html"))
# 관리 안 「돈 관리」 가계부·세무 (판매허브 사본, scripts/build_hub_apps.py) — 관리와 같은 주소여야 로그인이 이어져요
# 📱 홈 화면 위젯 연결 화면 (갤럭시 오더혜 앱 위젯이 엶) — 입구와 같은 주소여야 로그인이 이어져요
shutil.copy(os.path.join(src, "widget.html"), os.path.join(out, "app", "widget.html"))
for f in ("hub-books.html", "hub-tax.html"):
    shutil.copy(os.path.join(src, f), os.path.join(out, "app", f))

# 📲 앱 설치용: 앱 정보(manifest)·빠른 시작(sw.js)·아이콘은 입구와 같은 주소에 있어야 해요 (설치 버튼·홈 화면 아이콘)
for f in ("manifest.webmanifest", "sw.js"):
    shutil.copy(os.path.join(src, f), os.path.join(out, "app", f))
shutil.copytree(os.path.join(src, "icons"), os.path.join(out, "app", "icons"), dirs_exist_ok=True)
# 앱 받는 곳 한 주소 → orderhye.github.io/download/ (기기 알아서 구분 + QR)  원본: download/index.html · qr.svg
os.makedirs(os.path.join(out, "download"), exist_ok=True)
for f in ("index.html", "qr.svg"):
    shutil.copy(os.path.join(src, "..", "download", f), os.path.join(out, "download", f))

# 첫 화면 = 판매 안내 (sales/index.html 사본). 업체 코드가 붙어 오면(?s=) 앱으로 보내요
sales = open(os.path.join(src, "..", "sales", "index.html"), encoding="utf-8").read()
sales = re.sub(r"<!--REDIRECT-->.*?<!--/REDIRECT-->", "", sales, flags=re.S)
for a, b in (('href="../app/"', 'href="./app/"'), ('href="../demo/"', 'href="./app/?s=demo"'), ('href="../demo-basics/"', 'href="./app/?s=demo-basics"'), ('href="../app/?s=demo-simple"', 'href="./app/?s=demo-simple"'), ('href="../app/?s=demo-zero"', 'href="./app/?s=demo-zero"'), ('"../app/icons/', '"./app/icons/'), ('"../download/', '"./download/'), ('"../pay/"', '"./pay/"')):
    sales = sales.replace(a, b)
if "../" in sales: sys.exit("[멈춤] 판매 페이지에 예전 주소(../)가 남았어요")
sales = sales.replace("<head>", '<head>\n<script>if(/[?&]s=/.test(location.search))location.replace("./app/"+location.search+location.hash);</script>', 1)
open(os.path.join(out, "index.html"), "w", encoding="utf-8").write(sales)
# 「준비 중」 칸을 뺀 판매 안내 → orderhye.github.io/simple/ (지금 업체가 쓸 수 있는 기능만, 혜 요청 2026-12-09)
#   sales/index.html 의 <!--SOON-->…<!--/SOON--> 부분만 빠져요. 나머지는 첫 화면과 똑같아요
if sales.count("<!--SOON-->") != sales.count("<!--/SOON-->"): sys.exit("[멈춤] SOON 표시 짝이 안 맞아요")
simple = re.sub(r"<!--SOON-->.*?<!--/SOON-->\n?", "", sales, flags=re.S).replace('"./', '"../')
if "준비 중" in simple: sys.exit("[멈춤] simple 판매 페이지에 「준비 중」이 남았어요")
os.makedirs(os.path.join(out, "simple"), exist_ok=True)
open(os.path.join(out, "simple", "index.html"), "w", encoding="utf-8").write(simple)
import shutil
shutil.copy(os.path.join(src, "..", "sales", "promo.png"), os.path.join(out, "promo.png"))
# 업체용 서버 만들기 5분 안내 → orderhye.github.io/setup/
os.makedirs(os.path.join(out, "setup"), exist_ok=True)
shutil.copy(os.path.join(src, "..", "sales", "setup", "index.html"), os.path.join(out, "setup", "index.html"))
# 오더혜 전용 송금 페이지 → orderhye.github.io/pay/  (원본: pay/index.html — 대표 이미지 그라데이션, 좌 by 혜랑이 · 우 오더혜 문의)
os.makedirs(os.path.join(out, "pay"), exist_ok=True)
shutil.copy(os.path.join(src, "..", "pay", "index.html"), os.path.join(out, "pay", "index.html"))
open(os.path.join(out, ".nojekyll"), "w").write("")
# 갤럭시 앱(TWA) 연결 확인 파일 — 주소창 없이 열리려면 꼭 필요. Play 콘솔 「앱 서명」의 SHA-256 도 android/assetlinks.json 에 더해요.
os.makedirs(os.path.join(out, ".well-known"), exist_ok=True)
shutil.copy(os.path.join(src, "..", "android", "assetlinks.json"), os.path.join(out, ".well-known", "assetlinks.json"))
open(os.path.join(out, "README.md"), "w", encoding="utf-8").write(
    "# 오더혜 (신규 업체 주소)\n\n"
    "업체 주소: https://orderhye.github.io/app/?s=업체코드\n\n"
    f"이 저장소는 입구만 있어요. 화면·업체 목록·출시는 `hye-market/vendor-order-pro` 에서 관리해요 ({base}).\n"
    "파일은 `scripts/build_orderhye.py` 로 만들어요 — 직접 고치지 마세요.\n")
print(f"완료: {out} (app/ 입구 3개 + 첫 화면 이동, 화면은 {base})")
