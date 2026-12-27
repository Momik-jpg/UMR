"""Rounded people for block models: helpers shared by the humanoid mobs (density 2, light baked).

* ``tag`` / ``Kinds``  every group of cubes carries the name of its material; ``Kinds.material(fn)`` paints each
                       texel with ``fn(kind, bone, point, normal)``,
* ``plate``            a drawn outline (hood opening, cape, blade, icicles) as a slab of cubes,
* ``rod``              a tapered branch, horn, bone or crystal through points,
* ``limb``             half width of an upright limb whose centre line may bend,
* ``around``           length round a trunk or limb, so that folds and belts run round the body,
* ``folds`` / ``rag``  tone steps of hanging cloth and the uneven length of a torn hem,
* ``pixels``           a face drawn as text, one letter per texel, mirrored.
"""
from __future__ import annotations

import math

import numpy as np

from mobs._form import RES, _cover, _opened, curve
from surface import hash01
from umr_mob import Bone, box


def tag(kind: str, cubes) -> list:
    """Marks cubes with their material; a single cube may be passed as it is."""
    cubes = [cubes] if cubes and isinstance(cubes[0][0], (int, float)) else cubes
    return [(kind, c) for c in cubes]


class Kinds:
    """Remembers the material of every cube of one model."""

    def __init__(self):
        self.of: dict = {}

    @staticmethod
    def _key(bone, origin, size):
        return bone, tuple(round(float(v), 3) for v in origin), tuple(round(float(v), 3) for v in size)

    def strip(self, bones: list[Bone]) -> list[Bone]:
        """Bones with plain cubes for the exporter; the tags stay here."""
        out = []
        for b in bones:
            seen = []
            for kind, c in b.cubes:
                key = self._key(b.name, c[0], c[1])
                if key not in {k for k, _ in seen}:
                    seen.append((key, c))
                    self.of[key] = kind
            out.append(Bone(b.name, b.parent, b.pivot, b.rotation, [c for _, c in seen]))
        return out

    def material(self, fn):
        from surface import texels

        def material(p, cube, name):
            kind = self.of[self._key(name, cube["origin"], cube["size"])]
            for tx, ty, point, normal in texels(cube):
                out = fn(kind, name, point, normal)
                colour, glow = out if isinstance(out, tuple) and len(out) == 2 else (out, False)
                if colour is None:
                    continue
                p.img.putpixel((tx, ty), colour)
                if glow:
                    p.glow.putpixel((tx, ty), colour)
        return material


def flip(cubes: list) -> list:
    """Tagged cubes mirrored to the other side (x -> -x)."""
    return [(k, ((-o[0] - s[0], o[1], o[2]), s, *r)) for k, (o, s, *r) in cubes]


# ---------------------------------------------------------------- forms
def plate(mask, u0, u1, v0, v1, w0, w1, axis: str = "z") -> list:
    """The outline ``mask(u, v)`` as a slab from w0 to w1 along ``axis``: (u, v) = (x, y) for z,
    (z, y) for x and (x, z) for y."""
    nu, nv = round((u1 - u0) / RES), round((v1 - v0) / RES)
    m = np.array([[bool(mask(u0 + (i + 0.5) * RES, v0 + (j + 0.5) * RES)) for j in range(nv)] for i in range(nu)])
    m = _opened(m)
    out = []
    for a, b, c, d in _cover(m, m):
        u, v, su, sv, w = u0 + a * RES, v0 + c * RES, (b - a) * RES, (d - c) * RES, w1 - w0
        out.append(box(u, v, w0, su, sv, w) if axis == "z" else box(w0, v, u, w, sv, su) if axis == "x" else box(u, w0, v, su, w, sv))
    return out


def rod(points, radii) -> list:
    """A tapered rod through ``points`` (``radii``: start and end, or one per point): boxes on the
    half-pixel grid, one per run of equal cross sections, each overlapping its neighbour by half a pixel."""
    n = len(points)
    if len(radii) == 2 and n > 2:
        radii = [radii[0] + (radii[1] - radii[0]) * i / (n - 1) for i in range(n)]
    cubes = []
    for i in range(n - 1):
        a, b, ra, rb = points[i], points[i + 1], radii[i], radii[i + 1]
        ax = max(range(3), key=lambda k: abs(b[k] - a[k]))
        o1, o2 = (k for k in range(3) if k != ax)
        lo, hi = sorted((round(a[ax] * 2), round(b[ax] * 2)))
        runs = []
        for c in range(lo, max(hi, lo + 2)):
            t = min(1, max(0, ((c + 0.5) / 2 - a[ax]) / (b[ax] - a[ax])))
            w = max(2, round(4 * (ra + (rb - ra) * t)))
            key = (w, *(round((a[k] + (b[k] - a[k]) * t) * 2 - w / 2) for k in (o1, o2)))
            if runs and runs[-1][0] == key:
                runs[-1][2] = c + 1
            else:
                runs.append([key, c, c + 1])
        for r, ((w, u, v), c0, c1) in enumerate(runs):
            if c1 - c0 < 2 or r:
                c0 -= 1
            o, s = [0.0] * 3, [w / 2] * 3
            o[o1], o[o2], o[ax], s[ax] = u / 2, v / 2, c0 / 2, (c1 - c0) / 2
            cubes.append(box(*o, *s))
    return cubes


def limb(centre, radii, depth: float = 1.0, p: float = 2.6):
    """Half width of an upright limb: ``centre`` = (y, z) points or one z, ``radii`` = (y, radius) points,
    ``depth`` = z radius / x radius."""
    c = curve(centre) if isinstance(centre, list) else (lambda y: centre)
    r = curve(radii)

    def f(y, z):
        q = 1 - abs((z - c(y)) / (r(y) * depth)) ** p
        return r(y) * q ** (1 / p) if q > 0 else 0.0
    return f


# ---------------------------------------------------------------- paint
def around(p, cx: float = 0.0, cz: float = 0.0, r: float = 4.0) -> float:
    """Length round an upright trunk or limb, 0 at the front, growing towards +X."""
    return r * math.atan2(p[0] - cx, -(p[2] - cz))


def folds(a: float, y: float, salt: int = 0, width: float = 3.0, top: float | None = None) -> int:
    """Hanging cloth: -1 in the valley of a fold, +1 on its lit ridge, 0 on the calm cloth between. Every
    fold has its own place, length and height, wanders a little and ends below ``top``."""
    lane = math.floor(a / width)
    h = hash01(lane, salt, 1)
    if h < 0.12:
        return 0
    long = 4.5 + 5 * hash01(lane, salt, 3)
    v = y / long + hash01(lane, salt, 4)
    if v % 1 > 0.82 or (top is not None and y > top - 0.5 - 2.5 * hash01(lane, salt, 2)):
        return 0
    u = a - lane * width - 0.25 * width - 0.4 * width * hash01(lane, math.floor(v), salt) - 0.35 * math.sin(y * 0.6 + lane)
    return -1 if 0 <= u < 0.55 else 1 if 0.55 <= u < 1.1 and h > 0.45 else 0


def rag(a: float, salt: int = 0, depth: float = 2.0, width: float = 1.5) -> float:
    """How far a torn hem is cut back at ``a``: uneven tongues ``width`` px wide."""
    k = math.floor(a / width)
    u = a / width - k
    h = hash01(k, salt, 7)
    return round(2 * depth * min(1.0, h + 0.5 * abs(u - 0.5))) / 2


def pixels(rows, p, y_top: float, half: float, density: int = 2) -> str:
    """Letter of a face drawn from the outer edge to the middle, one per texel, mirrored in x."""
    r = min(len(rows) - 1, max(0, math.floor((y_top - p[1]) * density)))
    c = min(len(rows[0]) - 1, max(0, math.floor((half - abs(p[0])) * density)))
    return rows[r][c]
