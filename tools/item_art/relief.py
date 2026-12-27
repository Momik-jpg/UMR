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


S = 2.0                                                 # texels per quarter of a model unit; all marks below are in quarters


def _grid(a):
    ph, pw = a.shape
    yy, xx = np.mgrid[0:ph, 0:pw]
    return (yy + 0.5) / S, (xx + 0.5) / S, ph / S, pw / S


def _depth(a):
    """Distance of every texel of an area from its outline, in quarters of a unit."""
    return ndimage.distance_transform_cdt(np.pad(a, 1), "chessboard")[1:-1, 1:-1] / S


def _plate(a, rng, stone, form="frame", left=False):
    """Polished, bevelled plate. form says how the smith worked it:

    breast   gothic fluting: fine channels that fan out from the foot of the central ridge
    lame     one channel along each unit of the edge, like a scallop shell
    keel     two flat sides that meet in a ridge
    frame    plain, with one broad clean sheen
    Obsidian is struck instead of forged: flat facets that meet in sharp bright ridges."""
    d = _depth(a)
    yy, xx, ph, pw = _grid(a)
    if left:
        xx = pw - xx
    h = np.minimum(d, 1.5) * 1.0
    tone = np.zeros(a.shape)
    if stone:
        n = max(2, int(ph * pw / 70))
        pts = np.stack([rng.uniform(0, ph, n), rng.uniform(0, pw, n)], 1)
        dist = np.sqrt((yy[..., None] - pts[:, 0]) ** 2 + 1.7 * (xx[..., None] - pts[:, 1]) ** 2)
        near = np.argsort(dist, -1)[..., :2]
        lean = rng.uniform(-0.8, 0.8, (n, 3))[near[..., 0]]   # every facet has its own light and a slight gradient
        off = pts[near[..., 0]]
        tone += lean[..., 0] + 0.10 * lean[..., 1] * (yy - off[..., 0]) + 0.10 * lean[..., 2] * (xx - off[..., 1])
        gap = np.take_along_axis(dist, near, -1)
        tone += np.where((gap[..., 1] - gap[..., 0] < 0.55) & (d > 1), 0.9, 0.0)
    elif form == "breast":
        angle = np.degrees(np.arctan2(pw + 1.5 - xx, ph + 3 - yy))    # 0 = straight up along the ridge
        t = (angle % 11.0) / 11.0
        reach = np.hypot(pw + 1.5 - xx, ph + 3 - yy)
        on = (reach > 9) & (d > 2)
        tone += np.where(on, np.where(t < 0.16, -1.1, np.where(t < 0.32, 0.8, 0.25 - 0.4 * t)), 0.0)
    elif form == "lame" and min(ph, pw) >= 4:
        long, n = (xx, pw) if pw >= ph else (yy, ph)
        t = (long % 4) / 4
        tone += np.where(d > 1, np.where(t < 0.14, -0.9, np.where(t < 0.3, 0.7, 0.2 - 0.4 * t)), 0.0)
    if form == "keel" and pw >= 8:
        side = xx - pw / 2
        tone += np.where(d > 1, np.where(side < 0, 0.45, -0.5), 0.0)
        tone += np.where((np.abs(side + 0.25) < 0.5) & (d > 1), 1.2, 0.0)
        tone += np.where((np.abs(np.abs(side) - pw / 2 + 2.25) < 0.3) & (d > 1.5), -0.7, 0.0)
    if form == "frame" and ph >= 8 and pw >= 8:         # mirror polish: one broad sheen with a sharp line beside it
        s = (xx + yy) / (ph + pw)
        gain = 0.6 if stone else 1.0
        tone += gain * (np.clip(0.9 - np.abs(s - 0.35) / 0.09, 0, 0.8) + np.where(np.abs(s - 0.475) < 0.014, 0.7, 0.0))
    return h, tone


def inlay(mat, plates, metal):
    """A fine line of precious metal let into every large plate, its corners stepped inwards like on court armour."""
    out = mat.copy()
    for m in plates:
        areas, _ = ndimage.label(mat == m)
        for k, (sy, sx) in enumerate(ndimage.find_objects(areas), 1):
            here = areas[sy, sx] == k
            ph, pw = here.shape
            if min(ph, pw) < 20 * S:
                continue
            yy, xx = np.mgrid[0:ph, 0:pw]
            dy, dx = np.minimum(yy, ph - 1 - yy) // S, np.minimum(xx, pw - 1 - xx) // S
            line = ((dy == 3) & (dx >= 6)) | ((dx == 3) & (dy >= 6)) | ((dy == 6) & (dx >= 3) & (dx <= 6)) | ((dx == 6) & (dy >= 3) & (dy <= 6))
            out[sy, sx][line & here] = metal
    return out


def _trim(a, rng):
    """Polished moulding: light rolls over it like over a mirror; broad ones carry a row of cut lozenges between two
    fine lines."""
    d = _depth(a)
    yy, xx, ph, pw = _grid(a)
    h = np.minimum(d, 1.5) * 1.1
    tone = np.zeros(a.shape)
    long, across, m, n = (xx, yy, ph, pw) if pw >= ph else (yy, xx, pw, ph)
    s = np.abs(long / n - 0.3)
    if n >= 12:
        tone += np.clip(1.3 - s / 0.09, 0, 1)
    if m < 3:
        return h, tone
    if m <= 5 and a.all():                              # one unit wide: a rounded rod with a bright line along it
        tone += np.array([0.2, 1.0, 0.6, 0.1, -0.3, -0.5, -0.8, -0.6, -0.4, -0.4])[np.minimum((across * S).astype(int), 9)]
    elif 6 <= m <= 9 and n >= 12 and a.all():
        x, y = (long - n / 2 + 4) % 8 - 4, across - m / 2
        u = np.abs(x) / 2.9 + np.abs(y) / 2.0
        tone += np.where(u <= 1, np.where(y + x * 0.7 < 0, 1.5, 0.1), np.where(u <= 1.35, -1.3, -0.2))
        edge = m / 2 - np.abs(y)
        tone += np.where((edge > 1) & (edge < 1.6) & (u > 1.35), -1.2, 0.0)
    elif m > 9:
        h -= np.where(np.abs(d - 3) < 0.4, 1.0, 0.0)
    return h, tone


def _wood(a, rng):
    """Oiled heartwood: long fibres that run down the piece, a few deep cracks, the grain parts around a knot."""
    yy, xx, ph, pw = _grid(a)
    x = xx + 0.9 * np.sin(yy / 5.0 + rng.uniform(0, 6)) + 0.4 * np.sin(yy / 2.3 + rng.uniform(0, 6))
    knot = np.zeros(a.shape)
    if ph >= 24 and pw >= 28:
        cy, cx = rng.uniform(0.3, 0.7) * ph, rng.uniform(0.3, 0.7) * pw
        q = np.sqrt(((yy - cy) / 1.7) ** 2 + (xx - cx) ** 2)
        x += np.sign(xx - cx) * 2.2 * np.exp(-(q / 3.2) ** 2)
        knot = np.where(q < 1.2, -1.6, np.where(q < 2.2, 0.9, np.where(q < 3.0, -0.7, 0.0)))
    x += rng.uniform(0, 11)
    fibre = np.interp(x % 11, np.arange(12), [0.0, 0.5, 0.7, 0.3, -0.3, 0.1, 0.6, 0.4, 0.0, -0.4, 0.2, 0.0])
    fine = 0.28 * np.sin(x * 4.1 + 0.6 * np.sin(yy / 3))
    crack = (np.abs(x % 11 - 4.2) < 0.32) & (((yy + 7 * (x // 11)) // 13) % 3 == 0)
    return np.minimum(_depth(a), 1.5) * 0.8 + knot, 0.9 * fibre + fine + np.where(crack, -2.0, 0.0)


def _leaves(a, rng, size=6):
    """Overlapping leaves with a midrib and side veins; the lower tip lies on the next leaf."""
    yy, xx, ph, pw = _grid(a)
    h, tone = np.zeros(a.shape), np.zeros(a.shape)
    step = size - 2
    for row in range(-1, int(ph // step) + 1):
        shift = (row % 2) * size // 2
        for col in range(-1, int(pw // size) + 2):
            cx, top = col * size - shift + size / 2, row * step
            t = (yy - top) / (size + 1.0)
            half = size / 2 * np.where(t < 0.45, 0.75 + 0.55 * t, 1.0 - 1.55 * np.maximum(t - 0.45, 0))
            m = (t >= 0) & (t < 1.05) & (np.abs(xx - cx) <= half)
            h[m] = (1.6 * t - 0.25 * np.abs(xx - cx))[m]
            tone[m] = rng.choice([-0.5, 0.0, 0.0, 0.6])
            vein = m & ((yy - top - 0.8 * np.abs(xx - cx)) % 1.8 < 0.45) & (t < 0.85)
            tone[vein] += 0.45
            tone[m & (half - np.abs(xx - cx) < 0.5)] -= 0.7
            tone[m & (np.abs(xx - cx) < 0.3) & (t < 0.85)] += 1.1
    return h, tone


def _feather(a, rng):
    """Vane with a pale shaft and fine barbs that run down and outwards; two notches where they have parted."""
    yy, xx, ph, pw = _grid(a)
    side = xx - pw / 2
    barb = (yy - 0.9 * np.abs(side)) % 2.0
    tone = np.where(barb < 0.5, -0.55, 0.25) - 0.10 * np.abs(side) + np.where(side > 0, -0.35, 0.15)
    tone = np.where(np.abs(side) < 0.5, np.where(side < 0, 1.4, 0.5), tone)
    if pw > 8:
        for at, sign in ((0.42, 1), (0.7, -1)):
            cut = np.abs(yy - at * ph - 0.9 * np.abs(side)) < 0.3
            tone[cut & (side * sign > 1.5)] -= 1.3
    return np.minimum(_depth(a), 1.0) * 0.9, tone


def _horn(a, rng):
    """Horn: growth rings across, polished along the lit side."""
    yy, xx, ph, pw = _grid(a)
    ring = (yy + 1.2 * np.abs(xx / pw - 0.5)) % 4
    h = np.interp(ring, [0, 0.4, 1.2, 3, 4], [0.0, 0.9, 1.1, 0.7, 0.0])
    return h + np.minimum(_depth(a), 1.0), np.clip(1.0 - np.abs(xx / pw - 0.28) / 0.16, 0, 1) - 0.8 * np.clip(xx / pw - 0.6, 0, 1)


def _skin(a, rng):
    """Wing skin: soft folds that hang along the fingers, crossed by a few thin veins."""
    yy, xx, ph, pw = _grid(a)
    tone = 0.9 * np.sin(xx / 3.4 + yy / 22.0) + 0.5 * (0.5 - xx / pw)
    vein = np.abs((yy + 0.55 * xx + 0.8 * np.sin(xx / 2)) % 15 - 7) < 0.35
    return np.zeros(a.shape), tone + np.where(vein, 0.9, 0.0)


def _gem(a, t, cut=False):
    """Glowing stone. cut: a square stone standing on its corner, four facets round a clear table."""
    d = _depth(a)
    top = max(1.0, d.max())
    yy, xx, ph, pw = _grid(a)
    if cut:
        y, x = yy / ph * 2 - 1, xx / pw * 2 - 1
        q = np.maximum(np.abs(x), np.abs(y))
        facet = np.where(np.abs(y) > np.abs(x), np.where(y < 0, 1.3, -1.5), np.where(x > 0, 0.1, -0.5))
        table = 0.6 + np.where(x + y < -0.35, 1.2, np.where(x + y > 0.45, 0.5, 0.0))
        edge = np.where(np.abs(q - 0.5) < 0.05, 0.9, 0.0) + np.where((np.abs(np.abs(x) - np.abs(y)) < 0.07) & (q > 0.5), 0.6, 0.0)
        return np.zeros(a.shape), np.where(q < 0.5, table, facet) + edge
    soft = ndimage.uniform_filter(np.where(a, t, 0.0), 5) / np.maximum(ndimage.uniform_filter(a.astype(float), 5), 1e-6)
    lit = np.where(np.abs(xx - pw / 2) < np.abs(yy - ph / 2), 0.35, -0.25)
    return np.minimum(d, 1.5) * 0.8, soft - 5.0 + 1.4 * d / top + (lit if top > 1.5 else 0.0)


def taiji(size, light, dark):
    """Yin and yang as a mask pair at full density: 1 = light, 0 = dark, -1 = outside the disc."""
    yy, xx = np.mgrid[0:size, 0:size] - (size - 1) / 2
    r = size / 2 - 1.2 * S
    up, low = np.hypot(yy + r / 2, xx), np.hypot(yy - r / 2, xx)
    m = np.where(xx < 0, 1, 0)
    m = np.where(up < r / 2, 1, m)
    m = np.where(low < r / 2, 0, m)
    m = np.where(up < r / 6, 0, m)
    m = np.where(low < r / 6, 1, m)
    return np.where(np.hypot(yy, xx) > r, -1, m)


def form_of(part):
    for form, words in (("breast", ("chest_plate",)), ("lame", ("pauldron", "tasset", "sleeve_low", "breastplate_low")),
                        ("keel", ("greave", "sabaton", "vambrace", "shin"))):
        if any(w in part for w in words):
            return form
    return "frame"


def surface_of(material, part):
    if material in PLATES and any(k in part for k in ("feather", "covert", "helm_wing")):
        return "feather"
    if material == "horn":
        return "horn"
    return {"wood": "wood", "moss": "leaf", "skin": "skin"}.get(material, "gem" if material in GEMS else
            "plate" if material in PLATES else "trim")


def work(img, materials, faces, factor=8, emissive=()):
    """img: authored atlas; materials: [(ramp of hex colours, material name)]; faces: [(part, face, x, y, w, h)].
    Returns the enlarged atlas and its glow layer (areas painted in an emissive colour)."""
    assert factor == 4 * S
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
        if "moss" in names and "wood" in names:
            moss, wood = names.index("moss"), names.index("wood")
            for i in range(mat.shape[1]):               # moss grows a little over the bark above and below it
                hang = int(S * (0, 1, 2, 1, 0, 2, 3, 1)[int(i / S) % 8]) + i % int(S)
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
                    hh, tt = _gem(a, t, "stone" in part and face == "north")
                    base = 4.0
                elif kind == "plate":
                    hh, tt = _plate(a, rng, name == "obsidian", form_of(part), part.endswith("_left"))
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
        c, p = c * S, p * S
        slope = 0.62 * (c - p[:-2, 1:-1]) + 0.38 * (c - p[1:-1, :-2]) \
            - 0.62 * np.maximum(c - p[2:, 1:-1], 0) - 0.38 * np.maximum(c - p[1:-1, 2:], 0)
        hollow = np.minimum(c - ndimage.uniform_filter(p, 9)[1:-1, 1:-1], 0) / S
        k = light + (0.6 if face == "up" else -1.4 if face == "down" else 0.0)
        gain = np.vectorize(lambda m: CONTRAST.get(names[m], 0.9) if m >= 0 else 0)(mat)
        k = k + gain * (np.clip(slope, -2.2, 2.0) + 0.7 * hollow)
        k = np.clip(np.rint(k * 4) / 4, 0, 7)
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
