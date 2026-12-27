"""Relief painter for the worn path armour: plain shapes, worked surfaces.

The armour generator paints which material sits where, one texel per model unit. This pass enlarges that map and
gives every material its own surface at the finer density. Each cube face gets a height map (bevelled plates with an
engraved frame and rivets, chased trim, wood fibres, overlapping leaves, feather barbs, ringed horn, folded wing
skin, cut stones) and is lit once from the top left, like a vanilla texture. Tones stay on the hue-shifted ramps of
armor_finish.TONES, in half steps. No random grain: every mark belongs to a form.
"""
from __future__ import annotations

import sys
import zlib
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parent))
from armor_finish import TONES  # noqa: E402
from crown_art import FINE, ramp  # noqa: E402

RAMPS = dict(TONES)
RAMPS.update({
    # the same polished metals as on the crowns
    "gold": FINE["gold"], "ivory": FINE["ivory"], "onyx": FINE["onyx"], "obsidian": FINE["obsidian"], "wood": FINE["walnut"],
    "holy": ramp("545a8c", "8088b4", "b0b8d6", "d6dcec", "edf0f7", "f8f8fa", "fffdf6", "ffffff"),
    "amethyst": ramp("24063e", "430f6c", "661f9c", "8a38c8", "ae5ee8", "cf90fc", "ecc6ff", "fff2ff"),
    "moss": FINE["leaf"],
    "skin": ramp("12061c", "1f0b2c", "2e1240", "401a58", "552472", "6d338e", "8a4cac", "ac74cc"),
    "fire": ramp("7a1804", "b8360a", "ea6a12", "ff9a24", "ffc246", "ffe07c", "fff3bc", "fffdf0"),
    "life": ramp("06382e", "0c5c46", "148a60", "2cc084", "5ce6a8", "96fad0", "d0ffec", "f6fffc"),
    "magenta": ramp("38063e", "6a0e78", "a01eb0", "d432dc", "f45ef4", "ff96fa", "ffccff", "fff6ff"),
})
GLOW = (0.45, 0.45, 0.45, 1.0)   # the glow is drawn additively on top: half strength keeps the cut visible
GEMS = ("fire", "life", "magenta")
# how far a material stands above the plate it lies on, and how strongly its light falls down the piece
RAISED = {"gold": 1.6, "amethyst": 1.4, "moss": 1.8, "fire": 1.0, "life": 0.8, "magenta": 0.8}
PLATES = ("ivory", "holy", "onyx", "obsidian")
CONTRAST = {"ivory": 1.0, "holy": 1.05, "onyx": 0.85, "obsidian": 0.85, "gold": 1.0, "wood": 1.0, "moss": 1.0}


def _rgb(c):
    c = c.lstrip("#")
    return tuple(int(c[k:k + 2], 16) for k in (0, 2, 4))


def _seed(*key):
    return np.random.default_rng(zlib.crc32(repr(key).encode()))


def _depth(a):
    """Distance of every texel of an area from its outline (1 = the outermost texel)."""
    return ndimage.distance_transform_cdt(np.pad(a, 1), "chessboard")[1:-1, 1:-1].astype(float)


def _plate(a, rng, stone, form="frame"):
    """Polished, bevelled plate with a clean sheen; legs have a keel down the middle, sleeves overlapping lames.
    The inlaid line of the large plates is set by inlay()."""
    d = _depth(a)
    ph, pw = a.shape
    h = np.minimum(d, 2.0) * 0.8
    tone = np.zeros(a.shape)
    yy, xx = np.mgrid[0:ph, 0:pw]
    if stone:                                           # struck obsidian: large flat facets that meet in soft ridges
        n = max(2, ph * pw // 110)
        pts = np.stack([rng.uniform(0, ph, n), rng.uniform(0, pw, n)], 1)
        dist = np.sqrt((yy[..., None] - pts[:, 0]) ** 2 + 1.6 * (xx[..., None] - pts[:, 1]) ** 2)
        near = np.argsort(dist, -1)[..., :2]
        tone += rng.uniform(-0.8, 0.8, n)[near[..., 0]]
        gap = np.take_along_axis(dist, near, -1)
        tone += np.where((gap[..., 1] - gap[..., 0] < 1.0) & (d > 2), 0.55, 0.0)
    if form == "keel" and pw >= 12:                    # two flat sides that meet in a ridge
        side = xx - (pw - 1) / 2
        tone += np.where(d > 1, np.where(side < 0, 0.4, -0.45), 0.0)
        tone += np.where(np.abs(side + 0.5) < 0.6, 0.9, 0.0) * (d > 1)
        h -= np.where((np.minimum(xx, pw - 1 - xx) == 3) & (d > 2), 0.5, 0.0)
    elif form == "lame" and pw >= 12 and ph >= 12:      # each lame lies over the next one, its rim polished bright
        row = yy % 8
        h += np.where(row == 7, -0.9, 0.0) + np.where(row == 0, 0.5, 0.0)
        tone += 0.35 - 0.1 * row
    if form != "keel" and ph >= 10 and pw >= 10:        # mirror polish: one broad sheen with a sharp line beside it
        s = (xx + yy) / (ph + pw)
        gain = 0.7 if stone else 1.0
        tone += gain * (np.where((s > 0.28) & (s < 0.42), 0.7, 0.0) + np.where((s > 0.45) & (s < 0.48), 0.7, 0.0))
    return h, tone


def inlay(mat, plates, metal):
    """A fine line of precious metal let into every large plate, its corners stepped inwards like on court armour."""
    out = mat.copy()
    for m in plates:
        areas, _ = ndimage.label(mat == m)
        for k, (sy, sx) in enumerate(ndimage.find_objects(areas), 1):
            ph, pw = sy.stop - sy.start, sx.stop - sx.start
            if min(ph, pw) < 20:
                continue
            yy, xx = np.mgrid[0:ph, 0:pw]
            dy, dx = np.minimum(yy, ph - 1 - yy), np.minimum(xx, pw - 1 - xx)
            line = ((dy == 3) & (dx >= 6)) | ((dx == 3) & (dy >= 6)) | ((dy == 6) & (dx >= 3) & (dx <= 6)) | ((dx == 6) & (dy >= 3) & (dy <= 6))
            out[sy, sx][line & (areas[sy, sx] == k)] = metal
    return out


def _trim(a, rng):
    """Polished band: light rolls over it like over a mirror; broad ones carry one row of cut lozenges."""
    d = _depth(a)
    ph, pw = a.shape
    h = np.minimum(d, 2.0) * 0.9
    tone = np.zeros(a.shape)
    yy, xx = np.mgrid[0:ph, 0:pw]
    long, across, m, n = (xx, yy, ph, pw) if pw >= ph else (yy, xx, pw, ph)
    if m <= 2:                                          # an inlaid line: flush with its plate, only bright
        return np.full(a.shape, -1.2), tone + 0.6
    s = (long + 0.5) / n
    tone += np.where(np.abs(s - 0.3) < 0.08, 1.0, np.where(np.abs(s - 0.3) < 0.15, 0.5, 0.0)) * (n >= 16)
    if 6 <= m <= 9 and n >= 16 and a.all():
        mid, x = (m - 1) / 2, (long - n / 2 + 4) % 8 - 3.5
        y = across - mid
        u = np.abs(x) + np.abs(y)
        tone += np.where(u <= 2.1, np.where(x + y < 0, 1.6, 0.4), np.where((u <= 3.1) & (d > 1), -1.0, 0.0))
    elif m > 9:
        h -= np.where(d == 4, 0.9, 0.0)
    return h, tone


def _wood(a, rng):
    """Bark: long fibres that run down the piece and part around a knot."""
    ph, pw = a.shape
    yy, xx = np.mgrid[0:ph, 0:pw].astype(float)
    x = xx + 0.9 * np.sin(yy / 5.0 + rng.uniform(0, 6)) + 0.5 * np.sin(yy / 2.3 + rng.uniform(0, 6))
    knot = np.zeros(a.shape)
    if ph >= 24 and pw >= 28:
        cy, cx = rng.uniform(0.3, 0.7) * ph, rng.uniform(0.3, 0.7) * pw
        q = np.sqrt(((yy - cy) / 1.7) ** 2 + (xx - cx) ** 2)
        x += np.sign(xx - cx) * 2.2 * np.exp(-(q / 3.2) ** 2)
        knot = np.where(q < 1.2, -1.6, np.where(q < 2.2, 0.9, np.where(q < 3.0, -0.7, 0.0)))
    fibre = np.array([0.0, 0.4, 0.6, 0.4, -0.6, 0.1, 0.5, 0.3, 0.0, -0.8, 0.2])
    off = int(rng.integers(0, 11))
    idx = (np.floor(x).astype(int) + off) % 11
    h = fibre[idx] * 0.6
    split = (np.floor((yy + 7 * ((np.floor(x).astype(int) + off) // 11)) / 13).astype(int) % 4 == 0)
    h = np.where(np.isin(idx, (4, 9)) & split, h - 0.6, h)   # deep cracks, broken in length
    return h + np.minimum(_depth(a), 2.0) * 0.6 + knot, np.zeros(a.shape)


def _leaves(a, rng, size=6):
    """Overlapping leaves with a midrib, every second row shifted, the lower tip lies on the next leaf."""
    ph, pw = a.shape
    h, tone = np.zeros(a.shape), np.zeros(a.shape)
    yy, xx = np.mgrid[0:ph, 0:pw]
    step = size - 2
    for row in range(-1, ph // step + 1):
        shift = (row % 2) * size // 2
        for col in range(-1, pw // size + 2):
            cx, top = col * size - shift + size / 2 - 0.5, row * step
            t = (yy - top) / (size + 1.0)
            half = size / 2 * np.where(t < 0.45, 0.75 + 0.55 * t, 1.0 - 1.55 * np.maximum(t - 0.45, 0))
            m = (t >= 0) & (t < 1.05) & (np.abs(xx - cx) <= half)
            h[m] = (1.6 * t - 0.25 * np.abs(xx - cx))[m]
            tone[m] = rng.choice([-0.5, 0.0, 0.0, 0.6])
            rib = m & (np.abs(xx - cx) < 0.6) & (t < 0.8)
            tone[rib] += 0.9
    return h, tone


def _feather(a, rng):
    """Vane with a pale shaft and barbs that run down and outwards."""
    ph, pw = a.shape
    yy, xx = np.mgrid[0:ph, 0:pw]
    mid = pw // 2 if pw > 5 else pw / 2
    side = xx - mid
    barb = (yy - np.abs(side).astype(int)) % 4
    tone = np.array([0.35, 0.1, 0.0, -0.75])[barb] - 0.12 * np.abs(side) + np.where(side > 0, -0.35, 0.15)
    tone = np.where(np.abs(side + 0.5) < 0.6, 1.3, tone)
    if pw > 8:                                          # two notches where the barbs have parted
        for k in (0.42, 0.7):
            y = int(ph * k)
            s = 1 if k < 0.5 else -1
            for i in range(pw // 2 - 2):
                x = pw - 1 - i if s > 0 else i
                if 0 <= y - i // 1 < ph:
                    tone[y - i, x] -= 1.2
    return np.minimum(_depth(a), 1.5) * 0.7, tone


def _horn(a, rng):
    """Horn: growth rings across, polished along the lit side."""
    ph, pw = a.shape
    yy, xx = np.mgrid[0:ph, 0:pw]
    ring = (yy + (np.abs(xx - pw / 2) > pw / 4)) % 5
    h = np.array([0.0, 0.8, 1.1, 0.9, 0.3])[ring]
    return h + np.minimum(_depth(a), 1.0), np.where((xx >= 1) & (xx < 1 + max(1, pw // 4)), 0.6, 0.0)


def _skin(a, rng):
    """Wing skin: soft folds that hang along the fingers, crossed by a few thin veins."""
    ph, pw = a.shape
    yy, xx = np.mgrid[0:ph, 0:pw].astype(float)
    tone = 0.9 * np.sin(xx / 3.4 + yy / 22.0) + 0.5 * (0.5 - (xx + 0.5) / pw)
    vein = np.abs((yy + 0.55 * xx) % 15 - 7) < 0.6
    return np.zeros(a.shape), tone + np.where(vein, 0.9, 0.0)


def _gem(a, t):
    """Glowing stone: the authored light in the middle runs out in facets towards a darker rim."""
    d = _depth(a)
    top = max(1.0, d.max())
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    soft = ndimage.uniform_filter(np.where(a, t, 0.0), 3) / np.maximum(ndimage.uniform_filter(a.astype(float), 3), 1e-6)
    cut = np.where(np.abs((xx - a.shape[1] / 2 + 0.5)) < np.abs(yy - a.shape[0] / 2 + 0.5), 0.35, -0.25)
    return np.minimum(d, 2.0) * 0.7, soft - 4.6 + 1.4 * d / top - 0.4 + (cut if top > 2 else 0.0)


def _cut(a, high):
    """Kite-cut stone in a setting: a flat table, four sloping facets, lit from the top left."""
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    cy, cx = (np.argwhere(a).min(0) + np.argwhere(a).max(0)) / 2
    dy, dx = (yy - cy) / high, (xx - cx) / (high * 0.72)
    q = np.abs(dy) + np.abs(dx)
    facet = np.where(dy < 0, np.where(dx < 0, 1.1, 0.2), np.where(dx < 0, -0.4, -1.5))
    return np.zeros(a.shape), np.where(q < 0.42, 0.9 + np.where(dx + dy < -0.1, 0.9, 0.0), facet)


def set_stone(mat, gem, metal, high=8.5):
    """Turns a stone that the map can only draw as a cross into a kite in a metal setting."""
    yy, xx = np.mgrid[0:mat.shape[0], 0:mat.shape[1]]
    at = np.argwhere(mat == gem)
    cy, cx = (at.min(0) + at.max(0)) / 2
    q = np.abs(yy - cy) / high + np.abs(xx - cx) / (high * 0.72)
    out = mat.copy()
    out[mat == gem] = np.bincount(mat[mat >= 0][mat[mat >= 0] != gem]).argmax()
    out[q <= 1.42] = metal
    out[q <= 1.0] = gem
    return out


def taiji(size, light, dark):
    """Yin and yang as a mask pair at full density: 1 = light, 0 = dark, -1 = outside the disc."""
    yy, xx = np.mgrid[0:size, 0:size] - (size - 1) / 2
    r = size / 2 - 1.2
    up, low = np.hypot(yy + r / 2, xx), np.hypot(yy - r / 2, xx)
    m = np.where(xx < 0, 1, 0)
    m = np.where(up < r / 2, 1, m)
    m = np.where(low < r / 2, 0, m)
    m = np.where(up < r / 6, 0, m)
    m = np.where(low < r / 6, 1, m)
    return np.where(np.hypot(yy, xx) > r, -1, m)


def form_of(part):
    return "lame" if "sleeve" in part else "keel" if any(k in part for k in ("greave", "sabaton")) else "frame"


def surface_of(material, part):
    if material in PLATES and any(k in part for k in ("feather", "covert", "helm_wing")):
        return "feather"
    if material == "horn":
        return "horn"
    return {"wood": "wood", "moss": "leaf", "skin": "skin"}.get(material, "gem" if material in GEMS else
            "plate" if material in PLATES else "trim")


def work(img, materials, faces, factor=4, emissive=()):
    """img: authored atlas; materials: [(ramp of hex colours, material name)]; faces: [(part, face, x, y, w, h)].
    Returns the enlarged atlas and its glow layer (areas painted in an emissive colour)."""
    src = np.array(img.convert("RGBA"))
    names, table = [], {}
    for cols, name in materials:
        if name not in names:
            names.append(name)
        for i, c in enumerate(cols):
            table.setdefault(_rgb(c), (names.index(name), i * 7 / (len(cols) - 1)))
    lit = {_rgb(c) for c in emissive}
    tones = {n: np.array(RAMPS[n], float) for n in names}
    out = np.zeros((src.shape[0] * factor, src.shape[1] * factor, 4), np.uint8)
    glow = np.zeros_like(out)
    done = set()
    up = lambda a: np.repeat(np.repeat(a, factor, 0), factor, 1)  # noqa: E731
    for part, face, x, y, w, h in faces:
        if (x, y) in done:
            continue
        done.add((x, y))
        cell = src[y:y + h, x:x + w]
        mat, tone, shine = np.full((h, w), -1), np.zeros((h, w)), np.zeros((h, w), bool)
        for j in range(h):
            for i in range(w):
                if cell[j, i, 3]:
                    c = tuple(int(v) for v in cell[j, i, :3])
                    mat[j, i], tone[j, i] = table[c]
                    shine[j, i] = c in lit
        mat, tone, shine = up(mat), up(tone), up(shine)
        if part == "balance_emblem" and face == "north":
            size, m = min(mat.shape), mat.copy()
            disc = taiji(size, 1, 0)
            mat = np.where(disc < 0, names.index("gold"), np.where(disc > 0, names.index("ivory"), names.index("onyx")))
            assert mat.shape == m.shape
        if not (mat >= 0).any():
            continue
        cut = None                                      # the stone on the breast, the centrepiece of its set
        if "breastplate" in part and face == "north":
            cut = next((names.index(g) for g in GEMS if g in names and (mat == names.index(g)).any()), None)
        if cut is not None:
            mat = set_stone(mat, cut, names.index("amethyst" if names[cut] == "magenta" else "gold"))
            shine = mat == cut
        if "moss" in names and "wood" in names:
            moss, wood = names.index("moss"), names.index("wood")
            for i in range(mat.shape[1]):               # moss grows a little over the bark above and below it
                hang = (0, 1, 2, 1, 0, 2, 3, 1)[i % 8]
                for j in np.flatnonzero((mat[1:, i] == wood) & (mat[:-1, i] == moss)):
                    mat[j + 1:j + 1 + hang, i][mat[j + 1:j + 1 + hang, i] == wood] = moss
                for j in np.flatnonzero((mat[1:, i] == moss) & (mat[:-1, i] == wood)):
                    mat[max(0, j + 1 - hang // 2):j + 1, i] = moss
        if form_of(part) == "frame" and "gold" in names and part != "balance_emblem":
            mat = inlay(mat, [names.index(p) for p in (*PLATES, "wood") if p in names and surface_of(p, part) != "feather"],
                        names.index("amethyst" if (mat == names.index("obsidian")).any() else "gold"))
        height, light = np.full(mat.shape, -1.5), np.zeros(mat.shape)
        for m in np.unique(mat[mat >= 0]):
            name = names[m]
            kind = surface_of(name, part)
            areas, n = ndimage.label(mat == m)
            for k, (sy, sx) in enumerate(ndimage.find_objects(areas), 1):
                a = areas[sy, sx] == k
                rng = _seed(part.rsplit("_left", 1)[0], face, name, k)
                t = tone[sy, sx]
                base = float(np.median(t[a]))
                if kind == "gem":
                    hh, tt = _cut(a, 8.5) if m == cut else _gem(a, t)
                    base = 4.0
                elif kind == "plate":
                    hh, tt = _plate(a, rng, name == "obsidian", form_of(part))
                    base = {"ivory": 4.0, "holy": 3.9, "onyx": 2.9, "obsidian": 3.6}[name]
                else:
                    hh, tt = {"wood": _wood, "leaf": _leaves, "feather": _feather, "horn": _horn, "skin": _skin,
                              "trim": _trim}[kind](a, rng)
                    base = {"wood": 3.3, "leaf": 3.7, "feather": 4.1, "horn": 3.2, "skin": 2.6, "trim": 3.9}[kind]
                    if name == "moss" and base and np.median(t[a]) < 2.6:
                        base -= 0.6
                fall = 0.0 if kind == "gem" else 0.9 * (0.45 - (np.arange(a.shape[0])[:, None] + 0.5) / a.shape[0])
                height[sy, sx][a] = (hh + RAISED.get(name, 0.0))[a]
                light[sy, sx][a] = (base + tt + fall)[a]
        p = np.pad(height, 1, constant_values=-1.5)
        c = p[1:-1, 1:-1]
        slope = 0.62 * (c - p[:-2, 1:-1]) + 0.38 * (c - p[1:-1, :-2]) \
            - 0.62 * np.maximum(c - p[2:, 1:-1], 0) - 0.38 * np.maximum(c - p[1:-1, 2:], 0)
        hollow = np.minimum(c - ndimage.uniform_filter(p, 5)[1:-1, 1:-1], 0)
        k = light + (0.6 if face == "up" else -1.4 if face == "down" else 0.0)
        gain = np.vectorize(lambda m: CONTRAST.get(names[m], 0.9) if m >= 0 else 0)(mat)
        k = k + gain * (np.clip(slope, -2.2, 2.0) + 0.7 * hollow)
        k = np.clip(np.rint(k * 2) / 2, 0, 7)
        cell_out = out[y * factor:(y + h) * factor, x * factor:(x + w) * factor]
        for m in np.unique(mat[mat >= 0]):
            r = tones[names[m]]
            lo = np.floor(k).astype(int)
            col = r[lo] + (r[np.minimum(lo + 1, 7)] - r[lo]) * (k - lo)[..., None]
            hit = mat == m
            cell_out[hit, :3] = np.rint(col[hit]).astype(np.uint8)
            cell_out[hit, 3] = 255
        glow[y * factor:(y + h) * factor, x * factor:(x + w) * factor][shine] = \
            cell_out[shine] * GLOW
    return Image.fromarray(out, "RGBA"), Image.fromarray(glow, "RGBA")
