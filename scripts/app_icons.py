#!/usr/bin/env python3
"""오더혜 앱 아이콘·다운로드 QR 만들기 (한 번 만들어 커밋해 두는 그림 파일)

  python3 scripts/app_icons.py <Pretendard-ExtraBold.otf 경로>

만드는 것: app/icons/icon-192.png · icon-512.png · maskable-512.png · apple-180.png · favicon-32.png
          download/qr.svg (https://orderhye.github.io/download/ — 판매 안내·카톡에 붙이는 QR)
필요: pip install pillow qrcode
"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
import qrcode, qrcode.image.svg

FONT = sys.argv[1]
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
PINK, WHITE = (233, 120, 154), (255, 255, 255)

def icon(size, safe, round_):
    S = size * 4   # 크게 그린 뒤 줄여서 가장자리 매끈하게
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if round_: d.rounded_rectangle([0, 0, S - 1, S - 1], radius=int(S * .22), fill=PINK)
    else: d.rectangle([0, 0, S, S], fill=PINK)
    text, w = "오더혜", S * safe
    fs = int(S * .5)
    while True:
        f = ImageFont.truetype(FONT, fs)
        b = d.textbbox((0, 0), text, font=f)
        if b[2] - b[0] <= w: break
        fs -= 4
    x = (S - (b[2] - b[0])) / 2 - b[0]; y = (S - (b[3] - b[1])) / 2 - b[1]
    d.text((x, y), text, font=f, fill=WHITE)
    return im.resize((size, size), Image.LANCZOS)

out = os.path.join(ROOT, "app", "icons")
os.makedirs(out, exist_ok=True)
icon(192, .74, True).save(os.path.join(out, "icon-192.png"), optimize=True)
icon(512, .74, True).save(os.path.join(out, "icon-512.png"), optimize=True)
icon(512, .58, False).save(os.path.join(out, "maskable-512.png"), optimize=True)   # 안드로이드가 동그랗게 잘라도 글자가 안 잘리게
icon(180, .70, False).convert("RGB").save(os.path.join(out, "apple-180.png"), optimize=True)   # 아이폰은 투명 없이 (모서리는 아이폰이 둥글게)
icon(32, .92, True).save(os.path.join(out, "favicon-32.png"), optimize=True)
q = qrcode.QRCode(border=2, error_correction=qrcode.constants.ERROR_CORRECT_M)
q.add_data("https://orderhye.github.io/download/"); q.make(fit=True)
os.makedirs(os.path.join(ROOT, "download"), exist_ok=True)
q.make_image(image_factory=qrcode.image.svg.SvgPathImage).save(os.path.join(ROOT, "download", "qr.svg"))
print("완료: app/icons/*.png · download/qr.svg")
