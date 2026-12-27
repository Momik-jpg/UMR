"""Smith's finish for worn armour: turns the authored tone maps into worked plates.

The armour generators paint with five-tone ramps (dark .. light) at one texel per unit. This pass enlarges the
atlas, keeps every authored shape, line and glow colour, and works each material area of each cube face like the
crowns (crown_art.py): eight hue-shifted tones, a lit and a shaded edge, light falling down the plate, a dark mirror
line and one diagonal sheen on metal, long fibres on wood, overlapping leaves on moss, cut facets on crystal.
There is no random grain: tiny one-step speckles of the source are smoothed away, real lines stay.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parent))
from crown_art import ramp  # noqa: E402

# eight tones, dark -> light, the hue wanders with the light
TONES = {
    "gold": ramp("4a1f0a", "7d3b0b", "b0660e", "d8921a", "f0b92e", "fbdc55", "fff296", "fffde0"),
    "gold_trim": ramp("4a1f0a", "7d3b0b", "b0660e", "d8921a", "f0b92e", "fbdc55", "fff296", "fffde0"),
    "ivory": ramp("6c5f7c", "9a8d9c", "c2b6b4", "dcd3c6", "ece6d8", "f6f2e8", "fdfbf4", "ffffff"),
    "holy": ramp("5c5a94", "8886bc", "b2b2da", "d0d2ec", "e6e8f6", "f4f4fb", "fdfaf4", "ffffff"),
    "onyx": ramp("08060f", "130f1e", "1f1a30", "2d2744", "40385c", "5a507a", "7e74a0", "b4acd0"),
    "obsidian": ramp("05030c", "0e0820", "1a1036", "2a1a50", "3c286c", "543a90", "7a5cbc", "b49cec"),
    "amethyst": ramp("26084e", "451478", "6a28a8", "9044d4", "b468f0", "d294ff", "eac4ff", "fdf0ff"),
    "horn": ramp("0c0818", "1c142e", "302346", "493760", "66507e", "88709e", "b09abe", "dccce0"),
    "wood": ramp("1c0e0a", "34190f", "502a18", "6e4024", "8c5a32", "aa7846", "c89c64", "e6c890"),
    "moss": ramp("06261a", "0c3e1c", "175a1e", "2a7a22", "479c2a", "72be38", "a6dc58", "dcf69a"),
    "fungus": ramp("4a2418", "744020", "9c6230", "bf8644", "d8a860", "ecc886", "f8e4b4", "fff6dc"),
    "bone": ramp("5a4c70", "867898", "b0a4b8", "d2c8d0", "e8e0e2", "f5f0ee", "fdfaf6", "ffffff"),
    "steel": ramp("0c1420", "1c2a3a", "324456", "4c6272", "6c848e", "94aab0", "c2d2d2", "f0f8f4"),
    "brass": ramp("3c1c08", "68360e", "965818", "c08228", "e0aa40", "f4cc68", "fee89c", "fffbe0"),
    "slime": ramp("0c3c22", "176024", "2c8a2a", "4cb434", "78d846", "a8f064", "d4fc96", "f8ffdc"),
    "chitin": ramp("0c0814", "1a1226", "2c203c", "423254", "5c4a6e", "7c688c", "a490ae", "d4c4d8"),
}
# material -> (surface, how strongly the plate is modelled)
SURFACE = {"gold": "metal", "gold_trim": "metal", "ivory": "metal", "holy": "metal", "onyx": "metal", "obsidian": "metal",
           "amethyst": "crystal", "horn": "metal", "wood": "wood", "moss": "leaf", "fungus": "metal", "bone": "metal",
           "steel": "metal", "brass": "metal", "slime": "crystal", "chitin": "metal"}
SOFT = {"ivory": 0.7, "holy": 0.7, "obsidian": 0.9, "onyx": 0.9, "bone": 0.7}


def _rgb(c):
    if isinstance(c, str):
        c = c.lstrip("#")
        return tuple(int(c[k:k + 2], 16) for k in (0, 2, 4))
    return tuple(int(v) for v in c[:3])


def _box_mean(t, m, r):
    size = 2 * r + 1
    k = ndimage.uniform_filter(np.where(m, t, 0.0), size, mode="constant")
    n = ndimage.uniform_filter(m.astype(float), size, mode="constant")
    return np.where(m, k / np.maximum(n, 1e-6), 0.0)


def _surface(kind, yy, xx, h, w):
    """Tone offsets of a material over one area (coordinates from its top left corner)."""
    f = (yy + 0.5) / h
    if kind == "wood":
        fibre = np.array([0.7, 0.2, 0.0, -1.0, -0.3, 0.5, -0.2, 0.3, -0.9, 0.1])
        return fibre[(xx + ((yy + 3 * (xx // 5)) // 9) % 2) % 10] + 0.5 * (0.5 - f)
    if kind == "leaf":                                  # shingled leaves, every second row shifted
        row = yy // 4
        a, b = (xx + 2 * (row % 2)) % 4, yy % 4
        tile = np.array([[0.6, 1.3, 0.8, -0.9], [0.9, 0.8, 0.2, -1.2], [0.1, 0.3, -0.4, -1.0], [-1.3, -0.3, -1.2, -1.5]])
        return tile[b, a] + 0.9 * (0.5 - f)
    if kind == "crystal":
        d = (xx * 2 + yy) // 5 % 3
        return np.array([0.8, 0.0, -0.8])[d] + 0.8 * (0.5 - f)
    k = 1.7 * (0.45 - f)
    if h >= 8:
        k = k + np.where((f > 0.58) & (f < 0.72), -0.8, 0.0) + np.where(f >= 0.72, 0.9, 0.0)
    s = (xx + yy) % 19
    if h >= 4 and w >= 6:
        k = k + np.where((s == 7) | (s == 8), 1.0, 0.0) + np.where(s == 11, 0.6, 0.0)
    return k


def finish(img, materials, labels, factor=2, relief=None):
    """img: authored atlas; materials: [(five-tone ramp, material name or None)]; labels: int array of the same size
    giving every texel its cube face (areas never run across faces); relief: strength of the
    pattern per surface (metal, crystal, wood, leaf; default 1, 0 = a plain plate with a lit and a shaded edge). Unknown and None colours are only enlarged."""
    src = np.array(img.convert("RGBA"))
    h, w = src.shape[:2]
    table, names = {}, []
    for cols, name in materials:
        if name is None:
            continue
        if name not in names:
            names.append(name)
        for i, c in enumerate(cols):
            table.setdefault(_rgb(c), (names.index(name), i * 7 / (len(cols) - 1)))
    mat = np.full((h, w), -1)
    tone = np.zeros((h, w))
    for y, x in zip(*np.nonzero(src[..., 3])):
        hit = table.get(tuple(int(v) for v in src[y, x, :3]))
        if hit:
            mat[y, x], tone[y, x] = hit
    up = lambda a: np.repeat(np.repeat(a, factor, 0), factor, 1)  # noqa: E731
    out, mat, tone, lab = up(src), up(mat), up(tone), up(labels)
    for m, name in enumerate(names):
        kind, soft = SURFACE[name], SOFT.get(name, 1.0)
        colours = np.array(TONES[name], np.uint8)
        for face in np.unique(lab[mat == m]):
            whole = (mat == m) & (lab == face)
            ys, xs = np.nonzero(whole)
            y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            box = whole[y0:y1, x0:x1]
            parts, count = ndimage.label(box)
            t_all = tone[y0:y1, x0:x1]
            for p in range(1, count + 1):
                sy, sx = ndimage.find_objects(parts, p)[p - 1]
                a = parts[sy, sx] == p
                t = t_all[sy, sx]
                ph, pw = a.shape
                mean = _box_mean(t, a, 3)
                r = t - mean                            # authored lines stay, one-step speckle goes
                k = mean * 0.55 + t[a].mean() * 0.45 + np.where(np.abs(r) >= 2.4, r * 0.8, r * 0.12)
                yy, xx = np.mgrid[0:ph, 0:pw]
                k = k + (relief or {}).get(kind, 1.0) * soft * _surface(kind, yy, xx, ph, pw)
                pad = np.pad(a, 1)
                if ph > 2:
                    k = k + np.where(a & ~pad[:-2, 1:-1], 1.4, 0) - np.where(a & ~pad[2:, 1:-1], 1.4, 0)
                if pw > 2:
                    k = k + np.where(a & ~pad[1:-1, :-2], 0.8, 0) - np.where(a & ~pad[1:-1, 2:], 0.8, 0)
                idx = np.clip(np.rint(k), 0, 7).astype(int)
                view = out[y0:y1, x0:x1][sy, sx]
                view[..., :3] = np.where(a[..., None], colours[idx], view[..., :3])
    return Image.fromarray(out, "RGBA")


def vanilla_labels(size=(64, 32)):
    """Cube faces of the vanilla armour layout (head, hat, leg, body, arm)."""
    w, h = size
    lab = np.zeros((h, w), int)
    n = 0
    for u, v, a, b, d in ((0, 0, 8, 8, 8), (32, 0, 8, 8, 8), (0, 16, 4, 12, 4), (16, 16, 8, 12, 4), (40, 16, 4, 12, 4)):
        for x, y, fw, fh in ((u + d, v, a, d), (u + d + a, v, a, d), (u, v + d, d, b), (u + d, v + d, a, b),
                             (u + d + a, v + d, d, b), (u + 2 * d + a, v + d, a, b)):
            n += 1
            lab[y:y + fh, x:x + fw] = n
    return lab
