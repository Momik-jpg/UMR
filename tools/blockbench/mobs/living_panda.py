"""Living Panda (Core replacement for the vanilla panda, 10.12.2026).

Natural reference (Ailuropoda melanoleuca): a heavy, barrel-shaped bear with a big round head,
short broad muzzle, round black ears, black eye patches that slant down and out like teardrops,
a black band over the shoulders that runs down into the black forelegs, black hind legs and a
short white tail. Fur short and dense: white is creamy, never pure, and gets a warm grey in the
shadows; black is a soft sooty brown-black with a lighter sheen on top.

Build: chest and a slightly wider, lower rump as two blocks, no visible neck, a big head with a
short muzzle and a hinged jaw (bamboo chewing), round ears on the crown corners, three-part legs
(upper, lower, paw) on flat plantigrade paws, a stub tail. Faces -Z, left = +X.
Texture at 2 texels per model pixel, painted by rules (light from above, short fur locks, exact
face texels). Gene variants share the UV layout and differ only in the face (lazy half-closed
eyes, worried brows, playful tongue, aggressive brows, weak runny nose) and the brown palette.
Hitbox 1.3 x 1.25 like vanilla.
"""
from __future__ import annotations

import math

from contact_shadow import contact_shadow
from surface import hash01, hexc, surface_material
from mobs._fk_gait import Rig, Sampler, close_ends, eased, key_times, lift_clear, lift_root, plant_chain, smooth
from umr_mob import Bone, box, clip, cycle, kf, mirror, wave

D = 2  # texels per model pixel

PALETTES = {
    # light ramp (white fur, light -> shadow), dark ramp (black fur, sheen -> deep)
    "black": (("#fbfaf5", "#f1eee5", "#e3ded1", "#cfc8b8", "#aea79a"),
              ("#55525a", "#3a383f", "#2a282e", "#1d1c21", "#131216")),
    "brown": (("#efe1c8", "#e2d0b1", "#d1bb98", "#b9a07c", "#957d5e"),
              ("#8a6446", "#6e4d35", "#5a3d2a", "#46301f", "#342317")),
}
NOSE, NOSE_HI, MOUTH, GUM, TONGUE = "#141317", "#6c6a72", "#3b2c2c", "#9c5a60", "#d9707e"
EYE, GLINT, PAD, SOLE, SNOT = "#060607", "#e9eef2", "#0e0d10", "#3c3a40", "#a8dcef"
CLAW = "#b9b2a4"
GENES = ("normal", "lazy", "worried", "playful", "aggressive", "weak", "brown")


# ---------------------------------------------------------------- model
FRONT_Z, BACK_Z, LEG_X = -7.0, 6.0, 4.5


def bones() -> list[Bone]:
    core = [
        Bone("root", None, (0, 10, 0)),
        # barrel chest and a lower, wider rump; inflated overlays carry the shaggy belly fringe
        # Rounded barrel (2026-12-15): each trunk block is a core with a back cap inset by a pixel on
        # top and a belly inset underneath, so the long edges read round instead of crate corners.
        Bone("body", "root", (0, 13, 6), cubes=[box(-8, 9, -12, 16, 10, 13), box(-7, 19, -11, 14, 1, 12.5),
                                               box(-7, 8, -11, 14, 1, 11.5),
                                               # rounded chest: the front steps in a pixel all round
                                               box(-7, 10, -13, 14, 8, 1)]),
        Bone("body_layer", "body", (0, 13, 6), cubes=[box(-8, 9, -12, 16, 10, 13, inflate=0.4)]),
        Bone("hips", "body", (0, 13, 6), cubes=[box(-8, 8.5, 0, 16, 10, 12), box(-7, 18.5, 1.5, 14, 1.5, 10),  # back cap level with the shoulders: one back line
                                               
                                               box(-7, 7.5, 1, 14, 1, 10.5),
                                               # rounded rump (2026-12-15, Momik "Struktur"): same width as the
                                               # chest (no side step), the back end steps in a pixel all round
                                               box(-7, 9.5, 12, 14, 8, 1)]),
        Bone("hips_layer", "hips", (0, 13, 6), cubes=[box(-8, 8.5, 0, 16, 10, 12, inflate=0.4)]),
        # big round head: full cheek block below, a narrower crown stepped in on top
        Bone("head", "body", (0, 15, -11), cubes=[box(-6.5, 11, -20.5, 13, 8, 8.5), box(-5.5, 19, -19.5, 11, 2, 7),
                                                # hidden nape plug: the head seam stays shut when it nods
                                                box(-6, 11.5, -12.5, 12, 7, 1.5),
                                                # chewing-muscle cheeks: the face is widest low down, like a real panda
                                                box(-7.5, 12, -19, 1, 3, 5), box(6.5, 12, -19, 1, 3, 5)]),
        Bone("snout", "head", (0, 13, -20.5), cubes=[box(-3.5, 11.5, -23.5, 7, 4, 3)]),  # 1 px brow step
        Bone("jaw", "head", (0, 11.5, -20.5), cubes=[box(-2.5, 10.5, -23, 5, 1, 3)]),
        Bone("tail", "hips", (0, 17, 12), rotation=(-20, 0, 0), cubes=[box(-1.5, 15, 12, 3, 3, 2)]),
    ]
    left = [Bone("ear_left", "head", (5, 20.5, -16.5), cubes=[box(3, 20, -17.5, 4, 4, 2)])]
    for label, parent, zc in (("front", "body", FRONT_Z), ("back", "hips", BACK_Z)):
        upper = f"leg_{label}_left"
        # thick columnar legs: the elbow / knee sits at the belly line inside the body, so the visible
        # leg is one straight column and every bend happens hidden in the fur; a slightly wider
        # rounded paw with a row of toes in front
        left += [Bone(upper, parent, (LEG_X, 14, zc), cubes=[box(1.5, 7, zc - 3, 6, 8, 6)]),
                 Bone(f"{upper}_lower", upper, (LEG_X, 8.5, zc), cubes=[box(1.75, 1, zc - 2.75, 5.5, 9, 5.5)]),  # 2 px into the thigh, 1 px into the paw
                 Bone(f"paw_{label}_left", f"{upper}_lower", (LEG_X, 2, zc),
                      cubes=[box(1.25, 0, zc - 3, 6.5, 2, 6),
                             box(1.5, 2, zc - 3, 6, 1, 6),  # fur cuff round the ankle: the joint stays closed
                             # four round toes in a fan: the middle two reach furthest
                             box(1.5, 0, zc - 4, 1.5, 1.5, 1), box(3, 0, zc - 4.5, 1.5, 1.5, 1.5),
                             box(4.5, 0, zc - 4.5, 1.5, 1.5, 1.5), box(6, 0, zc - 4, 1.5, 1.5, 1)])]
    return core + left + mirror(left)


_BOXES: dict[str, list] = {}


def _cube(bone: str, p):
    """The cube of ``bone`` the surface point lies on: (lo, hi)."""
    if not _BOXES:
        for b in bones():
            _BOXES[b.name] = [((o[0], o[1], o[2]), (o[0] + s[0], o[1] + s[1], o[2] + s[2])) for o, s, *_ in b.cubes]
    for lo, hi in _BOXES[bone]:
        if all(lo[i] - 1e-4 <= p[i] <= hi[i] + 1e-4 for i in range(3)):
            return lo, hi
    return _BOXES[bone][0]


# ---------------------------------------------------------------- texture
def _t(v: float) -> int:
    return math.floor(v * D + 1e-6)


# Fur locks in texel offsets (a grows backwards / sideways, b grows upwards), as on the polar bear.
BODY_LOCK = (((0, 0), (1, 0), (2, -1), (3, -1), (4, -2)), ((0, 1), (1, 1), (2, 0)))  # hook, back and down
HEAD_LOCK = (((0, 0), (1, 0), (2, -1), (3, -1)), ((0, 1), (1, 1)))
LEG_LOCK = (((0, 0), (0, -1), (1, -2), (1, -3)), ((0, 1), (-1, 0)))  # hangs down, curls back at the tip
HANG_LOCK = (((0, 0), (0, -1), (0, -2)), ((0, 1),))                   # chest front, rump, leg fronts
TOP_LOCK = (((0, 0), (1, 0), (2, 0)), ((0, 1), (1, 1)))               # along the back, seen from above


def _lock(a: int, b: int, lock, cw: int, ch: int, salt: int, fill: float = 0.72):
    """Rows of locks: one lock per lattice cell, every other row shifted half a cell (like real
    overlapping fur), jittered by at most one texel, a few cells left calm. 'dark', 'light' or None."""
    dark, light = lock
    rb0 = b // ch
    for rb in (rb0 - 1, rb0, rb0 + 1):
        shift = (cw // 2) if rb % 2 else 0
        ca0 = (a - shift) // cw
        for ca in (ca0 - 1, ca0, ca0 + 1):
            if hash01(ca, rb, salt, 7) > fill:
                continue
            ax = ca * cw + shift + int(hash01(ca, rb, salt, 1) * 2)
            off = (a - ax, b - (rb * ch + ch - 2))
            if off in dark:
                return "dark"
            if off in light:
                return "light"
    return None


def _hang(col: int, salt: int, most: int = 3) -> int:
    """Length (texels) of the lock hanging over a tone edge or below the belly line in this column."""
    h = hash01(col, salt, 3)
    return 0 if h < 0.3 else 1 if h < 0.6 else 2 if h < 0.85 else most


class Painter:
    def __init__(self, gene: str) -> None:
        self.gene = gene
        light, dark = PALETTES["brown" if gene == "brown" else "black"]
        self.light = [hexc(c) for c in light]
        self.dark = [hexc(c) for c in dark]

    def tone(self, black: bool, i: int):
        ramp = self.dark if black else self.light
        return ramp[max(0, min(len(ramp) - 1, i))]

    def fur(self, black: bool, p, n, lo, hi, salt: int, base: int = 1, lock=BODY_LOCK, cell=(8, 6), belly: int = 0):
        """Side fur lit from above with hanging tone edges; rows of locks two tones darker with a
        guard-hair top one tone lighter (black fur: a brownish sheen); an optional darker belly band."""
        x, y, z = p
        if n[1] > 0:
            t = _lock(_t(z), _t(x), TOP_LOCK, 7, 4, salt, fill=0.45)
            i = base - 1
        elif n[1] < 0:
            return self.tone(black, 3 if black else 4)
        else:
            a = _t(z) if n[0] != 0 else _t(x)
            row = _t(hi[1]) - 1 - _t(y)
            h = max(1, _t(hi[1]) - _t(lo[1]))
            f = max(0, row - _hang(a, salt)) / h
            i = base + (0 if f < 0.3 else 1 if f < 0.75 else 2)
            if belly and h - row <= belly + (_hang(a, salt + 9) if h - row > 1 else 0):
                i = max(i, base + 2) if h - row > 1 else 4  # shaggy belly band, shade on the last row
            t = _lock(a, _t(y), lock, cell[0], cell[1], salt, fill=0.38)  # calmer coat (2026-12-15)
        if t == "dark":
            i += 1
        elif t == "light":
            i -= 1
        return self.tone(black, i)

    def layer(self, bone: str, p, n, lo, hi):
        """Overlay fur: only the long hair is painted (belly fringe, leg trousers), the rest is clear."""
        x, y, z = p
        up = _t(y) - _t(lo[1])  # 0 = lowest texel row
        if bone in ("body_layer", "hips_layer"):
            if n[0] == 0:
                return None
            if up < _hang(_t(z), 71, 4):
                black = bone == "body_layer" and self.shoulder_band(p) or bone == "hips_layer" and self.thigh_patch((x, 8.0, z))
                return self.tone(black, 3 if up < 2 else 2)
            return None
        return None

    # -- regions
    @staticmethod
    def shoulder_band(p) -> bool:
        """The black saddle over the shoulders, its edges wavy like real fur boundaries."""
        x, y, z = p
        wob = 0.5 * math.sin(y * 1.3 + x * 0.7)
        return z <= -2.5 + wob + 0.6 * math.sin(x * 0.9)

    @staticmethod
    def thigh_patch(p) -> bool:
        """Black of the hind legs reaching up onto the rump sides as a rounded patch."""
        x, y, z = p
        return abs(x) > 7.9 and ((z - BACK_Z) / 4.2) ** 2 + ((y - 8.0) / 4.0) ** 2 <= 1.0

    def eye_patch(self, ax: float, y: float) -> bool:
        """Teardrop patch slanting down and out (ax = |x| on the face)."""
        cx, cy, ang = 3.5, 16.9, math.radians(-28)
        dx, dy = ax - cx, y - cy
        u = dx * math.cos(ang) - dy * math.sin(ang)
        v = dx * math.sin(ang) + dy * math.cos(ang)
        widen = 1.0 + 0.25 * max(0.0, -v)  # fuller at the bottom
        return (u / (2.35 * widen)) ** 2 + (v / 1.75) ** 2 <= 1.0

    # -- parts
    def paint(self, bone: str, p, n):
        x, y, z = p
        lo, hi = _cube(bone, p)
        if bone.endswith("_layer"):
            return self.layer(bone, p, n, lo, hi)
        if bone in ("body", "hips") and hi[1] - lo[1] <= 1.5:  # back cap or belly inset (rounded edges)
            black = self.shoulder_band(p) if bone == "body" else False
            if lo[1] > 15:
                if n[1] > 0:
                    return self.fur(black, p, n, lo, hi, 14 if bone == "body" else 24)
                return self.tone(black, 1)
            return self.tone(black, 3 if n[1] == 0 else 4 if abs(x) < 5 else 3)
        if bone in ("body", "hips") and n[1] > 0:
            cap_x, cap_z = (7, (-11, 1.5)) if bone == "body" else (7, (1.5, 11.5))
            if abs(x) > cap_x or not cap_z[0] <= z <= cap_z[1]:
                black = bone == "body" and self.shoulder_band(p)
                return self.tone(black, 2)  # the ledge beside the back cap turns away from the light
        if bone == "body":
            if n[2] < 0:  # chest front: black from the band down between the forelegs
                return self.fur(True, p, n, lo, hi, 11, lock=HANG_LOCK, cell=(4, 6))
            if self.shoulder_band(p):
                return self.fur(True, p, n, lo, hi, 12, belly=4)
            if n[1] < 0:
                return self.tone(False, 4 if abs(x) < 5 else 3)
            return self.fur(False, p, n, lo, hi, 13, belly=5)
        if bone == "hips":
            if n[1] < 0:
                return self.tone(False, 4 if abs(x) < 5 else 3)
            if n[0] != 0 and self.thigh_patch(p):
                return self.fur(True, p, n, lo, hi, 21)
            if n[2] > 0:  # rump: the hair parts round the tail
                if abs(x) < 2.5 and 14.5 < y < 18.5:
                    return self.tone(False, 3)
                return self.fur(False, p, n, lo, hi, 23, lock=HANG_LOCK, cell=(4, 6), belly=4)
            return self.fur(False, p, n, lo, hi, 22, belly=5)
        if bone == "head":
            return self.head(p, n, lo, hi)
        if bone == "snout":
            return self.snout(p, n, lo, hi)
        if bone == "jaw":
            if n[1] > 0:
                return hexc(GUM)
            if self.gene == "playful" and n[2] < 0 and abs(x) < 1.5:
                return hexc(TONGUE)
            return self.tone(False, 3 if n[1] < 0 else 2)
        if bone.startswith("ear_"):
            r = _t(hi[1]) - 1 - _t(y)
            w = _t(hi[0]) - _t(lo[0])
            c = _t(x) - _t(lo[0])
            if n[2] != 0 and r == 0 and c in (0, w - 1):
                return None  # rounded top corners
            if n[1] > 0 and c in (0, w - 1):
                return None
            if n[2] < 0 and 1 <= r <= 5 and 1 <= c <= w - 2:
                return self.tone(True, 3)  # inner ear, deeper
            return self.tone(True, 1 if r < 2 else 2)
        if bone == "tail":
            if n[1] < 0:
                return self.tone(False, 3)
            return self.tone(False, 1 if n[1] > 0 else 2)
        if bone.startswith("paw_"):
            return self.paw(bone, p, n, lo, hi)
        if bone.startswith("leg_"):
            # tone by height, not per cube: one column of fur instead of a ring at every segment
            salt = 40 + (5 if "back" in bone else 0)
            if n[1] != 0:
                return self.tone(True, 2)
            lock = HANG_LOCK if n[2] != 0 else LEG_LOCK
            a = _t(z) if n[0] != 0 else _t(x)
            i = 1 if y >= 9 else 2 if y >= 3 else 3
            t = _lock(a, _t(y), lock, 4 if n[2] != 0 else 5, 7, salt, fill=0.6)
            return self.tone(True, i + (1 if t == "dark" else -1 if t == "light" else 0))
        return self.tone(False, 2)

    def head(self, p, n, lo, hi):
        x, y, z = p
        ax = abs(x)
        crown = lo[1] > 18.5
        if n[1] > 0:
            return self.fur(False, p, n, lo, hi, 51, base=1)
        if n[1] < 0:
            return self.tone(False, 3)
        if n[2] > 0:
            return self.fur(False, p, n, lo, hi, 52, lock=HANG_LOCK, cell=(4, 5))
        if n[2] < 0:
            return self.face(p)
        if crown:
            return self.tone(False, 1 if _t(z) % 3 else 2)
        # sides: white cheeks with short locks; the eye patch wraps a little round the front corner
        if z < -19.5 and 15.8 < y < 18.2:
            return self.tone(True, 2)
        return self.fur(False, p, n, lo, hi, 55, base=1, lock=HEAD_LOCK, cell=(5, 4))

    def face(self, p):
        x, y, _ = p
        ax = abs(x)
        col = _t(ax)            # 0 = centre column pair
        row = _t(y)             # texel rows from the ground
        eye_c, eye_r = _t(3.4), _t(17.4)
        g = self.gene
        if self.eye_patch(ax, y):
            # eye: two texels wide, two high; glint at the inner top
            if col in (eye_c, eye_c + 1) and row in (eye_r - 1, eye_r):
                if g == "lazy" and row == eye_r:
                    return self.tone(True, 0)  # heavy lid
                if row == eye_r and col == eye_c:
                    return hexc(SNOT if g == "weak" else GLINT)
                return hexc(EYE)
            if g == "lazy" and row == eye_r + 1 and col in (eye_c, eye_c + 1):
                return self.tone(True, 0)
            return self.tone(True, 2 if row > eye_r else 3)
        # brows (white forehead above the patches)
        if g == "worried" and row == _t(19.4) - (1 if col <= _t(2.6) else 0) and _t(2.0) <= col <= _t(4.4):
            return self.tone(False, 4)  # inner ends raised
        if g == "aggressive" and _t(1.6) <= col <= _t(4.8):
            k = col - _t(1.6)
            if row == _t(18.8) + k // 2 or row == _t(18.8) + k // 2 + 1:
                return self.tone(True, 2)  # dark brows sloping down to the middle
        f = (21 - y) / 10
        return self.tone(False, 0 if f < 0.15 else 1 if f < 0.55 else 2)

    def snout(self, p, n, lo, hi):
        x, y, z = p
        ax = abs(x)
        c = _t(ax)
        r = _t(hi[1]) - 1 - _t(y)   # 0..9 from the top
        k = _t(z) - _t(lo[2])        # 0 = front
        if n[2] < 0:
            if r <= 2 and c <= 2 and not (r == 2 and c == 2):
                if r == 0 and c == 1 and x > 0:
                    return hexc(NOSE_HI)
                return hexc(NOSE)
            if c == 0 and 3 <= r <= 6:
                if self.gene == "weak" and x > 0 and r <= 5:
                    return hexc(SNOT)
                return hexc(MOUTH)
            if r == 7 and c <= 3:
                return hexc(MOUTH)  # mouth line
            if self.gene == "playful" and r >= 8 and c <= 1:
                return hexc(TONGUE)
            return self.tone(False, 1 if r < 4 else 2)
        if n[1] > 0:
            if k <= 1 and c <= 2:
                return hexc(NOSE) if not (k == 0 and c == 1 and x > 0) else hexc(NOSE_HI)
            return self.tone(False, 0 if k > 3 else 1)
        if n[1] < 0:
            return self.tone(False, 3)
        if n[2] > 0:
            return self.tone(False, 2)
        if r == 7 and k <= 3:
            return hexc(MOUTH)
        return self.tone(False, 1 if r < 3 else 2 if r < 7 else 3)

    def paw(self, bone, p, n, lo, hi):
        x, y, z = p
        w = _t(hi[0]) - _t(lo[0])
        c = (_t(x) - _t(lo[0])) if x > 0 else (_t(hi[0]) - 1 - _t(x))  # 0 = inner
        k = _t(z) - _t(lo[2])                                          # 0 = front
        r = _t(hi[1]) - 1 - _t(y)                                      # 0 = top
        if lo[1] >= 1.9:  # fur cuff round the ankle, hanging locks over the paw
            if n[1] != 0:
                return self.tone(True, 2)
            a = _t(z) if n[0] != 0 else _t(x)
            return self.tone(True, 3 if r == 1 and hash01(a, 77, 2) < 0.5 else 2)
        if hi[1] - lo[1] < 1.9:  # one of the four round toes, a short pale claw at its tip
            tc = _t(abs(x)) - _t(min(abs(lo[0]), abs(hi[0])))       # 0..2 across the toe
            if n[1] < 0:
                return hexc(PAD)                                     # black toe bean
            if n[2] < 0:
                if tc == 1 and r == 2:
                    return hexc(CLAW)
                return self.tone(True, 0 if r == 0 and tc == 1 else 1 if r == 0 else 2)
            if n[1] > 0:
                return self.tone(True, 0 if tc == 1 else 1)          # the sheen on the toe knuckle
            return self.tone(True, 3)                                # the shadowed gap between toes
        if n[1] < 0:  # sole: big black pad, dark grey fur round it
            if 2 <= k <= w - 2 and 2 <= c <= w - 3 and not (k in (2, w - 2) and c in (2, w - 3)):
                return hexc(PAD)
            return hexc(SOLE)
        if n[1] > 0:  # continues the leg fur, a lighter sheen at the toes
            return self.tone(True, 1 if k < 3 else 2)
        if n[2] < 0:
            return self.tone(True, 2 if r == 0 else 3)
        return self.tone(True, 2 if r == 0 else 3)  # sides and heel: shade where it meets the ground


def material(gene: str):
    painter = Painter(gene)
    return [("*", surface_material(painter.paint))]


# ---------------------------------------------------------------- animation
# Every weight-bearing paw is solved with forward kinematics (mobs/_fk_gait.py) like the polar bear:
# the sole stays flat and planted, rolling heel to toe. Timings follow LivingPandaEntity: "sneeze"
# when the panda sneezes (its gift), "attack" at the hit, the poses (sit, lie, roll, scared) are
# locomotion loops chosen from the vanilla panda flags.
def _sole(side: str, kind: str):
    x = LEG_X if side == "left" else -LEG_X
    zc = FRONT_Z if kind == "front" else BACK_Z
    return (x, 0, zc - 3.5), (x, 0, zc + 3)


LEGS = {f"leg_{k}_{s}": (f"leg_{k}_{s}_lower", f"paw_{k}_{s}") + _sole(s, k)
        for k in ("front", "back") for s in ("left", "right")}
BEND = {f"leg_{k}_{s}": (1 if k == "front" else -1) for k in ("front", "back") for s in ("left", "right")}
_RIG = None


def _rig():
    global _RIG
    if _RIG is None:
        _RIG = Rig(bones())
    return _RIG


def _plant(c: dict, legs=None, times=None, targets=None) -> None:
    legs = {k: LEGS[k] for k in (legs or LEGS)}
    plant_chain(_rig(), c, legs, times if times is not None else key_times(c),
                targets or (lambda leg, t: (0.0, 0.0, 0.0)), BEND)


def _gait(period, duty, stride, lift, phases, heel=-6.0, toe=18.0):
    def target(leg, t):
        ph = (t / period - phases[leg]) % 1.0
        if ph < duty:
            u = ph / duty
            dz = -stride / 2 + stride * u
            pitch = heel * (1 - smooth(u / 0.18)) if u < 0.18 else toe * smooth((u - 0.7) / 0.3) if u > 0.7 else 0.0
            return dz, 0.0, pitch
        u = (ph - duty) / (1 - duty)
        dz = stride / 2 - stride * smooth(u)
        dy = lift * math.sin(math.pi * u) ** 0.8
        return dz, dy, toe + (heel - toe) * smooth(u)
    return target


def clips() -> dict:
    # ---- idle (6 s): slow breathing, the big head looks round and drops, an ear flicks, the nose
    # twitches; paws planted
    ip = 6.0
    idle = {"body": {"scale": cycle(3.0, 12, lambda ph: [1 + 0.015 * wave(ph), 1, 1 + 0.005 * wave(ph)]),
                     "rotation": cycle(ip, 8, lambda ph: [0, 0, 1.0 * wave(ph)]),
                     "position": cycle(ip, 8, lambda ph: [0.25 * wave(ph), -0.1 + 0.05 * wave(2 * ph), 0])},
            "head": {"rotation": cycle(ip, 12, lambda ph: [5 * wave(ph, 0.3) + 2, 14 * wave(ph), 3 * wave(ph, 0.1)])},
            "snout": {"rotation": kf({0: [0, 0, 0], 1.6: [0, 0, 0], 1.7: [-3, 0, 0], 1.8: [0, 0, 0],
                                      1.9: [-3, 0, 0], 2.0: [0, 0, 0], ip: [0, 0, 0]})},
            "ear_left": {"rotation": kf({0: [0, 0, 0], 4.0: [0, 0, 0], 4.08: [0, 0, -22], 4.2: [0, 0, 5], 4.3: [0, 0, 0], ip: [0, 0, 0]})},
            "tail": {"rotation": kf({0: [0, 0, 0], 2.6: [0, 0, 0], 2.7: [0, 14, 0], 2.82: [0, -10, 0], 2.95: [0, 0, 0], ip: [0, 0, 0]})}}
    _plant(idle, times=[i * ip / 16 for i in range(17)])

    # ---- walk (0.8 s at rate 1.0): lazy lateral four-beat amble, 62 % stance; the barrel rolls onto
    # the supporting side, the hips waddle, the head nods low. Stride 9 px in 0.5 s of stance:
    # 18 px/s = 1.13 blocks/s; LivingPandaEntity plays it at ground speed / 1.13.
    wp, duty, stride = 0.8, 0.62, 7.0
    phases = {"leg_back_left": 0.0, "leg_front_left": 0.25, "leg_back_right": 0.5, "leg_front_right": 0.75}
    walk = {"body": {"rotation": cycle(wp, 24, lambda ph: [0.8 * wave(2 * ph, 0.2), 2.0 * wave(ph, 0.1), 3.2 * wave(ph, 0.125)]),
                     "position": cycle(wp, 24, lambda ph: [0.35 * wave(ph, 0.125), -1.3 + 0.25 * wave(2 * ph), 0])},
            "hips": {"rotation": cycle(wp, 24, lambda ph: [0, -3 * wave(ph, 0.05), -3 * wave(ph, 0.375)])},
            "head": {"rotation": cycle(wp, 24, lambda ph: [3 + 3 * wave(2 * ph, 0.2), -4 * wave(ph, 0.25), -2 * wave(ph, 0.1)])},
            "ear_left": {"rotation": cycle(wp, 12, lambda ph: [0, 0, -5 * wave(2 * ph, 0.4)])},
            "ear_right": {"rotation": cycle(wp, 12, lambda ph: [0, 0, 5 * wave(2 * ph, 0.4)])},
            "tail": {"rotation": cycle(wp, 12, lambda ph: [0, 10 * wave(ph, 0.35), 0])}}
    _plant(walk, times=[i * wp / 24 for i in range(25)], targets=_gait(wp, duty, stride, 2.2, phases, heel=-8.0, toe=24.0))

    # ---- run (0.45 s): bounding gallop when panicking or chasing, 25 % stance, rounded back
    rp, rduty, rstride = 0.45, 0.25, 9.0
    rph = {"leg_back_left": 0.0, "leg_back_right": 0.1, "leg_front_left": 0.45, "leg_front_right": 0.55}
    run = {"body": {"rotation": cycle(rp, 24, lambda ph: [5 * wave(ph, 0.3), 0, 1.2 * wave(ph, 0.1)]),
                    "position": cycle(rp, 24, lambda ph: [0, -2.6 + 0.9 * max(0.0, wave(2 * ph, -0.45)), 0])},
           "hips": {"rotation": cycle(rp, 24, lambda ph: [-7 * wave(ph, 0.3), 0, 0])},
           "head": {"rotation": cycle(rp, 24, lambda ph: [-4 + 5 * wave(ph, 0.6), 0, 0])},
           "ear_left": {"rotation": cycle(rp, 12, lambda ph: [0, 0, 16])},
           "ear_right": {"rotation": cycle(rp, 12, lambda ph: [0, 0, -16])},
           "tail": {"rotation": cycle(rp, 12, lambda ph: [-12 * wave(ph, 0.5), 0, 0])}}
    _plant(run, times=[i * rp / 24 for i in range(25)], targets=_gait(rp, rduty, rstride, 3.2, rph, heel=-6.0, toe=16.0))

    # ---- sit (4 s loop): sits up on its rump like a panda eating bamboo, forepaws raised to the
    # mouth, the jaw chews twice a second, the head bobs with the bites. Hind paws stay planted.
    sp = 4.0
    sit = {"body": {"rotation": cycle(sp, 16, lambda ph: [-58 + 1.5 * wave(2 * ph), 0, 1.5 * wave(ph)]),
                    "position": cycle(sp, 16, lambda ph: [0, -2.0 + 0.2 * wave(2 * ph), 0])},
           "hips": {"rotation": cycle(sp, 16, lambda ph: [52, 0, 0])},
           "head": {"rotation": cycle(sp, 32, lambda ph: [46 + 4 * wave(8 * ph), 6 * wave(ph), 0])},
           "jaw": {"rotation": cycle(sp, 32, lambda ph: [6 + 6 * wave(8 * ph), 0, 0])},
           "ear_left": {"rotation": cycle(sp, 16, lambda ph: [0, 0, -4 * wave(2 * ph)])},
           "ear_right": {"rotation": cycle(sp, 16, lambda ph: [0, 0, 4 * wave(2 * ph)])}}
    for side, s in (("left", 1), ("right", -1)):
        sit[f"leg_front_{side}"] = {"rotation": cycle(sp, 32, lambda ph, s=s: [-30 + 6 * wave(8 * ph), 0, s * 12])}
        sit[f"leg_front_{side}_lower"] = {"rotation": cycle(sp, 16, lambda ph: [-55, 0, 0])}
        sit[f"paw_front_{side}"] = {"rotation": cycle(sp, 16, lambda ph: [-20, 0, 0])}
    _plant(sit, legs=("leg_back_left", "leg_back_right"), times=[i * sp / 16 for i in range(17)])

    # ---- lie (3 s loop): lazy, on its back, paws in the air paddling slowly, head rolled aside
    lp = 3.0
    lie = {"root": {"rotation": cycle(lp, 12, lambda ph: [0, 0, 180 + 4 * wave(ph)]),
                    "position": cycle(lp, 12, lambda ph: [0, 0.5, 0])},
           "head": {"rotation": cycle(lp, 12, lambda ph: [-14, 0, 18 + 5 * wave(ph, 0.2)])},
           "jaw": {"rotation": cycle(lp, 12, lambda ph: [4 + 4 * wave(ph, 0.4), 0, 0])},
           "tail": {"rotation": cycle(lp, 12, lambda ph: [10 * wave(ph), 0, 0])}}
    for i, leg in enumerate(LEGS):
        lie[leg] = {"rotation": cycle(lp, 12, lambda ph, i=i: [14 * wave(ph, i * 0.25), 0, 0])}
        lie[f"{leg}_lower"] = {"rotation": cycle(lp, 12, lambda ph, i=i: [-20 + 8 * wave(ph, i * 0.25 + 0.1), 0, 0])}

    # ---- roll (1.0 s loop): the playful forward somersault, curled into a ball
    rl = 1.0
    roll = {"root": {"rotation": cycle(rl, 24, lambda ph: [-360 * ph, 0, 0]),
                     "position": cycle(rl, 24, lambda ph: [0, 0, 0])},
            "head": {"rotation": cycle(rl, 12, lambda ph: [40, 0, 0])},
            "hips": {"rotation": cycle(rl, 12, lambda ph: [-18, 0, 0])}}
    for leg in LEGS:
        roll[leg] = {"rotation": cycle(rl, 12, lambda ph, f="front" in leg: [50 if f else -50, 0, 0])}
        roll[f"{leg}_lower"] = {"rotation": cycle(rl, 12, lambda ph, f="front" in leg: [-40 if f else 40, 0, 0])}
    lift_root(_rig(), roll, rl)

    # ---- scared (1 s loop): worried, cowering with the head tucked, ears flat, trembling
    sc = 1.0
    scared = {"body": {"rotation": cycle(sc, 20, lambda ph: [6, 0, 1.2 * wave(5 * ph)]),
                       "position": cycle(sc, 20, lambda ph: [0.15 * wave(5 * ph), -2.4, 0])},
              "head": {"rotation": cycle(sc, 20, lambda ph: [26, 0, 2 * wave(5 * ph, 0.2)])},
              "ear_left": {"rotation": cycle(sc, 10, lambda ph: [-10, 0, 30])},
              "ear_right": {"rotation": cycle(sc, 10, lambda ph: [-10, 0, -30])},
              "tail": {"rotation": cycle(sc, 10, lambda ph: [24, 0, 0])}}
    _plant(scared, times=[i * sc / 20 for i in range(21)])

    # ---- sneeze (1.2 s; the gift): the head draws back and up with the breath, the jaw opens,
    # then the whole body jerks forward at 0.75 s, ears flap
    sn = 1.2
    sneeze = {"body": {"rotation": eased({0: [0, 0, 0], 0.6: [-6, 0, 0], 0.75: [7, 0, 0], 0.95: [-1, 0, 0], sn: [0, 0, 0]}),
                       "position": eased({0: [0, -1.0, 0], 0.6: [0, -1.4, 0.6], 0.75: [0, -1.8, -0.8], 0.95: [0, -1.1, 0], sn: [0, -1.0, 0]})},
              "head": {"rotation": eased({0: [0, 0, 0], 0.3: [-10, 0, 0], 0.62: [-24, 0, 0], 0.75: [22, 0, 0], 0.9: [6, 0, 0], sn: [0, 0, 0]})},
              "jaw": {"rotation": eased({0: [0, 0, 0], 0.55: [16, 0, 0], 0.72: [24, 0, 0], 0.8: [2, 0, 0], sn: [0, 0, 0]})},
              "snout": {"rotation": eased({0: [0, 0, 0], 0.5: [-5, 0, 0], 0.62: [-7, 0, 0], 0.75: [3, 0, 0], sn: [0, 0, 0]})},
              "ear_left": {"rotation": eased({0: [0, 0, 0], 0.75: [0, 0, -28], 0.9: [0, 0, 8], sn: [0, 0, 0]})},
              "ear_right": {"rotation": eased({0: [0, 0, 0], 0.75: [0, 0, 28], 0.9: [0, 0, -8], sn: [0, 0, 0]})}}
    _plant(sneeze)

    # ---- attack (0.6 s; at the hit): rears a little and swipes the left forepaw down across the
    # target while the head lunges with an open jaw
    at = 0.6
    attack = {"body": {"rotation": eased({0: [0, 0, 0], 0.15: [-7, 6, 0], 0.3: [3, -4, 0], 0.45: [0, 0, 0], at: [0, 0, 0]}),
                       "position": eased({0: [0, -1.0, 0], 0.15: [0, -1.8, 0], 0.3: [0, -2.2, -0.8], 0.45: [0, -1.3, 0], at: [0, -1.0, 0]})},
              "head": {"rotation": eased({0: [0, 0, 0], 0.15: [-12, 0, 0], 0.3: [14, -8, 0], 0.45: [0, 0, 0], at: [0, 0, 0]})},
              "jaw": {"rotation": eased({0: [0, 0, 0], 0.15: [20, 0, 0], 0.3: [26, 0, 0], 0.45: [4, 0, 0], at: [0, 0, 0]})},
              "leg_front_left": {"rotation": eased({0: [0, 0, 0], 0.15: [-70, 0, -14], 0.3: [10, 0, 6], 0.45: [0, 0, 0]})},
              "leg_front_left_lower": {"rotation": eased({0: [0, 0, 0], 0.15: [30, 0, 0], 0.3: [-6, 0, 0], 0.45: [0, 0, 0]})}}
    _plant(attack, legs=("leg_back_left", "leg_back_right", "leg_front_right"))
    _plant(attack, legs=("leg_front_left",), times=[t for t in key_times(attack) if t == 0 or t >= 0.45])
    lift_clear(_rig(), attack, ["leg_front_left", "leg_front_right"], at, step=1 / 60)

    # ---- hurt (0.4 s)
    hurt = {"body": {"rotation": eased({0: [0, 0, 0], 0.07: [-3, 5, 1], 0.2: [1.5, -2, -0.5], 0.4: [0, 0, 0]}),
                     "position": eased({0: [0, -1.0, 0], 0.07: [0, -1.6, 0.6], 0.2: [0, -1.3, -0.2], 0.4: [0, -1.0, 0]})},
            "head": {"rotation": eased({0: [0, 0, 0], 0.08: [-14, -8, -4], 0.22: [4, 3, 2], 0.4: [0, 0, 0]})},
            "jaw": {"rotation": eased({0: [0, 0, 0], 0.07: [18, 0, 0], 0.24: [4, 0, 0], 0.4: [0, 0, 0]})},
            "ear_left": {"rotation": eased({0: [0, 0, 0], 0.07: [0, 0, 22], 0.3: [0, 0, 0], 0.4: [0, 0, 0]})},
            "ear_right": {"rotation": eased({0: [0, 0, 0], 0.07: [0, 0, -22], 0.3: [0, 0, 0], 0.4: [0, 0, 0]})}}
    _plant(hurt)

    # ---- death (1.0 s, hold): the forelegs give way, rolls onto its side, settles
    # the entity is removed after 20 ticks, so it lands at 0.55 s
    d = {0: 0, 0.12: -5, 0.32: 40, 0.55: 92, 0.64: 86, 0.74: 90, 1.0: 90}
    death = {"root": {"rotation": eased({t: [0, 0, r] for t, r in d.items()}, 1),
                      "position": eased({0: [0, 0, 0], 0.55: [0, -3, 0], 1.0: [0, -3, 0]}, 1)},
             "body": {"rotation": eased({0: [0, 0, 0], 0.2: [8, 0, 0], 0.65: [2, 0, 0], 1.0: [2, 0, 0]})},
             "head": {"rotation": eased({0: [0, 0, 0], 0.15: [-10, 0, 0], 0.7: [16, 0, 6], 1.0: [14, 0, 8]})},
             "jaw": {"rotation": eased({0: [0, 0, 0], 0.15: [16, 0, 0], 1.0: [6, 0, 0]})}}
    for side, s in (("left", 1), ("right", -1)):
        death[f"leg_front_{side}"] = {"rotation": eased({0: [0, 0, 0], 0.2: [10, 0, 0], 0.5: [-10, 0, s * 4], 1.0: [-18, 0, s * 6]})}
        death[f"leg_front_{side}_lower"] = {"rotation": eased({0: [0, 0, 0], 0.2: [24, 0, 0], 1.0: [14, 0, 0]})}
        death[f"leg_back_{side}"] = {"rotation": eased({0: [0, 0, 0], 0.5: [10, 0, s * 3], 1.0: [16, 0, s * 5]})}
    lift_root(_rig(), death, 1.0)
    death = {**clip(1.0, death), "loop": "hold_on_last_frame"}

    return close_ends({"idle": clip(ip, idle, loop=True), "walk": clip(wp, walk, loop=True), "run": clip(rp, run, loop=True),
                       "sit": clip(sp, sit, loop=True), "lie": clip(lp, lie, loop=True), "roll": clip(rl, roll, loop=True),
                       "scared": clip(sc, scared, loop=True), "sneeze": clip(sn, sneeze), "attack": clip(at, attack),
                       "hurt": clip(0.4, hurt), "death": death})


SPEC = {
    "name": "Living Panda", "name_de": "Lebendiger Panda", "faction": "Living",
    "summary": "Runder Bambusbär mit echtem Pandagesicht. Wird mit Bambus zum Freund, niest Geschenke "
               "und hilft dir je nach Persönlichkeit: wacht, warnt, heilt, findet Schätze oder kämpft.",
    "abilities": ["Bambusfreund: niest Geschenke", "Persönlichkeiten mit Wirkung (7 Gene)",
                  "Sitzt und kaut, rollt, liegt auf dem Rücken, zittert bei Gewitter"],
    "sounds": ["panda/ambient", "panda/sneeze", "panda/hurt", "panda/death"], "triggers": ["sneeze"],
    "bones": bones, "clips": clips, "scale": 1.0, "bounds": (3, 2.5),
    "density": D,
    "materials": material("normal"),
    "texture_variants": {f"_{g}": material(g) for g in GENES if g != "normal"},
    "details": lambda painter, geo: contact_shadow(painter, geo),
    # tools/blockbench/form_check.py: the old crate build fails these (counter-test 2026-12-15)
    "form_check": {"trunk": ["body", "hips"], "paws": "paw_",
                   "joints": {f"leg_{k}_{s}": (f"leg_{k}_{s}_lower", f"paw_{k}_{s}")
                              for k in ("front", "back") for s in ("left", "right")}},
}
