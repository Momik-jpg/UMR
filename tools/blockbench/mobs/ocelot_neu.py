"""Ocelot built from nothing (2026-12-15) in three styles, to compare against living_ocelot.

A naturgetreu: a long, low, muscular jungle cat: deep chest, rounded back, a round head with full
  cheeks, a short muzzle and big eyes, rounded ears with the white "eye spot" on their dark backs,
  a thick tail. Coat (2 texels per px): tawny gold with black-rimmed open rosettes in chains along
  the flanks, solid spots on the legs, two black cheek stripes, stripes running back over the
  crown and neck, a cream-white belly and throat, a ringed tail with a black tip.
B Minecraft-Stil: the vanilla ocelot's block language and flat yellow coat with simple dark spots,
  green eyes with the white outer pixel.
C Charakter: a kitten-like big head with big ears and big eyes, a short round body, stubby legs,
  soft rounded spots.

The clips are living_ocelot's (same bone names and pivots; the tail keeps its rest rotations).
Faces -Z, left = +X.
"""
from __future__ import annotations

import math

from mobs import living_ocelot as _src
from mobs._neu import fix_zfight
from surface import hash01, hexc, surface_material
from umr_mob import Bone, box

D = 2
PAL = {  # ground ramp light -> dark, spot ink, rosette centre, belly
    "a": dict(g=["#f3c879", "#e3ad5c", "#cf9548", "#b37b39", "#8a5c2a"], ink="#1f150d", ink2="#3b2716",
              warm="#c98a3f", belly=["#fbf2df", "#eadcc0", "#d4c3a2"], eye="#d8b13a", eye2="#9c7a1e"),
    "b": dict(g=["#ffdd74", "#f0cb74", "#e2b15c", "#cf9a4c", "#a87638"], ink="#5e3618", ink2="#8e552a",
              warm="#de9a48", belly=["#fff4dc", "#f2d19a", "#e0bc84"], eye="#6bbf3a", eye2="#3f8a1e"),
    "c": dict(g=["#f7d088", "#ebb868", "#d9a052", "#bf8642", "#94652f"], ink="#3a2614", ink2="#5a3c20",
              warm="#d59448", belly=["#fff8ea", "#f1e4c8", "#dccaa8"], eye="#7fbf4a", eye2="#4a8a28"),
}
NOSE, NOSE_HI, PUPIL, GLINT, PINK, PAD = "#b46e62", "#d99a8c", "#0b0a09", "#f6f3ea", "#e5a492", "#3a2a22"


def _f(v: float) -> int:
    return math.floor(v * D + 1e-6)


# ---------------------------------------------------------------- model
def _legs(style: str) -> list[Bone]:
    th = {"a": 2, "b": 2, "c": 2.5}[style]
    out = []
    for side, s in (("left", 1), ("right", -1)):
        def fl(a, w):
            return a if s > 0 else -(a + w)
        fx = 0.2 if style != "c" else 0.0
        top = 4.9 if style != "c" else 4.4
        out += [
            Bone(f"leg_front_{side}", "root", (s * 1.2, 7.5, -4),
                 cubes=[box(fl(fx, th), top, -5, th, round((9.5 - top) * 2) / 2, th + (0.5 if style == "a" else 0))]),
            Bone(f"leg_front_{side}_lower", f"leg_front_{side}", (s * 1.2, top, -4),
                 cubes=[box(fl(fx, th), 0.9, -5, th, top - 0.9 + 0.5, th),
                        box(fl(fx - 0.25, th + 0.5), -0.1, -5.5, th + 0.5, 1.5, 3),
                        box(fl(fx - 0.25, th + 0.5), -0.1, -6.5, th + 0.5, 1, 1)]),
            Bone(f"leg_back_{side}", "root", (s * 1.1, 7, 7),
                 cubes=[box(fl(0.5 if style != "c" else 0.25, th), 3, 5, th, 5, 3.5 if style != "b" else 3),
                        box(fl(0.75 if style != "c" else 0.5, th - 0.5), 3.5, 4.5, th - 0.5, 4, 4.5, inflate=-0.05)]),
            Bone(f"leg_back_{side}_lower", f"leg_back_{side}", (s * 1.1, 3, 7.5),
                 cubes=[box(fl(0.1, th), 1, 6.5, th, 2.5, 2),
                        box(fl(0.05 - 0.25, th + 0.5), 0, 6, th + 0.5, 1.5, 3),
                        box(fl(0.05 - 0.25, th + 0.5), 0, 5, th + 0.5, 1, 1)]),
        ]
    return out


def _tail(style: str) -> list[Bone]:
    w = {"a": 1.5, "b": 1, "c": 2}[style]
    h = -w / 2
    R = _src.REST
    return [
        Bone("tail", "root", (0, 9, 8), rotation=tuple(R["tail"]), cubes=[box(h, 1, 8.5 - w / 2, w, 8, w)]),
        Bone("tail_2", "tail", (0, 1, 8.5), rotation=tuple(R["tail_2"]),
             cubes=[box(h, -3, 8.5 - w / 2, w, 4, w, inflate=-0.02), box(h, 0.5, 8.5 - w / 2, w, 1, w, inflate=-0.05)]),
        Bone("tail_3", "tail_2", (0, -3, 8.5), rotation=tuple(R["tail_3"]),
             cubes=[box(h, -5, 8.5 - w / 2, w, 2, w, inflate=-0.02), box(h, -3.5, 8.5 - w / 2, w, 1, w, inflate=-0.05)]),
        Bone("tail_4", "tail_3", (0, -5, 8.5), rotation=tuple(R["tail_4"]),
             cubes=[box(h, -7, 8.5 - w / 2, w, 2, w, inflate=-0.02), box(h, -5.5, 8.5 - w / 2, w, 1, w, inflate=-0.05)]),
    ]


def bones(style: str = "a") -> list[Bone]:
    if style == "a":
        body = [box(-2.5, 6, -7.5, 5, 4, 6), box(-2, 5, -7, 4, 6, 5, inflate=-0.05),     # deep chest, rounded
                box(-2, 6.5, -1.5, 4, 3.5, 5.5), box(-1.5, 6, -1, 3, 4.5, 4.5, inflate=-0.05),  # waist, tucked belly
                box(-2.5, 5.5, 4, 5, 4.5, 5), box(-2, 5, 4.5, 4, 5.5, 4, inflate=-0.05)]    # haunch
        head = [box(-2.5, 8, -12, 5, 4, 4.5), box(-3, 8, -11, 6, 2.5, 2.5),              # skull, full cheeks
                box(-1.5, 8, -13.5, 3, 2, 2), box(-1.5, 6.5, -9.5, 3, 2.5, 2.5, inflate=-0.05)]
        ears = lambda s: [box(s * 2 - 1, 12, -9, 2, 2, 1), box(s * 2 - 1.5, 11.5, -9, 3, 1, 1, inflate=-0.05)]
    elif style == "b":
        body = [box(-2, 5, -7, 4, 5, 6), box(-2, 5.5, -1, 4, 4.5, 5), box(-2, 5, 4, 4, 5, 5)]
        head = [box(-2.5, 8, -12, 5, 4, 5), box(-1.5, 8, -13, 3, 2, 2), box(-1.5, 6.5, -9, 3, 2, 2, inflate=-0.05)]
        ears = lambda s: [box(s * 2 - 1, 12, -9, 2, 1, 1), box(s * 2 - 0.5 + (0.5 if s > 0 else -0.5) * 0, 13, -9, 1, 1, 1)]
    else:
        body = [box(-2.5, 5.5, -6.5, 5, 4.5, 6), box(-2, 5, -6, 4, 5.5, 5, inflate=-0.05),
                box(-2.5, 5.5, -1, 5, 4.5, 6), box(-2, 5, 4, 4, 5, 4.5, inflate=-0.05)]
        head = [box(-3.5, 7.5, -12.5, 7, 5.5, 5.5), box(-3, 13, -12, 6, 1, 4.5),          # big round head
                box(-4, 8, -11.5, 8, 2.5, 3),                                              # fluffy cheeks
                box(-1.5, 7.5, -13.5, 3, 2, 1.5), box(-1.5, 6.5, -9, 3, 2, 2, inflate=-0.05)]
        ears = lambda s: [box(s * 2.25 - 1.5, 13, -9.5, 3, 2, 1), box(s * 2.25 - 1, 15, -9.5, 2, 1, 1)]
    out = [Bone("root", None, (0, 0, 0)),
           Bone("body", "root", (0, 12, -10), cubes=body),
           Bone("head", "root", (0, 10, -9), cubes=head)]
    for side, s in (("left", 1), ("right", -1)):
        out.append(Bone(f"ear_{side}", "head", (s * 2, 12, -8.5), cubes=ears(s)))
    return fix_zfight(out + _legs(style) + _tail(style))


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
    def __init__(self, style: str):
        self.s, self.p = style, PAL[style]

    def g(self, i):
        r = self.p["g"]
        return hexc(r[max(0, min(len(r) - 1, i))])

    def b(self, i):
        r = self.p["belly"]
        return hexc(r[max(0, min(len(r) - 1, i))])

    def rosette(self, a: int, c: int, salt: int, cell: float):
        """Open rosettes on a jittered grid: a dark broken rim around a warm centre. Returns 'ink',
        'warm' or None. A: elongated rims in chains; C: round soft spots; B: solid 1-2 texel dots."""
        ca, cc = int(a // cell), int(c // cell)
        best, bd = None, 9e9
        for i in (ca - 1, ca, ca + 1):
            for j in (cc - 1, cc, cc + 1):
                px = (i + 0.25 + 0.5 * hash01(i, j, salt, 1)) * cell
                py = (j + 0.25 + 0.5 * hash01(i, j, salt, 2)) * cell
                sx = 1.5 if self.s == "a" else 1.0                     # stretched along the body
                d = (((a + 0.5 - px) / sx) ** 2 + (c + 0.5 - py) ** 2) ** 0.5
                if d < bd:
                    best, bd = (i, j), d
        i, j = best
        r = cell * (0.28 + 0.1 * hash01(i, j, salt, 3))
        if self.s == "b":
            return "ink" if bd < r * 0.6 else None
        if self.s == "c":
            return "ink2" if bd < r * 0.75 else None
        if bd < r * 0.55:
            return "warm"
        if bd < r * 1.0:
            ang = math.atan2(c + 0.5, a + 0.5)
            return "ink" if hash01(i, j, int(ang * 3) & 7, salt) > 0.25 else None   # broken rim
        return None

    def coat(self, p, n, salt, belly_y=None):
        x, y, z = p
        if n[1] < 0 or (belly_y is not None and y < belly_y and n[1] == 0):
            return self.b(1 if n[1] < 0 else 0)
        if n[1] > 0:
            if self.s != "b" and abs(x) < 0.6 and hash01(_f(z), 3, salt) < 0.85:
                return hexc(self.p["ink2"])                         # dark line along the spine
            a, c = _f(z), _f(x)
        else:
            a, c = (_f(z) if n[0] != 0 else _f(x)), -_f(y)
        r = self.rosette(a, c, salt, 7.0 if self.s == "a" else 5.0 if self.s == "b" else 6.0)
        tone = 0 if n[1] > 0 else 1 if y > 8.5 else 2
        if r == "ink":
            return hexc(self.p["ink"])
        if r == "ink2":
            return hexc(self.p["ink2"])
        if r == "warm":
            return hexc(self.p["warm"])
        return self.g(tone)

    def head(self, p, n, lo, hi):
        x, y, z = p
        ax, row, col = abs(x), _f(y), _f(abs(x))
        face = n[2] < 0 and lo[2] <= {"a": -11.9, "b": -11.9, "c": -12.4}[self.s]
        if face:
            ey = {"a": 9.75, "b": 10.0, "c": 10.0}[self.s]
            ex = {"a": 0.75, "b": 0.5, "c": 0.75}[self.s]
            ew = {"a": 1.5, "b": 1.0, "c": 1.75}[self.s]                 # eye width in px
            if ex <= ax < ex + ew and ey <= y < ey + (1.0 if self.s == "b" else 1.5):
                inner = ax < ex + ew / 2
                if self.s == "b":
                    return hexc("#ffffff") if not inner else hexc(self.p["eye"])
                if inner and y < ey + 0.5:
                    return hexc(PUPIL)                                 # slit pupil on the inner half
                if _f(ax) == _f(ex + ew - 0.5) and row == _f(ey + (0.5 if self.s == "a" else 1.0)):
                    return hexc(GLINT)
                return hexc(self.p["eye"] if y >= ey + 0.5 else self.p["eye2"])
            eh = 1.0 if self.s == "b" else 1.5
            if self.s != "b" and ex <= ax < ex + ew + 0.5 and ey <= y < ey + eh + 0.5:
                return hexc(self.p["ink"])                             # dark lid line round the eye
            if self.s == "a" and row == _f(ey - 0.5) and _f(ex) <= col <= _f(ex + ew):
                return self.b(0)                                       # white line under the eye
            if self.s == "a" and _f(ex + 0.5) == col and _f(ey - 1.0) <= row <= _f(ey - 0.5) and False:
                return hexc(self.p["ink"])
            if y >= ey + 1.75 and self.s != "b" and col in (_f(0.25), _f(1.25)) and hash01(row, 5) < 0.9:
                return hexc(self.p["ink2"])                            # forehead stripes
            return self.g(0 if y >= 10 else 1)
        if n[2] < 0:
            return self.g(1)
        if n[1] > 0:
            if self.s != "b" and _f(ax) in (_f(0.25), _f(1.25)):
                return hexc(self.p["ink2"])                            # the stripes run back over the crown
            return self.g(0)
        if n[1] < 0:
            return self.b(0)
        if n[0] != 0 and self.s == "a" and y < 10 and _f(z) % 4 == 0:
            return hexc(self.p["ink"])                                 # cheek stripes
        return self.g(1 if y > 9.5 else 2) if y > 8.75 else self.b(0)

    def muzzle(self, p, n, lo, hi):
        x, y, z = p
        ax = abs(x)
        if n[2] < 0:
            if y >= hi[1] - 0.5 and ax < 0.75:
                return hexc(NOSE_HI if ax < 0.25 else NOSE)
            if _f(ax) == 0 and y < hi[1] - 0.5 and y >= hi[1] - 1:
                return hexc(NOSE)
            return self.b(0)
        if n[1] > 0:
            return self.g(1) if z > lo[2] + 0.75 else hexc(NOSE)
        return self.b(0 if n[1] == 0 else 1)

    def ear(self, p, n, lo, hi):
        x, y, z = p
        if n[2] < 0:
            return hexc(PINK) if (y - lo[1] > 0.4 and hi[1] - lo[1] >= 1.5) else self.g(1)
        if n[2] > 0:
            if self.s == "b":
                return hexc(self.p["ink"])
            mid = (lo[0] + hi[0]) / 2
            if self.s == "a" and abs(x - mid) < 0.5 and lo[1] + 0.5 <= y < lo[1] + 1.5:
                return self.b(0)                                       # the white eye spot on the ear back
            return hexc(self.p["ink"])
        return self.g(1)

    def leg(self, bone, p, n, lo, hi):
        x, y, z = p
        if hi[1] - lo[1] <= 1.6 and lo[1] < 0.5:                       # paw
            if n[1] < 0:
                return hexc(PAD)
            if n[2] < 0 and _f(x) % 2 == 0 and lo[2] < -6 or n[2] < 0 and lo[2] < 5.5 and _f(x) % 2 == 0:
                return self.g(3)                                       # toe gaps
            return self.g(1) if n[1] > 0 else self.g(2)
        if n[1] != 0:
            return self.g(2)
        a = _f(z) if n[0] != 0 else _f(x)
        spot = hash01(a // 2, _f(y) // 2, 61) < (0.22 if self.s != "b" else 0.12)
        if spot:
            return hexc(self.p["ink"] if self.s != "c" else self.p["ink2"])
        inner = (n[0] != 0 and (x * n[0]) < 0) or n[2] > 0
        return self.b(1) if inner and self.s != "b" else self.g(1 if y > 4 else 2)

    def tail(self, bone, p, n):
        k = {"tail": 0, "tail_2": 1, "tail_3": 2, "tail_4": 3}[bone]
        y = p[1]
        if bone == "tail_4" and self.s != "b":
            return hexc(self.p["ink"])
        ring = (_f(y) // (3 if self.s == "a" else 4)) % 2 == 0 if k >= 1 else False
        if ring:
            return hexc(self.p["ink"] if self.s != "c" else self.p["ink2"])
        return self.g(0 if n[1] > 0 else 1) if n[2] >= 0 else self.b(0)

    def paint(self, bone, p, n):
        lo, hi = _cube(self.s, bone, p)
        if bone == "head":
            if lo[2] <= -12.9 and hi[1] - lo[1] <= 2.01 and lo[1] >= 7.4:
                return self.muzzle(p, n, lo, hi)
            if lo[1] < 7.5 and hi[1] <= 9.1:
                return self.b(0)                                       # throat
            return self.head(p, n, lo, hi)
        if bone.startswith("ear_"):
            return self.ear(p, n, lo, hi)
        if bone.startswith("tail"):
            return self.tail(bone, p, n)
        if bone.startswith("leg_"):
            return self.leg(bone, p, n, lo, hi)
        return self.coat(p, n, 21, belly_y=6.0 if self.s != "c" else 6.25)


def make_spec(style: str) -> dict:
    label = {"a": "naturgetreu", "b": "Minecraft-Stil", "c": "Charakter"}[style]
    return {
        "name": f"Ocelot ({style.upper()})", "name_de": f"Ozelot {style.upper()} ({label})", "faction": "Living",
        "summary": f"Vergleichsmodell: Ozelot von null, Fassung {style.upper()} ({label}).", "abilities": [],
        "sounds": [], "triggers": ["pounce"], "bones": lambda: bones(style), "clips": _src.clips, "scale": 0.8,
        "bounds": (3, 2), "density": D, "clips_absolute": True, "animation_prefix": "living_ocelot",
        "materials": [("*", surface_material(Painter(style).paint))],
        "contact_shadow": {"radius": 2.0},
    }


SPEC = make_spec("a")
