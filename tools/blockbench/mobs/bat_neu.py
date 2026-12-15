"""Bat built from nothing (2026-12-15) in three styles, to compare against living_bat.

A naturgetreu (brown long-eared bat): compact furred body with a thick neck ruff, a short-snouted
  head with a pug nose, very long ears in a V with a pink inner side and a tragus, the arm with an
  elbow step and thumb claw, the third finger along the leading edge and the fourth and fifth
  finger radiating from the wrist across a thin membrane whose trailing edge is scalloped between
  the finger tips and runs back to the ankle; tail membrane with vertebrae between the legs.
B Minecraft-Stil: the vanilla bat's language: a cube head, a box body, square ears, flat wing
  planes with stepped notches, two flat browns and black eyes.
C Charakter: a big round head with huge ears and big shiny eyes, two little fangs, a small round
  body and short rounded wings.

The clips are living_bat's (same bone names, pivots near the old ones). Faces -Z, left = +X.
"""
from __future__ import annotations

import math

from mobs import living_bat as _src
from mobs._neu import fix_zfight
from surface import hash01, hexc, surface_material
from umr_mob import Bone, box, mirror

D = 2
FUR = ["#1c1409", "#2a1d0f", "#372816", "#45311c", "#533f27", "#624e35", "#715f45", "#857456"]
MEM_TOP = ["#47352a", "#3a2b20", "#2e2118", "#1e150e"]
MEM_UNDER = ["#5e4836", "#4f3c2c", "#423224", "#2b1e14"]
BONE_TOP, BONE_UNDER, SKIN, SKIN_DARK = "#56412f", "#6a5440", "#3a2a1e", "#241810"
EAR_IN, EAR_IN_LIT, EAR_FOLD, TRAGUS = "#9a6a5a", "#b3816f", "#6e473c", "#c49a88"
EYE, GLINT, NOSE, MOUTH, FANG, CLAW = "#0c0705", "#f6f2e8", "#100905", "#5e2826", "#efe6d6", "#1a110a"
MY = 10.5   # the membrane plane runs through the middle of the arm bones

# per style: geometry numbers. wing = (upper arm end, forearm end, finger end), poly = membrane outline
ST = {
    "a": dict(wing=(4.5, 8.5, 17.5), tips=[(17.5, -2.0), (15.5, 3.5), (11.0, 6.5), (2.5, 6.6)], bow=0.9,
              fingers=[(15.5, 3.5), (11.0, 6.5)], eye=(1.25, 10.25), ear=(2, 5, 18)),
    "b": dict(wing=(4.0, 8.0, 16.0), poly=[(2, -1.5), (16, -1.5), (16, 2), (14, 2), (14, 3.5), (11, 3.5),
                                           (11, 5), (8, 5), (8, 6), (2, 6)],
              fingers=[], eye=(1.5, 10.5), ear=(2, 3, 8)),
    "c": dict(wing=(4.0, 7.0, 13.5), tips=[(13.5, -2.0), (13.0, 2.5), (9.5, 5.0), (2.5, 5.0)], bow=1.1,
              fingers=[(13.0, 2.5), (9.5, 5.0)], eye=(1.5, 10.5), ear=(3, 5, 24)),
}


def _f(v: float) -> int:
    return math.floor(v * D + 1e-6)


# ---------------------------------------------------------------- model
def bones(style: str = "a") -> list[Bone]:
    m = ST[style]
    if style == "a":
        body = [box(-2, 7, -3, 4, 4, 5), box(-1.5, 7.5, 2, 3, 3, 2), box(-2.5, 6.5, -3.5, 5, 5, 2)]
        head = [box(-2, 8, -7, 4, 3.5, 4), box(-1.5, 11.5, -6.5, 3, 1, 3)]
        snout, jaw = box(-1, 9, -8.5, 2, 1.5, 1.5), box(-1, 8, -8.5, 2, 1, 1.5)
        ear = box(0.5, 11, -5, 2, 5, 1)
        tail = box(-2.5, 9.5, 4, 5, 0, 5)
    elif style == "b":
        body = [box(-2.5, 7, -3, 5, 4, 7)]
        head = [box(-2.5, 7.5, -8, 5, 5, 5)]
        snout, jaw = box(-1, 8.5, -9, 2, 1, 1), box(-1.5, 7.5, -9, 3, 1, 1)
        ear = box(1, 12.5, -5.5, 2, 3, 1)
        tail = box(-2, 9.5, 4, 4, 0, 3)
    else:
        body = [box(-2, 7, -3, 4, 4, 4), box(-1.5, 7.5, 1, 3, 3, 2), box(-1.5, 6.5, -2.5, 3, 1, 3)]
        head = [box(-3, 7.5, -8.5, 6, 5, 5.5), box(-2.5, 12.5, -8, 5, 1, 4.5)]
        snout, jaw = box(-1, 8.5, -9.5, 2, 1, 1), box(-1.5, 7.5, -9.5, 3, 1, 1)
        ear = box(1, 12.5, -6, 3, 5, 1)
        tail = box(-2, 9.5, 3, 4, 0, 3)
    ua, fa, fe = m["wing"]
    ez = ear[0][2] + 0.5
    core = [Bone("root", None, (0, 9, 0)),
            Bone("body", "root", (0, 9, 0), cubes=body),
            Bone("head", "body", (0, 10, -3), cubes=head),
            Bone("snout", "head", (0, 9.5, snout[0][2] + snout[1][2]), cubes=[snout]),
            Bone("jaw", "head", (0, jaw[0][1] + 1, jaw[0][2] + jaw[1][2]), cubes=[jaw]),
            Bone("tail", "body", (0, 9.5, tail[0][2]), cubes=[tail])]
    zmax = max(t[1] for t in (m.get("tips") or m["poly"]))
    left = [Bone("ear_left", "head", (ear[0][0] + 1, ear[0][1] + 0.5, ez), rotation=(0, 0, m["ear"][2]), cubes=[ear]),
            Bone("wing_left", "body", (2, 10.5, -2),
                 cubes=[box(2, 10, -2, ua - 2, 1, 1),                       # upper arm
                        box(ua, 10, -2.5, fa - ua, 1, 1),                   # forearm, a step forward (elbow)
                        box(fa - 1, 10, -3.5, 1, 1, 1),                     # thumb claw at the wrist
                        box(2, MY, -2, fa - 2, 0, zmax + 2.5)]),
            Bone("wing_left_outer", "wing_left", (fa, 10.5, -2),
                 cubes=[box(fa, 10, -2.5, fe - fa, 1, 1),                   # third finger, leading edge
                        box(fa, MY, -2.5, fe - fa + 1, 0, zmax + 3)]),
            Bone("leg_left", "body", (1.5 if style != "b" else 2, 9.5, 2),
                 cubes=[box(1, 9, 2, 1, 1, 4 if style == "a" else 3), box(1, 8.5, 6 if style == "a" else 5, 1, 1, 1)])]
    return fix_zfight(core + left + mirror(left))


# ---------------------------------------------------------------- membrane outline
def _outline(style: str) -> list:
    m = ST[style]
    if "poly" in m:
        return m["poly"]
    tips = m["tips"]
    pts = [(2.0, -1.6), (m["wing"][1], -1.8), tips[0]]
    for a, b in zip(tips, tips[1:]):          # scallops: each trailing span bows in towards the wrist
        dx, dz = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx, dz)
        nx, nz = -dz / ln, dx / ln             # normal, flipped to point inwards (towards the wrist)
        w = (m["wing"][1], -2.0)
        if (w[0] - a[0]) * nx + (w[1] - a[1]) * nz < 0:
            nx, nz = -nx, -nz
        for i in range(1, 13):
            t = i / 12
            k = m["bow"] * math.sin(math.pi * t) * min(1.0, ln / 5)
            pts.append((a[0] + dx * t + nx * k, a[1] + dz * t + nz * k))
    return pts


_POLY: dict = {}


def _inside(style, x, z) -> bool:
    if style not in _POLY:
        _POLY[style] = _outline(style)
    p, ins = _POLY[style], False
    for (x1, z1), (x2, z2) in zip(p, p[1:] + p[:1]):
        if (z1 > z) != (z2 > z) and x < x1 + (z - z1) * (x2 - x1) / (z2 - z1):
            ins = not ins
    return ins


def _seg_dist(px, pz, a, b) -> float:
    dx, dz = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((px - a[0]) * dx + (pz - a[1]) * dz) / (dx * dx + dz * dz)))
    return math.hypot(px - a[0] - t * dx, pz - a[1] - t * dz)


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

    def fur(self, t):
        return hexc(FUR[max(0, min(len(FUR) - 1, t))])

    def lock(self, a, b) -> int:
        """Fur locks lying towards the tail: lit tip, body, shadow gap, staggered per column."""
        if self.s == "b":
            return 0
        t = (b - (a * 3) % 4) % 4
        return 1 if t == 0 else -1 if t == 3 else 0

    def body(self, p, n, lo, hi):
        x, y, z = p
        X, Y, Z = _f(x), _f(y), _f(z)
        if n[1] > 0:
            return self.fur(2 + self.lock(X, Z))
        if n[1] < 0:
            return self.fur(6 if z < 0 else 5)
        if self.s == "b":
            return self.fur(3 if y > 9 else 5)
        row = (hi[1] - y) / max(1e-6, hi[1] - lo[1])           # 0 top .. 1 bottom
        tone = 2 if row < 0.3 else 3 if row < 0.55 else 5 if row < 0.8 else 6
        if n[2] < 0 and lo[2] <= -3.4:                         # front of the ruff: pale chest
            tone = min(7, tone + 2)
        return self.fur(tone + (self.lock(Y, Z if n[0] else X) if row < 0.5 else 0))

    def head(self, p, n, lo, hi):
        x, y, z = p
        ax = abs(x)
        ex, ey = self.m["eye"]
        if n[1] > 0:
            return self.fur(2 + max(0, self.lock(_f(x), _f(z))))
        if n[1] < 0:
            return self.fur(5)
        if n[2] < 0:
            big = self.s == "c"
            r = 1.0 if big else 0.5
            if abs(ax - ex) < r and abs(y - ey) < r:
                u, v = ax - ex, y - ey
                if big and (u < -0.25 and v > 0.25 or (abs(u + 0.25) < 0.25 and abs(v - 0.25) < 0.25)):
                    return hexc(GLINT)                         # two-texel glint on the inner upper corner
                if not big and self.s == "a" and u < 0 and v > 0:
                    return hexc(GLINT)
                return hexc(EYE)
            if self.s == "a" and abs(ax - ex) < 1.0 and abs(y - ey) < 1.0 and y > ey - 0.6:
                return self.fur(6)                             # pale fur ring sets the dark bead off
            if self.s == "b":
                return self.fur(4 if y < 9.5 else 3)
            if y > ey + (1.0 if self.s == "c" else 0.5):
                return self.fur(4 if ax < 1 else 3)
            if y < ey - (1.0 if self.s == "c" else 0.5):
                return self.fur(6 if ax < 1.5 else 5)          # pale cheek puffs round the muzzle
            return self.fur(5 if ax < ex - 0.5 else 4)
        if n[2] > 0:
            return self.fur(2)
        row = (hi[1] - y) / max(1e-6, hi[1] - lo[1])
        return self.fur((3 if row < 0.4 else 4 if row < 0.75 else 5) + (0 if self.s == "b" else self.lock(_f(y), _f(z))))

    def snout(self, p, n, lo, hi):
        x, y, z = p
        if n[2] < 0:
            if y > hi[1] - 0.5 and 0.0 < abs(x) < (0.5 if self.s == "a" else 0.5):
                return hexc(NOSE)                              # two nostrils on the pug nose
            return self.fur(5 if self.s != "b" else 4)
        if n[1] < 0:
            return hexc(MOUTH)
        if n[1] > 0:
            return self.fur(4)
        return self.fur(4)

    def jaw(self, p, n, lo, hi):
        x, y, z = p
        if n[2] < 0:
            if self.s == "c" and y > hi[1] - 0.5 and 0.5 <= abs(x) < 1.0:
                return hexc(FANG)                              # two little fangs
            if self.s == "a" and y > hi[1] - 0.5 and abs(x) >= 0.5:
                return hexc(FANG)
            return self.fur(5)
        if n[1] > 0:
            return hexc(MOUTH)
        return self.fur(5 if n[1] < 0 else 4)

    def ear(self, p, n, lo, hi):
        x, y, z = p
        ax = abs(x)
        w, h = hi[0] - lo[0], hi[1] - lo[1]
        if n[2] < 0:
            u = (ax - min(abs(lo[0]), abs(hi[0]))) / w
            v = (hi[1] - y) / h                                 # 0 tip .. 1 base
            if self.s == "b":
                return hexc(EAR_IN) if 0.25 < u < 0.75 and 0.2 < v < 0.9 else self.fur(2)
            if u < 0.25 or u > 0.75 or v < 0.1:
                return hexc(SKIN)                               # dark rim
            if self.s == "a" and u < 0.5 and v > 0.6:
                return hexc(TRAGUS)
            if _f(y) % 3 == 0 and self.s == "a":
                return hexc(EAR_FOLD)                           # cross folds
            return hexc(EAR_IN_LIT if v < 0.45 else EAR_IN)
        if n[2] > 0:
            return self.fur(2) if y < lo[1] + 1 else hexc(SKIN_DARK)
        return hexc(SKIN) if y > lo[1] + 1 else self.fur(2)

    def membrane(self, p, n):
        x, y, z = p
        ax = abs(x)
        if not _inside(self.s, ax, z):
            return None
        under = n[1] < 0
        ramp = MEM_UNDER if under else MEM_TOP
        wr = (self.m["wing"][1], -2.0)
        for tip in self.m["fingers"]:
            if _seg_dist(ax, z, wr, tip) < 0.3:
                return hexc(BONE_UNDER if under else BONE_TOP)
        if self.s != "b":
            e = 0.5
            if not _inside(self.s, ax, z + e) or not _inside(self.s, ax + e, z + e * 0.3):
                return hexc(ramp[3])                            # dark trailing rim
            if self.s == "a" and hash01(_f(ax), _f(z), 41) < 0.05:
                return hexc(ramp[1])                            # faint blotches in the thin skin
        else:
            if not _inside(self.s, ax, z + 0.5) or not _inside(self.s, ax + 0.5, z):
                return hexc(ramp[3])
        d = ax - 2
        return hexc(ramp[0] if d < 2 else ramp[1] if d < 7 else ramp[2])

    def arm(self, bone, p, n, lo, hi):
        x, y, z = p
        if hi[2] - lo[2] == 1 and lo[2] <= -3.4:                 # thumb claw
            return hexc(CLAW) if n[2] >= 0 else hexc("#7a6a52")
        if bone.endswith("_outer") and abs(x) > max(abs(lo[0]), abs(hi[0])) - 1:
            return hexc(SKIN_DARK)
        if abs(x) < 3.5 and not bone.endswith("_outer"):
            return self.fur(3 if n[1] >= 0 else 5)              # furred shoulder
        return hexc(BONE_TOP if n[1] > 0 else BONE_UNDER if n[1] < 0 else SKIN)

    def tail(self, p, n, lo, hi):
        x, y, z = p
        w, L = (hi[0] - lo[0]) / 2, hi[2] - lo[2]
        t = (z - lo[2]) / L
        if abs(x) > w * (1 - t * (0.85 if self.s != "b" else 0.4)):
            return None
        if self.s != "b" and abs(x) < 0.25:
            return hexc(BONE_UNDER if n[1] < 0 else BONE_TOP)  # vertebrae
        return hexc((MEM_UNDER if n[1] < 0 else MEM_TOP)[0 if t < 0.6 else 2])

    def leg(self, p, n, lo, hi):
        if hi[2] - lo[2] == 1:
            return hexc(CLAW) if p[1] > lo[1] + 0.5 else hexc("#7a6a52")
        return self.fur(3) if p[2] < lo[2] + 1.5 else hexc(SKIN)

    def paint(self, bone, p, n):
        lo, hi = _cube(self.s, bone, p)
        if bone.startswith("wing_"):
            if hi[1] - lo[1] < 0.01:
                return self.membrane(p, n)
            return self.arm(bone, p, n, lo, hi)
        fn = {"body": self.body, "head": self.head, "snout": self.snout, "jaw": self.jaw, "tail": self.tail}.get(bone)
        if fn:
            return fn(p, n, lo, hi)
        if bone.startswith("ear_"):
            return self.ear(p, n, lo, hi)
        if bone.startswith("leg_"):
            return self.leg(p, n, lo, hi)
        return self.fur(2)


def make_spec(style: str) -> dict:
    label = {"a": "naturgetreu", "b": "Minecraft-Stil", "c": "Charakter"}[style]
    return {
        "name": f"Bat ({style.upper()})", "name_de": f"Fledermaus {style.upper()} ({label})", "faction": "Living",
        "summary": f"Vergleichsmodell: Fledermaus von null, Fassung {style.upper()} ({label}).", "abilities": [],
        "sounds": [], "bones": lambda: bones(style), "clips": _src.clips, "scale": 1.0,
        "bounds": (2, 1), "density": D, "animation_prefix": "living_bat",
        "materials": [("*", surface_material(Painter(style).paint))],
        "min_contrast": (45, "dark cave bat: vanilla bat.png measures p5-p95 = 52.5"),
        "contact_shadow": {"radius": 2.0},
    }


SPEC = make_spec("a")
