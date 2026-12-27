"""Free round forms for block models: a body is described by its half width over (y, z) and covered
with a small set of interlocking cubes on a half-pixel grid (density 2).

* ``loft``         cubes for a form that is symmetric about x = cx,
* ``egg``          the half width of a rounded egg/ellipsoid, the building block of heads and trunks,
* ``blob``         a round part (muzzle, ear, paw, thigh) as cubes,
* ``curve``        smooth outline through (z, value) points,
* ``finish``       ``post_geo``: drops faces that lie inside the same bone, parts shared planes, packs UVs,
* ``round_light``  bakes the light of the smooth surface into the texture. Minecraft lights an entity by face
                   direction only, which turns the half-pixel steps of a round body into stripes, so our
                   renderers switch that off (BakedLightRenderer.java) and show the baked light.
"""
from __future__ import annotations

import math

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter, map_coordinates

from contact_shadow import _bone_matrices, _texels, contact_shadow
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


def loft(half, y0: float, y1: float, z0: float, z1: float, cx: float = 0.0, step: int = 1) -> list:
    """Cubes of the form whose half width at (y, z) is ``half(y, z)`` (0 or less: nothing there).
    ``step`` > 1 makes the width steps coarser (fewer cubes on big bodies)."""
    ny, nz = round((y1 - y0) / RES), round((z1 - z0) / RES)
    lv = np.zeros((ny, nz), int)
    for i in range(ny):
        for k in range(nz):
            h = half(y0 + (i + 0.5) * RES, z0 + (k + 0.5) * RES)
            n = int(h / RES + 0.5) if h > 0 else 0
            lv[i, k] = n if n < step else n - n % step if step > 1 else n
    cubes = []
    levels = sorted({int(v) for v in np.unique(lv) if v > 0}, reverse=True)
    carry = np.zeros_like(lv, bool)                 # cells too thin for this width fall to the next one
    for n in levels:
        region = _opened(lv >= n)
        target = region & ((lv == n) | carry)
        carry = (carry | (lv == n)) & ~region
        for a, b, c, d in _cover(region, target):
            cubes.append(box(cx - n * RES, y0 + a * RES, z0 + c * RES, 2 * n * RES, (b - a) * RES, (d - c) * RES))
    return cubes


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


def blob(cx, cy, cz, rx, ry, rz, p: float = 2.4, step: int = 1, **k) -> list:
    """A round part around (cx, cy, cz), snapped to the half-pixel grid."""
    up, back = k.get("up", ry), k.get("back", rz)
    lo = lambda v: math.floor(v * 2) / 2  # noqa: E731
    hi = lambda v: math.ceil(v * 2) / 2  # noqa: E731
    return loft(egg(cy, cz, rx, ry, rz, p, **k), lo(cy - ry), hi(cy + up), lo(cz - rz), hi(cz + back), cx, step)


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
def round_light(painter, geo: dict, sigma: float = 1.3, strength: float = 1.0, skip: tuple[str, ...] = (),
                steps: int = 32, folds: bool = False, warm: float = 0.0) -> None:
    """Bakes the light of the smooth, rounded surface into every texel: 1.0 on top, 0.8 on the flanks, a
    little more in front and behind, 0.56 below. The renderer (BakedLightRenderer.java) adds no direction light of
    its own, so half-pixel steps stay invisible. ``strength`` < 1 flattens the light.
    ``folds`` also darkens creases and touching parts (neck, armpits, between the legs), measured on the
    same solid: how much of the space in front of the texel is filled. Fast on models with many cubes.
    ``warm`` lets shaded texels turn a little warmer (fur)."""
    bones = geo["minecraft:geometry"][0]["bones"]
    mats = _bone_matrices(bones)
    used = [b for b in bones if not b["name"].startswith(skip)] if skip else bones
    pts, nrm, pix = (np.asarray(a) for a in _texels(used, mats))
    if not len(pts):
        return
    pad = 4.0
    lo_c, hi_c = pts.min(0) - pad, pts.max(0) + pad
    cell = max(RES, float(np.prod(hi_c - lo_c) / 4e6) ** (1 / 3))
    shape = np.ceil((hi_c - lo_c) / cell).astype(int)
    occ = np.zeros(shape, np.float32)
    for b in bones:
        inv = np.linalg.inv(mats[b["name"]])
        for c in b.get("cubes", []):
            if min(c["size"]) <= 0:
                continue
            o, s = np.array(c["origin"], float), np.array(c["size"], float)
            corner = np.array([[o[0] + s[0] * i, o[1] + s[1] * j, o[2] + s[2] * k] for i in (0, 1) for j in (0, 1) for k in (0, 1)]) * [-1, 1, 1]
            w = corner @ mats[b["name"]][:3, :3].T + mats[b["name"]][:3, 3]
            a = np.maximum(np.floor((w.min(0) - lo_c) / cell).astype(int), 0)
            e = np.minimum(np.ceil((w.max(0) - lo_c) / cell).astype(int) + 1, shape)
            g = np.stack(np.meshgrid(*(lo_c[i] + (np.arange(a[i], e[i]) + 0.5) * cell for i in range(3)), indexing="ij"), -1)
            q = (g @ inv[:3, :3].T + inv[:3, 3]) * [-1, 1, 1]
            occ[tuple(slice(a[i], e[i]) for i in range(3))][((q > o) & (q < o + s)).all(-1)] = 1
    smooth = gaussian_filter(occ, sigma / cell)
    at = ((pts - lo_c) / cell - 0.5).T
    grad = np.stack([map_coordinates(g, at, order=1) for g in np.gradient(smooth)], -1)
    length = np.linalg.norm(grad, axis=1)
    ny = np.where(length > 1e-4, -grad[:, 1] / np.maximum(length, 1e-6), nrm[:, 1])
    nz = np.where(length > 1e-4, np.abs(grad[:, 2]) / np.maximum(length, 1e-6), np.abs(nrm[:, 2]))
    k = np.where(ny > 0, 0.79 + 0.20 * ny, 0.79 + 0.24 * ny) + 0.05 * nz * (1 - np.abs(ny))
    k = np.clip(1 - (1 - k) * strength, 0, 1)
    if folds:
        near = gaussian_filter(occ, 2.0 / cell)
        out = -grad / np.maximum(length, 1e-6)[:, None]
        full = map_coordinates(near, ((pts + out * 2.0 - lo_c) / cell - 0.5).T, order=1)
        k = k * (1 - 0.30 * np.clip((full - 0.24) / 0.35, 0, 1))
    k = np.round(k * steps) / steps
    px = painter.img.load()
    for (u, v), f in zip(pix.astype(int), k):
        r, g, b_, al = px[int(u), int(v)]
        if al:
            d = warm * max(0.0, 1 - f)
            px[int(u), int(v)] = (min(255, round(r * f)), min(255, round(g * f * (1 - 0.35 * d))),
                                  min(255, round(b_ * f * (1 - d))), al)
    painter.baked = True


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


def light(sigma: float = 1.3, strength: float = 1.0, shadow: bool = True, skip: tuple[str, ...] = (), folds: bool = False, **k):
    """``details``: round light, contact shadow in a warm tint (``folds``: from the solid, for large
    models), border texels."""
    def details(painter, geo):
        round_light(painter, geo, sigma, strength, skip=skip, folds=folds, **k)
        if shadow and not folds:
            contact_shadow(painter, geo, tints=_soft.WARM_SHADE, lift=1.1)
        one_colour(painter, geo)
        dilate(painter, geo)
    return details


def bake_light(painter, geo: dict) -> None:
    """Default for mobs whose ``details`` bake no light themselves (build_mob.py)."""
    round_light(painter, geo, 1.0)
    one_colour(painter, geo)
    if geo.get("padded"):
        dilate(painter, geo)
