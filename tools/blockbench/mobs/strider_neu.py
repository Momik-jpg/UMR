"""Lava strider built from nothing (2026-12-15) in three styles, to compare against living_strider.

A naturgetreu (a believable lava animal): the body block bevelled at top and bottom so it reads
  round, a heavy brow ridge over small deep-set eyes, the deep frown, a crusted hide (darker
  cooled-rock plates in clusters, a lit top), thinner long legs with knee knobs, ash socks and
  clawed toes, four tapered hair locks per row (thick root, thin tip).
B Minecraft-Stil: the vanilla strider's blocks: a 16 x 14 x 16 box, straight 4 x 4 legs, flat
  bristle planes with strands, flat red with a few darker texels.
C Charakter: a soft rounded body, big sad eyes with heavy lids, a small wobbly frown, chunky
  short-looking legs with round feet, fluffy thick locks.

The clips are living_strider's (same bone names and pivots). Faces -Z, left = +X.
"""
from __future__ import annotations

import math

from mobs import living_strider as _src
from mobs._neu import fix_zfight
from surface import hash01, hexc, surface_material
from umr_mob import Bone, box, mirror

D = 2
SKIN = ["#4a1216", "#661a1d", "#832525", "#9e3332", "#b84541", "#d05e52", "#e47e68"]
CRUST = ["#3a1a1c", "#552426"]
STRAND = ["#b8463f", "#d9785a", "#eeb985", "#f8dfbd", "#fff4e2"]
ASH = ["#3a363c", "#4f4a52", "#6f686f", "#8d878c"]
CLAW, EYE_WHITE, PUPIL, MOUTH, LID = "#221e22", "#f2ede6", "#1a1010", "#2e0c0e", "#5c171a"
ROWS = (("top", 27.5, 40), ("mid", 23.5, 55), ("low", 19.5, 68))

ST = {
    "a": dict(eye=(3.0, 24.0, 1.0, 0.5), mouth=20.5, locks=(-6, -2, 2, 6), lock_len={"top": 5, "mid": 6, "low": 4}),
    "b": dict(eye=(3.0, 24.5, 1.0, 0.5), mouth=20.5, lock_len={"top": 10, "mid": 12, "low": 9}),
    "c": dict(eye=(3.5, 23.5, 1.75, 1.5), mouth=19.5, locks=(-5, 0, 5), lock_len={"top": 5, "mid": 6, "low": 4}),
}


def _f(v: float) -> int:
    return math.floor(v * D + 1e-6)


# ---------------------------------------------------------------- model
def bones(style: str = "a") -> list[Bone]:
    m = ST[style]
    if style == "a":
        body = [box(-8, 16, -8, 16, 12, 16), box(-7, 28, -7, 14, 1, 14), box(-7, 15, -7, 14, 1, 14),
                box(-6, 25, -9, 12, 1.5, 1)]                                   # brow ridge
        up, low = box(2.5, 8, -1.5, 3, 8, 3), [box(2.5, 1, -1.5, 3, 7, 3), box(2, 6.5, -2, 4, 2, 4)]  # knee knob
        foot = [box(1.5, 0, -2.5, 5, 1.5, 5), box(1.5, 0, -4, 1, 1, 1.5), box(3.5, 0, -4.5, 1, 1, 2),
                box(5.5, 0, -4, 1, 1, 1.5), box(3.5, 0, 2.5, 1, 1, 1)]
    elif style == "b":
        body = [box(-8, 15, -8, 16, 14, 16)]
        up, low = box(2, 8, -2, 4, 8, 4), [box(2, 1, -2, 4, 7, 4)]
        foot = [box(2, 0, -2, 4, 1, 4)]
    else:
        body = [box(-8, 16, -8, 16, 11, 16), box(-7, 27, -7, 14, 2, 14), box(-5, 29, -5, 10, 1, 10),
                box(-7, 14.5, -7, 14, 1.5, 14)]
        up, low = box(1.5, 8, -2.5, 5, 8, 5), [box(1.5, 1.5, -2.5, 5, 6.5, 5)]
        foot = [box(1, 0, -3, 6, 1.5, 6), box(1.5, 0, -4, 5, 1, 1)]
    main = body[0]
    core = [Bone("root", None, (0, 0, 0)),
            Bone("body", "root", (0, 16, 0), cubes=body),
            Bone("saddle", "body", (0, 29, 0), cubes=[(main[0], main[1], 0.5)])]
    left = [Bone("leg_left", "root", (4, 16, 0), cubes=[up]),
            Bone("leg_left_lower", "leg_left", (4, 8, 0), cubes=low),
            Bone("foot_left", "leg_left_lower", (4, 1, 0), cubes=foot)]
    for row, y, rise in ROWS:
        L = m["lock_len"][row]
        if style == "b":                                    # flat vanilla plane, strands painted
            cubes = [box(8, y, -8, L, 0, 16)]
        elif style == "a":
            cubes = [c for z0 in m["locks"] for c in (box(8, y - 1, z0 - 1, L, 2, 2),
                                                      box(8 + L, y - 0.5, z0 - 0.5, 2 + (z0 in (-2, 2)), 1, 1))]
        else:
            cubes = [box(8, y - 1.5, z0 - 1.5, L, 3, 3) for z0 in m["locks"]] + \
                    [box(8 + L, y - 1, z0 - 1, 2, 2, 2) for z0 in m["locks"]]
        left.append(Bone(f"bristle_{row}_left", "body", (8, y, 0), rotation=(0, 0, -rise), cubes=cubes))
    return fix_zfight(core + left + mirror(left))


# ---------------------------------------------------------------- texture
_BOX: dict[str, dict] = {}


def _cube(style, bone, p):
    if style not in _BOX:
        _BOX[style] = {b.name: [(c[0], tuple(c[0][i] + c[1][i] for i in range(3)), c[2] if len(c) > 2 else 0)
                                for c in b.cubes] for b in bones(style)}
    for lo, hi, inf in _BOX[style][bone]:
        if all(lo[i] - inf - 1e-4 <= p[i] <= hi[i] + inf + 1e-4 for i in range(3)):
            return lo, hi
    return _BOX[style][bone][0][:2]


class Painter:
    def __init__(self, style):
        self.s, self.m = style, ST[style]

    def k(self, i):
        return hexc(SKIN[max(0, min(len(SKIN) - 1, i))])

    def uv(self, p, n):
        x, y, z = p
        return (_f(z), _f(y)) if n[0] != 0 else (_f(x), _f(z)) if n[1] != 0 else (_f(x), _f(y))

    def hide(self, p, n, base):
        """Skin tone with the style's mottling: A cooled-rock crust plates in clusters, B sparse darker
        texels, C a soft smooth hide."""
        a, b = self.uv(p, n)
        if self.s == "a":
            cell = hash01(a // 3, b // 3, 7)
            if cell < 0.14:                               # cooled plate: one step darker, a dark seam below
                return self.k(base - 2) if b % 3 == 0 else self.k(base - 1)
            if cell > 0.9 and (a + b) % 3 == 0:
                return self.k(base + 1)
        elif self.s == "b":
            if hash01(a, b, 3) < 0.07:
                return self.k(base - 1)
        return self.k(base)

    def face(self, p, lo, hi):
        x, y, z = p
        ex, ey, ew, eh = self.m["eye"]
        ax = abs(x)
        u, v = ax - ex, y - ey
        if abs(u) < ew and abs(v) < eh:
            if self.s == "c":
                if v > eh - 0.5:
                    return hexc(LID)                            # heavy droopy lid
                if abs(u + 0.25) < 0.75 and v < 0.25:
                    return hexc("#f6f2e8") if (u < -0.25 and v > -0.25) else hexc(PUPIL)
                return hexc(EYE_WHITE)
            return hexc(PUPIL) if u < 0 else hexc(EYE_WHITE)   # pupil turned in: the glower
        if self.s != "b" and abs(u) < ew + 0.5 and ey + eh <= y < ey + eh + 0.5:
            return hexc(LID)
        my = self.m["mouth"]
        if self.s == "c":
            line = my + 0.5 * math.cos(ax * 1.2)                 # small wobbly frown
            if ax < 3 and abs(y - line) < 0.26:
                return hexc(MOUTH)
        else:
            w = 6.5 if self.s == "a" else 6
            sag = 0 if ax < 3 else -(ax - 3) * 0.6               # the deep vanilla frown, corners down
            if ax < w and _f(y) == _f(my + sag):
                return hexc(MOUTH)
            if self.s == "a" and ax < w - 0.5 and _f(y) == _f(my + sag) - 1:
                return self.k(1)                                 # lower lip shadow
        return None

    def body(self, p, n, lo, hi):
        x, y, z = p
        if n[2] < 0 and z <= -7.99 and lo[1] < 20:
            f = self.face(p, lo, hi)
            if f:
                return f
        if hi[0] - lo[0] == 12 and hi[1] - lo[1] == 1.5:         # brow ridge
            return self.k(5 if n[1] > 0 else 2 if n[1] < 0 else 3)
        if n[1] > 0:
            return self.hide(p, n, 5 if self.s != "b" else 4)
        if n[1] < 0:
            return self.k(1)
        top = 29 if self.s != "c" else 30
        t = (top - y) / 15
        base = 5 if t < 0.12 else 4 if t < 0.45 else 3 if t < 0.8 else 2
        if self.s == "b":
            base = 4 if t < 0.6 else 3
        return self.hide(p, n, base)

    def leg(self, bone, p, n, lo, hi):
        x, y, z = p
        ash_top = {"a": 5.0, "b": 4.0, "c": 4.5}[self.s]
        if y < ash_top:
            a, b = self.uv(p, n)
            lvl = 3 if y > ash_top - 1 and self.s != "b" else 1 if (a + b) % 4 == 0 and self.s == "a" else 2
            return hexc(ASH[lvl] if n[1] <= 0 else ASH[3])
        if self.s == "a" and hi[0] - lo[0] == 4 and hi[1] - lo[1] == 2:
            return self.k(4 if n[1] >= 0 else 2)                  # knee knob, lit cap
        return self.hide(p, n, 3 if n[0] * x > 0 else 2)

    def foot(self, p, n, lo, hi):
        if hi[1] - lo[1] <= 1 and (hi[2] - lo[2] <= 2):
            return hexc(CLAW) if (p[2] < lo[2] + 0.5 or p[2] > hi[2] - 0.5) else hexc(ASH[1])
        return hexc(ASH[3] if n[1] > 0 else ASH[1] if n[1] < 0 else ASH[2])

    def bristle(self, p, n, lo, hi):
        x, y, z = p
        ax = abs(x)
        if self.s == "b":                                        # flat plane: strands with gaps
            col = _f(z) // 2
            L = hi[0] - lo[0]
            t = (ax - 8) / L
            if col % 2 and t > 0.3:
                return None
            if t > 0.85 - 0.15 * (col % 3 == 0):
                return None
            return hexc(STRAND[0 if t < 0.3 else 2 if t < 0.65 else 3])
        root = 8
        full = {"a": 8, "c": 8}[self.s]
        t = (ax - root) / full
        i = 0 if t < 0.2 else 1 if t < 0.45 else 2 if t < 0.75 else 3
        if n[1] > 0 and i < 4:
            i += 1
        if self.s == "a" and (_f(z) + _f(ax)) % 3 == 0 and i < 3:
            i = max(0, i - 1)                                    # strand grooves along the lock
        return hexc(STRAND[min(4, i)])

    def paint(self, bone, p, n):
        if bone == "saddle":
            return None
        lo, hi = _cube(self.s, bone, p)
        if bone == "body":
            return self.body(p, n, lo, hi)
        if bone.startswith("bristle_"):
            return self.bristle(p, n, lo, hi)
        if bone.startswith("foot_"):
            return self.foot(p, n, lo, hi)
        if bone.startswith("leg_"):
            return self.leg(bone, p, n, lo, hi)
        return self.k(3)


def make_spec(style: str) -> dict:
    label = {"a": "naturgetreu", "b": "Minecraft-Stil", "c": "Charakter"}[style]
    return {
        "name": f"Strider ({style.upper()})", "name_de": f"Lava-Schreiter {style.upper()} ({label})", "faction": "Living",
        "summary": f"Vergleichsmodell: Lava-Schreiter von null, Fassung {style.upper()} ({label}).", "abilities": [],
        "sounds": [], "triggers": ["rescue"], "bones": lambda: bones(style), "clips": _src.clips, "scale": 1.0,
        "bounds": (2, 3), "density": D, "animation_prefix": "living_strider",
        "materials": [("*", surface_material(Painter(style).paint))],
        "min_contrast": (68.7, "vanilla strider.png itself measures p5-p95 = 68.7"),
        "contact_shadow": {"radius": 4.0},
    }


SPEC = make_spec("a")
