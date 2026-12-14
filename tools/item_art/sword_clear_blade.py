"""Clear-blade pass for the pack-style 3D swords (sword_refpack.py output, committed textures).

The painted blade faces carried per-texel material noise (damascus, marble rays, starfield specks) that read as
grain in game, so the blade did not look like a blade. This pass repaints only the blade sprite of each sword:

* body: the median colour of every blade column (keeps designed bands, drops texel noise) with a soft top-to-bottom gradient and one clean
  diagonal sheen band, like the light streak on vanilla swords;
* fuller: a darker 1-texel line left and right of the centre ridge;
* edge: the outermost texel of every row in a bright edge colour taken from the old edge, the next one a step
  lighter than the body, so the silhouette reads sharp;
* blade side strips (east/west/up/down faces of the blade elements) get a mix of edge and body colour.

Drawn motifs (clusters of 6+ texels that clearly differ from their column, e.g. vines or inlays) are kept.
Only elements whose name starts with "blade_" are touched (glowing cores "blade_core*", portal panels, guards,
grips and decorations keep their texels). The generator no longer reproduces the committed textures, so this works
on the PNGs in src/ directly. Run it ONCE on a texture (it is not idempotent: a second run adds the sheen again).

sword_refpack.build() applies this pass to every generated sword, so normally just rebuild with the generator.
Standalone run:  python tools/item_art/sword_clear_blade.py [--root .] [--out-dir DIR] [items...]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

NS = "usless_mobs"
SWORDS = ("schleimkern_schwert", "netherite_slime_core_sword", "void_slime_core_sword", "celestial_slime_core_sword",
          "balance_slime_core_sword", "true_void_sword", "true_celestial_sword")
SKIP = ("blade_core",)


def _rect(uv, k):
    u0, v0, u1, v1 = (c * k for c in uv)
    x0, x1 = sorted((u0, u1))
    y0, y1 = sorted((v0, v1))
    return int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))


def _lum(c):
    return c[..., 0] * 0.2126 + c[..., 1] * 0.7152 + c[..., 2] * 0.0722


def _shade(rgb, f):
    return np.clip(np.asarray(rgb, float) * f, 0, 255)


def blade_elements(model):
    return [e for e in model["base"]["elements"]
            if str(e.get("name", "")).startswith("blade_") and not str(e.get("name", "")).startswith(SKIP)]


def clear_blade(model, tex):
    """Returns a new RGBA array with the blade sprite repainted."""
    img = tex.copy()
    h, w = img.shape[:2]
    k = w / 16.0
    els = blade_elements(model)
    face = np.zeros((h, w), bool)
    ridge = np.zeros((h, w), bool)
    sides = []
    for e in els:
        for fname, f in e["faces"].items():
            x0, y0, x1, y1 = _rect(f["uv"], k)
            if fname in ("south", "north"):
                face[y0:y1, x0:x1] = True
                if "ridge" in e["name"]:
                    ridge[y0:y1, x0:x1] = True
            else:
                sides.append((x0, y0, x1, y1))
    face &= img[..., 3] > 0
    if face.sum() < 6:
        return img
    rgb = img[..., :3].astype(float)

    # edge texels: outermost covered texel of every row
    edge = np.zeros_like(face)
    for y in np.nonzero(face.any(1))[0]:
        xs = np.nonzero(face[y])[0]
        # contiguous runs (a row can hold the blade and a separate card)
        runs = np.split(xs, np.nonzero(np.diff(xs) > 1)[0] + 1)
        for r in runs:
            edge[y, r[0]] = edge[y, r[-1]] = True
    inner = face & ~edge
    inner2 = np.zeros_like(face)
    for y in np.nonzero(face.any(1))[0]:
        xs = np.nonzero(face[y])[0]
        for r in np.split(xs, np.nonzero(np.diff(xs) > 1)[0] + 1):
            if len(r) >= 5:
                inner2[y, r[1]] = inner2[y, r[-2]] = True

    body = rgb[inner] if inner.any() else rgb[face]
    base = np.median(body, axis=0)
    old_edge = rgb[edge]
    # edge colour: the brighter half of the old edge texels (keeps magenta/gold/steel identity), lifted a little
    le = _lum(old_edge)
    edge_col = old_edge[le >= np.median(le)].mean(0)
    if _lum(edge_col) < _lum(base) * 1.15:
        edge_col = _shade(base, 1.45) + 18
    edge_col = np.clip(edge_col, 0, 255)

    ys, xs = np.nonzero(face)
    y_lo, y_hi = ys.min(), ys.max()
    t = (np.arange(h)[:, None] - y_lo) / max(1, y_hi - y_lo)  # 0 at tip row (top of sprite), 1 at the hilt
    grad = 1.08 - 0.16 * t
    X = np.arange(w)[None, :]
    Y = np.arange(h)[:, None]
    band = ((Y + 2 * X) % 26) < 3  # one clean diagonal sheen every 26 texels
    # per-column median keeps the designed bands (dark/light halves, coloured core) and drops texel noise
    colmed = np.broadcast_to(base, rgb.shape).copy()
    for x in np.nonzero(face.any(0))[0]:
        m = inner[:, x] if inner[:, x].any() else face[:, x]
        colmed[:, x] = np.median(rgb[m, x], axis=0)
    new = colmed * grad[..., None]
    # bevelled blades (sword_refpack bevel_plates): light runs down the centre crease and falls off to the edge,
    # a bright 1-texel crease line on the lit half and a soft shadow line on the other
    crease = None
    for e in els:
        if "_bevel_l_south" in e["name"]:
            crease = _rect(e["faces"]["south"]["uv"], k)[2]
            half = max(1, crease - _rect(e["faces"]["south"]["uv"], k)[0])
    if crease is not None:
        dist = np.abs(np.arange(w)[None, :] - crease + 0.5) / half
        new = new * np.clip(1.14 - 0.2 * dist, 0.9, 1.14)[..., None]
        cl = np.zeros_like(face)
        cl[:, max(crease - 1, 0)] = True
        new = np.where((cl & inner)[..., None], np.clip(colmed * 1.3 + 14, 0, 255), new)
        cs = np.zeros_like(face)
        cs[:, min(crease, w - 1)] = True
        new = np.where((cs & inner)[..., None], colmed * 0.86, new)
    new = np.where(band[..., None], new * 1.16 + 6, new)

    # fuller: dark line beside the ridge
    if ridge.any():
        rx = np.nonzero(ridge.any(0))[0]
        fl = np.zeros_like(face)
        fl[:, max(rx.min() - 1, 0)] = True
        fl[:, min(rx.max() + 1, w - 1)] = True
        fl &= inner & ~inner2
        new = np.where(fl[..., None], new * 0.72, new)
        new = np.where((ridge & inner)[..., None], new * 1.06, new)

    new = np.where(inner2[..., None], np.clip(colmed * 1.12 + 10, 0, 255), new)   # bevel: a step lighter than its own column
    new = np.where(edge[..., None], np.broadcast_to(edge_col, rgb.shape), new)

    # keep drawn motifs (leaves, vines, inlays): clusters of >= 6 texels that differ strongly from the column
    dev = face & ~edge & (np.abs(rgb - colmed).sum(-1) > 90)
    from scipy import ndimage
    lab, n = ndimage.label(dev)
    if n:
        sizes = ndimage.sum(dev, lab, range(1, n + 1))
        keep = np.isin(lab, 1 + np.nonzero(sizes >= 6)[0])
    else:
        keep = np.zeros_like(dev)
    out = rgb.copy()
    put = face & ~keep
    out[put] = new[put]
    for x0, y0, x1, y1 in sides:
        m = img[y0:y1, x0:x1, 3] > 0
        out[y0:y1, x0:x1][m] = edge_col * 0.55 + base * 0.45  # the thin sides: between edge and body, not neon
    img[..., :3] = np.clip(np.round(out), 0, 255).astype(np.uint8)
    return img


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--out-dir", default=None, help="write PNGs here instead of over src/")
    ap.add_argument("items", nargs="*")
    a = ap.parse_args(argv)
    root = Path(a.root)
    assets = root / "src/main/resources/assets" / NS
    for item in a.items or SWORDS:
        model = json.loads((assets / "models/item" / f"{item}.json").read_text())
        tex_id = model["base"]["textures"]["main"].split(":", 1)[1]
        src = assets / "textures" / f"{tex_id}.png"
        tex = np.asarray(Image.open(src).convert("RGBA")).copy()
        res = clear_blade(model, tex)
        dst = Path(a.out_dir) / src.name if a.out_dir else src
        dst.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(res).save(dst)
        print(f"{item}: {int((res != tex).any(-1).sum())} texels changed -> {dst}")


if __name__ == "__main__":
    main()
