#!/usr/bin/env python3
"""오더혜 앱 아이콘·다운로드 QR 만들기 (한 번 만들어 커밋해 두는 그림 파일)

  python3 scripts/app_icons.py [로고 그림]   (기본: brand/orderhye-logo-paper.png — 혜가 준 Order Hye 종이 로고, 2026-12-15)

만드는 것: app/icons/icon-192.png · icon-512.png · maskable-512.png(안드로이드가 동그랗게 잘라도 로고가 안 잘리게 여백 넓게)
          · apple-180.png · favicon-32.png · logo-mark.png(투명 로고: 로그인·설치·앱 받기 화면 머리)
          download/qr.svg (https://orderhye.github.io/download/ — 판매 안내·카톡에 붙이는 QR)
로고 가운데는 진한 글씨 부분을 찾아 저절로 맞춰요. 종이 여백이 모자라면 종이 결을 거울처럼 이어 붙여요.
필요: pip install pillow numpy qrcode
"""
import os, sys
import numpy as np
from PIL import Image
import qrcode, qrcode.image.svg

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "brand", "orderhye-logo-paper.png")
im = Image.open(SRC).convert("RGB")
g = np.asarray(im.convert("L"))
ys, xs = np.where(g < 150)
cx, cy, lh = (xs.min() + xs.max()) // 2, (ys.min() + ys.max()) // 2, ys.max() - ys.min()
big = np.pad(np.asarray(im), ((2000, 2000), (2000, 2000), (0, 0)), mode="reflect")
def crop(side):
    x0, y0 = cx - side // 2 + 2000, cy - side // 2 + 2000
    return Image.fromarray(big[y0:y0 + side, x0:x0 + side])
def save(img, path, size, colors=128):
    img = img.resize((size, size), Image.LANCZOS)
    if colors: img = img.quantize(colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG)
    img.save(path, optimize=True)
out = os.path.join(ROOT, "app", "icons"); os.makedirs(out, exist_ok=True)
a = crop(int(lh / .64))          # 로고 높이 = 아이콘의 64%
save(a, os.path.join(out, "icon-512.png"), 512); save(a, os.path.join(out, "icon-192.png"), 192); save(a, os.path.join(out, "apple-180.png"), 180)
save(crop(int(lh / .52)), os.path.join(out, "maskable-512.png"), 512)
save(crop(int(lh / .76)), os.path.join(out, "favicon-32.png"), 32, 0)
# 투명 로고(글씨만) — 로그인·설치·앱 받기 화면 머리 (종이 밝기 → 투명, 글씨 → 진회색)
al = np.clip((214.0 - g.astype(float)) / (214.0 - 112.0), 0, 1)
y0, y1, x0, x1 = ys.min() - 14, ys.max() + 14, xs.min() - 14, xs.max() + 14
al = (al[y0:y1, x0:x1] * 255).astype(np.uint8)
rgba = np.dstack([np.full_like(al, 74), np.full_like(al, 75), np.full_like(al, 70), al])
mk = Image.fromarray(rgba, "RGBA"); mk = mk.resize((300, int(300 * mk.height / mk.width)), Image.LANCZOS)
mk.quantize(64, method=Image.Quantize.FASTOCTREE).save(os.path.join(out, "logo-mark.png"), optimize=True)
q = qrcode.QRCode(border=2, error_correction=qrcode.constants.ERROR_CORRECT_M)
q.add_data("https://orderhye.github.io/download/"); q.make(fit=True)
os.makedirs(os.path.join(ROOT, "download"), exist_ok=True)
q.make_image(image_factory=qrcode.image.svg.SvgPathImage).save(os.path.join(ROOT, "download", "qr.svg"))
print("완료: app/icons/* · download/qr.svg")
