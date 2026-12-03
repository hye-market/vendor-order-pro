#!/usr/bin/env python3
"""신규 업체용 새 주소 orderhye.github.io 입구 만들기

  python3 scripts/build_orderhye.py <orderhye.github.io 저장소 폴더> [--base=https://hye-market.github.io/vendor-order-pro/]

새 주소에는 「입구」만 있어요: app/index.html·ledger.html·privacy.html (+ 첫 화면 이동)
화면(release/)·업체 목록(app/s/)·loader.js 는 이 저장소(vendor-order-pro)에서 그대로 불러와요
→ 업체 등록·출시·되돌리기는 지금처럼 이 저장소에서 한 번만 하면 두 주소 모두 반영돼요
"""
import os, re, sys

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

open(os.path.join(out, "index.html"), "w", encoding="utf-8").write(
    '<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
    '<title>오더혜</title><script>location.replace("./app/" + location.search + location.hash);</script>'
    '<meta http-equiv="refresh" content="0; url=./app/"></head><body><a href="./app/">오더혜 열기</a></body></html>\n')
open(os.path.join(out, ".nojekyll"), "w").write("")
open(os.path.join(out, "README.md"), "w", encoding="utf-8").write(
    "# 오더혜 (신규 업체 주소)\n\n"
    "업체 주소: https://orderhye.github.io/app/?s=업체코드\n\n"
    f"이 저장소는 입구만 있어요. 화면·업체 목록·출시는 `hye-market/vendor-order-pro` 에서 관리해요 ({base}).\n"
    "파일은 `scripts/build_orderhye.py` 로 만들어요 — 직접 고치지 마세요.\n")
print(f"완료: {out} (app/ 입구 3개 + 첫 화면 이동, 화면은 {base})")
