"""Squid and glow squid built from nothing (2026-12-15) in three styles each, to compare against
living_squid / living_glow_squid. Same skeleton names as giant_squid.common_bones, so the clips
(giant_squid.common_clips) drive them unchanged.

A naturgetreu (Loligo): a slender octagonal mantle that tapers in four steps to a point, long
  rhomboid fins over the rear third, a small head with a large silver-ringed eye, arms tapering
  from 3 to 1 px with two alternating sucker rows on the inner side; chromatophore clusters on the
  back (the glow squid: photophore dots and dashed light lines instead).
B Minecraft-Stil: the vanilla squid's blocks: a box head and a box mantle, square fins, straight
  2 x 2 arms, a square eye, flat colour with a pale belly.
C Charakter: a short chubby mantle, a big round head with huge shiny eyes, round ear-like fins,
  thick short arms with big pale spots.
Faces -Z (the arm crown), the mantle trails to +Z. Left = +X.
"""
from __future__ import annotations

import math

from mobs import giant_squid as _src
from mobs._neu import fix_zfight
from mobs._squid_paint import PALETTES
from surface import hash01, hexc, surface_material
from umr_mob import Bone, box, mirror

D = 2

GEO = {
    "a": dict(
        body=[(-5, 6, -5, 10, 8, 8), (-6, 7.5, -5, 12, 5, 8)],
        mantle=[(-6, 5, 3, 12, 10, 15), (-7, 6.5, 3, 14, 7, 15)],
        mantle_2=[(-5, 5.5, 18, 10, 9, 14), (-6, 7, 18, 12, 6, 14)],
        mantle_3=[(-3.5, 6.5, 32, 7, 7, 12), (-4.5, 8, 32, 9, 4, 12)],
        mantle_tip=[(-1.5, 8.5, 44, 3, 3, 6), (-0.5, 9.5, 50, 1, 1, 3)],
        fin=(1, 28, 15, 25), eye=(6, 7, -4, 6), pupil=3, arms=((10, 3), (10, 2), (9, 1.5), (8, 1))),
    "b": dict(
        body=[(-6, 4, -5, 12, 12, 9)],
        mantle=[(-6, 4, 4, 12, 12, 14)],
        mantle_2=[(-5, 5, 18, 10, 10, 10)],
        mantle_3=[(-3, 7, 28, 6, 6, 6)],
        mantle_tip=[(-1, 9, 34, 2, 2, 2)],
        fin=(2, 22, 10, 14), eye=(6, 8, -4, 4), pupil=2, arms=((7, 2), (6, 2), (5, 2), (4, 2))),
    "c": dict(
        body=[(-6.5, 4.5, -5.5, 13, 11, 9.5), (-5.5, 3.5, -4.5, 11, 1, 7.5), (-5.5, 15.5, -4.5, 11, 1, 7.5)],
        mantle=[(-7, 4, 4, 14, 12, 10), (-8, 5.5, 4, 16, 9, 10), (-6, 16, 5, 12, 1, 8)],
        mantle_2=[(-6, 5, 14, 12, 10, 7), (-7, 6.5, 14, 14, 7, 7)],
        mantle_3=[(-4, 6.5, 21, 8, 7, 5), (-5, 8, 21, 10, 4, 5)],
        mantle_tip=[(-2, 8.5, 26, 4, 3, 2)],
        fin=(3, 12, 11, 15), eye=(6.5, 6, -4, 8), pupil=4, arms=((6, 3), (5, 3), (5, 2), (4, 2))),
}


def _f(v: float) -> int:
    return math.floor(v * D + 1e-6)


def bones(style: str = "a") -> list[Bone]:
    g = GEO[style]
    cubes = lambda k: [box(*c) for c in g[k]]
    ex, ey, ez, es = g["eye"]
    fx, fz, fw, fl = g["fin"]
    ps = g["pupil"]
    pc = (ey + es / 2, ez + es / 2)                        # eye centre (y, z)
    b = [Bone("root", None, (0, 0, 0)),
         Bone("body", "root", (0, 10, 0), cubes=cubes("body")),
         Bone("beak", "body", (0, 10, -5), cubes=[box(-1.5, 8.5, g["body"][0][2] - 1, 3, 3, 1)]),
         Bone("siphon", "body", (0, 5, 3), rotation=(-15, 0, 0), cubes=[box(-2, 3.5, 2, 4, 2, 5)]),
         Bone("mantle", "body", (0, 10, 4), cubes=cubes("mantle")),
         Bone("mantle_2", "mantle", (0, 10, 18), cubes=cubes("mantle_2")),
         Bone("mantle_3", "mantle_2", (0, 10, 32), cubes=cubes("mantle_3")),
         Bone("mantle_tip", "mantle_3", (0, 10, 44), cubes=cubes("mantle_tip")),
         Bone("fin_left", "mantle_3", (5, 10, 38), cubes=[box(fx, 10, fz, fw, 0, fl)]),
         Bone("eye_left", "body", (ex + 1, 10, -1), cubes=[box(ex, ey, ez, 1, es, es)]),
         Bone("eyelid_upper_left", "eye_left", (ex + 1, ey + es, -1), cubes=[box(ex - 0.5, ey + es, ez - 0.5, 2, 1, es + 1)]),
         Bone("eyelid_lower_left", "eye_left", (ex + 1, ey, -1), cubes=[box(ex - 0.5, ey - 1, ez - 0.5, 2, 1, es + 1)]),
         Bone("pupil_left", "eye_left", (ex + 1.05, pc[0], pc[1]),
              cubes=[box(ex + 1.05, pc[0] - ps / 2, pc[1] - ps / 2, 0, ps, ps)]),
         Bone("glint_left", "eye_left", (ex + 1.1, pc[0] + ps / 4, pc[1] - ps / 4),
              cubes=[box(ex + 1.1, pc[0] + ps / 4 - 0.5, pc[1] - ps / 4 - 0.5, 0, 1, 1)])]
    for i in range(8):
        a = math.radians(22.5 + i * 45)
        x, y = round(3.6 * math.cos(a), 1), round(10 + 3.0 * math.sin(a), 1)
        z, parent = -5.0, "body"
        for k, (suffix, (length, thick)) in enumerate(zip(("", "_b", "_c", "_d"), g["arms"])):
            name = f"arm_{i}{suffix}"
            b.append(Bone(name, parent, (x, y, z), rotation=tuple(_src.arm_rest(i, k, True)),
                          cubes=[box(x - thick / 2, y - thick / 2, z - length, thick, thick, length)]))
            parent, z = name, z - length
    return fix_zfight(b + mirror([x for x in b if x.name.endswith("_left")]))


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
    def __init__(self, style, kind):
        self.s, self.g = style, GEO[style]
        self.c = PALETTES["living_glow_squid" if kind == "glow" else "living_squid"]
        self.glow = kind == "glow"

    def r(self, i):
        return hexc(self.c["ramp"][max(0, min(7, i))])

    def uv(self, p, n):
        x, y, z = p
        return (_f(z), _f(y)) if n[0] != 0 else (_f(x), _f(z)) if n[1] != 0 else (_f(x), _f(y))

    def spots(self, p, n, band):
        """A: one small chromatophore cluster per 3 x 3 cell (dense on the back, sparse lower);
        C: a few big round pale spots; glow: the clusters are photophores, plus a dashed light line."""
        a, b = self.uv(p, n)
        if self.s == "b":
            if self.glow and band < 2 and hash01(a // 4, b // 4, 11) < 0.2 and a % 4 == 1 and b % 4 == 1:
                return (hexc(self.c["spot"]), True) if self.glow else self.r(1)
            return None
        if self.s == "c":
            ca, cb = a // 6, b // 6
            h = hash01(ca, cb, 23)
            if band < 2 and h < 0.35:
                ox, oy = 1 + int(hash01(ca, cb, 5) * 3), 1 + int(hash01(ca, cb, 6) * 3)
                if (a % 6 - ox) ** 2 + (b % 6 - oy) ** 2 <= 1:
                    return (hexc(self.c["spot"]), True) if self.glow else self.r(5)
            return None
        ca, cb = a // 3, b // 3
        dens = (0.55, 0.35, 0.12)[min(2, band)] * (0.4 if self.glow else 1)
        if hash01(ca, cb, 31) < dens:
            ox, oy = int(hash01(ca, cb, 1) * 3), int(hash01(ca, cb, 2) * 3)
            big = hash01(ca, cb, 3) < 0.35
            if (a % 3, b % 3) == (ox, oy) or (big and abs(a % 3 - ox) + abs(b % 3 - oy) == 1):
                if self.glow:
                    return (hexc(self.c["spot2"] if (a % 3, b % 3) == (ox, oy) else self.c["spot"]), True)
                return self.r(0 if (a % 3, b % 3) == (ox, oy) else 1)
        return None

    def skin(self, p, n, lo, hi):
        x, y, z = p
        if n[1] > 0:
            band, tone = 0, 2
        elif n[1] < 0:
            band, tone = 3, 7
        elif n[2] != 0 and abs(n[2]) > 0.5:
            band, tone = 1, 3 if y > 10 else 5
        else:
            t = (hi[1] - y) / max(1e-6, hi[1] - lo[1])
            band = 0 if t < 0.3 else 1 if t < 0.6 else 2
            tone = (3, 4, 6)[band] if self.s != "b" else (3, 3, 6)[band]
            if self.glow and self.s == "a" and band == 1 and abs(t - 0.45) < 0.08 and (_f(z) // 2) % 3 != 2:
                return hexc(self.c["line"]), True          # dashed light line along the flank
        sp = self.spots(p, n, band)
        return sp if sp is not None else self.r(tone)

    def fin(self, p, n, lo, hi):
        x, y, z = p
        ax = abs(x)
        fx, fz, fw, fl = self.g["fin"]
        if self.s == "a":
            t = (z - fz) / fl
            w = 11 * (t / 0.6 if t < 0.6 else (1 - t) / 0.4)
            inner = 4.5 if z < 44 else 1.5
            out = inner + w
            if ax > out:
                return None
            if ax > out - 0.6:
                return self.r(1)                           # dark rim
            return self.r(3 if _f(z) % 3 else 2)           # fine transverse muscle lines
        if self.s == "b":
            mid = fz + fl / 2
            out = fx + (fw if abs(z - mid) < fl / 4 else fw * 0.55)
            return None if ax > out else self.r(3)
        cx, cz, rr = fx + fw * 0.5, fz + fl * 0.55, min(fw, fl) * 0.48
        d = math.hypot((ax - cx) / rr, (z - cz) / rr)
        if d > 1 and not (ax < cx and fz + 2 < z < fz + fl - 2):
            return None
        return self.r(2 if d > 0.82 else 4)

    def eye(self, p, n, lo, hi):
        y, z = p[1], p[2]
        if n[0] == 0:
            return self.r(1)
        cy, cz = (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2
        d = math.hypot(y - cy, z - cz) / ((hi[1] - lo[1]) / 2)
        ir = self.c["iris"]
        if self.s == "b":
            return hexc("#e8eef0") if d < 0.75 else self.r(1)
        if d > 0.92:
            return self.r(1)                               # dark socket ring
        if self.s == "c":
            return hexc("#eef4f6") if d > 0.55 else hexc(ir[2])
        ray = int(math.degrees(math.atan2(y - cy, z - cz)) // 30) % 2
        return hexc(ir[1] if ray else ir[2]) if d > 0.55 else hexc(ir[3])

    def arm(self, bone, p, n, lo, hi):
        x, y, z = p
        cx, cy = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2
        inner = n[0] * (0 - cx) + n[1] * (10 - cy) > 0.1      # face looking at the crown axis
        if n[2] != 0:
            return self.r(3)
        if not inner:
            if self.s == "a" and hash01(_f(z), _f(x + y), 9) < 0.12:
                return (hexc(self.c["spot"]), True) if self.glow else self.r(2)
            return self.r(3 if self.s != "c" else 4)
        th = hi[0] - lo[0]
        k = _f(z) + (0 if n[0] != 0 else 1)
        if self.s == "a":
            if th >= 1.5 and k % 2 == 0:
                return (hexc(self.c["sucker"]), self.glow)
            if th < 1.5 and k % 3 == 0:
                return (hexc(self.c["sucker_rim"]), self.glow)
            return self.r(5)
        if self.s == "c":
            return (hexc(self.c["sucker"]), self.glow) if k % 4 in (0, 1) else self.r(6)
        return self.r(5) if k % 3 else (hexc(self.c["sucker"]), self.glow)

    def paint(self, bone, p, n):
        lo, hi = _cube(self.s, bone, p)
        if bone.startswith("fin_"):
            return self.fin(p, n, lo, hi)
        if bone.startswith("eye_"):
            return self.eye(p, n, lo, hi)
        if bone.startswith("pupil_"):
            return hexc(self.c["pupil"])
        if bone.startswith("glint_"):
            return None if self.s == "b" else hexc(self.c["glint"])
        if bone.startswith("eyelid_"):
            return self.r(3)
        if bone.startswith("arm_"):
            return self.arm(bone, p, n, lo, hi)
        if bone == "beak":
            return hexc("#2a1a14")
        if bone == "siphon":
            return self.r(5)
        return self.skin(p, n, lo, hi)


def make_spec(style: str, kind: str = "squid") -> dict:
    label = {"a": "naturgetreu", "b": "Minecraft-Stil", "c": "Charakter"}[style]
    glow = kind == "glow"
    name = "Leuchttintenfisch" if glow else "Tintenfisch"
    return {
        "name": f"{'Glow ' if glow else ''}Squid ({style.upper()})", "name_de": f"{name} {style.upper()} ({label})",
        "faction": "Living", "summary": f"Vergleichsmodell: {name} von null, Fassung {style.upper()} ({label}).",
        "abilities": [], "sounds": [], "bones": lambda: bones(style), "clips": _src.common_clips,
        "scale": 0.55 if glow else 0.7, "bounds": (4, 2) if glow else (5, 2), "density": D,
        "animation_prefix": "living_glow_squid" if glow else "living_squid",
        "materials": [("*", surface_material(Painter(style, kind).paint))],
        "contact_shadow": {"radius": 3.0},
    }


SPEC = make_spec("a")
