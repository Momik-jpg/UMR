"""Caravan Llama (Karawanen-Lama), the UMR Core replacement of the vanilla llama. Rebuilt from scratch 27.12.2026.

Natural reference (Lama glama): a tall neck carried upright out of a deep chest, a level back, a small
head with a straight muzzle, split upper lip and big dark eyes, long banana ears that curve inwards at
the tip, a topknot that falls over the forehead, woolly "trousers" on slim legs, two-toed feet with dark
nails, a short bushy tail. Face, ears and lower legs are short-haired and darker than the wool.

Build: every part is one plain block, the wool a few large ones that step out from chest, back and skirt.
The wool sits on its own ``*_fleece`` bones that the renderer hides once the llama is shorn; the slim
body underneath is painted as clipped fur.
Pack gear: two wooden pack chests on the flanks (shown only with a chest), and the caravan harness
(``decor_*``: blanket, saddle pad, flaps with tassels, collar, halter) painted in greys; the renderer
hides it in the base pass and draws it again tinted with the carpet colour. Coat variants follow
vanilla's four llama colours (creamy base texture, ``_white``, ``_brown``, ``_gray``).
Texture at 2 texels per model pixel. Faces -Z, left = +X. Hitbox 0.90 x 1.87.
"""
from __future__ import annotations

import math

from surface import hash01, hexc, surface_material
from mobs._fk_gait import Rig, eased, lift_root, plant_walk
from mobs._form import finish, light
from mobs._soft import tuft
from umr_mob import Bone, box, clip, cycle, kf, mirror, wave

D = 2  # texels per model pixel

# wool, light -> dark
COATS = {
    "creamy": ["#fff6e0", "#f4e5c4", "#e6d0a5", "#d2b684", "#b39465", "#866a45"],
    "white": ["#ffffff", "#f6f4ee", "#e8e5dc", "#d3cec1", "#b3ad9f", "#89836f"],
    "brown": ["#b98657", "#a06c42", "#875634", "#6d4328", "#53311d", "#3a2114"],
    "gray": ["#cbc8c3", "#b0aca7", "#948f8a", "#78736f", "#5d5956", "#433f3d"],
}
# short hair of face, ears and lower legs, light -> dark
SHORT = {
    "creamy": ["#e2c08c", "#cfa76f", "#b88d57", "#997143", "#775533", "#573c24"],
    "white": ["#f1e9dc", "#e0d5c4", "#cbbda8", "#ae9f8a", "#8c7e6b", "#695d4e"],
    "brown": ["#8a5b39", "#71472b", "#5a3721", "#462a19", "#341e12", "#24140c"],
    "gray": ["#8f8b88", "#76726f", "#5f5b59", "#4a4745", "#383534", "#272524"],
}
EYE, EYE_HI, EYE_LOW, NOSE = "#100c0b", "#fbf7ee", "#4a2f1e", "#2b1f1b"
PAD, NAIL = "#3b332c", "#1d1915"
WOOD = ["#c0935a", "#a57c48", "#866136", "#634525", "#422d17"]
IRON = ["#e2e2e2", "#b9b9b9", "#8a8a8a", "#5d5d5d"]
# caravan harness in greys, the renderer multiplies it with the carpet colour
WOOL = ["#ffffff", "#ececec", "#d2d2d2", "#a9a9a9", "#7a7a7a", "#4e4e4e"]


# ---------------------------------------------------------------- model
HEAD = ("head", "snout", "jaw", "ear_", "decor_halter")
LIFT = 2.5                                            # how much the long neck raises the head


def bones() -> list[Bone]:
    core = [
        Bone("root", None, (0, 0, 0)),
        Bone("body", "root", (0, 15, 0), cubes=[box(-5.5, 12, -8.5, 11, 9, 17)]),
        # the wool: one big block, a chest bib in front, a rump behind and a skirt below
        Bone("body_fleece", "body", (0, 15, 0), cubes=[box(-6.5, 12, -9, 13, 10, 18.5), box(-4.5, 11, -11, 9, 10, 3),
                                                       box(-5.5, 13, 8.5, 11, 8, 2), box(-5.5, 10.5, -8, 11, 2, 16)]),
        Bone("neck", "body", (0, 20, -7.5), cubes=[box(-2.5, 17, -10, 5, 16, 5)]),
        Bone("neck_fleece", "neck", (0, 20, -7.5), cubes=[box(-4, 17, -11.5, 8, 9, 8), box(-3, 25, -10.75, 6, 8, 6.25)]),
        Bone("head", "neck", (0, 29, -7.5), cubes=[box(-3, 29, -12.5, 6, 6, 7)]),
        # the topknot with a forelock over the brow
        Bone("head_tuft", "head", (0, 34.5, -8), cubes=[box(-2.5, 34, -12, 5, 2.5, 6), box(-2, 33, -13.5, 4, 3, 2)]),
        Bone("snout", "head", (0, 30, -12), cubes=[box(-2, 29.5, -16, 4, 3.5, 4)]),
        Bone("jaw", "head", (0, 29.5, -11.5), cubes=[box(-1.5, 28.5, -15.5, 3, 1.5, 4)]),
        Bone("tail", "body", (0, 20, 10), rotation=(-22, 0, 0), cubes=[box(-1.5, 14, 9.5, 3, 7, 3)]),
        # caravan blanket (tinted pass), saddle pad, collar with a tassel, halter
        Bone("decor_top", "body", (0, 22, 0), cubes=[box(-7, 21.75, -7, 14, 1, 14), box(-4, 22.25, -5, 8, 1.5, 9)]),
        # what a Caravan Trader's llama carries: two rolled rugs and a bundle, a lantern on the rump
        Bone("trader_rugs", "body", (0, 23, 0), cubes=[box(-6, 23.5, -5.5, 12, 3.5, 3.5), box(-6, 23.5, 1.5, 12, 3.5, 3.5), box(-3.5, 23.5, -2, 7, 5, 3.5)]),
        Bone("trader_lantern", "body", (0, 23, 8), cubes=[box(-1, 21.5, 6, 2, 3, 4), box(-1.5, 24.5, 6.5, 3, 4, 3), box(-1, 28.5, 7, 2, 1, 2)]),
        Bone("decor_collar", "neck", (0, 22, -7.5), cubes=[box(-4.5, 20.5, -12, 9, 2, 9), box(-1, 17.5, -12.5, 2, 3.5, 1)]),
        Bone("decor_halter", "head", (0, 31, -12), cubes=[box(-2, 29.5, -14, 4, 3.5, 1, inflate=0.25), box(-3, 29, -9, 6, 6, 1, inflate=0.25)]),
    ]
    left = [
        # banana ears: an upright base and a tip that curves back in
        Bone("ear_left", "head", (2, 34.5, -7.5), rotation=(0, 0, -14), cubes=[box(1, 34, -8, 2, 4, 1)]),
        Bone("ear_tip_left", "ear_left", (2, 37.5, -7.5), rotation=(0, 0, 26), cubes=[box(1, 37, -8, 2, 3, 1, inflate=-0.05)]),
        Bone("chest_left", "body", (8, 16, 3.5), cubes=[box(6, 12, 0, 4, 6.5, 8), box(6, 17.5, 0, 4, 2.5, 8, inflate=0.25),
                                                        box(9.5, 16.5, 3, 1, 2, 2)]),
        Bone("trader_sack_left", "body", (8, 20, 2.5), cubes=[box(7, 12.5, -0.5, 4, 7.5, 7.5), box(7.5, 20, 1, 3, 1.5, 4.5)]),
        Bone("decor_flap_left", "body", (7, 21, -3.5), cubes=[box(6.25, 13.5, -7, 1, 9, 7)]),
        Bone("decor_band_left", "body", (7, 21, 3.5), cubes=[box(6.25, 20, -0.5, 1, 2.5, 7.5)]),
    ]
    for label, zc, wool in (("front", -6.5, box(0.75, 8, -9, 4.5, 6, 5)), ("back", 6.5, box(0.5, 7.5, 3.5, 5, 6.5, 6))):
        leg = f"leg_{label}_left"
        left += [
            Bone(leg, "body", (3, 13, zc), cubes=[box(1.5, 6, zc - 1.5, 3, 8, 3)]),
            Bone(f"{leg}_fleece", leg, (3, 13, zc), cubes=[wool]),
            # slimmer cannon bone, 1.5 px up into the thigh and 1 px into the foot: the knee stays shut
            Bone(f"{leg}_lower", leg, (3, 6, zc), cubes=[box(1.5, 1, zc - 1.5, 3, 6.5, 3, inflate=-0.15)]),
            # padded foot with two toes that reach a pixel forward (the cleft is painted)
            Bone(f"foot_{label}_left", f"{leg}_lower", (3, 1, zc), cubes=[box(1.25, 0, zc - 3, 3.5, 2, 4.5)]),
        ]
    out = core + left + mirror(left)
    for b in out:                                     # head, ears and halter are authored LIFT px lower
        if b.name.startswith(HEAD):
            b.pivot = (b.pivot[0], b.pivot[1] + LIFT, b.pivot[2])
            b.cubes = [((o[0], o[1] + LIFT, o[2]), *rest) for o, *rest in b.cubes]
    return out


_BOXES: dict[str, list] = {}


def _cube(bone: str, p):
    if not _BOXES:
        for b in bones():
            _BOXES[b.name] = [((o[0], o[1], o[2]), (o[0] + s[0], o[1] + s[1], o[2] + s[2]), (c[2] if len(c) > 2 else 0.0))
                              for c in b.cubes for o, s in [c[:2]]]
    for lo, hi, inf in _BOXES[bone]:
        if all(lo[i] - inf - 1e-4 <= p[i] <= hi[i] + inf + 1e-4 for i in range(3)):
            return lo, hi
    return _BOXES[bone][0][:2]


def _t(v: float) -> int:
    return math.floor(v * D + 1e-6)


# ---------------------------------------------------------------- texture
def _along(p, n):
    """Coordinate along a side face."""
    return p[2] if abs(n[0]) > 0.5 else p[0]


class _Coat:
    def __init__(self, name: str) -> None:
        self.wool, self.short = COATS[name], SHORT[name]

    def tone(self, i: int):
        return hexc(self.wool[max(0, min(5, i))])

    def hair(self, i: int):
        return hexc(self.short[max(0, min(5, i))])


def _curl(a: float, b: float, salt: int) -> int:
    """Wool in soft hanging locks, five texels wide and seven high, every other row shifted by half: -1 on
    the crest of a lock, +1 along its curved lower end, 0 elsewhere. A third of the locks stay calm."""
    ta, tb = _t(a), _t(b)
    row = tb // 7
    ta += (row % 2) * 3 + int(hash01(row, salt) * 4)
    col = ta // 5
    if hash01(col, row, salt, 2) > 0.68:
        return 0
    da, db = ta % 5, tb % 7
    if (db == 0 and da in (1, 2, 3)) or (db == 1 and da in (0, 4)):
        return 1
    return -1 if db == 4 and da in (1, 2) else 0


def _wool(coat: _Coat, p, n, bands, salt: int, base: int = 1):
    """Fleece: the tone falls with the height, the borders hang in tufts, locks on top."""
    x, y, z = p
    if n[1] > 0.5:
        return coat.tone(base - 1 + max(0, _curl(x, z + 40, salt)))
    if n[1] < -0.5:
        return coat.tone(4)
    a = _along(p, n)
    i = base + sum(y + 0.5 * tuft(a, salt) < b for b in bands)
    return coat.tone(i + _curl(a, y, salt))


def _shorn(coat: _Coat, p, n):
    """Clipped coat under the fleece: smooth, a shade darker, faint shear lines."""
    if n[1] > 0.5:
        return coat.tone(3 if _t(p[2]) % 5 == 0 else 2)
    if n[1] < -0.5:
        return coat.tone(4)
    return coat.tone((3 if _t(p[1]) % 5 == 0 else 2) + (p[1] < 14))


def _head(coat: _Coat, p, n):
    x, y, z = p
    if n[2] < -0.5 or abs(n[0]) > 0.5:                # big dark eyes that reach round the corner of the head
        c = _t(3 - abs(x)) if n[2] < -0.5 else _t(z + 12.5)
        r = _t(34 - y)
        if 0 <= r < 3 and 0 <= c < 2:
            if r == 0 and c == (1 if n[2] < -0.5 else 0):
                return hexc(EYE_HI)
            return hexc(EYE_LOW if r == 2 and c == 1 else EYE)
        if r == -1 and 0 <= c < 3:
            return coat.hair(4)                       # lashes
    if n[1] < -0.5:
        return coat.hair(3)
    if n[2] > 0.5 or z > -8 + 0.5 * tuft(y, 3):
        return _wool(coat, p, n, (31,), 55)           # the wool of the neck reaches the cheeks
    return coat.hair(1 + (y < 31.5 + 0.5 * tuft(_along(p, n), 7)) + (y < 29.5))


def _snout(coat: _Coat, p, n):
    x, y, z = p
    if n[2] < -0.5:
        r, a = _t(33 - y), _t(abs(x))
        if r == 1 and a in (1, 2):
            return hexc(NOSE) if a == 1 else coat.hair(4)       # nostrils
        if a == 0 and r >= 4:
            return coat.hair(3)                       # the split upper lip
        return coat.hair(0 if r < 5 else 1)
    if n[1] > 0.5:
        return coat.hair(1)
    if n[1] < -0.5:
        return coat.hair(4)
    return coat.hair(0 if z < -14.5 + 0.5 * tuft(y, 2) else 1 if y > 30.5 else 2)


def _ear(coat: _Coat, p, n, tip: bool):
    x, y, z = p
    a = _t(abs(x) - 1)                                # 0 .. 3 from the head outwards
    if n[2] < -0.5 and a in (1, 2) and y < 39.5:
        return hexc("#c98f7c") if y > 35 else coat.hair(4)
    return coat.hair(3 if tip and y > 38.5 else 2)


def _leg(coat: _Coat, p, n):
    x, y, z = p
    if abs(n[1]) > 0.5:
        return coat.hair(3)
    if y > 8:
        return coat.tone(3)                           # clipped thigh, under the trousers
    if n[2] < -0.5 and 6 < y < 7.5 and abs(abs(x) - 3) < 1:
        return coat.hair(1)                           # knee
    return coat.hair((3 if n[2] > 0.5 else 2) + (y < 2.5 + 0.5 * tuft(_along(p, n), 9)))


def _foot(coat: _Coat, p, n, lo):
    x, y, z = p
    k, a = _t(z - lo[2]), _t(abs(x) - 1.25)
    if n[1] < -0.5:
        return hexc(PAD)
    if a in (3,) and k < 5 and (n[1] > 0.5 or n[2] < -0.5):
        return coat.hair(5)                           # the cleft between the two toes
    if n[2] < -0.5:
        return hexc(NAIL) if y < 1.5 else coat.hair(3)
    if n[1] > 0.5:
        return hexc(NAIL) if k == 0 else coat.hair(2)
    return hexc(NAIL) if k < 2 and y < 1.5 else hexc(PAD) if y < 0.5 else coat.hair(3)


def _chest(p, n, lo, hi):
    """Wooden pack chest with a lid: planks, two iron bands, an iron latch."""
    x, y, z = p
    r = _t(hi[1]) - 1 - _t(y)   # 0..13 from the top
    if n[1] > 0:
        return hexc(WOOD[1]) if _t(z) % 5 else hexc(WOOD[3])
    if n[1] < 0:
        return hexc(WOOD[3])
    a = _t(z) if n[0] != 0 else _t(x)
    span = _t(hi[2]) - _t(lo[2]) if n[0] != 0 else _t(hi[0]) - _t(lo[0])
    edge = a - (_t(lo[2]) if n[0] != 0 else _t(lo[0]))
    if hi[0] - lo[0] < 1.5:
        return hexc(IRON[0] if r == 0 else IRON[2])  # the latch
    if y > 17.3 and r > 4:
        return hexc(WOOD[4])  # the shadow under the lid
    if edge in (2, span - 3):
        return hexc(IRON[1] if r % 4 else IRON[2])  # iron bands with rivets
    if r == 0:
        return hexc(WOOD[0])
    plank = edge % 5 == 0
    return hexc(WOOD[3] if plank else WOOD[1] if r < 6 else WOOD[2])


def _decor(bone: str, p, n, lo, hi):
    """Caravan blanket in greys: woven border, a row of diamonds, tassels along the hem."""
    x, y, z = p
    if bone == "decor_halter":
        return hexc(WOOL[3] if (_t(x) + _t(y)) % 6 == 0 else WOOL[1])
    if bone == "decor_collar" and hi[0] - lo[0] < 3:          # the tassel on the breast
        return hexc(WOOL[4] if y > 20 or (y < 19 and _t(x) % 2) else WOOL[1])
    if bone == "decor_top" and hi[0] - lo[0] < 10:            # saddle pad
        if n[1] > 0:
            edge = min(_t(x) - _t(lo[0]), _t(hi[0]) - 1 - _t(x), _t(z) - _t(lo[2]), _t(hi[2]) - 1 - _t(z))
            return hexc(WOOL[3] if edge == 1 else WOOL[1] if edge == 0 else WOOL[0] if (_t(x) + _t(z)) % 6 else WOOL[2])
        return hexc(WOOL[2] if y > 23 else WOOL[4])
    if bone == "decor_collar":
        if n[1] != 0:
            return hexc(WOOL[3])
        r = _t(hi[1]) - 1 - _t(y)
        a = _t(x) if n[2] != 0 else _t(z)
        if r in (0, 3):
            return hexc(WOOL[4])
        return hexc(WOOL[0] if a % 4 < 2 else WOOL[2])
    if bone == "decor_top":
        if n[1] < 0:
            return hexc(WOOL[4])
        if n[1] > 0:
            a, b = _t(x) - _t(lo[0]), _t(z) - _t(lo[2])
            w, h = _t(hi[0]) - _t(lo[0]), _t(hi[2]) - _t(lo[2])
            if a in (0, w - 1) or b in (0, h - 1):
                return hexc(WOOL[4])          # dark woven edge
            if a in (2, w - 3) or b in (2, h - 3):
                return hexc(WOOL[2])          # inner border line
            cx, cz = w / 2 - 0.5, h / 2 - 0.5
            d = abs(a - cx) / 1.0 + abs((b - cz) % 8 - 3.5)
            if d < 2.5:
                return hexc(WOOL[3])          # diamonds along the spine
            return hexc(WOOL[0] if (a + b) % 2 else WOOL[1])
        return hexc(WOOL[4])
    # side flaps and bands
    if n[0] == 0 or n[1] != 0:
        return hexc(WOOL[3])
    a = _t(z) - _t(lo[2])
    r = _t(hi[1]) - 1 - _t(y)
    rows = _t(hi[1]) - _t(lo[1])
    if r == rows - 1:  # tassels: every other texel, darker knots
        return hexc(WOOL[4]) if a % 2 == 0 else None
    if r == rows - 2:
        return hexc(WOOL[4])
    if r in (0, 1):
        return hexc(WOOL[2])
    band = (r // 3) % 2
    zig = (a + r) % 6 < 3
    return hexc(WOOL[0] if band == 0 else WOOL[1] if zig else WOOL[3])


RUGS = (["#a8362a", "#8a241d", "#6b1915"], ["#4d6aa6", "#3b5389", "#2b3f6c"])       # the trader's red and blue
GOLD, CANVAS, ROPE = ["#f2c04a", "#c88c2a"], ["#cbb48a", "#b59c70", "#97805a", "#776346"], "#5c4327"


def _wares(bone: str, p, n, lo, hi):
    """The trader's goods: rolled rugs with a gold stripe, a bundle and sacks of canvas tied with rope, a lantern."""
    x, y, z = p
    end, side = abs(n[0]) > 0.5, abs(n[1]) < 0.5
    a, span = (_t(z - lo[2]), _t(hi[2] - lo[2])) if end else (_t(x - lo[0]), _t(hi[0] - lo[0]))
    if bone == "trader_lantern":
        if hi[1] - lo[1] < 4:
            return hexc(WOOD[3] if y < 24.5 else IRON[3])
        if not side or a in (0, 5) or y < 25 or y > 28:
            return hexc(IRON[3])
        return hexc("#ffe7a0" if 26 < y < 27.5 and a in (2, 3) else "#f7b945")
    if bone == "trader_rugs" and hi[0] - lo[0] > 10:
        rug = RUGS[0 if lo[2] < 0 else 1]
        if end:                                                # the end of the roll: rug and gold lining in rings
            v = _t(y - lo[1])
            ring = min(a, 6 - a, v, 6 - v)
            return hexc((rug[1], GOLD[1], rug[2], rug[0])[ring])
        if _t(abs(x)) in (8, 10):
            return hexc(GOLD[0 if n[1] > 0.5 else 1])
        return hexc(ROPE if _t(abs(x)) == 4 else rug[0 if n[1] > 0.5 else 2 if n[1] < -0.5 else 1])
    if hi[1] - lo[1] < 2:                                      # the tied neck of a sack
        return hexc(ROPE if side and y < 20.5 else CANVAS[0 if n[1] > 0.5 else 1])
    if bone == "trader_rugs" and (a == span // 2 or side and _t(hi[1] - y) == 4):
        return hexc(ROPE)
    if n[1] > 0.5:
        return hexc(CANVAS[0])
    return hexc(CANVAS[1 + (y < lo[1] + 3) + (a in (0, span - 1))])


def _painter(coat_name: str):
    coat = _Coat(coat_name)

    def paint(bone: str, p, n):
        lo, hi = _cube(bone, p)
        if bone.startswith(HEAD):
            p, lo, hi = (p[0], p[1] - LIFT, p[2]), (lo[0], lo[1] - LIFT, lo[2]), (hi[0], hi[1] - LIFT, hi[2])
        if bone.startswith("decor_"):
            return _decor(bone, p, n, lo, hi)
        if bone.startswith("trader_"):
            return _wares(bone, p, n, lo, hi)
        if bone.startswith("chest_"):
            return _chest(p, n, lo, hi)
        if bone == "body_fleece":
            return _wool(coat, p, n, (18.5, 14.5, 12), 21)
        if bone == "neck_fleece":
            return _wool(coat, p, n, (28, 21), 31)
        if bone.endswith("_fleece"):
            return _wool(coat, p, n, (12.5, 9.5), 41, 2)
        if bone == "head_tuft":
            return _wool(coat, p, n, (33.6,), 61)
        if bone == "tail":
            return _wool(coat, p, n, (17, 15), 71)
        if bone in ("body", "neck"):
            return _shorn(coat, p, n)
        if bone == "head":
            return _head(coat, p, n)
        if bone == "snout":
            return _snout(coat, p, n)
        if bone == "jaw":
            return hexc("#a8605c") if n[1] > 0.5 else coat.hair(1 if n[1] > -0.5 else 3)
        if bone.startswith("ear_"):
            return _ear(coat, p, n, bone.startswith("ear_tip_"))
        if bone.startswith("foot_"):
            return _foot(coat, p, n, lo)
        return _leg(coat, p, n)
    return paint


# ---------------------------------------------------------------- animation
LEGS = ("leg_front_left", "leg_front_right", "leg_back_left", "leg_back_right")


def _rig():
    return Rig(bones())


def _gait(tracks: dict, period: float, duty: float, stride: float, phases: dict, **step) -> None:
    """Solves all four legs so the planted feet stay where they touch the ground (LivingLlamaEntity's
    ``umrClipGroundSpeed`` is ``ground_speed(stride, duty, period)``)."""
    plant_walk(_rig(), tracks, {leg: (f"{leg}_lower", leg.replace("leg_", "foot_")) for leg in LEGS}, period, duty,
               stride, phases, {leg: 1 if "front" in leg else -1 for leg in LEGS}, trunk="body", steps=20, **step)


def clips() -> dict:
    # ---- idle (6 s): calm breathing, the long neck sways and looks around, the llama chews its cud
    # (lower lip), one ear flicks, the tail twitches
    ip = 6.0
    idle = {"body": {"scale": cycle(3.0, 12, lambda ph: [1 + 0.012 * wave(ph), 1 + 0.006 * wave(ph), 1])},
            "neck": {"rotation": cycle(ip, 12, lambda ph: [2.5 * wave(ph, 0.2), 0, 1.5 * wave(ph)])},
            "head": {"rotation": cycle(ip, 12, lambda ph: [3 * wave(2 * ph), 0, 0])},
            "jaw": {"rotation": kf({0: [0, 0, 0], 1.0: [0, 0, 0], 1.15: [6, 3, 0], 1.3: [1, -3, 0], 1.45: [6, 3, 0],
                                    1.6: [1, -3, 0], 1.75: [6, 3, 0], 1.9: [0, 0, 0], ip: [0, 0, 0]})},
            "ear_left": {"rotation": kf({0: [0, 0, 0], 3.6: [0, 0, 0], 3.68: [-14, 0, -12], 3.8: [4, 0, 3], 3.92: [0, 0, 0], ip: [0, 0, 0]})},
            "ear_right": {"rotation": kf({0: [0, 0, 0], 4.6: [0, 0, 0], 4.66: [-10, 0, 9], 4.78: [3, 0, -2], 4.9: [0, 0, 0], ip: [0, 0, 0]})},
            "tail": {"rotation": kf({0: [0, 0, 0], 2.4: [0, 0, 0], 2.5: [0, 14, 0], 2.62: [0, -10, 0], 2.76: [0, 4, 0], 2.9: [0, 0, 0], ip: [0, 0, 0]})}}

    # ---- walk (0.9 s at rate 1.0): llamas pace, both legs of one side swing together; the body rolls
    # onto the supporting side, the upright neck nods twice per cycle and counter-sways
    wp = 0.9
    walk = {"body": {"rotation": cycle(wp, 16, lambda ph: [0, 0, 2.6 * wave(ph, 0.25)])},
            "neck": {"rotation": cycle(wp, 16, lambda ph: [3 * wave(2 * ph, 0.1), 0, -2.0 * wave(ph, 0.25)])},
            "head": {"rotation": cycle(wp, 16, lambda ph: [-2.5 * wave(2 * ph, 0.1), 0, 0])},
            "ear_left": {"rotation": cycle(wp, 8, lambda ph: [0, 0, -3 * wave(2 * ph, 0.3)])},
            "ear_right": {"rotation": cycle(wp, 8, lambda ph: [0, 0, 3 * wave(2 * ph, 0.3)])},
            "tail": {"rotation": cycle(wp, 8, lambda ph: [0, 7 * wave(ph, 0.4), 0])}}
    _gait(walk, wp, duty=0.6, stride=10.0, fold=42, phases={leg: 0.75 if leg.endswith("_left") else 0.25 for leg in LEGS})

    # ---- run (0.5 s at rate 1.0): when ridden fast or fleeing the llama breaks from its pace into a
    # bounding gallop - hind legs push off together a little apart, the forelegs reach out, the long
    # body rocks nose-up / nose-down and the neck pumps against it to keep the head steady
    rp = 0.5
    run = {"body": {"rotation": cycle(rp, 20, lambda ph: [4.5 * wave(ph, 0.15), 0, 0.8 * wave(ph, 0.4)])},
           "neck": {"rotation": cycle(rp, 20, lambda ph: [10 + 6 * wave(ph, 0.65), 0, 0])},
           "head": {"rotation": cycle(rp, 20, lambda ph: [-9 - 5 * wave(ph, 0.65), 0, 0])},
           "ear_left": {"rotation": cycle(rp, 10, lambda ph: [18, 0, 8 + 3 * wave(ph, 0.3)])},
           "ear_right": {"rotation": cycle(rp, 10, lambda ph: [18, 0, -8 - 3 * wave(ph, 0.3)])},
           "tail": {"rotation": cycle(rp, 10, lambda ph: [-30 + 8 * wave(ph, 0.5), 0, 0])}}
    _gait(run, rp, duty=0.36, stride=13.0, fold=70, hop=1.0, push=22.0,
          phases={"leg_back_left": 0.75, "leg_back_right": 0.67, "leg_front_left": 0.25, "leg_front_right": 0.17})

    # ---- attack = spit (0.8 s; triggered when the spit leaves, LivingLlamaEntity#performRangedAttack):
    # ears flat, the llama rocks back onto its haunches with the neck cocked and the chin up, then stamps a forefoot
    # forward and throws the whole neck after the spit with the lip wide open; it shakes its head and stands proud again
    at = 0.8
    zero = [0, 0, 0]
    spit = {"body": {"rotation": eased({0: zero, 0.08: [-6, 0, 0], 0.16: [6, 0, 0], 0.3: [4, 0, 0], 0.55: [-1, 0, 0], at: zero}),
                     "position": eased({0: zero, 0.08: [0, 0, 1.2], 0.16: [0, -0.5, -1.8], 0.3: [0, -0.3, -1.4], 0.55: zero, at: zero})},
            "neck": {"rotation": eased({0: zero, 0.08: [-24, 0, 0], 0.16: [34, 0, 0], 0.28: [28, 0, 0], 0.52: [-6, 0, 0], at: zero})},
            "head": {"rotation": eased({0: zero, 0.08: [-26, 0, 0], 0.16: [-20, 0, 0], 0.28: [-22, 0, 0], 0.4: [0, 14, 8], 0.5: [2, -12, -7],
                                        0.6: [0, 5, 2], at: zero})},
            "jaw": {"rotation": eased({0: zero, 0.08: [8, 0, 0], 0.15: [40, 0, 0], 0.28: [30, 0, 0], 0.42: zero, at: zero})},
            "ear_left": {"rotation": eased({0: zero, 0.07: [52, 0, 24], 0.45: [44, 0, 20], at: zero})},
            "ear_right": {"rotation": eased({0: zero, 0.07: [52, 0, -24], 0.45: [44, 0, -20], at: zero})},
            "tail": {"rotation": eased({0: zero, 0.12: [-46, 0, 0], 0.26: [-20, 12, 0], 0.4: [-14, -10, 0], at: zero})},
            "leg_front_left": {"rotation": eased({0: zero, 0.08: [-26, 0, 0], 0.16: [-16, 0, 0], 0.4: [-10, 0, 0], 0.6: zero, at: zero})},
            "leg_front_left_lower": {"rotation": eased({0: zero, 0.08: [44, 0, 0], 0.16: [8, 0, 0], 0.4: [8, 0, 0], 0.6: zero, at: zero})},
            "leg_front_right": {"rotation": eased({0: zero, 0.08: [6, 0, 0], 0.16: [-3, 0, 0], 0.6: zero, at: zero})},
            "leg_back_left": {"rotation": eased({0: zero, 0.08: [5, 0, 0], 0.16: [9, 0, 0], 0.4: [5, 0, 0], 0.6: zero, at: zero})},
            "leg_back_right": {"rotation": eased({0: zero, 0.08: [5, 0, 0], 0.16: [12, 0, 0], 0.4: [6, 0, 0], 0.6: zero, at: zero})}}

    # ---- hurt (0.35 s): the whole llama flinches, neck jerks away, ears back
    hurt = {"body": {"rotation": eased({0: [0, 0, 0], 0.07: [-2, 3, 1.5], 0.2: [1, -1.5, -0.5], 0.35: [0, 0, 0]})},
            "neck": {"rotation": eased({0: [0, 0, 0], 0.07: [-10, -10, 0], 0.2: [4, 4, 0], 0.35: [0, 0, 0]})},
            "ear_left": {"rotation": eased({0: [0, 0, 0], 0.07: [30, 0, 12], 0.35: [0, 0, 0]})},
            "ear_right": {"rotation": eased({0: [0, 0, 0], 0.07: [30, 0, -12], 0.35: [0, 0, 0]})},
            "head": {"rotation": eased({0: [0, 0, 0], 0.07: [-8, 0, 4], 0.2: [3, 0, -1], 0.35: [0, 0, 0]})},
            "jaw": {"rotation": eased({0: [0, 0, 0], 0.07: [10, 0, 0], 0.22: [0, 0, 0], 0.35: [0, 0, 0]})},
            "tail": {"rotation": eased({0: [0, 0, 0], 0.07: [-26, 8, 0], 0.22: [-6, -3, 0], 0.35: [0, 0, 0]})}}
    for leg in LEGS:  # all four knees give a little as it flinches, then it stands firm again
        front = "front" in leg
        hurt[f"{leg}_lower"] = {"rotation": eased({0: [0, 0, 0], 0.07: [(1 if front else -1) * 10, 0, 0], 0.2: [0, 0, 0], 0.35: [0, 0, 0]})}

    # ---- death (1.0 s, hold): the forelegs fold first, the llama rolls onto its side, the neck sinks
    d = {0: 0, 0.25: -4, 0.5: 40, 0.72: 90, 0.82: 85, 0.92: 89, 1.0: 88}
    death = {"root": {"rotation": eased({t: [0, 0, r] for t, r in d.items()}, 1),
                      "position": kf({0: [0, 0, 0], 1.0: [0, 0, 0]})},
             "body": {"rotation": eased({0: [0, 0, 0], 0.25: [7, 0, 0], 0.72: [2, 0, 0], 1.0: [2, 0, 0]})},
             "neck": {"rotation": eased({0: [0, 0, 0], 0.2: [-12, 0, 0], 0.6: [30, 0, 0], 0.8: [46, 0, 0], 1.0: [44, 0, 0]})},
             "head": {"rotation": eased({0: [0, 0, 0], 0.2: [-10, 0, 0], 0.8: [12, 0, 0], 1.0: [10, 0, 0]})}}
    for side, s in (("left", 1), ("right", -1)):
        death[f"leg_front_{side}"] = {"rotation": eased({0: [0, 0, 0], 0.25: [-20, 0, 0], 0.6: [-14, 0, s * 4], 1.0: [-18, 0, s * 5]})}
        death[f"leg_front_{side}_lower"] = {"rotation": eased({0: [0, 0, 0], 0.25: [60, 0, 0], 0.7: [34, 0, 0], 1.0: [36, 0, 0]})}
        death[f"leg_back_{side}"] = {"rotation": eased({0: [0, 0, 0], 0.3: [-4, 0, 0], 0.7: [10, 0, s * 3], 1.0: [14, 0, s * 4]})}
        death[f"leg_back_{side}_lower"] = {"rotation": eased({0: [0, 0, 0], 0.7: [-16, 0, 0], 1.0: [-18, 0, 0]})}
    lift_root(_rig(), death, 1.0, skip=("decor_", "chest_", "trader_"))
    death = {**clip(1.0, death), "loop": "hold_on_last_frame"}

    return {"idle": clip(ip, idle, loop=True), "walk": clip(wp, walk, loop=True), "run": clip(rp, run, loop=True),
            "attack": clip(at, spit), "hurt": clip(0.35, hurt), "death": death}


SPEC = {
    "name": "Caravan Llama", "name_de": "Karawanen-Lama", "faction": "Living",
    "summary": "Ersetzt in UMR Core das Vanilla-Lama: Packtier mit 15 Plätzen, mit Teppich reitbar, sammelt Beute ein, "
               "führt eine Karawane an und lässt sich scheren.",
    "abilities": ["Mit Teppich lenkbar, trittsicher im Gebirge", "Packtier: sammelt Gegenstände in die Kiste",
                  "Karawane folgt dem Reiter", "Spucke verlangsamt, schützt den Besitzer", "Scherbar: Wolle wächst nach"],
    "sounds": ["llama/ambient", "llama/hurt", "llama/death", "llama/spit"], "triggers": [],
    "bones": bones, "clips": clips, "scale": 1.0, "bounds": (2.5, 2.5),
    "density": D,
    "materials": [("*", surface_material(_painter("creamy")))],
    "texture_variants": {f"_{name}": [("*", surface_material(_painter(name)))] for name in ("white", "brown", "gray")},
    "post_geo": finish, "details": light(skip=("decor_", "chest_", "trader_")),
    "form_check": {"trunk": ["body"], "neck": "neck", "paws": "foot_",
                   "joints": {f"leg_{k}_{s}": (f"leg_{k}_{s}_lower", f"foot_{k}_{s}")
                              for k in ("front", "back") for s in ("left", "right")}},
}
