"""Gate for new model versions: a new version must not be worse than the current model.

    python tools/blockbench/compare_gate.py <dir> <old_name> <new_name> [<new_name> ...]

<dir> holds <name>.geo.json and <name>.png for every name. Checks (numbers from the 3D-model skill and
14 Vanilla mobs, 1.20.1):
- contrast p5-p95 of the luminance >= min(130, current) - 10 (flat textures read as plastic)
- colours 7-40, or at most the current count + 5 when the current model already has more
  (soft gradients add dozens of near-equal colours that read as mud, not as detail)
- isolated pixels (speckle) <= 0.35 (above that it is noise)
- face: when the current head front has marks (eyes) the new one needs some too
- head volume not below 0.8x of the current share for A/B (small heads lose the character)
- stepping: rounded bands stacked 1 px inside each other read as terraces; flagged when more
  than 25 % of the cubes are such bands and 15 points more than in the current model
Prints one line per version, exit code 1 when anything fails.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

LUM = np.array([0.2126, 0.7152, 0.0722])


def tex_metrics(png: Path):
    im = np.asarray(Image.open(png).convert("RGBA")).astype(int)
    op = im[..., 3] > 128
    rgb = im[..., :3]
    iso = op.copy()
    nb = np.zeros(op.shape, int)
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        s_rgb, s_op = np.roll(rgb, (dy, dx), (0, 1)), np.roll(op, (dy, dx), (0, 1))
        iso &= (np.abs(rgb - s_rgb).sum(-1) > 18) | ~s_op
        nb += s_op
    speckle = (iso & (nb >= 3)).sum() / max(1, op.sum())
    colours = len(np.unique(rgb[op], axis=0))
    lum = (rgb[op] * LUM).sum(-1)
    p5, p95 = np.percentile(lum, [5, 95]) if len(lum) else (0, 0)
    return colours, speckle, p95 - p5


def _vol(c):
    s = c["size"]
    return s[0] * s[1] * s[2]


def geo_metrics(geo: Path):
    g = json.loads(geo.read_text())["minecraft:geometry"][0]
    cubes = [(b["name"], c) for b in g["bones"] for c in b.get("cubes", [])]
    total = sum(_vol(c) for _, c in cubes) or 1
    head = sum(_vol(c) for n, c in cubes if n in ("head", "skull", "real_head"))
    bands = 0
    for i, (n, c) in enumerate(cubes):
        for n2, c2 in cubes:
            if n2 != n or c2 is c:
                continue
            s, s2 = c["size"], c2["size"]
            d = sorted(abs(s[k] - s2[k]) for k in range(3))
            if d[0] < 0.01 and 0.9 < d[1] < 2.1 and 0.9 < d[2] < 2.1:   # same length, 1 px in on two sides
                bands += 1
                break
    return head / total, bands / max(1, len(cubes))


def face_marks(geo: Path, png: Path) -> bool:
    """Does the front of the head carry marks that differ strongly from its median (eyes)?"""
    g = json.loads(geo.read_text())["minecraft:geometry"][0]
    tw = g["description"]["texture_width"]
    im = np.asarray(Image.open(png).convert("RGBA")).astype(int)
    k = im.shape[1] / tw
    for b in g["bones"]:
        if b["name"] not in ("head", "skull", "real_head") and "eye" not in b["name"]:
            continue
        for c in b.get("cubes", []):
            uv = c.get("uv")
            if isinstance(uv, dict) and "north" in uv:
                u, v = uv["north"]["uv"]
                w, h = uv["north"]["uv_size"]
            elif isinstance(uv, list):
                sx, sy, sz = c["size"]
                u, v, w, h = uv[0] + sz, uv[1] + sz, sx, sy
            else:
                continue
            x0, x1 = sorted((int(u * k), int((u + w) * k)))
            y0, y1 = sorted((int(v * k), int((v + h) * k)))
            reg = im[y0:y1, x0:x1]
            if reg.size == 0:
                continue
            m = reg[..., 3] > 128
            if m.sum() < 4:
                continue
            lum = (reg[..., :3][m] * LUM).sum(-1)
            if (np.abs(lum - np.median(lum)) > 60).mean() > 0.01:
                return True
    return False


def check(d: Path, old: str, new: str) -> list[str]:
    co, so, cto = tex_metrics(d / f"{old}.png")
    cn, sn, ctn = tex_metrics(d / f"{new}.png")
    ho, band_old = geo_metrics(d / f"{old}.geo.json")
    hn, band = geo_metrics(d / f"{new}.geo.json")
    out = []
    if ctn < min(130, cto) - 10:
        out.append(f"Kontrast {ctn:.0f} < {min(130, cto):.0f}")
    lim = 40 if co <= 40 else co + 5
    if cn < 7 or cn > lim:
        out.append(f"Farben {cn} (erlaubt 7-{lim}, jetzt {co})")
    if sn > 0.35:
        out.append(f"Rauschen {sn:.2f}")
    if face_marks(d / f"{old}.geo.json", d / f"{old}.png") and not face_marks(d / f"{new}.geo.json", d / f"{new}.png"):
        out.append("Gesicht ohne Augen/Zeichnung")
    if not new.endswith("_c") and ho > 0.02 and hn < 0.8 * ho:
        out.append(f"Kopf {hn:.2f} < 0.8 x {ho:.2f}")
    if band > 0.25 and band > band_old + 0.15:      # fish bodies are slices on purpose: compare with now
        out.append(f"Stufen-Bänder {band:.0%} der Würfel")
    return out


def main(argv):
    d, old, news = Path(argv[1]), argv[2], argv[3:]
    bad = False
    for n in news:
        p = check(d, old, n)
        bad |= bool(p)
        print(("FAIL " if p else "ok   ") + f"{n:34s}" + "; ".join(p))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
