"""Polar bear built from nothing (2026-12-15), to compare against living_polar_bear.

Momik asked for a clean-sheet bear: model and texture are new here, nothing is copied from the
current build; only the clip choreography (FK gait, rear-up, charge) is reused, because the entity
plays the same clip names at the same ground speeds.

Shape (Ursus maritimus): a long, pear-shaped body whose rump stands higher than the shoulders, no
grizzly hump; a long neck that leaves the chest low and slopes up to a small, flat, wedge-shaped
head; a long "Roman" muzzle without a stop, a black nose leather, small round ears set low on the
sides of the skull; thick columnar forelegs on huge snowshoe paws, hind legs with heavy thighs and
"trousers" of long hair; a short tail.
Every mass is a rounded block (``_rb``): a full-width band, a narrower full-height band and a back
ridge, so each cross-section steps round in 1 px instead of a crate corner, in all three views.

Texture (2 texels per px), painted from scratch: value by height (sunlit back, cream flanks, a warm
yellow stain low on the legs and belly, warm-grey underside), soft fur clumps that follow the hair
(down the sides, back along the top), short hair without clumps on the head, black skin only at the
nose, lips and eye rims. Contact shadow from the cubes on top. Faces -Z, left = +X.
"""
from __future__ import annotations

import math

from contact_shadow import contact_shadow
from mobs import living_polar_bear as _clips_src
from mobs._fk_gait import Rig
from mobs._neu import fix_zfight
from surface import hash01, hexc, surface_material
from umr_mob import Bone, box, mirror

D = 2

# ---------------------------------------------------------------- palette (from scratch)
# coat ramp light -> dark; the yellow stain and the cool underside are separate accents
RAMP = ["#fdfbf3", "#f3eedd", "#e5d9bb", "#d0c19e", "#b3a993", "#9196a2", "#727785"]  # warm cream lights, cool blue-grey shadows
STAIN = "#c9b98c"
NOSE, NOSE_HI, NOSTRIL, LIP = "#1c1c1f", "#55575d", "#050506", "#2e2c2d"
EYE, GLINT, RIM = "#0c0c0d", "#cfd3d6", "#5d5852"
CLAW, PAD, PAD_HI, EAR_IN = "#3d3832", "#1f1f22", "#3a3a3e", "#a59f94"


def _rb(xh: float, y0: float, y1: float, z0: float, z1: float, ridge: bool = True) -> list:
    """Rounded block, centred on x: full-width band (1 px off top and bottom), a band 1 px narrower
    each side over the full height (half a pixel short at both ends, so no end faces coincide), and
    an optional back ridge one more pixel in and up."""
    w, h, ln = 2 * xh, y1 - y0, z1 - z0
    # the inner band is shrunk by 0.05 px: where two blocks meet, its faces never lie in another's plane
    cubes = [box(-xh, y0 + 1, z0, w, h - 2, ln), box(-xh + 1, y0, z0 + 0.5, w - 2, h, ln - 1, inflate=-0.05)]
    if ridge and w >= 8 and ln >= 6:
        cubes.append(box(-xh + 2.5, y1, z0 + 2, w - 5, 1, ln - 4))
    return cubes


def _paw(zc: float, z_toe: float, z_heel: float) -> list:
    """Snowshoe paw for the left leg (centre x 4): broad palm, four toes in a fan whose middle two
    reach furthest, a fur cuff round the ankle wider than the leg."""
    return [box(0.5, 0, z_toe + 1.5, 7, 2.5, z_heel - z_toe - 1.5),
            box(0.5, 0, z_toe + 0.5, 1.5, 1.5, 1), box(2, 0, z_toe, 2, 1.5, 1.5),
            box(4, 0, z_toe, 2, 1.5, 1.5), box(6, 0, z_toe + 0.5, 1.5, 1.5, 1),
            box(1, 2.5, zc - 2.5, 6, 1.5, 5)]


FRONT_Z, BACK_Z = -8.0, 7.5


def _legs(lx, fz, bz, hip, knee, w_front=6, w_back=6, thick=0, trousers=True) -> list:
    """Left legs: upper column (with an inner band), shoulder/thigh mass, lower leg, snowshoe paw."""
    out = []
    for label, parent, zc in (("front", "body", fz), ("back", "hips", bz)):
        upper = f"leg_{label}_left"
        w = (w_front if label == "front" else w_back) + thick
        d = (5 if label == "front" else 6) + thick
        x0 = lx - w / 2
        h = hip + 1 - (knee - 0.5)
        ub = [box(x0, knee - 0.5, zc - d / 2, w, h, d),
              box(x0 + 0.5, knee, zc - d / 2 - 0.5, w - 1, h - 1, d + 1, inflate=-0.05)]
        mass = (box(x0 + w, knee + 3.5, zc - d / 2 - 1.5, 1.5, 7, d + 1.5) if label == "front"
                else box(x0 + w, knee + 3.5, zc - d / 2 - 1, 1, 8.5, d + 2.5))
        lw, ld = 5 + thick / 2, 4.5 + thick / 2
        lower = [box(lx - lw / 2, 2, zc - ld / 2, lw, knee + 0.5 - 2, ld),
                 box(lx - lw / 2 + 0.5, 3, zc - ld / 2 - 0.5, lw - 1, max(1.0, knee - 4.5), ld + 1)]
        o = lx - 4
        paw = [box(0.5 + o, 0, zc - 2.5, 7, 2.5, 6) if label == "front" else box(0.5 + o, 0, zc - 3, 7, 2.5, 7),
               box(0.5 + o, 0, zc - 3.5, 1.5, 1.5, 1), box(2 + o, 0, zc - 4, 2, 1.5, 1.5),
               box(4 + o, 0, zc - 4, 2, 1.5, 1.5), box(6 + o, 0, zc - 3.5, 1.5, 1.5, 1),
               box(1 + o, 2.5, zc - 2.5, 6, 1.5, 5)]
        if label == "back":
            paw = [box(0.5 + o, 0, zc - 3.5, 7, 2.5, 7)] + [box(c[0][0], c[0][1], c[0][2] - 0.5, *c[1]) for c in paw[1:5]] + [paw[5]]
        out += [Bone(upper, parent, (lx, hip, zc), cubes=ub),
                Bone(f"{'shoulder' if label == 'front' else 'thigh'}_left", upper, (lx, hip, zc), cubes=[mass]),
                Bone(f"{upper}_lower", upper, (lx, knee, zc), cubes=lower),
                Bone(f"paw_{label}_left", f"{upper}_lower", (lx, 2, zc), cubes=paw)]
        if label == "back" and trousers:
            out.append(Bone(f"{upper}_layer", upper, (lx, hip, zc), cubes=[box(x0, knee - 0.5, zc - d / 2, w + 0.5, h, d, inflate=0.4)]))
    return out


def bones(style: str = "a") -> list[Bone]:
    if style == "a":
        return _bones_a()
    if style == "b":       # Minecraft style: long level back, square head on a short neck, column legs
        core = [
            Bone("root", None, (0, 0, 0)),
            Bone("body", "root", (0, 15, 6), cubes=[box(-7, 9, -14, 14, 10, 17), box(-6, 19, -13, 12, 1, 15)]),
            Bone("hips", "body", (0, 15, 6), cubes=[box(-6.5, 9.5, 3, 13, 9.5, 10), box(-5.5, 19, 3.5, 11, 1, 8.5)]),
            Bone("body_layer", "body", (0, 15, 6), cubes=[box(-7, 9, -12, 14, 2, 14, inflate=0.4)]),
            Bone("neck", "body", (0, 16, -12), rotation=(8, 0, 0), cubes=[box(-4.5, 11, -17, 9, 8, 5), box(-4, 11.5, -19, 8, 7, 2.5)]),
            Bone("head", "neck", (0, 15, -18.5), rotation=(-8, 0, 0), cubes=[box(-4, 12, -25.5, 8, 7, 7)]),
            Bone("snout", "head", (0, 15, -25.5), cubes=[box(-2.5, 12.5, -29.5, 5, 3.5, 4)]),
            Bone("jaw", "head", (0, 13, -25), cubes=[box(-2, 11.5, -29, 4, 1, 3.5)]),
            Bone("tail", "hips", (0, 18, 13), rotation=(-30, 0, 0), cubes=[box(-1.5, 16.5, 12.5, 3, 2.5, 2)]),
        ]
        left = [Bone("ear_left", "head", (3, 19, -22), cubes=[box(2.5, 18.5, -22.5, 2, 2, 1)])]
        left += _legs(4, -9, 8.5, 15, 6.5, trousers=False)
    else:                  # character: a big fluffy head with a ruff, a round body, short stocky legs
        core = [
            Bone("root", None, (0, 0, 0)),
            Bone("body", "root", (0, 14, 5), cubes=_rb(7.5, 7.5, 18.5, -12, -1) + _rb(8, 7, 18, -4, 4, ridge=False)),
            Bone("hips", "body", (0, 14, 5), cubes=_rb(7.5, 8, 18, 3, 11.5)),
            Bone("body_layer", "body", (0, 14, 5), cubes=[box(-7.5, 7, -10, 15, 3, 16, inflate=0.4)]),
            Bone("neck", "body", (0, 15, -11), rotation=(10, 0, 0), cubes=_rb(5.5, 9.5, 18.5, -16, -9, ridge=False)),
            Bone("head", "neck", (0, 15, -16), rotation=(-10, 0, 0),
                 cubes=_rb(5.5, 11, 21, -26, -16, ridge=False) + [box(-7, 11.5, -22, 14, 5.5, 4),
                                                                 box(-3.5, 21, -24, 7, 1, 6)]),
            Bone("snout", "head", (0, 14, -26), rotation=(4, 0, 0),
                 cubes=[box(-2.5, 11.5, -29.5, 5, 3.5, 3.5), box(-1.5, 15, -28.5, 3, 1, 2.5)]),
            Bone("jaw", "head", (0, 12, -24.5), cubes=[box(-2, 10.5, -28.5, 4, 1.5, 4)]),
            Bone("tail", "hips", (0, 17, 11.5), rotation=(-30, 0, 0), cubes=[box(-2, 15, 11, 4, 3, 2.5)]),
        ]
        left = [Bone("ear_left", "head", (4.5, 21, -20), rotation=(0, 0, -10), cubes=[box(3.5, 20.5, -20.5, 3, 3, 1.5)])]
        left += _legs(4.25, -7, 6.5, 13.5, 5.5, thick=1)
    return fix_zfight(core + left + mirror(left))


def _bones_a() -> list[Bone]:
    core = [
        Bone("root", None, (0, 0, 0)),
        # chest low and deep between the forelegs, barrel behind it rising to the high rump
        Bone("body", "root", (0, 15, 6), cubes=_rb(6.5, 9.5, 18.5, -14, -1) + _rb(7, 10, 19, -4, 5, ridge=False)
             + [box(-4.5, 19, -3, 9, 1, 7)]),
        Bone("hips", "body", (0, 15, 6), cubes=_rb(7.5, 11, 20, 3, 13.5)),
        # long shaggy hair under the belly (overlay, only the hanging hem is painted)
        Bone("body_layer", "body", (0, 15, 6), cubes=[box(-6.5, 9.5, -12, 13, 3, 16, inflate=0.4)]),
        # neck: thick where it leaves the chest, slimmer towards the head, sloping down
        Bone("neck", "body", (0, 16, -12), rotation=(16, 0, 0),
             cubes=_rb(5, 10.5, 18.5, -17, -9, ridge=False) + _rb(4, 11.5, 18, -22.5, -15.5, ridge=False)),
        # small flat skull, jowls wider at the back, a low brow
        Bone("head", "neck", (0, 15, -22), rotation=(-16, 0, 0),
             cubes=_rb(3.5, 12.5, 18.5, -28, -21, ridge=False) + [box(-4.5, 13, -24.5, 9, 3.5, 3),
                                                                 box(-2.5, 18.5, -26.5, 5, 1, 4.5)]),
        # long muzzle with no stop, a touch of Roman nose (tips down), the nose leather on its tip
        Bone("snout", "head", (0, 15, -28), rotation=(9, 0, 0),
             cubes=[box(-2.5, 13, -34, 5, 3, 6.5), box(-2, 16, -33.5, 4, 1, 5.5)]),
        Bone("jaw", "head", (0, 13, -27), cubes=[box(-2, 11.5, -33, 4, 1.5, 6)]),
        Bone("tail", "hips", (0, 19, 13), rotation=(-30, 0, 0), cubes=[box(-1.5, 17, 12.5, 3, 2.5, 2)]),
    ]
    left = [Bone("ear_left", "head", (3.5, 18.5, -23), cubes=[box(2.5, 18, -23.5, 2, 2, 1)])]
    for label, parent, zc in (("front", "body", FRONT_Z), ("back", "hips", BACK_Z)):
        upper = f"leg_{label}_left"
        if label == "front":
            ub = [box(1, 6, zc - 2.5, 6, 10, 5), box(1.5, 6.5, zc - 3, 5, 9, 6, inflate=-0.05)]
            mass = box(6, 10, zc - 4.5, 1.5, 7, 6.5)                   # shoulder over the foreleg
            paw = _paw(zc, zc - 4, zc + 3)
        else:
            ub = [box(0.5, 6, zc - 3, 6, 10, 6), box(1, 6.5, zc - 3.5, 6, 9, 7, inflate=-0.05)]
            mass = box(7, 10, zc - 4, 1, 8.5, 8.5)                   # heavy thigh
            paw = _paw(zc, zc - 4.5, zc + 3.5)
        lower = [box(1.25, 2, zc - 2.25, 5, 6, 4.5), box(1.75, 3, zc - 2.75, 4, 4.5, 5.5)]
        left += [Bone(upper, parent, (4, 15, zc), cubes=ub),
                 Bone(f"{'shoulder' if label == 'front' else 'thigh'}_left", upper, (4, 15, zc), cubes=[mass]),
                 Bone(f"{upper}_lower", upper, (4, 6.5, zc), cubes=lower),
                 Bone(f"paw_{label}_left", f"{upper}_lower", (4, 2, zc), cubes=paw)]
        if label == "back":   # the long "trousers" on the back of the hind leg (overlay)
            left.append(Bone(f"{upper}_layer", upper, (4, 15, zc), cubes=[box(0.5, 6, zc - 3, 6.5, 10, 6, inflate=0.4)]))
    return core + left + mirror(left)


# ---------------------------------------------------------------- texture
_BOX: dict[str, dict] = {}
_STYLE = "a"


def _cube(bone: str, p):
    if _STYLE not in _BOX:
        _BOX[_STYLE] = {b.name: [(o, tuple(o[i] + s[i] for i in range(3))) for o, s, *_ in b.cubes]
                        for b in bones(_STYLE)}
    boxes = _BOX[_STYLE][bone]
    for lo, hi in boxes:
        if all(lo[i] - 1e-4 <= p[i] <= hi[i] + 1e-4 for i in range(3)):
            return lo, hi
    return boxes[0]


def _t(v: float) -> int:
    return math.floor(v * D + 1e-6)


def _c(i: int) -> tuple:
    return hexc(RAMP[max(0, min(len(RAMP) - 1, i))])


def _clump(a: int, b: int, salt: int, cw: int = 3, ch: int = 5) -> int:
    """Hair strands along the flow (b grows against it): sparse streaks one texel wide and 2-5 long,
    a shade darker where hair parts, a lighter guard hair at the root of some. Columns ``cw`` apart
    with jitter, rows of length ``ch`` shifted per column, so no horizontal dashes line up.
    Returns -1, 0 or +1."""
    col = a // cw
    if a - col * cw != int(hash01(col, salt, 1) * cw):
        return 0
    off = int(hash01(col, salt, 2) * ch)
    row = (b + off) // ch
    if hash01(col, row, salt, 3) < 0.45:
        return 0
    k = (b + off) - row * ch                  # 0 = tip .. ch-1 = root
    length = 2 + int(hash01(col, row, salt, 4) * (ch - 2))
    if k < length:
        return 1
    if k == length and hash01(col, row, salt, 6) < 0.5:
        return -1
    return 0


def _side_tone(y: float, a: int = 0) -> int:
    """Value by height on the flanks and legs: sunlit back, coat, cream, then the stained lower legs.
    The borders are ragged per texel column ``a`` (hair hangs over them), never a ruled line."""
    y = y + (hash01(a, 7, 9) - 0.5) * 1.6
    return 1 if y >= 17.5 else 2 if y >= 14 else 3 if y >= 9.5 else 4


def _fur(p, n, salt: int, base_shift: int = 0, flow: str = "down") -> tuple:
    x, y, z = p
    if _STYLE == "b":                     # Minecraft style: calm fields, a few 1-texel hair marks
        if n[1] > 0:
            return _c(0 if y >= 18.9 else 1)
        if n[1] < 0:
            return _c(5)
        a = _t(z) if n[0] != 0 else _t(x)
        return _c((1 if y >= 15 else 2 if y >= 9 else 3) + (1 if hash01(a, _t(y), salt) < 0.1 else 0))
    if n[1] > 0:
        c = _clump(_t(x), -_t(z), salt, 4, 6)     # on the back the hair runs to the tail
        ledge = 0 if y >= 19.4 else 1 if y >= 17 else 2   # lower steps of the rounding turn away
        return _c(ledge + max(0, c) + base_shift)
    if n[1] < 0:
        return _c(5 if abs(x) > 3 else 6)
    a = _t(z) if n[0] != 0 else _t(x)
    i = _side_tone(y, a) + base_shift
    return _c(i + _clump(a, _t(y), salt, 3, 6))


def _head(bone: str, p, n, lo, hi) -> tuple:
    """Short hair, no tufts; face features as exact texels."""
    x, y, z = p
    ax = abs(x)
    if bone == "snout":
        if n[2] < 0 and y > 14.5 and ax < 1.1:    # nose leather on the tip, nostrils at its sides
            if _t(y) == _t(14.6) and _t(ax) == _t(0.6):
                return hexc(NOSTRIL)
            return hexc(NOSE_HI) if _t(y) == _t(15.9) and x > 0 and _t(ax) == 1 else hexc(NOSE)
        if n[1] > 0 and z < -33 and ax < 1.1:
            return hexc(NOSE)
        if n[1] < 0:
            return hexc(LIP) if ax > 1.5 else _c(4)
        if n[0] != 0 and _t(y) == _t(13):        # lip line along the bottom edge
            return hexc(LIP)
        return _c(0 if n[1] > 0 else 2 if y > 15 else 3)
    if bone == "jaw":
        if n[1] > 0:
            return hexc("#4a2e30")
        if n[2] < 0 or (n[0] != 0 and _t(y) == _t(12.9)):
            return hexc(LIP) if n[2] >= 0 else _c(3)
        return _c(4 if n[1] < 0 else 3)
    if bone.startswith("ear_"):
        if n[2] < 0:
            r = _t(hi[1]) - 1 - _t(y)
            c = _t(ax) - _t(lo[0] if x > 0 else -hi[0])
            return hexc(EAR_IN) if 1 <= r <= 2 and 1 <= c <= 2 else _c(2)
        return _c(1 if n[1] > 0 else 2)
    # skull and jowls
    if n[1] > 0:
        return _c(0 if y > 18.6 else 1)
    if n[1] < 0:
        return _c(5)
    if n[2] < 0 and lo[2] <= {"a": -27.9, "b": -25.4, "c": -25.9}[_STYLE]:               # face: eyes high on the front, wide apart
        row, col = _t(y), _t(ax)
        if row in (_t(16.6), _t(17.1)) and col in (_t(2.6), _t(3.1)):   # small dark eye beside the muzzle
            if row == _t(17.1) and col == _t(2.6):
                return hexc(GLINT)
            return hexc(EYE)
        if row == _t(16.1) and col in (_t(2.6), _t(3.1)):
            return hexc(RIM)                                              # dark lower lid
        return _c(1 if y > 16 else 2)
    if n[2] > 0:
        return _c(2)
    return _c(1 if y > 17 else 2 if y > 14.5 else 3)


def _paw_paint(bone: str, p, n, lo, hi) -> tuple:
    x, y, z = p
    if lo[1] >= 2.4:                                     # fur cuff, long hair over the paw
        if n[1] != 0:
            return _c(3)
        a = _t(z) if n[0] != 0 else _t(x)
        return _c(4 if _t(y) == _t(2.5) and hash01(a, 91, 2) < 0.5 else 3)
    toe = hi[1] - lo[1] < 2
    if n[1] < 0:
        if toe:
            return hexc(PAD)
        ax = abs(x) - 4
        return hexc(PAD) if abs(ax) < 2.6 and lo[2] + 1 < z < hi[2] - 1 else hexc(PAD_HI)
    if toe:
        if n[2] < 0:
            return hexc(CLAW) if _t(y) == 0 else _c(3)
        if n[1] > 0:
            return _c(2)
        return _c(5)                                     # the gaps between the toes
    if n[1] > 0:
        return _c(2 if z > lo[2] + 1 else 3)
    return _c(4 if _t(y) <= 1 else 3)


def _layer(bone: str, p, n, lo, hi):
    """Overlay hair: a ragged hem of long locks hanging below the belly and on the hind trousers."""
    x, y, z = p
    if n[1] != 0:
        return None
    a = _t(z) if n[0] != 0 else _t(x)
    up = _t(y) - _t(lo[1])
    if bone == "body_layer":
        length = 2 + int(hash01(a, 61, 1) * 4)
        if up < length:
            return _c(4 if up == 0 else 3)
        return None
    # trousers: on the back face and the back half of the sides, long hair down to the hock
    if n[2] > 0 or (n[0] != 0 and z > (lo[2] + hi[2]) / 2):
        if up >= int(hash01(a, 63, 1) * 3):
            return _c(_side_tone(y) + (1 if hash01(a, _t(y) // 3, 64) < 0.25 else 0))
    return None


def _paint(bone: str, p, n):
    lo, hi = _cube(bone, p)
    if bone.endswith("_layer"):
        return _layer(bone, p, n, lo, hi)
    if bone in ("head", "snout", "jaw") or bone.startswith("ear_"):
        return _head(bone, p, n, lo, hi)
    if bone.startswith("paw_"):
        return _paw_paint(bone, p, n, lo, hi)
    if bone == "tail":
        return _c(1 if n[1] > 0 else 3)
    if bone == "neck":
        return _fur(p, n, 31)
    if bone.startswith(("shoulder", "thigh")):
        return _fur(p, n, 41 if bone.startswith("thigh") else 43)
    if bone.startswith("leg_"):
        return _fur(p, n, 51 if "back" in bone else 53)
    if bone == "hips":
        if n[2] > 0:                                  # rump: hair parting round the tail
            return _c(_side_tone(p[1]) + _clump(_t(p[0]), _t(p[1]), 23, 2, 6))
        return _fur(p, n, 21)
    return _fur(p, n, 11)


# ---------------------------------------------------------------- animation
# Same choreography and ground speeds as living_polar_bear (the entity plays these clip names at
# fixed sole speeds): the clips are solved again on this skeleton with forward kinematics.
def _sole(side: str, kind: str):
    x = 4.0 if side == "left" else -4.0
    z0 = FRONT_Z - 4 if kind == "front" else BACK_Z - 4.5
    return (x, 0, z0), (x, 0, z0 + 7)


LEGS = {f"leg_{k}_{s}": (f"leg_{k}_{s}_lower", f"paw_{k}_{s}") + _sole(s, k)
        for k in ("front", "back") for s in ("left", "right")}


def _legs_table(style: str) -> dict:
    if style == "a":
        return LEGS
    out, by = {}, {b.name: b for b in bones(style)}
    for k in ("front", "back"):
        for sd in ("left", "right"):
            palm = by[f"paw_{k}_{sd}"].cubes[0]
            x = palm[0][0] + palm[1][0] / 2
            out[f"leg_{k}_{sd}"] = (f"leg_{k}_{sd}_lower", f"paw_{k}_{sd}", (x, 0, palm[0][2] - 1.5),
                                    (x, 0, palm[0][2] + palm[1][2]))
    return out


def clips(style: str = "a") -> dict:
    saved = (_clips_src._RIG, _clips_src.LEGS)
    _clips_src._RIG, _clips_src.LEGS = Rig(bones(style)), _legs_table(style)
    try:
        out = _clips_src.clips()
    finally:
        _clips_src._RIG, _clips_src.LEGS = saved
    return out


def _painter(style: str):
    def paint(bone, p, n):
        global _STYLE
        _STYLE = style
        return _paint(bone, p, n)
    return paint


def make_spec(style: str) -> dict:
    label = {"a": "naturgetreu", "b": "Minecraft-Stil", "c": "Charakter"}[style]
    return {
        "name": f"Polar Bear ({style.upper()})", "name_de": f"Eisbär {style.upper()} ({label})", "faction": "Living",
        "summary": f"Vergleichsmodell: Eisbär von null, Fassung {style.upper()} ({label}).", "abilities": [],
        "sounds": [], "triggers": ["charge"],
        "bones": lambda: bones(style), "clips": lambda: clips(style), "scale": 1.0, "bounds": (3, 2.5), "density": D,
        "animation_prefix": "living_polar_bear",
        "min_contrast": (55, "white fur: vanilla polarbear.png itself measures p5-p95 = 32.9"),
        "materials": [("*", surface_material(_painter(style)))],
        "contact_shadow": {"radius": 4.0},
        "form_check": {"trunk": ["hips"], **({"neck": "neck"} if style != "c" else {}), "paws": "paw_",
                       "joints": {f"leg_{k}_{s}": (f"leg_{k}_{s}_lower", f"paw_{k}_{s}")
                                  for k in ("front", "back") for s in ("left", "right")},
                       **({"masses": {"leg_front_left": "body", "leg_front_right": "body",
                                      "leg_back_left": "hips", "leg_back_right": "hips"}} if style == "a" else {})},
    }


SPEC = make_spec("a")
