"""Caravan Llama (Karawanen-Lama), the UMR Core replacement of the vanilla llama.

Natural reference (Lama glama): a long upright neck on a deep, level back, a small wedge head with a
split upper lip and big dark eyes with lashes, long banana-shaped ears that curve inwards at the
tip, slim legs with a woolly "trouser" on the upper leg, two-toed padded feet with dark nails, a
short tail carried a little raised. The fleece is long and crimped on the body, the lower neck and
the upper legs; face, ears and lower legs are short-haired.

Build: body, neck, head with a muzzle and a small lower lip, ears tilted out, a woolly crown tuft;
the fleece is a separate inflated overlay (``*_fleece`` bones) that the renderer hides once the
llama is shorn, so the shorn coat underneath is painted as short clipped fur with shear lines.
Pack gear: two wooden pack chests on the flanks (shown only with a chest) and a caravan blanket
(``decor_*``) painted in greys; the renderer hides it in the base pass and draws it again tinted
with the carpet colour. Coat variants follow vanilla's four llama colours (creamy base texture,
``_white``, ``_brown``, ``_gray``). Texture at 2 texels per model pixel, painted by rules (light from
above, rows of crimped wool locks, ragged fleece hem), no per-texel noise. Faces -Z, left = +X.
Hitbox 0.90 x 1.87.
"""
from __future__ import annotations

import math

from contact_shadow import contact_shadow
from surface import hash01, hexc, surface_material
from mobs._fk_gait import eased, lift_root
from mobs._fk_gait import Rig
from umr_mob import Bone, box, clip, cycle, kf, mirror, wave

D = 2  # texels per model pixel

# coat ramps, light -> dark: guard-hair light, light, coat, shade, dark, deep
COATS = {
    "creamy": ["#f7eed8", "#e9dab7", "#d8c399", "#bea47a", "#957c58", "#6b573c"],
    "white": ["#ffffff", "#f3f1ea", "#e3e0d6", "#cbc6b9", "#a7a194", "#7f796e"],
    "brown": ["#bd9268", "#a0724b", "#85593a", "#6a452c", "#50331f", "#372315"],
    "gray": ["#c4beb6", "#a8a29a", "#8d867e", "#736c65", "#59534d", "#403b36"],
}
EYE, EYE_HI, LASH, NOSE, LIP = "#0d0b0a", "#e9e4da", "#1c1814", "#2a221c", "#3a2e26"
PAD, NAIL = "#3b332c", "#1d1915"
WOOD = ["#b48a55", "#9c7644", "#7f5d33", "#5e4223", "#3f2b16"]
IRON = ["#e2e2e2", "#b9b9b9", "#8a8a8a", "#5d5d5d"]
# caravan blanket in greys, the renderer multiplies it with the carpet colour
WOOL = ["#ffffff", "#ececec", "#d2d2d2", "#a9a9a9", "#7a7a7a", "#4e4e4e"]


# ---------------------------------------------------------------- model
def bones() -> list[Bone]:
    core = [
        Bone("root", None, (0, 0, 0)),
        # rounded back (2026-12-15): a cap inset by a pixel on top of the body and of its fleece, so
        # the long top edges read as a round back instead of a crate
        Bone("body", "root", (0, 15, 0), cubes=[box(-5.5, 12, -9, 11, 8, 18), box(-4.5, 20, -8.5, 9, 1, 17)]),
        Bone("body_fleece", "body", (0, 15, 0), cubes=[box(-4.5, 20, -8.5, 9, 1, 17, inflate=0.75),
                                                      box(-5.5, 12, -9, 11, 8, 18, inflate=0.75)]),
        # the neck is thick where it leaves the chest and slims towards the head
        Bone("neck", "body", (0, 20, -7.5), cubes=[box(-2.5, 17, -10, 5, 13, 5), box(-3, 17.5, -10.5, 6, 5, 6)]),
        Bone("neck_fleece", "neck", (0, 20, -7.5), cubes=[box(-3, 17.5, -10.5, 6, 5, 6, inflate=0.6),
                                                         box(-2.5, 17, -10, 5, 9, 5, inflate=0.6)]),
        # cheek block below, a narrower crown stepped in on top (like the polar bear's head)
        Bone("head", "neck", (0, 29, -7.5), cubes=[box(-3, 28, -11.5, 6, 4, 6), box(-2.5, 32, -11, 5, 1.5, 5)]),
        Bone("head_tuft", "head", (0, 33.5, -8), cubes=[box(-2, 33.5, -10, 4, 1, 4)]),
        Bone("snout", "head", (0, 29.5, -11.5), cubes=[box(-2, 28, -15, 4, 3, 3.5)]),
        Bone("jaw", "head", (0, 28, -11), cubes=[box(-1.5, 27, -14.5, 3, 1, 4)]),
        Bone("tail", "body", (0, 19.5, 9), rotation=(-18, 0, 0), cubes=[box(-1.5, 15.5, 9, 3, 5, 2)]),
        # caravan blanket (tinted pass) and its collar
        Bone("decor_top", "body", (0, 22, 0), cubes=[box(-6.5, 21.8, -8.5, 13, 1, 15)]),
        Bone("decor_collar", "neck", (0, 22, -7.5), cubes=[box(-4, 21, -11.5, 8, 2, 8)]),
    ]
    left = [
        # banana ears: an upright base and a tip that curves back in
        Bone("ear_left", "head", (2, 33, -7.5), rotation=(0, 0, -12), cubes=[box(1, 33, -8, 2, 3, 1)]),
        Bone("ear_tip_left", "ear_left", (2, 36, -7.5), rotation=(0, 0, 22), cubes=[box(1, 36, -8, 2, 2, 1)]),
        Bone("chest_left", "body", (8, 16, 3), cubes=[box(6.5, 12.5, -1, 3, 7, 8)]),
        Bone("decor_flap_left", "body", (6.8, 21, -4.75), cubes=[box(6.3, 15, -8, 1, 7, 6.5)]),
        Bone("decor_band_left", "body", (6.8, 21, 2.25), cubes=[box(6.3, 20, -1.5, 1, 2, 7.5)]),
    ]
    for label, zc in (("front", -6.5), ("back", 6.5)):
        leg = f"leg_{label}_left"
        left += [
            Bone(leg, "body", (3, 13, zc), cubes=[box(1.5, 6, zc - 1.5, 3, 8, 3)]),
            Bone(f"{leg}_fleece", leg, (3, 13, zc), cubes=[box(1.5, 9, zc - 1.5, 3, 5, 3, inflate=0.6)]),
            # slimmer cannon bone, 1.5 px up into the thigh and 1 px into the foot: the knee stays shut
            Bone(f"{leg}_lower", leg, (3, 6, zc), cubes=[box(1.75, 1, zc - 1.25, 2.5, 6.5, 2.5)]),
            # padded two-toed foot: a soft heel pad under the pastern and two toes that reach a pixel
            # forward, each with its own dark nail (the cleft between them is painted)
            Bone(f"foot_{label}_left", f"{leg}_lower", (3, 1, zc),
                 cubes=[box(1.5, 0, zc - 1, 3, 2, 2.5),
                        box(1.25, 0, zc - 3, 1.75, 1.5, 2), box(3, 0, zc - 3, 1.75, 1.5, 2)]),
        ]
    return core + left + mirror(left)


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
class _Coat:
    def __init__(self, ramp: list[str]) -> None:
        self.ramp = ramp

    def tone(self, i: int):
        return hexc(self.ramp[max(0, min(len(self.ramp) - 1, i))])


def _crimp(a: int, b: int, salt: int, cw: int = 5, ch: int = 4) -> str | None:
    """Crimped wool: rows of small round curls - a light crest on top, a short soft shadow curving
    under one side - every other row shifted half a curl, each curl nudged by up to a texel so the
    rows never line up into bricks. A few cells stay calm. Deterministic, no noise."""
    rb0 = b // ch
    for rb in (rb0, rb0 - 1):
        shift = cw // 2 if rb % 2 else 0
        ca0 = (a - shift) // cw
        for ca in (ca0, ca0 - 1):
            if hash01(ca, rb, salt) > 0.78:
                continue
            ja = int(hash01(ca, rb, salt, 3) * 2)
            jb = int(hash01(ca, rb, salt, 4) * 2)
            da, db = a - (ca * cw + shift + ja), b - (rb * ch + jb)
            if db == 2 and da in (1, 2):
                return "light"   # crest of the curl
            if (db == 0 and da in (2, 3)) or (db == 1 and da == 3):
                return "dark"    # the shadow curving round under the curl
    return None


def _lock(a: int, b: int, salt: int, lw: int = 3, lh: int = 6) -> str | None:
    """Combed fleece (Momik 2026-12-15: the crimp blots read as dirt): hanging locks 3 texels wide,
    a light crest down the middle of each lock's upper half, a dark parting between neighbours that
    stops where the lock ends, rows of locks staggered by a hash so no brick grid forms."""
    band = b // lh
    off = int(hash01(band, salt, 7) * lw)
    col = (a + off) // lw
    da = (a + off) % lw
    start = band * lh + int(hash01(col, band, salt, 8) * 2)
    db = b - start            # 0 at the bottom of this lock .. lh-1 at its top
    if db < 0:
        return "dark"         # the tip of the lock above hangs over: shadow under it
    if da == lw - 1 and db >= 1:
        return "dark" if hash01(col, band, salt, 9) > 0.25 else None
    if da == 1 and db >= lh // 2:
        return "light"
    return None


def _fleece_side(coat: _Coat, p, n, lo, hi, salt: int, hem: bool = True):
    """Side of a fleece overlay: tone bands lit from above, crimped locks, a ragged hem."""
    x, y, z = p
    a = _t(z) if n[0] != 0 else _t(x)
    b = _t(y)
    rows = max(1, _t(hi[1]) - _t(lo[1]))
    from_bottom = _t(y) - _t(lo[1])
    if hem and from_bottom == 0 and hash01(a, salt, 5) < 0.45:
        return None  # ragged hem: some locks end a texel higher
    f = 1.0 - from_bottom / rows  # 0 top .. 1 bottom
    base = 1 if f < 0.3 else 2 if f < 0.75 else 3
    c = _lock(a, b, salt)
    if c == "dark":
        return coat.tone(base + 1)
    if c == "light":
        return coat.tone(base - 1)
    return coat.tone(base)


def _fleece_top(coat: _Coat, p, salt: int):
    x, _, z = p
    c = _crimp(_t(x), _t(z), salt, 4, 4)
    return coat.tone(0 if c == "light" else 2 if c == "dark" else 1)


def _shorn(coat: _Coat, p, n):
    """Clipped coat under the fleece: smooth, a shade darker, faint shear lines."""
    x, y, z = p
    if n[1] > 0:
        if y < 20.5:
            return coat.tone(3)  # ledge beside the back cap turns away from the light
        return coat.tone(2 if _t(z) % 4 else 3)
    if n[1] < 0:
        return coat.tone(4)
    row = _t(y)
    return coat.tone(3 if row % 5 == 0 else 2) if row > _t(14) else coat.tone(3)


def _head(coat: _Coat, p, n, lo, hi):
    x, y, z = p
    r = _t(hi[1]) - 1 - _t(y)   # 0..7 from the top of the cheek block
    if lo[1] > 31.5:            # crown: short hair, a brow ridge over the forehead
        if n[1] > 0:
            return coat.tone(0 if _t(x) % 3 else 1)
        if n[2] < 0:
            return coat.tone(3 if r == 2 else 1)
        return coat.tone(1 if r < 2 else 2)
    if n[1] > 0:
        return coat.tone(1)
    if n[1] < 0:
        return coat.tone(3)
    if n[2] > 0:
        return coat.tone(2)
    if n[2] < 0:  # forehead between the eyes, above the muzzle
        return coat.tone(1 if r < 2 else 2)
    k = _t(z) - _t(lo[2])       # 0 = front column of the side
    # big dark eye with a lash line and a glint, set high and forward on the side
    if 3 <= r <= 4 and 2 <= k <= 3:
        return hexc(EYE_HI) if (r == 3 and k == 2) else hexc(EYE)
    if r == 2 and 2 <= k <= 3:
        return hexc(LASH)
    if r == 5 and 2 <= k <= 3:
        return coat.tone(3)   # shadow under the eye
    if r >= 7:
        return coat.tone(3)   # cheek / jaw line
    return coat.tone(1 if r == 0 else 2)


def _snout(coat: _Coat, p, n, lo, hi):
    x, y, z = p
    w = _t(hi[0]) - _t(lo[0])   # 8
    c = _t(x) - _t(lo[0])
    r = _t(hi[1]) - 1 - _t(y)   # 0..5
    if n[2] < 0:  # split upper lip: two slanted nostrils, the cleft below, a short mouth line
        if r == 0:
            return coat.tone(1)
        if (r == 1 and c in (1, w - 2)) or (r == 2 and c in (2, w - 3)):
            return hexc(NOSE)
        if c in (w // 2 - 1, w // 2) and r == 3:
            return coat.tone(4)   # the cleft of the split lip, one step darker (no black moustache)
        if r == 5 and 2 <= c <= w - 3:
            return coat.tone(4)   # mouth line: a fold in the muzzle, not a painted grin
        return coat.tone(1 if r < 3 else 2 if r < 5 else 3)
    if n[1] > 0:
        k = _t(z) - _t(lo[2])
        return coat.tone(1 if k > 2 else 2)
    if n[1] < 0:
        return coat.tone(4)
    if n[2] > 0:
        return coat.tone(3)
    k = _t(z) - _t(lo[2])
    if r == 5 and k <= 4:
        return coat.tone(4)   # the mouth fold seen from the side, a step darker, no black line
    if r == 1 and k == 1:
        return hexc(NOSE)   # nostril seen from the side
    return coat.tone(2 if r < 4 else 3)


def _ear(coat: _Coat, p, n, lo, hi, tip: bool = True):
    x, y, z = p
    r = _t(hi[1]) - 1 - _t(y)   # 0..7
    w = _t(hi[0]) - _t(lo[0])
    c = (_t(x) - _t(lo[0])) if x > 0 else (_t(hi[0]) - 1 - _t(x))  # 0 = inner
    if n[1] > 0:
        return (None if c == w - 1 else coat.tone(1)) if tip else coat.tone(2)
    if tip and r == 0 and c == w - 1 and n[1] == 0:
        return None   # the tip curves in: outer top corner cut
    if n[2] < 0:      # inner ear
        if (1 if tip else 0) <= r <= 6 and 1 <= c <= w - 2:
            return coat.tone(4 if r >= 2 else 3)
        return coat.tone(2)
    return coat.tone(1 if r < 2 else 2)


def _leg(coat: _Coat, bone: str, p, n, lo, hi):
    """Slim, short-haired legs: lit front, shaded back and inside, fine vertical hair streaks and a
    darker tuft at the fetlock where the hair hangs over the foot (no horizontal bands)."""
    x, y, z = p
    if n[1] > 0:
        return coat.tone(2)
    if n[1] < 0:
        return coat.tone(4)
    lower = bone.endswith("_lower")
    if not lower and y > 11.5:
        return coat.tone(3)   # in the body's shadow, hidden under the fleece
    a = _t(z) if n[0] != 0 else _t(abs(x))
    if lower and _t(y) - _t(lo[1]) == 0:
        return coat.tone(3 if a % 2 else 4)   # fetlock tuft over the foot
    base = 3 if n[2] > 0 else 2
    if n[0] != 0 and (x > 0) != (n[0] > 0):
        base = 3                               # inner side of the leg
    streak = hash01(a, _t(y) // 3, 17 if lower else 19) < 0.18
    return coat.tone(base + 1 if streak else base)


def _foot(coat: _Coat, p, n, lo, hi):
    """Heel pad and two toes with dark nails, a cleft between the toes."""
    x, y, z = p
    toe = hi[0] - lo[0] < 2.5                      # toes are 1.75 wide, the heel pad 3
    inner_edge = abs(abs(x) - 3) < 0.26           # texel column next to the cleft (x = +-3)
    if not toe:                                   # heel pad behind the toes
        if n[1] < 0:
            return hexc(PAD)
        if n[1] > 0:
            return coat.tone(3)                   # hair from the pastern covers it
        return hexc(PAD) if _t(y) == 0 else coat.tone(4)
    r = _t(hi[1]) - 1 - _t(y)                     # 0..2 from the top
    k = _t(z) - _t(lo[2])                         # 0 = tip of the toe
    if n[1] < 0:
        return hexc(PAD)
    if inner_edge and (n[1] > 0 or n[2] < 0) and r < 2:
        return coat.tone(5)                       # the cleft between the two toes
    if n[2] < 0:                                  # hair over the toe, the nail, the soft toe below
        return coat.tone(3) if r == 0 else hexc(NAIL) if r == 1 else hexc(PAD)
    if n[1] > 0:
        if k == 0:
            return hexc(NAIL)
        return coat.tone(3)
    if r == 2:
        return hexc(PAD)                          # the soft toe where it meets the ground
    return hexc(NAIL) if k <= 1 and r == 1 else coat.tone(3 if r == 0 else 4)


def _tail(coat: _Coat, p, n, lo, hi):
    x, y, z = p
    if n[1] < 0:
        return coat.tone(3)
    a = _t(x) if n[0] == 0 else _t(z)
    c = _crimp(a, _t(y), 91, 3, 3)
    return coat.tone(2 if c == "dark" else 0 if c == "light" else 1)


def _chest(p, n, lo, hi):
    """Wooden pack chest: vertical planks, two iron bands, a latch on the outer face, a lid seam."""
    x, y, z = p
    r = _t(hi[1]) - 1 - _t(y)   # 0..13 from the top
    if n[1] > 0:
        return hexc(WOOD[1]) if _t(z) % 5 else hexc(WOOD[3])
    if n[1] < 0:
        return hexc(WOOD[3])
    a = _t(z) if n[0] != 0 else _t(x)
    span = _t(hi[2]) - _t(lo[2]) if n[0] != 0 else _t(hi[0]) - _t(lo[0])
    edge = a - (_t(lo[2]) if n[0] != 0 else _t(lo[0]))
    if r == 3:
        return hexc(WOOD[4])  # the lid seam
    if edge in (1, span - 2) and r not in (3,):
        return hexc(IRON[1] if r % 4 else IRON[2])  # iron bands with rivets
    outer = n[0] != 0 and abs(x) > 7
    if outer and r in (4, 5, 6) and span // 2 - 2 <= edge <= span // 2 + 1:
        return hexc(IRON[0] if r == 4 else IRON[2])  # the latch
    if r == 0:
        return hexc(WOOD[0])
    plank = edge % 5 == 0
    return hexc(WOOD[3] if plank else WOOD[1] if r < 6 else WOOD[2])


def _decor(bone: str, p, n, lo, hi):
    """Caravan blanket in greys: woven border, a row of diamonds, tassels along the hem."""
    x, y, z = p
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


def _painter(coat_name: str):
    coat = _Coat(COATS[coat_name])

    def paint(bone: str, p, n):
        lo, hi = _cube(bone, p)
        if bone.startswith("decor_"):
            return _decor(bone, p, n, lo, hi)
        if bone.startswith("chest_"):
            return _chest(p, n, lo, hi)
        if bone.endswith("_fleece"):
            if n[1] < 0:
                return coat.tone(4) if bone == "body_fleece" else None
            if n[1] > 0:
                if bone == "body_fleece" and p[1] < 21.2:
                    return coat.tone(3 if _crimp(_t(p[0]), _t(p[2]), 12, 4, 4) == "dark" else 2)  # ledge beside the cap
                return _fleece_top(coat, p, 11) if bone == "body_fleece" else None
            if bone == "neck_fleece" and n[2] > 0:
                return _fleece_side(coat, p, (1, 0, 0), lo, hi, 33, hem=True)
            salt = {"body_fleece": 21, "neck_fleece": 31}.get(bone, 41)
            return _fleece_side(coat, p, n, lo, hi, salt)
        if bone in ("body",):
            return _shorn(coat, p, n)
        if bone == "neck":
            if n[1] < 0:
                return coat.tone(3)
            return coat.tone(1) if p[1] > 26.5 else _shorn(coat, p, n)
        if bone == "head":
            return _head(coat, p, n, lo, hi)
        if bone == "head_tuft":
            if n[1] < 0:
                return None
            c = _crimp(_t(p[0]), _t(p[2]), 7, 3, 3)
            return coat.tone(0 if c == "light" else 2 if c == "dark" else 1)
        if bone == "snout":
            return _snout(coat, p, n, lo, hi)
        if bone == "jaw":
            if n[1] > 0:
                return hexc(LIP)
            return coat.tone(3) if n[1] < 0 else coat.tone(2)
        if bone.startswith("ear_"):
            return _ear(coat, p, n, lo, hi, tip=bone.startswith("ear_tip_"))
        if bone == "tail":
            return _tail(coat, p, n, lo, hi)
        if bone.startswith("foot_"):
            return _foot(coat, p, n, lo, hi)
        if bone.startswith("leg_"):
            return _leg(coat, bone, p, n, lo, hi)
        return coat.tone(2)
    return paint


# ---------------------------------------------------------------- animation
LEGS = ("leg_front_left", "leg_front_right", "leg_back_left", "leg_back_right")


def _rig():
    return Rig(bones())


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
    walk = {"body": {"rotation": cycle(wp, 16, lambda ph: [0, 0, 2.6 * wave(ph, 0.25)]),
                     "position": cycle(wp, 16, lambda ph: [0, 0.35 * abs(wave(ph)), 0])},
            "neck": {"rotation": cycle(wp, 16, lambda ph: [3 * wave(2 * ph, 0.1), 0, -2.0 * wave(ph, 0.25)])},
            "head": {"rotation": cycle(wp, 16, lambda ph: [-2.5 * wave(2 * ph, 0.1), 0, 0])},
            "ear_left": {"rotation": cycle(wp, 8, lambda ph: [0, 0, -3 * wave(2 * ph, 0.3)])},
            "ear_right": {"rotation": cycle(wp, 8, lambda ph: [0, 0, 3 * wave(2 * ph, 0.3)])},
            "tail": {"rotation": cycle(wp, 8, lambda ph: [0, 7 * wave(ph, 0.4), 0])}}
    for leg in LEGS:
        off = 0.0 if leg.endswith("_left") else 0.5
        front = "front" in leg
        walk[leg] = {"rotation": cycle(wp, 16, lambda ph, off=off: [24 * wave(ph, off), 0, 0])}
        # knees fold while the leg swings forward (front: wrist folds back, back: hock)
        walk[f"{leg}_lower"] = {"rotation": cycle(wp, 16, lambda ph, off=off, f=front:
                                                  [(1 if f else -1) * 26 * max(0.0, wave(ph, off + 0.25)), 0, 0])}
        foot = leg.replace("leg_", "foot_")
        walk[foot] = {"rotation": cycle(wp, 16, lambda ph, off=off: [-12 * max(0.0, wave(ph, off + 0.4)), 0, 0])}

    # ---- run (0.5 s at rate 1.0): when ridden fast or fleeing the llama breaks from its pace into a
    # bounding gallop - hind legs push off together a little apart, the forelegs reach out, the long
    # body rocks nose-up / nose-down and the neck pumps against it to keep the head steady
    rp = 0.5
    run = {"body": {"rotation": cycle(rp, 20, lambda ph: [4.5 * wave(ph, 0.15), 0, 0.8 * wave(ph, 0.4)]),
                    "position": cycle(rp, 20, lambda ph: [0, 0.9 * max(0.0, wave(ph, 0.05)) - 0.2, 0])},
           "neck": {"rotation": cycle(rp, 20, lambda ph: [10 + 6 * wave(ph, 0.65), 0, 0])},
           "head": {"rotation": cycle(rp, 20, lambda ph: [-9 - 5 * wave(ph, 0.65), 0, 0])},
           "ear_left": {"rotation": cycle(rp, 10, lambda ph: [18, 0, 8 + 3 * wave(ph, 0.3)])},
           "ear_right": {"rotation": cycle(rp, 10, lambda ph: [18, 0, -8 - 3 * wave(ph, 0.3)])},
           "tail": {"rotation": cycle(rp, 10, lambda ph: [-30 + 8 * wave(ph, 0.5), 0, 0])}}
    phases = {"leg_back_left": 0.0, "leg_back_right": 0.08, "leg_front_left": 0.5, "leg_front_right": 0.58}
    for leg, off in phases.items():
        front = "front" in leg
        run[leg] = {"rotation": cycle(rp, 20, lambda ph, off=off, f=front: [(40 if f else 34) * wave(ph, off), 0, 0])}
        run[f"{leg}_lower"] = {"rotation": cycle(rp, 20, lambda ph, off=off, f=front:
                                                 [(1 if f else -1) * 48 * max(0.0, wave(ph, off + 0.25)), 0, 0])}
        run[leg.replace("leg_", "foot_")] = {"rotation": cycle(rp, 20, lambda ph, off=off: [-18 * max(0.0, wave(ph, off + 0.4)), 0, 0])}

    # ---- attack = spit (0.7 s; triggered when the spit leaves, LivingLlamaEntity#performRangedAttack):
    # ears flatten, the neck draws back and the head tips up, then the neck snaps forward, lip open
    at = 0.7
    spit = {"neck": {"rotation": eased({0: [0, 0, 0], 0.18: [-14, 0, 0], 0.3: [16, 0, 0], 0.42: [8, 0, 0], at: [0, 0, 0]})},
            "head": {"rotation": eased({0: [0, 0, 0], 0.18: [-16, 0, 0], 0.3: [8, 0, 0], 0.45: [2, 0, 0], at: [0, 0, 0]})},
            "jaw": {"rotation": eased({0: [0, 0, 0], 0.2: [4, 0, 0], 0.3: [22, 0, 0], 0.45: [10, 0, 0], at: [0, 0, 0]})},
            "ear_left": {"rotation": eased({0: [0, 0, 0], 0.12: [38, 0, 18], 0.5: [30, 0, 14], at: [0, 0, 0]})},
            "ear_right": {"rotation": eased({0: [0, 0, 0], 0.12: [38, 0, -18], 0.5: [30, 0, -14], at: [0, 0, 0]})},
            "body": {"position": eased({0: [0, 0, 0], 0.18: [0, 0, 0.6], 0.3: [0, 0, -0.5], at: [0, 0, 0]})}}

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
    lift_root(_rig(), death, 1.0, skip=("decor_", "chest_"))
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
    # contact shadow only on the animal: the pack chests and the carpet blanket are tinted gear
    "details": lambda painter, geo: contact_shadow(painter, geo, skip=("decor_", "chest_")),
    "form_check": {"trunk": ["body"], "neck": "neck", "paws": "foot_",
                   "joints": {f"leg_{k}_{s}": (f"leg_{k}_{s}_lower", f"foot_{k}_{s}")
                              for k in ("front", "back") for s in ("left", "right")}},
}
