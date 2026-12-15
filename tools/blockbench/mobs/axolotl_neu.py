"""Axolotl built from nothing (2026-12-15) in three styles, to compare against living_axolotl.

A naturgetreu (leucistic): a flat, broad head rounded at the front and wider than the neck, small
  dark eyes on the head corners, a wide smile running back under them, three feathery gill rami
  per side, a soft body with costal grooves, a low dorsal crest that grows into a tall, rounded
  tail fin, short splayed legs with fingers. Pink skin with a pale belly, darker grooves, gold
  speckles, deep-red gill stalks with lighter filaments, translucent fins with rays.
B Minecraft-Stil: the vanilla axolotl's blocks (8 x 4 x 10 body, 8 x 5 x 5 head, flat gill and fin
  planes), flat pink with a few darker texels and simple 1 x 1 eyes.
C Charakter: a big round smiling head with big gill fans and big shiny eyes, a chubby short body.

The clips are living_axolotl's (same bone names, pivots near the old ones). Faces -Z, left = +X.
"""
from __future__ import annotations

import math

from mobs import living_axolotl as _src
from mobs._neu import fix_zfight
from surface import hash01, hexc, surface_material
from umr_mob import Bone, box, mirror

D = 2
SKIN = ["#fde0ef", "#fbcbe5", "#f3b0d5", "#e391c2", "#c96aa3", "#9e4a7e"]
GILL = ["#f37aa4", "#d9497f", "#b8326a", "#8a2050"]
FIN = ["#fdecf5", "#f8d4e8", "#ebb5d4"]
EYE, EYE_HI, MOUTH, GOLD = "#140a10", "#f6e9f0", "#8e2f63", "#ebbd95"

# per style: head box (x half, y0, y1, z0, z1), body, hips, tail lengths, gill sizes, leg x
ST = {
    "a": dict(head=(4.5, 2, 5, -9, -4), snout=(3.5, 2, 4.5, -10, -9), jaw=(3.5, 2, -9.5, 5),
              body=[(3.5, 1.5, 5, -4, 4), (3, 1, 5.5, -3.5, 3.5)], hips=(2.5, 2, 4.5, 4, 7.5),
              tail=(1.5, 2.5, 4, 7, 12, 1, 0, 8), tail2=(1, 2.75, 3.75, 12, 16, -0.5, 7.5, 7),
              gill=(3, 5), legx=(3, 2.5), eye=(3.5, 4.25)),
    "b": dict(head=(4, 2, 6, -9, -4), snout=None, jaw=(3.5, 2, -9, 5),
              body=[(4, 1, 5, -4, 5)], hips=(3, 1.5, 4.5, 4.5, 7.5),
              tail=(1.5, 2, 4, 7, 12, 0, 0, 7), tail2=(1, 2.5, 3.5, 12, 16, 0, 7, 7),
              gill=(3, 4), legx=(3.5, 3), eye=(3.5, 4.5)),
    "c": dict(head=(5.5, 1.5, 6.5, -10.5, -4), snout=(4.5, 1.5, 5.5, -11.5, -10.5), jaw=(4.5, 1.5, -11, 6.5),
              body=[(3.5, 1.5, 5, -4, 3), (3, 1, 5.5, -3.5, 2.5)], hips=(2.5, 2, 4.5, 3, 6),
              tail=(1.5, 2.5, 4, 6, 10, 1, -0.5, 9), tail2=(1, 2.75, 3.75, 10, 13, -0.5, 7.5, 8),
              gill=(4, 6), legx=(3, 2.5), eye=(4.25, 5.0)),
}
GILLS = ((0, 44, 34), (1, 22, 46), (2, 2, 56))     # (index, lift X, outward Y)


def _f(v: float) -> int:
    return math.floor(v * D + 1e-6)


# ---------------------------------------------------------------- model
def bones(style: str = "a") -> list[Bone]:
    m = ST[style]
    hx, hy0, hy1, hz0, hz1 = m["head"]
    head = [box(-hx, hy0, hz0, 2 * hx, hy1 - hy0, hz1 - hz0)]
    if style != "b":   # rounded: the top band one pixel in, the front a step narrower (snout)
        head = [box(-hx, hy0, hz0 + 0.5, 2 * hx, hy1 - hy0 - 1, hz1 - hz0 - 0.5),
                box(-hx + 1, hy0, hz0, 2 * hx - 2, hy1 - hy0, hz1 - hz0, inflate=-0.05)]
        sx, sy0, sy1, sz0, sz1 = m["snout"]
        head.append(box(-sx, sy0, sz0, 2 * sx, sy1 - sy0, sz1 - sz0))
    jx, jy, jz0, jl = m["jaw"]
    body = [box(-x, y0, z0, 2 * x, y1 - y0, z1 - z0, inflate=(-0.05 if i else 0)) for i, (x, y0, y1, z0, z1) in enumerate(m["body"])]
    bx, by0, by1, bz0, bz1 = m["hips"]
    tw, ty0, ty1, tz0, tz1, fy0, _, fh = m["tail"]
    t2w, t2y0, t2y1, t2z0, t2z1, f2y0, _, f2h = m["tail2"]
    top = max(c[2] for c in m["body"])
    core = [
        Bone("root", None, (0, 3, 0)),
        Bone("body", "root", (0, 3, 0), cubes=body),
        Bone("dorsal_fin", "body", (0, top, 0), cubes=[box(0, top - 0.5, -1, 0, 2 if style != "c" else 1.5, 5 if style != "c" else 4)]),
        Bone("hips", "body", (0, 3, bz0), cubes=[box(-bx, by0, bz0, 2 * bx, by1 - by0, bz1 - bz0),
                                                 box(0, by1 - 0.5, bz0, 0, 2.5, bz1 - bz0)]),
        Bone("head", "body", (0, 3.5, -4), cubes=head),
        Bone("jaw", "head", (0, 2, -4.5), cubes=[box(-jx, jy - 1, jz0, 2 * jx, 1, jl)]),
        Bone("tail", "hips", (0, 3, tz0), cubes=[box(-tw / 2 if style == "b" else -tw / 2, ty0, tz0, tw, ty1 - ty0, tz1 - tz0),
                                                 box(0, ty0 - 2 + (0.5 if style == "a" else 0), tz0, 0, fh, tz1 - tz0)]),
        Bone("tail_2", "tail", (0, 3, t2z0), cubes=[box(-t2w / 2, t2y0, t2z0, t2w, t2y1 - t2y0, t2z1 - t2z0),
                                                    box(0, ty0 - 2 + (0.5 if style == "a" else 0), t2z0, 0, f2h, t2z1 - t2z0 + 3)]),
    ]
    left: list[Bone] = []
    gl, gw = m["gill"]
    for k, rx, ry in GILLS:
        y = hy1 - 0.5 - 1.0 * k
        stalk = f"gill_left_{k}"
        left += [Bone(stalk, "head", (hx - 0.5, y, hz1 - 1.5), rotation=(rx, ry, 0),
                      cubes=[box(hx - 1, y - 0.5, hz1 - 1.5, 1, 1, gl)]),
                 Bone(f"{stalk}_fronds", stalk, (hx - 0.5, y, hz1 - 1.5),
                      cubes=[box(hx - 0.5, y - gw / 2, hz1 - 1, 0, gw, gl + 1)])]
    fx, bxl = m["legx"]
    for label, parent, z, x in (("front", "body", -2.5, fx), ("back", "hips", (bz0 + bz1) / 2, bxl)):
        upper = f"leg_{label}_left"
        th = 1.5 if style == "c" else 1
        left += [Bone(upper, parent, (x, 2, z), cubes=[box(x, 1.5, z - th / 2, 2, th, th)]),
                 Bone(f"{upper}_lower", upper, (x + 1.5, 2, z), rotation=(0, 0, -25),
                      cubes=[box(x + 1, 0, z - th / 2, th, 2, th)]),
                 Bone(f"paw_{label}_left", f"{upper}_lower", (x + 1.5, 0, z), rotation=(0, 0, 25),
                      cubes=[box(x + 0.5, 0, z - 1.5, 3, 0, 3)])]
    return fix_zfight(core + left + mirror(left))


# ---------------------------------------------------------------- texture
_BOX: dict[str, dict] = {}


def _cube(style, bone, p):
    if style not in _BOX:
        _BOX[style] = {b.name: [(c[0], tuple(c[0][i] + c[1][i] for i in range(3))) for c in b.cubes]
                       for b in bones(style)}
    for lo, hi in _BOX[style][bone]:
        if all(lo[i] - 1e-4 <= p[i] <= hi[i] + 1e-4 for i in range(3)):
            return lo, hi
    return _BOX[style][bone][0]


class Painter:
    def __init__(self, style):
        self.s, self.m = style, ST[style]

    def k(self, i):
        return hexc(SKIN[max(0, min(len(SKIN) - 1, i))])

    def speck(self, p, n) -> bool:
        if self.s == "b":
            return False
        a = _f(p[2]) if n[0] != 0 else _f(p[0])
        b = _f(p[1]) if n[1] == 0 else _f(p[2])
        return hash01(a, b, 17) < 0.025

    def skin(self, p, n, lo, hi, grooves=False):
        x, y, z = p
        if n[1] < 0:
            return self.k(2)
        if n[1] > 0:
            if self.s != "b" and abs(x) < 1 and hash01(_f(z), 5) < 0.8:
                return self.k(3)                       # pigmented line along the spine
            return hexc(GOLD) if self.speck(p, n) else self.k(1)
        if self.s == "b":
            return self.k(4 if hash01(_f(z), _f(y), 3) < 0.06 else 2 if y > 3 else 3)
        if grooves and n[0] != 0 and _f(z) % 3 == 0 and y < hi[1] - 0.5:
            return self.k(4)                           # costal grooves down the flanks
        if self.speck(p, n):
            return hexc(GOLD)
        return self.k(1 if y > hi[1] - 1 else 2 if y > lo[1] + 1 else 3)

    def fin(self, p, n, base_y, z0, z1, h, tail2=False):
        """Fin plane: a rounded outline, pale with rays; outside the outline transparent."""
        x, y, z = p
        t = (z - z0) / max(1e-6, z1 - z0)
        if tail2:
            half = h / 2 * math.sin(math.pi * min(1.0, 0.15 + 0.85 * t) / 1.0) ** 0.7 * (1 - 0.25 * t)
        else:
            half = h / 2 * (0.6 + 0.4 * t)
        mid = base_y + h / 2
        if abs(y - mid) > half:
            return None
        if self.s == "b":
            return hexc(FIN[1])
        edge = abs(y - mid) > half - 0.5
        ray = _f(z) % 3 == 0
        return hexc(FIN[2] if ray else FIN[0] if edge else FIN[1])

    def head(self, p, n, lo, hi):
        x, y, z = p
        ax = abs(x)
        ex, ey = self.m["eye"]
        if n[1] > 0:
            return hexc(GOLD) if self.speck(p, n) else self.k(1)
        if n[1] < 0:
            return self.k(2)
        if n[0] != 0 or (n[2] < 0 and ax > ex - 0.75):
            # eye on the head corner: on the side face near the front, and wrapping onto the front
            on_side = n[0] != 0 and z < lo[2] + 1.6
            on_front = n[2] < 0 and ax >= ex - 0.75
            if (on_side or on_front) and ey - 0.75 <= y < ey + (0.75 if self.s == "c" else 0.25):
                if self.s == "c" and y >= ey and (on_front and ax > ex - 0.25 or on_side and z < lo[2] + 0.5):
                    return hexc(EYE_HI)
                return hexc(EYE)
        if n[2] < 0 or n[0] != 0:
            # the smile: a line along the bottom of the head that curves up at the corners
            mouth_y = lo[1] + 0.5 + (0.5 if (n[0] != 0 and z > lo[2] + 1.5) else 0)
            front_most = lo[2] <= self.m["head"][3] + 0.01 if self.s == "b" else lo[2] <= (self.m["snout"] or self.m["head"])[3] + 0.01
            if _f(y) == _f(mouth_y) and ((n[2] < 0 and front_most) or (n[0] != 0 and z < lo[2] + 3)):
                return hexc(MOUTH)
            return self.k(1 if y > hi[1] - 1 else 2)
        return self.k(2)

    def gill(self, bone, p, n, lo, hi):
        if bone.endswith("_fronds"):
            x, y, z = p
            mid = (lo[1] + hi[1]) / 2
            t = (z - lo[2]) / max(1e-6, hi[2] - lo[2])
            half = (hi[1] - lo[1]) / 2 * (0.35 + 0.65 * math.sin(math.pi * min(1, t * 1.1)))
            if abs(y - mid) > half:
                return None
            if self.s == "b":
                return hexc(GILL[1])
            if abs(y - mid) < 0.25:
                return hexc(GILL[2])                   # the rachis
            fil = (_f(z) + (1 if y > mid else 0)) % 2 == 0
            return hexc(GILL[0] if abs(y - mid) > half - 0.5 else GILL[1] if fil else GILL[2])
        return hexc(GILL[2] if p[1] > (lo[1] + hi[1]) / 2 else GILL[3])

    def paint(self, bone, p, n):
        lo, hi = _cube(self.s, bone, p)
        m = self.m
        if bone.startswith("gill_"):
            return self.gill(bone, p, n, lo, hi)
        if bone in ("dorsal_fin",):
            return self.fin(p, n, lo[1], lo[2], hi[2], hi[1] - lo[1])
        if bone in ("hips", "tail", "tail_2") and hi[0] - lo[0] < 0.01:
            return self.fin(p, n, lo[1], lo[2], hi[2], hi[1] - lo[1], tail2=(bone != "hips"))
        if bone == "head":
            return self.head(p, n, lo, hi)
        if bone == "jaw":
            return self.k(3 if n[1] < 0 else 2) if n[1] <= 0 else hexc(MOUTH)
        if bone.startswith("paw_"):
            x, y, z = p
            u, v = (x - lo[0]) / 3, (z - lo[2]) / 3
            fing = _f(x - lo[0]) % 2 == 0 or v > 0.6
            return self.k(2 if fing else 3) if (v > 0.25 or fing) else None
        if bone.startswith("leg_"):
            return self.k(2 if p[1] > 1 else 3)
        return self.skin(p, n, lo, hi, grooves=bone == "body")


def make_spec(style: str) -> dict:
    label = {"a": "naturgetreu", "b": "Minecraft-Stil", "c": "Charakter"}[style]
    return {
        "name": f"Axolotl ({style.upper()})", "name_de": f"Axolotl {style.upper()} ({label})", "faction": "Living",
        "summary": f"Vergleichsmodell: Axolotl von null, Fassung {style.upper()} ({label}).", "abilities": [],
        "sounds": [], "triggers": ["bubble"], "bones": lambda: bones(style), "clips": _src.clips, "scale": 1.0,
        "bounds": (2, 1), "density": D, "animation_prefix": "living_axolotl",
        "materials": [("*", surface_material(Painter(style).paint))],
        "contact_shadow": {"radius": 2.0},
    }


SPEC = make_spec("a")
