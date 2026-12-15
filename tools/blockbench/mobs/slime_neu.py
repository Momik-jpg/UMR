"""Slimes built from nothing (2026-12-15) in three styles: blue slime, ender slime, celestial slime
and the King Slime boss (with crown), to compare against the current slimes.

A naturgetreu (real jelly): a cube that sags under its own weight (the base spreads, the top edges
  round off), a darker inner core seen through the jelly, eyes and mouth floating inside it as
  cubes, gas bubbles and a glossy highlight; ender: a dark sea-green jelly with an inner pearl that
  glows; celestial: a night-sky jelly with glowing stars; king: royal blue with a gold crown.
B Minecraft-Stil: the vanilla slime: a straight cube, a lighter 1-texel frame, a darker inner
  square, 2 x 2 black eyes and a 1-texel mouth.
C Charakter: a soft round blob with big shiny eyes, rosy cheeks and a smile.

Clips: the shared jelly clips (_slime.clips, body pivot 7); the King adds the crown bone.
"""
from __future__ import annotations

import math

from mobs import _slime, king_slime
from mobs._neu import fix_zfight
from surface import hash01, hexc, surface_material
from umr_mob import Bone, box

D = 2
KIND = {
    "blau": dict(ramp=["#0c2a52", "#174a8a", "#2a6fc4", "#56a0ec", "#a8d4ff"], core="#123a70", eye="#0a1a30",
                 glow=False, spark=None, de="Blauer Schleim"),
    "ender": dict(ramp=["#06141a", "#0d3330", "#175c50", "#2a9478", "#8fe8c8"], core="#3a1a52", eye="#d070ff",
                  glow=True, spark=None, de="Enderschleim"),
    "himmel": dict(ramp=["#0b0418", "#25104a", "#47208a", "#7a45d1", "#c7a6ff"], core="#1a0a36", eye="#fff2a8",
                   glow=True, spark="#fff6c8", de="Himmelsschleim"),
    "koenig": dict(ramp=["#0a1c4a", "#13328a", "#2350c8", "#4a80ec", "#a8c8ff"], core="#0e2660", eye="#081430",
                   glow=False, spark=None, de="Königsschleim"),
}
GOLD = ["#7a5410", "#b8841c", "#e8b830", "#fbe27a"]
GEM = "#d02040"


def _f(v: float) -> int:
    return math.floor(v * D + 1e-6)


def bones(kind: str = "blau", style: str = "a") -> list[Bone]:
    if style == "a":
        body = [box(-8, 1, -8, 16, 12, 16), box(-8.5, 0, -8.5, 17, 2, 17), box(-7, 13, -7, 14, 1, 14)]
        face = [box(-5, 7, -8.5, 3, 3, 1), box(2, 7, -8.5, 3, 3, 1), box(-1.5, 4, -8.5, 3, 1, 1)]
    elif style == "b":
        body = [box(-8, 0, -8, 16, 14, 16)]
        face = []
    else:
        body = [box(-8, 1, -8, 16, 11, 16), box(-8.5, 0, -8.5, 17, 2, 17), box(-6.5, 12, -6.5, 13, 2, 13),
                box(-4.5, 14, -4.5, 9, 1, 9)]
        face = [box(-6, 6, -8.5, 4, 4, 1), box(2, 6, -8.5, 4, 4, 1)]
    out = [Bone("root", None, (0, 0, 0)), Bone("body", "root", (0, 7, 0), cubes=body + face)]
    if kind == "koenig":
        top = max(c[0][1] + c[1][1] for c in body)
        crown = [box(-5, top, -5, 10, 2, 10)]
        for x, z in ((-5, -5), (4, -5), (-5, 4), (4, 4), (-0.5, -5), (-0.5, 4), (-5, -0.5), (4, -0.5)):
            crown.append(box(x, top + 2, z, 1, 2 if style != "c" else 1.5, 1))
        if style != "b":
            crown.append(box(-1, top + 0.5, -5.5, 2, 1, 1))                    # the gem on the front
        out.append(Bone("crown", "body", (0, top, 0), cubes=crown))
    return fix_zfight(out)


_BOX: dict = {}


def _cube(key, bone, p):
    if key not in _BOX:
        _BOX[key] = {b.name: [(c[0], tuple(c[0][i] + c[1][i] for i in range(3))) for c in b.cubes] for b in bones(*key)}
    for lo, hi in _BOX[key][bone]:
        if all(lo[i] - 1e-4 <= p[i] <= hi[i] + 1e-4 for i in range(3)):
            return lo, hi
    return _BOX[key][bone][0]


class Painter:
    def __init__(self, kind, style):
        self.k, self.s, self.c = kind, style, KIND[kind]

    def r(self, i):
        return hexc(self.c["ramp"][max(0, min(4, i))])

    def g(self, col):
        return (hexc(col), True) if self.c["glow"] else hexc(col)

    def face_feature(self, p, lo, hi):
        """Eye and mouth cubes (A, C) and the painted face (B) on the front."""
        x, y, z = p
        w = hi[0] - lo[0]
        if self.s == "b":
            if 7 <= y < 9 and (2 <= abs(x) < 4):
                return self.g(self.c["eye"])
            if 4 <= y < 4.5 and abs(x) < 0.5:
                return self.r(0)
            return None
        if w == 3 and hi[1] - lo[1] == 1:                     # A mouth
            return self.r(0)
        if w in (3, 4):                                        # eye cube
            u, v = (abs(x) - min(abs(lo[0]), abs(hi[0]))) / w, (hi[1] - y) / (hi[1] - lo[1])
            if self.s == "c" and u > 0.25 and u < 0.6 and v < 0.4:
                return hexc("#ffffff")
            if self.s == "a" and u > 0.6 and v < 0.35:
                return hexc("#ffffff")
            return self.g(self.c["eye"])
        return None

    def body(self, p, n, lo, hi):
        x, y, z = p
        if hi[2] - lo[2] <= 1 and lo[2] < -8:                  # face cubes
            f = self.face_feature(p, lo, hi)
            return f if f is not None else self.r(2)
        if n[2] < 0 and self.s == "b":
            f = self.face_feature(p, lo, hi)
            if f is not None:
                return f
        if n[2] < 0 and self.s == "c" and 3.5 <= y < 4.5 and abs(x) < 2.5 - (0 if y >= 4 else 1):
            return self.r(0)                                   # smile
        if n[2] < 0 and self.s == "c" and 4.5 <= y < 5.5 and 5 <= abs(x) < 7:
            return hexc("#e88aa8")                             # rosy cheeks
        # face-local coordinates
        if n[1] != 0:
            u, v = x - lo[0], z - lo[2]
            W, H = hi[0] - lo[0], hi[2] - lo[2]
        elif n[0] != 0:
            u, v = z - lo[2], hi[1] - y
            W, H = hi[2] - lo[2], hi[1] - lo[1]
        else:
            u, v = x - lo[0], hi[1] - y
            W, H = hi[0] - lo[0], hi[1] - lo[1]
        if n[1] < 0:
            return self.r(1)
        edge = min(u, W - u, v, H - v)
        if self.s == "b":
            if edge < 1:
                return self.r(4 if n[1] > 0 else 3)
            if edge > 3 and n[1] == 0:
                return hexc(self.c["core"])
            return self.r(2 if n[1] == 0 else 3)
        if self.c["spark"] and hash01(_f(u) // 2, _f(v) // 2, int(n[0] * 3 + n[2] * 5 + 9)) < 0.08 and _f(u) % 2 == 0 and _f(v) % 2 == 0:
            return (hexc(self.c["spark"]), True)               # stars
        if n[1] > 0:
            if 1 <= u < 3 and 1 <= v < 2.5 or (1 <= u < 2 and 2.5 <= v < 3.5):
                return hexc("#ffffff")                         # glossy highlight
            return self.r(4 if edge < 1 else 3)
        # inner core seen through the jelly, a soft lit rim, a few bubbles
        if self.s == "a" and H > 3 and n[1] == 0:
            if hash01(_f(u), _f(v), 77) < 0.03:
                return self.r(4)                               # gas bubble
            if 3.5 <= edge:
                if self.k == "ender" and abs(u - W / 2) < 1.5 and abs(v - H / 2) < 1.5:
                    return (hexc("#c070ff"), True)             # glowing inner pearl
                return hexc(self.c["core"])
            if edge < 1:
                return self.r(3)
        if self.s == "c":
            return self.r(3 if v < H * 0.35 else 2)
        return self.r(2)

    def crown(self, p, n, lo, hi):
        if hi[0] - lo[0] == 2 and hi[1] - lo[1] == 1:
            return hexc(GEM)
        if self.s == "b":
            return hexc(GOLD[2])
        if n[1] > 0:
            return hexc(GOLD[3])
        return hexc(GOLD[1] if n[1] < 0 or (p[1] - lo[1]) < 0.5 else GOLD[2])

    def paint(self, bone, p, n):
        lo, hi = _cube((self.k, self.s), bone, p)
        if bone == "crown":
            return self.crown(p, n, lo, hi)
        return self.body(p, n, lo, hi)


def make_spec(kind: str, style: str) -> dict:
    label = {"a": "naturgetreu", "b": "Minecraft-Stil", "c": "Charakter"}[style]
    de = KIND[kind]["de"]
    return {
        "name": f"{kind.title()} Slime ({style.upper()})", "name_de": f"{de} {style.upper()} ({label})",
        "faction": "Living", "summary": f"Vergleichsmodell: {de} von null, Fassung {style.upper()} ({label}).",
        "abilities": [], "sounds": [], "bones": lambda: bones(kind, style),
        "clips": king_slime.clips if kind == "koenig" else (lambda: _slime.clips(1.0)),
        "scale": 1.0, "bounds": (8, 8) if kind == "koenig" else (4, 4), "density": D,
        "animation_prefix": {"blau": "blauer_schleim", "ender": "ender_schleim", "himmel": "celestial_slime",
                             "koenig": "king_slime"}[kind],
        "materials": [("*", surface_material(Painter(kind, style).paint))],
        "min_contrast": (60, "jelly: few flat tones on purpose"),
    }


SPEC = make_spec("blau", "a")
