#!/usr/bin/env python3
"""Bild-zu-Block, Bogen: Blender-Ansichten (transparent, aus render.py mit TRANSP=1) zu einem 6-Ansichten-Bogen
wie die Referenz zusammensetzen (heller Grund, feines Gitter, Beschriftung, gleicher Massstab je Zeile).

Aufruf: b2m_bogen.py <ordner> <präfix> <aus.png>
"""
import sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

D, PRE, OUT = sys.argv[1:4]
VIEWS = [("front", "FRONT"), ("side", "LEFT SIDE"), ("right", "RIGHT SIDE"), ("back", "BACK"), ("top", "TOP"), ("iso", "3/4")]
CW, CH = 640, 500
sheet = Image.new("RGB", (CW * 3, CH * 2), (246, 244, 248))
d = ImageDraw.Draw(sheet)
for x in range(0, sheet.width, 14): d.line([(x, 0), (x, sheet.height)], fill=(234, 228, 238))
for y in range(0, sheet.height, 14): d.line([(0, y), (sheet.width, y)], fill=(234, 228, 238))
try:
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 26)
except OSError:
    font = ImageFont.load_default()
for k, (v, label) in enumerate(VIEWS):
    p = os.path.join(D, f"{PRE}_{v}.png")
    if not os.path.exists(p): continue
    im = Image.open(p).convert("RGBA")
    a = np.asarray(im)[..., 3]; ys, xs = np.where(a > 8)
    im = im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    s = min((CW - 40) / im.width, (CH - 80) / im.height)
    im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    cx, cy = (k % 3) * CW, (k // 3) * CH
    sheet.paste(im, (cx + (CW - im.width) // 2, cy + 60 + (CH - 70 - im.height) // 2), im)
    w = d.textlength(label, font=font)
    d.text((cx + (CW - w) / 2, cy + 14), label, fill=(20, 20, 20), font=font)
sheet.save(OUT)
print("Bogen", OUT)
