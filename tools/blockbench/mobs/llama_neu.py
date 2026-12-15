"""Llama built from nothing (2026-12-15) in three styles, to compare against living_llama.

A naturgetreu: a long, slightly forward-carried neck on a deep level back, long slim legs, a small
  wedge head with a long soft muzzle, long banana ears, fleece in rows of round crimped locks.
B Minecraft-Stil: the vanilla llama's block language (thick neck column, square head, straight
  legs), calm flat colour fields with a few hair marks.
C Charakter: a round woolly ball of a body, a short thick neck, a big head under a huge woolly
  crown, short legs, big ears; big soft curls.

The renderer (LivingLlamaRenderer) needs these bones: ``*_fleece`` (hidden once shorn),
``chest_left/right`` (shown with a chest) and ``decor_*`` (the carpet blanket, painted in greys and
tinted in a second pass). The clips are living_llama's (same clip names), solved on this skeleton.
Coat variants: creamy (base), _white, _brown, _gray. Faces -Z, left = +X.
"""
from __future__ import annotations

import math

from contact_shadow import contact_shadow
from mobs import living_llama as _clips_src
from mobs._fk_gait import Rig
from mobs._neu import fix_zfight
from mobs.polar_bear_neu import _rb
from surface import hash01, hexc, surface_material
from umr_mob import Bone, box, mirror

D = 2
COATS = {  # light -> deep, painted fresh for these models
    "creamy": ["#f6ecd6", "#e8d8b5", "#d5bf96", "#b99f76", "#927a57", "#68553b"],
    "white": ["#fdfcf8", "#f0eee6", "#ddd9cd", "#c4bfb1", "#9f998b", "#77726a"],
    "brown": ["#c39a70", "#a5774f", "#87603c", "#6b4a2e", "#4f3521", "#352316"],
    "gray": ["#c9c4bc", "#aca69e", "#908a82", "#756f68", "#5a554f", "#3f3b37"],
}
EYE, GLINT, LASH, NOSE, LIP, PAD, NAIL = "#0c0a09", "#e8e3d9", "#1b1713", "#2b231d", "#3b2f27", "#3a322b", "#1a1612"
WOOD = ["#b88d57", "#9e7745", "#805e34", "#5f4324", "#3f2b17"]
IRON, IRON_HI = "#5b5d63", "#a7abb2"
GREY = ["#f2f2f2", "#d6d6d6", "#b0b0b0", "#858585", "#5c5c5c"]


# ---------------------------------------------------------------- model
def _legs(lx, fz, bz, hip, knee, upper_w, lower_w, fleece_from, fleece_inf, foot_big=False) -> list:
    out = []
    for label, zc in (("front", fz), ("back", bz)):
        leg = f"leg_{label}_left"
        h = hip + 0.5 - (knee - 1.5)
        x0 = lx - upper_w / 2
        lw = lower_w
        foot = [box(lx - 1.5, 0, zc - 1, 3, 2, 2.5),
                box(lx - 1.75, 0, zc - 3, 1.5 if not foot_big else 2, 1.5, 2),
                box(lx + 0.25 if not foot_big else lx, 0, zc - 3, 1.5 if not foot_big else 2, 1.5, 2)]
        out += [
            Bone(leg, "body", (lx, hip, zc), cubes=[box(x0, knee - 1.5, zc - upper_w / 2, upper_w, h, upper_w)]),
            Bone(f"{leg}_fleece", leg, (lx, hip, zc),
                 cubes=[box(x0, fleece_from, zc - upper_w / 2, upper_w, hip + 0.5 - fleece_from, upper_w, inflate=fleece_inf)]),
            Bone(f"{leg}_lower", leg, (lx, knee, zc), cubes=[box(lx - lw / 2, 1, zc - lw / 2, lw, knee - 0.5, lw)]),
            Bone(f"foot_{label}_left", f"{leg}_lower", (lx, 1, zc), cubes=foot),
        ]
    return out


def bones(style: str = "a") -> list[Bone]:
    if style == "a":
        core = [
            Bone("root", None, (0, 0, 0)),
            Bone("body", "root", (0, 16, 0), cubes=_rb(5, 13, 21, -9.5, 9.5)),
            Bone("body_fleece", "body", (0, 16, 0), cubes=[box(-5, 14, -9.5, 10, 6, 19, inflate=0.75),
                                                          box(-4, 13, -9, 8, 8, 18, inflate=0.75)]),
            Bone("neck", "body", (0, 20, -7.5), rotation=(-6, 0, 0),
                 cubes=[box(-3, 18, -11, 6, 6, 6), box(-2.5, 19, -10.5, 5, 12.5, 5, inflate=-0.05)]),
            Bone("neck_fleece", "neck", (0, 20, -7.5), cubes=[box(-3, 18, -11, 6, 6, 6, inflate=0.6),
                                                             box(-2.5, 19, -10.5, 5, 8.5, 5, inflate=0.6)]),
            Bone("head", "neck", (0, 30.5, -8), rotation=(6, 0, 0),
                 cubes=[box(-3, 29.5, -12, 6, 4, 6), box(-2.5, 33.5, -11.5, 5, 1, 5)]),
            Bone("head_tuft", "head", (0, 34.5, -9), cubes=[box(-2, 34.5, -11, 4, 1, 3.5)]),
            Bone("snout", "head", (0, 31, -12), rotation=(4, 0, 0),
                 cubes=[box(-2, 29.5, -16, 4, 3, 4), box(-1.5, 32.5, -15, 3, 1, 3)]),
            Bone("jaw", "head", (0, 29.5, -12), cubes=[box(-1.5, 28.5, -15.5, 3, 1, 3.5)]),
            Bone("tail", "body", (0, 20, 9.5), rotation=(-22, 0, 0), cubes=[box(-1.5, 16, 9, 3, 5, 2)]),
            Bone("decor_top", "body", (0, 22.5, 0), cubes=[box(-6, 22, -8, 12, 1, 14)]),
            Bone("decor_collar", "neck", (0, 22, -8), cubes=[box(-4, 21, -12, 8, 2, 8)]),
        ]
        left = [
            Bone("ear_left", "head", (2, 34.5, -8.5), rotation=(0, 0, -10), cubes=[box(1, 34.5, -9, 2, 3.5, 1)]),
            Bone("ear_tip_left", "ear_left", (2, 38, -8.5), rotation=(0, 0, 24), cubes=[box(1, 38, -9, 2, 2, 1)]),
            Bone("chest_left", "body", (7.5, 17, 3), cubes=[box(6, 13.5, -1, 3, 7, 8)]),
            Bone("decor_flap_left", "body", (6.2, 22, -4.5), cubes=[box(5.8, 15.5, -8, 1, 7, 6.5)]),
            Bone("decor_band_left", "body", (6.2, 22, 2.25), cubes=[box(5.8, 21, -1.5, 1, 2, 7.5)]),
        ]
        left += _legs(2.75, -6.5, 6.5, 14, 7, 3, 2.5, 9.5, 0.6)
    elif style == "b":
        core = [
            Bone("root", None, (0, 0, 0)),
            Bone("body", "root", (0, 15, 0), cubes=[box(-6, 11, -9, 12, 9, 18), box(-5, 20, -8, 10, 1, 16)]),
            Bone("body_fleece", "body", (0, 15, 0), cubes=[box(-6, 11, -9, 12, 9, 18, inflate=0.6),
                                                          box(-5, 20, -8, 10, 1, 16, inflate=0.6)]),
            Bone("neck", "body", (0, 20, -7), cubes=[box(-4, 17, -11, 8, 11, 6)]),
            Bone("neck_fleece", "neck", (0, 20, -7), cubes=[box(-4, 17, -11, 8, 8, 6, inflate=0.6)]),
            Bone("head", "neck", (0, 28, -8), cubes=[box(-3.5, 28, -12, 7, 5, 7)]),
            Bone("head_tuft", "head", (0, 33, -9), cubes=[box(-2.5, 33, -11, 5, 1, 4)]),
            Bone("snout", "head", (0, 30, -12), cubes=[box(-2, 28, -15, 4, 3.5, 3)]),
            Bone("jaw", "head", (0, 28, -12), cubes=[box(-1.5, 27, -14.5, 3, 1, 2.5)]),
            Bone("tail", "body", (0, 19, 9), rotation=(-15, 0, 0), cubes=[box(-2, 15, 9, 4, 5, 2)]),
            Bone("decor_top", "body", (0, 22, 0), cubes=[box(-7, 21.5, -8.5, 14, 1, 15)]),
            Bone("decor_collar", "neck", (0, 22, -7), cubes=[box(-5, 20.5, -12, 10, 2, 8)]),
        ]
        left = [
            Bone("ear_left", "head", (2.5, 33, -8.5), cubes=[box(1.5, 33, -9, 2, 4, 1)]),
            Bone("ear_tip_left", "ear_left", (2.5, 37, -8.5), cubes=[box(1.5, 37, -9, 2, 1, 1, inflate=-0.05)]),
            Bone("chest_left", "body", (8, 16, 3), cubes=[box(6.6, 12, -1, 3, 8, 8)]),
            Bone("decor_flap_left", "body", (7, 21, -4.5), cubes=[box(6.6, 14.5, -8, 1, 7, 6.5)]),
            Bone("decor_band_left", "body", (7, 21, 2.25), cubes=[box(6.6, 20, -1.5, 1, 2, 7.5)]),
        ]
        left += _legs(3.5, -6, 6, 12, 6, 4, 3, 8, 0.5, foot_big=True)
    else:
        core = [
            Bone("root", None, (0, 0, 0)),
            Bone("body", "root", (0, 14, 0), cubes=_rb(5.5, 10.5, 19.5, -8, 8)),
            Bone("body_fleece", "body", (0, 14, 0), cubes=[box(-5.5, 11.5, -8, 11, 7, 16, inflate=1.25),
                                                          box(-4.5, 10.5, -7.5, 9, 9, 15, inflate=1.25)]),
            Bone("neck", "body", (0, 18, -6.5), cubes=[box(-3, 16, -9.5, 6, 9, 5.5)]),
            Bone("neck_fleece", "neck", (0, 18, -6.5), cubes=[box(-3, 16, -9.5, 6, 7, 5.5, inflate=1.0)]),
            Bone("head", "neck", (0, 25, -7), cubes=[box(-3.5, 24, -11.5, 7, 5, 6.5), box(-3, 29, -11, 6, 1, 5.5)]),
            Bone("head_tuft", "head", (0, 30, -8.5), cubes=[box(-3.5, 29.5, -11, 7, 3, 6, inflate=0.3)]),
            Bone("snout", "head", (0, 26, -11.5), cubes=[box(-2, 24, -14, 4, 3, 2.5)]),
            Bone("jaw", "head", (0, 24, -11.5), cubes=[box(-1.5, 23, -13.5, 3, 1, 2)]),
            Bone("tail", "body", (0, 18, 8), rotation=(-30, 0, 0), cubes=[box(-2, 14.5, 8, 4, 4.5, 3)]),
            Bone("decor_top", "body", (0, 21.5, 0), cubes=[box(-7, 21, -7, 14, 1, 13)]),
            Bone("decor_collar", "neck", (0, 20, -6.5), cubes=[box(-4.5, 19.5, -11, 9, 2, 7.5)]),
        ]
        left = [
            Bone("ear_left", "head", (2.5, 32, -8), rotation=(0, 0, -18), cubes=[box(1.5, 31.5, -8.75, 2.5, 4, 1.5)]),
            Bone("ear_tip_left", "ear_left", (2.75, 35.5, -8), rotation=(0, 0, 28), cubes=[box(1.5, 35.5, -8.75, 2.5, 2, 1.5)]),
            Bone("chest_left", "body", (8, 15, 2.5), cubes=[box(7, 11, -1.5, 3, 7, 8)]),
            Bone("decor_flap_left", "body", (7.2, 21, -4), cubes=[box(6.9, 14, -7, 1, 7, 6)]),
            Bone("decor_band_left", "body", (7.2, 21, 2.25), cubes=[box(6.9, 19.5, -1.5, 1, 2, 7.5)]),
        ]
        left += _legs(3, -5, 5, 11.5, 5, 3.5, 3, 7, 1.0, foot_big=True)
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


def _f(v: float) -> int:
    return math.floor(v * D + 1e-6)


class Painter:
    def __init__(self, coat: str, style: str):
        self.r, self.s = COATS[coat], style

    def c(self, i: int):
        return hexc(self.r[max(0, min(len(self.r) - 1, i))])

    # -- fleece: crimped locks
    def lock(self, a: int, b: int, salt: int) -> int:
        """Locks of wool as round curls on a jittered grid (never a brick grid): a lit crest on the
        upper side of each curl, a soft shadow along its lower rim. B: calm field, sparse marks.
        Returns -1 lighter, 0 or +1 darker."""
        if self.s == "b":
            return 1 if hash01(a, b, salt) < 0.1 else 0
        cell = 4.0 if self.s == "c" else 3.0
        best, bd = None, 9e9
        ca, cb = int(a // cell), int(b // cell)
        for i in (ca - 1, ca, ca + 1):
            for j in (cb - 1, cb, cb + 1):
                px = (i + 0.2 + 0.6 * hash01(i, j, salt, 1)) * cell
                py = (j + 0.2 + 0.6 * hash01(i, j, salt, 2)) * cell
                d = ((a + 0.5 - px) ** 2 + (b + 0.5 - py) ** 2) ** 0.5
                if d < bd:
                    best, bd = (px, py, i, j), d
        px, py, i, j = best
        r = cell * (0.55 + 0.2 * hash01(i, j, salt, 3))
        below = (b + 0.5) > py          # b grows downwards on the sides
        if bd < r * 0.55 and not below:
            return -1
        if r * 0.8 < bd and below:
            return 1
        return 0

    def fleece_side(self, p, n, lo, hi, salt, hem=True):
        x, y, z = p
        a = _f(z) if n[0] != 0 else _f(x)
        b = -_f(y)
        if hem:
            drop = int(hash01(a // 2, salt, 5) * (3 if self.s != "b" else 2))
            if _f(y) - _f(lo[1]) < drop:
                return None
        tone = 1 if y > hi[1] - 2 else 2 if y > (lo[1] + hi[1]) / 2 else 3
        return self.c(tone + self.lock(a, b, salt))

    def fleece_top(self, p, salt):
        return self.c(1 + max(0, self.lock(_f(p[0]), _f(p[2]), salt)))

    # -- parts
    def head(self, p, n, lo, hi, m):
        x, y, z = p
        ax = abs(x)
        if n[1] > 0:
            return self.c(1)
        if n[1] < 0:
            return self.c(3)
        if n[0] != 0:                                      # the big dark eye sits on the side, near the front
            ez, ey = m["eye_z"], m["eye_y"]
            row, col = _f(y), _f(z)
            if row in (_f(ey), _f(ey + 0.5)) and col in (_f(ez), _f(ez + 0.5)):
                if row == _f(ey + 0.5) and col == _f(ez):
                    return hexc(GLINT)
                return hexc(EYE)
            if row == _f(ey + 1) and col in (_f(ez - 0.5), _f(ez), _f(ez + 0.5)):
                return hexc(LASH)                          # lashes over the eye
            return self.c(1 if y > ey + 1.5 else 2)
        if n[2] < 0:
            return self.c(1 if y > lo[1] + 2 else 2)
        return self.c(2)

    def snout(self, p, n, lo, hi):
        x, y, z = p
        ax = abs(x)
        if n[2] < 0:
            if _f(ax) == 0 and y < lo[1] + 1.2 and hi[1] - lo[1] > 2:
                return hexc(LIP)                           # the split upper lip, short
            if hi[1] - lo[1] > 2 and _f(y) == _f(hi[1] - 0.8) and _f(ax) == 2:
                return hexc(NOSE)                          # one slit per nostril
            return self.c(1)
        if n[1] < 0:
            return self.c(3)
        return self.c(0 if n[1] > 0 else 1)

    def ear(self, p, n, lo, hi, tip):
        if n[2] < 0 and not tip:
            return self.c(4)                               # the dark inner ear
        if n[2] < 0:
            return self.c(3)
        return self.c(1 if n[1] > 0 else 2)

    def leg(self, p, n, lo, hi):
        y = p[1]
        if n[1] != 0:
            return self.c(3)
        a = _f(p[2]) if n[0] != 0 else _f(p[0])
        mark = 1 if self.s != "b" and hash01(a, _f(y) // 3, 81) < 0.2 else 0
        return self.c((2 if y > 4 else 3) + mark)

    def foot(self, p, n, lo, hi):
        y = p[1]
        if n[1] < 0:
            return hexc(PAD)
        toe = hi[2] - lo[2] <= 2.01 and hi[1] - lo[1] < 2
        if toe and (n[2] < 0 or n[1] > 0):
            return hexc(NAIL)
        return self.c(4 if y < 1 else 3)

    def tail(self, p, n, lo, hi):
        if n[1] < 0:
            return self.c(3)
        a = _f(p[0]) if n[0] == 0 else _f(p[2])
        return self.c(1 + self.lock(a, -_f(p[1]), 91))

    def chest(self, p, n, lo, hi):
        x, y, z = p
        if n[0] != 0:
            u, v = _f(z) - _f(lo[2]), _f(y) - _f(lo[1])
            w, h = _f(hi[2]) - _f(lo[2]), _f(hi[1]) - _f(lo[1])
            if v in (0, h - 1) or u in (0, w - 1):
                return hexc(WOOD[3])                       # frame
            if abs(u - w // 2) <= 1 and abs(v - (h * 2) // 3) <= 1:
                return hexc(IRON_HI if (u, v) == (w // 2, (h * 2) // 3) else IRON)   # latch
            return hexc(WOOD[3]) if v % 4 == 3 else hexc(WOOD[1] if (u + v // 4) % 5 else WOOD[2])
        return hexc(WOOD[2] if n[1] >= 0 else WOOD[4])

    def decor(self, bone, p, n, lo, hi):
        x, y, z = p
        if bone == "decor_top":
            if n[1] == 0:
                return hexc(GREY[3])
            u = abs(_f(x))
            k = (_f(z) + u) % 6
            return hexc(GREY[0] if u < 2 else GREY[3] if k < 2 else GREY[1])
        if bone == "decor_collar":
            return hexc(GREY[2] if (_f(y) + _f(x) + _f(z)) % 4 < 2 else GREY[1])
        v = _f(y)
        return hexc(GREY[3] if v % 3 == 0 else GREY[1])

    def paint(self, bone, p, n):
        lo, hi = _cube(self.s, bone, p)
        m = LM[self.s]
        if bone.startswith("decor_"):
            return self.decor(bone, p, n, lo, hi)
        if bone.startswith("chest_"):
            return self.chest(p, n, lo, hi)
        if bone.endswith("_fleece"):
            if n[1] < 0:
                return self.c(4) if bone == "body_fleece" else None
            if n[1] > 0:
                return self.fleece_top(p, 11) if bone in ("body_fleece", "neck_fleece") else None
            salt = {"body_fleece": 21, "neck_fleece": 31}.get(bone, 41)
            return self.fleece_side(p, n, lo, hi, salt)
        if bone == "body":                                 # shorn coat: short clipped wool, faint shear rows
            if n[1] < 0:
                return self.c(3)
            band = (_f(p[1]) % 5 == 0) if n[1] == 0 else (_f(p[2]) % 6 == 0)
            return self.c(2 + (1 if band and self.s != "b" else 0))
        if bone == "neck":
            if n[1] < 0:
                return self.c(3)
            return self.c(1 if p[1] > m["neck_hi"] else 2)
        if bone == "head":
            return self.head(p, n, lo, hi, m)
        if bone == "head_tuft":
            if n[1] < 0:
                return None if self.s == "c" else self.c(2)
            a = _f(p[0]) if n[1] > 0 or n[0] == 0 else _f(p[2])
            b = _f(p[2]) if n[1] > 0 else -_f(p[1])
            return self.c(1 + self.lock(a, b, 7))
        if bone == "snout":
            return self.snout(p, n, lo, hi)
        if bone == "jaw":
            return hexc(LIP) if n[1] > 0 else self.c(3 if n[1] < 0 else 2)
        if bone.startswith("ear_"):
            return self.ear(p, n, lo, hi, bone.startswith("ear_tip_"))
        if bone == "tail":
            return self.tail(p, n, lo, hi)
        if bone.startswith("foot_"):
            return self.foot(p, n, lo, hi)
        if bone.startswith("leg_"):
            return self.leg(p, n, lo, hi)
        return self.c(2)


LM = {"a": dict(eye_y=31.5, eye_z=-11, neck_hi=27.5),
      "b": dict(eye_y=30.5, eye_z=-11.5, neck_hi=25),
      "c": dict(eye_y=26, eye_z=-11, neck_hi=23)}


def material(coat: str, style: str):
    return [("*", surface_material(Painter(coat, style).paint))]


def make_spec(style: str) -> dict:
    label = {"a": "naturgetreu", "b": "Minecraft-Stil", "c": "Charakter"}[style]

    def _clips():
        saved = _clips_src._rig
        _clips_src._rig = lambda: Rig(bones(style))
        try:
            return _clips_src.clips()
        finally:
            _clips_src._rig = saved

    return {
        "name": f"Llama ({style.upper()})", "name_de": f"Lama {style.upper()} ({label})", "faction": "Living",
        "summary": f"Vergleichsmodell: Lama von null, Fassung {style.upper()} ({label}).", "abilities": [], "sounds": [],
        "triggers": [], "bones": lambda: bones(style), "clips": _clips, "scale": 1.0, "bounds": (2.5, 2.5),
        "density": D, "animation_prefix": "living_llama",
        "min_contrast": (100, "pale fleece; vanilla creamy llama is a low-contrast texture too"),
        "materials": material("creamy", style),
        "texture_variants": {f"_{c}": material(c, style) for c in ("white", "brown", "gray")},
        "details": lambda painter, geo: contact_shadow(painter, geo, skip=("decor_", "chest_")),
        "form_check": {"trunk": ["body"], "paws": "foot_",
                       "joints": {f"leg_{k}_{s}": (f"leg_{k}_{s}_lower", f"foot_{k}_{s}")
                                  for k in ("front", "back") for s in ("left", "right")}},
    }


SPEC = make_spec("a")
