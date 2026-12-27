"""Plain box forms for block models, like every Minecraft mob: a part is described by its half width over
(y, z) and built from one to three large boxes with square corners on a half-pixel grid (density 2).

* ``loft``        the boxes that fit a form best; symmetric about x = cx,
* ``egg``, ``tube``, ``column``  half widths of heads, trunks and legs, only used to place the boxes,
* ``blob``        a small part (muzzle, knee, eye) as boxes,
* ``curve``       smooth outline through (z, value) points,
* ``finish``      ``post_geo``: drops faces that lie inside the same bone, parts shared planes, packs UVs,
* ``light``       ``details``: block edges and warm contact shadows; the game lights the faces itself.
"""
from __future__ import annotations

import math

import numpy as np
from scipy.interpolate import PchipInterpolator

from contact_shadow import _texels, contact_shadow
from umr_mob import box
from mobs import _soft

RES = 0.5


def curve(points):
    pts = sorted(points)
    f = PchipInterpolator([p[0] for p in pts], [p[1] for p in pts], extrapolate=False)
    lo, hi = pts[0], pts[-1]
    return lambda z: lo[1] if z <= lo[0] else hi[1] if z >= hi[0] else float(f(z))


def _opened(m: np.ndarray) -> np.ndarray:
    """Cells of ``m`` that some 2 x 2 block of ``m`` covers (no cube side under one pixel)."""
    b = m[:-1, :-1] & m[1:, :-1] & m[:-1, 1:] & m[1:, 1:]
    out = np.zeros_like(m)
    out[:-1, :-1] |= b
    out[1:, :-1] |= b
    out[:-1, 1:] |= b
    out[1:, 1:] |= b
    return out


def _cover(region: np.ndarray, target: np.ndarray) -> list[tuple[int, int, int, int]]:
    """Rectangles inside ``region`` that cover every cell of ``target`` (greedy, few and large)."""
    ny, nz = region.shape
    rects = []
    for y0 in range(ny):
        ok = np.ones(nz, bool)
        for y1 in range(y0, ny):
            ok = ok & region[y1]
            if not ok.any():
                break
            if y1 == y0:
                continue
            z = 0
            while z < nz:
                if ok[z]:
                    e = z
                    while e < nz and ok[e]:
                        e += 1
                    if e - z >= 2:
                        rects.append((y0, y1 + 1, z, e))
                    z = e
                z += 1
    out, left = [], target.copy()
    while left.any():
        s = np.zeros((ny + 1, nz + 1), int)
        s[1:, 1:] = left.cumsum(0).cumsum(1)
        best = max(rects, key=lambda r: (s[r[1], r[3]] - s[r[0], r[3]] - s[r[1], r[2]] + s[r[0], r[2]],
                                         (r[1] - r[0]) * (r[3] - r[2])))
        if not left[best[0]:best[1], best[2]:best[3]].any():
            break
        left[best[0]:best[1], best[2]:best[3]] = False
        out.append(best)
    return out


def _one_box(lv: np.ndarray, floor: bool, y0: int, y1: int, z0: int, z1: int):
    """The rectangle and half width that fit the widths ``lv`` best: (error, y0, y1, z0, z1, width)."""
    total = lv.sum()

    def error(r):
        a, b, c, d = r
        cells = lv[a:b, c:d]
        n = max(1, int(np.median(cells) + 0.5))
        return total - cells.sum() + np.abs(cells - n).sum(), n

    r = [y0, y1, z0, z1]
    best, n = error(r)
    moved = True
    while moved:
        moved = False
        for i, step in ((0, 1), (1, -1), (2, 1), (3, -1), (0, -1), (1, 1), (2, -1), (3, 1)):
            q = list(r)
            q[i] += step
            if (floor and i == 0) or q[0] < y0 or q[1] > y1 or q[2] < z0 or q[3] > z1 or q[1] - q[0] < 2 or q[3] - q[2] < 2:
                continue
            e, m = error(q)
            if e < best:
                best, n, r, moved = e, m, q, True
    return (best, *r, n)


def _boxes(lv: np.ndarray, floor: bool, gain: float, most: int) -> list:
    """Few large boxes for the widths ``lv``: cut the part where one cut improves the fit the most."""
    ny, nz = lv.shape
    volume = lv.sum()
    parts = [((0, ny, 0, nz), _one_box(lv, floor, 0, ny, 0, nz))]

    def fit(a, b, c, d):
        part = np.zeros_like(lv)
        part[a:b, c:d] = lv[a:b, c:d]
        return _one_box(part, floor and a == 0, a, b, c, d) if part.any() else None

    while len(parts) < most:
        best = None
        for i, ((a, b, c, d), old) in enumerate(parts):
            cuts = [((a, s, c, d), (s, b, c, d)) for s in range(a + 2, b - 1)] + [((a, b, c, s), (a, b, s, d)) for s in range(c + 2, d - 1)]
            for one, two in cuts:
                f1, f2 = fit(*one), fit(*two)
                if f1 and f2:
                    better = old[0] - f1[0] - f2[0]
                    if best is None or better > best[0]:
                        best = (better, i, (one, f1), (two, f2))
        if best is None or best[0] < gain * volume:
            break
        parts[best[1]:best[1] + 1] = [best[2], best[3]]
    return [f[1:] for _, f in parts]


def loft(half, y0: float, y1: float, z0: float, z1: float, cx: float = 0.0, gain: float = 0.07,
         most: int = 3) -> list:
    """The form whose half width at (y, z) is ``half(y, z)``, built from one to ``most`` plain boxes with
    square corners like every Minecraft mob. A further box is added only where it improves the fit by ``gain``."""
    ny, nz = round((y1 - y0) / RES), round((z1 - z0) / RES)
    lv = np.array([[max(0.0, half(y0 + (i + 0.5) * RES, z0 + (k + 0.5) * RES)) / RES for k in range(nz)] for i in range(ny)])
    if not lv.any():
        return []
    rows, cols = np.flatnonzero(lv.any(1)), np.flatnonzero(lv.any(0))
    ry, rz = rows[0], cols[0]
    lv = lv[ry:rows[-1] + 1, rz:cols[-1] + 1]
    if min(lv.shape) < 2:
        lv = np.pad(lv, ((0, max(0, 2 - lv.shape[0])), (0, max(0, 2 - lv.shape[1]))), mode="edge")
    floor = abs(y0 + ry * RES) < 0.01
    rects = [list(r) for r in _boxes(lv, floor, gain, most)]
    for r in rects:                                 # the narrower of two neighbours reaches into the wider one
        for o in rects:
            if o is r or o[4] < r[4]:
                continue
            if min(r[3], o[3]) - max(r[2], o[2]) > 0:
                if 0 <= o[0] - r[1] <= 2:
                    r[1] = o[0] + 1
                elif 0 <= r[0] - o[1] <= 2:
                    r[0] = o[1] - 1
            if min(r[1], o[1]) - max(r[0], o[0]) > 0:
                if 0 <= o[2] - r[3] <= 2:
                    r[3] = o[2] + 1
                elif 0 <= r[2] - o[3] <= 2:
                    r[2] = o[3] - 1
    return [box(cx - n * RES, y0 + (ry + a) * RES, z0 + (rz + c) * RES, 2 * n * RES, (b - a) * RES, (d - c) * RES)
            for a, b, c, d, n in rects]


def egg(cy: float, cz: float, rx: float, ry: float, rz: float, p: float = 2.4, *, up: float | None = None,
        back: float | None = None):
    """Half width of a rounded egg: radii rx, ry (``up`` above the centre), rz (``back`` behind it);
    p = 2 is an ellipsoid, larger values fill the corners."""
    def f(y, z):
        a = abs(y - cy) / (up if up and y > cy else ry)
        b = abs(z - cz) / (back if back and z > cz else rz)
        r = 1 - a ** p - b ** p
        return rx * r ** (1 / p) if r > 0 else 0.0
    return f


def tube(top, bottom, width, p: float = 2.6):
    """Half width of a trunk, neck or tail that runs along z: back line, belly line and half width as
    ``curve`` points; p rounds the cross section (2 = ellipse)."""
    top, bottom, width = curve(top), curve(bottom), curve(width)

    def f(y, z):
        t, b = top(z), bottom(z)
        r = 1 - abs((y - (t + b) / 2) / ((t - b) / 2)) ** p if t > b else 0
        return width(z) * r ** (1 / p) if r > 0 else 0.0
    return f


def column(zc: float, radii, depth: float = 1.0, p: float = 2.6):
    """Half width of an upright leg: ``radii`` = (y, radius) points, ``depth`` = its z radius / x radius."""
    r = curve(radii)

    def f(y, z):
        q = 1 - abs((z - zc) / (r(y) * depth)) ** p
        return r(y) * q ** (1 / p) if q > 0 else 0.0
    return f


def union(*fs):
    return lambda y, z: max(f(y, z) for f in fs)


def blob(cx, cy, cz, rx, ry, rz, p: float = 2.4, **k) -> list:
    """A round part around (cx, cy, cz), snapped to the half-pixel grid."""
    up, back = k.get("up", ry), k.get("back", rz)
    lo = lambda v: math.floor(v * 2) / 2  # noqa: E731
    hi = lambda v: math.ceil(v * 2) / 2  # noqa: E731
    return loft(egg(cy, cz, rx, ry, rz, p, **k), lo(cy - ry), hi(cy + up), lo(cz - rz), hi(cz + back), cx)


# ------------------------------------------------------------------ geometry clean-up
def drop_hidden(geo: dict) -> None:
    """Faces that lie completely inside other cubes of the same bone are never seen: no quad, no texels."""
    axis = {"west": (0, 1), "east": (0, 0), "up": (1, 1), "down": (1, 0), "south": (2, 1), "north": (2, 0)}
    for b in geo["minecraft:geometry"][0]["bones"]:
        cubes = b.get("cubes", [])
        solid = [(np.array(c["origin"]), np.array(c["origin"]) + c["size"]) for c in cubes if min(c["size"]) > 0]
        for c in cubes:
            if min(c["size"]) <= 0:
                continue
            o, s = np.array(c["origin"], float), np.array(c["size"], float)
            for face in list(c["uv"]):
                a, side = axis[face]
                i, j = (k for k in range(3) if k != a)
                n1, n2 = max(1, round(s[i] * 2)), max(1, round(s[j] * 2))
                g = np.stack(np.meshgrid(o[i] + (np.arange(n1) + 0.5) * s[i] / n1, o[j] + (np.arange(n2) + 0.5) * s[j] / n2), -1).reshape(-1, 2)
                pts = np.zeros((len(g), 3))
                pts[:, i], pts[:, j] = g[:, 0], g[:, 1]
                pts[:, a] = o[a] + (s[a] + 0.1 if side else -0.1)
                hid = np.zeros(len(g), bool)
                for lo, hi in solid:
                    hid |= ((pts > lo) & (pts < hi)).all(1)
                if hid.all():
                    del c["uv"][face]


def finish(geo: dict) -> None:
    drop_hidden(geo)
    _soft.pad_rects(geo)


# ------------------------------------------------------------------ light
def dilate(painter, geo: dict) -> None:
    """Grows every face rect by one texel of its own edge colour (the border ``finish`` leaves)."""
    px = painter.img.load()
    for b in geo["minecraft:geometry"][0]["bones"]:
        for c in b.get("cubes", []):
            for f in c["uv"].values():
                (u, v), (w, h) = f["uv"], f["uv_size"]
                for i in range(-1, w + 1):
                    for j in (-1, h):
                        px[u + i, v + j] = px[u + min(max(i, 0), w - 1), v + min(max(j, 0), h - 1)]
                for j in range(h):
                    px[u - 1, v + j], px[u + w, v + j] = px[u, v + j], px[u + w - 1, v + j]


def one_colour(painter, geo: dict) -> None:
    """Where two faces of a bone lie in one plane both show the same texel, so they cannot flicker."""
    for b in geo["minecraft:geometry"][0]["bones"]:
        if len(b.get("cubes", [])) < 2:
            continue
        pts, nrm, pix = _texels([b], {b["name"]: np.eye(4)})
        cells = zip(np.round(pts * 8).astype(int).tolist(), np.round(nrm).astype(int).tolist(), pix)
        groups: dict = {}
        for cell, n, xy in cells:
            groups.setdefault((*cell, *n), []).append(xy)
        for spots in groups.values():
            spots = [xy for xy in spots if painter.img.getpixel(xy)[3]]
            for xy in spots[:-1]:
                painter.img.putpixel(xy, painter.img.getpixel(spots[-1]))
                painter.glow.putpixel(xy, painter.glow.getpixel(spots[-1]))


def edge_light(painter, geo: dict, skip: tuple[str, ...] = (), rim: float = 1.07, foot: float = 0.92) -> None:
    """Every side face gets a slightly lighter top row and a darker bottom row, so the boxes read as solid
    blocks; the game adds its own light by face direction."""
    px = painter.img.load()

    def shade(u, v, f):
        r, g, b, a = px[u, v]
        px[u, v] = (min(255, round(r * f)), min(255, round(g * f)), min(255, round(b * f)), a)

    for b in geo["minecraft:geometry"][0]["bones"]:
        if skip and b["name"].startswith(skip):
            continue
        for c in b.get("cubes", []):
            if min(c["size"]) <= 0:
                continue
            for name, f in c["uv"].items():
                (u, v), (w, h) = f["uv"], f["uv_size"]
                if name in ("up", "down") or h < 5:
                    continue
                for i in range(w):
                    shade(u + i, v, rim)
                    shade(u + i, v + h - 1, foot)


def light(shadow: bool = True, skip: tuple[str, ...] = (), folds: bool = False,
          rims: tuple[tuple[str, str], ...] = ()):
    """``details``: block edges, contact shadow in a warm tint, border texels. ``rims`` names (bone,
    face) pairs that keep their coat colour: end faces that show as a thin step around a joint."""
    def details(painter, geo):
        edge_light(painter, geo, skip)
        if shadow or folds:
            before = painter.img.copy()
            contact_shadow(painter, geo, tints=_soft.WARM_SHADE, lift=1.1)
            for b in geo["minecraft:geometry"][0]["bones"]:
                for c in b.get("cubes", []):
                    for face, f in c["uv"].items():
                        if (b["name"], face) in rims:
                            (u, v), (w, h) = f["uv"], f["uv_size"]
                            painter.img.paste(before.crop((u, v, u + w, v + h)), (u, v))
        one_colour(painter, geo)
        dilate(painter, geo)
    return details
