"""Free round forms for block models: a body is described by its half width over (y, z) and covered
with a small set of interlocking cubes on a half-pixel grid (density 2).

* ``loft``         cubes for a form that is symmetric about x = cx,
* ``egg``          the half width of a rounded egg/ellipsoid, the building block of heads and trunks,
* ``blob``         a round part (muzzle, ear, paw, thigh) as cubes,
* ``curve``        smooth outline through (z, value) points,
* ``finish``       ``post_geo``: drops faces that lie inside the same bone, parts shared planes, packs UVs,
* ``round_light``  paints every texel with the light its *rounded* surface would get. Minecraft lights an
                   entity by face direction only (up 1.0, sides about 0.6), which turns the half-pixel steps
                   of a round body into stripes; the correction makes them read as one curved surface.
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
def _face_light(ny):
    return np.where(ny > 0.7, 1.0, np.where(ny < -0.7, 0.42, 0.62))


def round_light(painter, geo: dict, sigma: float = 1.3, strength: float = 0.85, lo: float = 0.62, hi: float = 1.16,
                skip: tuple[str, ...] = (), steps: int = 24) -> None:
    """Multiplies every texel by (light of the smooth surface) / (light Minecraft gives the face)."""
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
    want = np.where(ny > 0, 0.62 + 0.30 * ny, 0.62 + 0.18 * ny)
    k = np.clip((want / _face_light(nrm[:, 1])) ** strength, lo, hi)
    k = np.round(k * steps) / steps
    px = painter.img.load()
    for (u, v), f in zip(pix.astype(int), k):
        r, g, b_, al = px[int(u), int(v)]
        if al:
            px[int(u), int(v)] = (min(255, round(r * f)), min(255, round(g * f)), min(255, round(b_ * f)), al)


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


def light(sigma: float = 1.3, strength: float = 0.85, shadow: bool = True, skip: tuple[str, ...] = (), **k):
    """``details``: round light, contact shadow in a warm tint, border texels."""
    def details(painter, geo):
        round_light(painter, geo, sigma, strength, skip=skip, **k)
        if shadow:
            contact_shadow(painter, geo, tints=_soft.WARM_SHADE, lift=1.1)
        dilate(painter, geo)
    return details
