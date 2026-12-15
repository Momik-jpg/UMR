"""Pufferfish built from nothing (2026-12-15) in three styles, to compare against living_pufferfish.

A naturgetreu: a rounded body (core, caps and side bulges), a beak mouth with a tooth plate, high
  bulging eyes, small fins far back; vanilla yellow with olive saddle bands and dark dots, a white
  belly, teal fins; spines as short cones in six groups (they rise when it puffs up).
B Minecraft-Stil: the vanilla pufferfish's cube body, flat yellow with a few olive texels,
  square eyes, single-cube spines.
C Charakter: a big ball with huge eyes on top, a tiny pout and stubby round spines.

Same bone names and pivots as living_pufferfish, so its clips (half, puff, ...) drive it.
"""
from __future__ import annotations

import math

from mobs import living_pufferfish as _src
from mobs._neu import fix_zfight
from surface import hash01, hexc, surface_material
from umr_mob import Bone, box, mirror

D = 2
BODY = ["#fbe27a", "#f2cc3e", "#e0b02a", "#c08e1c"]
BELLY = ["#fcf8e8", "#efe6c8"]
SADDLE, DOT = "#7a6420", "#5c4a16"
FIN = ["#62b4c0", "#3f9aa8", "#2a6e7a"]
RING, PUPIL, GLINT, LIP, TOOTH = "#5e7e34", "#0c0a08", "#fbf8ee", "#c08030", "#f4ecc8"
SPINE, SPINE_TIP = "#f4ecc8", "#b89a50"


def _f(v: float) -> int:
    return math.floor(v * D + 1e-6)


def bones(style: str = "a") -> list[Bone]:
    if style == "a":
        body = [box(-3, 1, -3, 6, 5, 6), box(-2.5, 6, -2.5, 5, 1, 5), box(-2.5, 0, -2.5, 5, 1, 5),
                box(-3.5, 1.5, -2.5, 7, 4, 5), box(-2.5, 1.5, -4, 5, 4, 1)]
        mouth = [box(-1, 2, -5, 2, 2, 1)]
        eye = box(2.5, 4.5, -3, 1, 2, 2)
        spines = lambda pts: [c for (x, y, z) in pts for c in (box(x, y, z, 1, 1, 1),)]
    elif style == "b":
        body = [box(-3, 0.5, -3, 6, 6, 6)]
        mouth = [box(-1, 1.5, -4, 2, 1, 1)]
        eye = box(2.5, 4, -3, 1, 2, 2)
        spines = lambda pts: [box(x, y, z, 1, 1, 1) for (x, y, z) in pts]
    else:
        body = [box(-3.5, 1, -3.5, 7, 6, 7), box(-3, 7, -3, 6, 1, 6), box(-3, 0, -3, 6, 1, 6),
                box(-4, 1.5, -3, 8, 5, 6), box(-3, 1.5, -4, 6, 5, 1)]
        mouth = [box(-1, 2, -5, 2, 1.5, 1)]
        eye = box(2, 5, -3.5, 2, 3, 3)
        spines = lambda pts: [box(x, y, z, 1, 1, 1) for (x, y, z) in pts]
    ytop = max(c[0][1] + c[1][1] for c in body)
    ybot = min(c[0][1] for c in body)
    xs = max(c[0][0] + c[1][0] for c in body)
    zb = max(c[0][2] + c[1][2] for c in body)
    zf = min(c[0][2] for c in body)
    left = [Bone("eye_left", "body", (eye[0][0], eye[0][1] + 1, eye[0][2] + 1), cubes=[eye]),
            Bone("fin_pectoral_left", "body", (xs, 3, 0.5), rotation=(0, -30, 0), cubes=[box(xs, 1.5, 0.5, 2, 3, 0)]),
            Bone("spines_left", "body", (0, 3.5, 0), cubes=spines([(xs, 3, -1.5), (xs, 1.5, 1), (xs, 4.5, 1.5)]))]
    out = [Bone("root", None, (0, 3.5, 0)),
           Bone("body", "root", (0, 3.5, 0), cubes=body),
           Bone("mouth", "body", (0, 2.5, zf), cubes=mouth),
           Bone("fin_dorsal", "body", (0, ytop, zb - 1), cubes=[box(0, ytop, zb - 2, 0, 2, 2)]),
           Bone("fin_anal", "body", (0, ybot, zb - 1), cubes=[box(0, ybot - 2, zb - 2, 0, 2, 2)]),
           Bone("tail_stalk", "body", (0, 3.5, zb), cubes=[box(-1, 2.5, zb, 2, 2, 2)]),
           Bone("tail", "tail_stalk", (0, 3.5, zb + 2), cubes=[box(0, 1, zb + 2, 0, 5, 3)]),
           Bone("spines_top", "body", (0, 3.5, 0), cubes=spines([(-1.5, ytop, -1.5), (0.5, ytop, -0.5), (-1, ytop, 1)])),
           Bone("spines_bottom", "body", (0, 3.5, 0), cubes=spines([(-1.5, ybot - 1, -1), (0.5, ybot - 1, 0.5)])),
           Bone("spines_back", "body", (0, 3.5, 0), cubes=spines([(-2.5, 4.5, zb), (1.5, 1.5, zb)])),
           Bone("spines_front", "body", (0, 3.5, 0), cubes=spines([(-2, 5, zf - 1), (1, 5, zf - 1)]))]
    return fix_zfight(out + left + mirror(left))


_BOX: dict = {}


def _cube(style, bone, p):
    if style not in _BOX:
        _BOX[style] = {b.name: [(c[0], tuple(c[0][i] + c[1][i] for i in range(3))) for c in b.cubes] for b in bones(style)}
    for lo, hi in _BOX[style][bone]:
        if all(lo[i] - 1e-4 <= p[i] <= hi[i] + 1e-4 for i in range(3)):
            return lo, hi
    return _BOX[style][bone][0]


class Painter:
    def __init__(self, style):
        self.s = style

    def b(self, i):
        return hexc(BODY[max(0, min(3, i))])

    def body(self, p, n, lo, hi):
        x, y, z = p
        if n[1] < 0 or y < 2:
            return hexc(BELLY[0 if n[1] < 0 else 1])
        a = _f(z) if n[0] != 0 else _f(x)
        b = _f(y) if n[1] == 0 else _f(z)
        if self.s != "b" and n[1] >= 0:
            # olive saddle bands over the back, broken at the edges; dark dots between
            band = (z + (0 if self.s == "a" else 1)) % 3.0 < (1.0 if self.s == "a" else 1.25)
            if band and y > 3 and not (n[2] != 0 and abs(x) < 1):
                return hexc(SADDLE) if hash01(a, b, 3) > 0.08 else self.b(2)
            if self.s == "a" and hash01(a // 2, b // 2, 9) < 0.18 and a % 2 == 0 and b % 2 == 1:
                return hexc(DOT)
        elif self.s == "b" and hash01(a, b, 4) < 0.06 and y > 3:
            return hexc(SADDLE)
        if n[1] > 0:
            return self.b(0)
        return self.b(1 if y > 3.5 else 2)

    def eye(self, p, n, lo, hi):
        if n[0] == 0:
            return self.b(1) if n[1] >= 0 else self.b(2)
        u, v = (p[2] - lo[2]) / (hi[2] - lo[2]), (hi[1] - p[1]) / (hi[1] - lo[1])
        if self.s == "b":
            return hexc(GLINT) if u < 0.5 and v < 0.5 else hexc(PUPIL)
        r = math.hypot(u - 0.5, v - 0.5)
        if r > 0.5:
            return self.b(1)
        if r > (0.36 if self.s == "a" else 0.4):
            return hexc(RING)
        return hexc(GLINT) if u < 0.45 and v < 0.45 else hexc(PUPIL)

    def paint(self, bone, p, n):
        lo, hi = _cube(self.s, bone, p)
        if bone == "body":
            return self.body(p, n, lo, hi)
        if bone.startswith("eye"):
            return self.eye(p, n, lo, hi)
        if bone == "mouth":
            if n[2] < 0 and self.s == "a" and p[1] > lo[1] + 0.5 and p[1] < hi[1] - 0.5:
                return hexc(TOOTH)                          # tooth plate in the beak
            return hexc(LIP)
        if bone.startswith("spines"):
            return hexc(SPINE_TIP) if (n[1] != 0 or self.s == "b") and abs(p[1] - 3.5) > 2 else hexc(SPINE)
        if bone == "tail_stalk":
            return self.b(2)
        u = (p[1] - lo[1]) / max(1e-6, hi[1] - lo[1])
        if self.s != "b" and bone in ("fin_dorsal", "fin_anal", "tail"):
            t = (p[2] - lo[2]) / max(1e-6, hi[2] - lo[2])
            if bone == "tail" and abs(u - 0.5) > 0.2 + 0.3 * t:
                return None
            if bone != "tail" and (u if bone == "fin_dorsal" else 1 - u) > 1 - t * 0.6:
                return None
        return hexc(FIN[1 if _f(p[2]) % 2 and self.s == "a" else 0])


def make_spec(style: str) -> dict:
    label = {"a": "naturgetreu", "b": "Minecraft-Stil", "c": "Charakter"}[style]
    return {
        "name": f"Pufferfish ({style.upper()})", "name_de": f"Kugelfisch {style.upper()} ({label})", "faction": "Living",
        "summary": f"Vergleichsmodell: Kugelfisch von null, Fassung {style.upper()} ({label}).", "abilities": [],
        "sounds": [], "bones": lambda: bones(style), "clips": _src.clips, "scale": 0.6, "bounds": (1.5, 1.5),
        "density": D, "animation_prefix": "living_pufferfish",
        "materials": [("*", surface_material(Painter(style).paint))],
        "contact_shadow": {"radius": 2.0},
        **({"min_contrast": (110, "flat vanilla-style yellow on purpose")} if style == "b" else {}),
    }


SPEC = make_spec("a")
