"""Living Ocelot (rebuilt body, head and coat, 26.12.2026).

Character: a shy, agile, curious jungle cat - a stealthy hunter that turns loyal once trusted.
One texel size (density 2) on the whole animal: face, body, legs and tail read as one coat.

Model (faces -Z, model left = +X):
* round cat head: a 6 px skull with a crown and cheek ruffs that stand out by half a pixel, a short
  muzzle with a chin, low round ears set wide on the corners (own bones: perk, twitch, flatten);
* a sleek trunk with one unbroken back line: a 4 px core from the withers to the tail root, a chest
  and a rump that bulge half a pixel out of it, the belly tucked up between them;
* legs split at the elbow / knee, upper arm and haunch as muscles outside the trunk, a slim forearm
  and round paws whose toes sit a step lower;
* a 1.5 px thick tail in 4 links (16 px).
All rounding is done with half-pixel steps (one texel), so no edge reads as a slab on a crate.
Texture: warm tawny back that fades through a light flank into a cream belly, open rosettes set by
hand in two offset chains, broken spine lines, the ocelot's forehead stripes, white eye frames and
cheeks with two dark stripes, dark ears with a pale spot, a ringed tail.

Clips: idle (stands, sits down like the vanilla cat, looks round with a curious head tilt, licks
a fore paw, tail curled around the feet with a tip flick, ear twitches, stands up again), walk
(trot, tail raised with a hooked tip and a travelling sway, wrists and hocks fold in the swing),
sneak (low stalk: body and head down, ears flat, low tail with a twitching tip), run (bounding
half-bound sprint, ears back, tail streaming), attack (quick left-right paw swat), pounce (crouch
with butt-wiggle and tail-tip lashing, big leap with the fore paws reaching, land and absorb),
hurt (ears flatten, flinch), death.
"""
from __future__ import annotations

import math

from contact_shadow import contact_shadow
from mobs._fk_gait import Rig, plant_walk
from surface import hexc, surface_material
from umr_mob import Bone, box, clip, death_topple, kf, to_geo_hd

TAIL_REST = 51.57                     # vanilla tail1.xRot = 0.9 rad
TAIL2_REST = 99.0 - TAIL_REST         # vanilla tail2.xRot = 1.7279 rad (absolute), chained to tail
TAIL3_REST = 20.0                     # relaxed hook of the last links
TAIL4_REST = 16.0
REST = {"tail": [TAIL_REST, 0, 0], "tail_2": [TAIL2_REST, 0, 0], "tail_3": [TAIL3_REST, 0, 0],
        "tail_4": [TAIL4_REST, 0, 0]}
# clips state full poses (clips_absolute): the build subtracts the rest rotations


# ---------------------------------------------------------------- model
def _leg_pair(side: str, s: int) -> list[Bone]:
    """Fore leg (upper arm + forearm with paw) and hind leg (haunch + shank with paw); s = +1 left."""
    def b(a, y, z, w, h, d, inflate=0.0):
        """Box whose inner side lies ``a`` px from the centre line on this side."""
        return box(a if s > 0 else -(a + w), y, z, w, h, d, inflate=inflate)
    return [
        # upper arm: the shoulder joint sits inside the chest (y 7.5) and stays hidden there at every
        # swing, so a raised leg always comes out of the chest, never off the back
        Bone(f"leg_front_{side}", "root", (s * 1.2, 7.5, -4), cubes=[
            b(0.5, 4.5, -5.5, 2.5, 5, 3)]),                                      # shoulder and upper arm
        Bone(f"leg_front_{side}_lower", f"leg_front_{side}", (s * 1.2, 4.9, -4), cubes=[
            b(0.5, 1, -5, 2, 4, 2),                                              # forearm
            b(0.5, 4.25, -5, 2, 1, 2, -0.05),                                    # elbow plug: fills the bend
            b(0.25, 0, -5.5, 2.5, 1.5, 3),                                       # paw: palm
            b(0.25, 0, -6.5, 2.5, 1, 1)]),                                       # toes, a step lower
        Bone(f"leg_back_{side}", "root", (s * 1.1, 7, 7), cubes=[
            b(0.5, 3, 4.5, 2.5, 6, 4)]),                                         # haunch
        Bone(f"leg_back_{side}_lower", f"leg_back_{side}", (s * 1.1, 3, 7.5), cubes=[
            b(0.5, 1, 6.5, 2, 2.5, 2),                                           # shank
            b(0.5, 2.5, 6.25, 2, 1, 2, -0.05),                                   # hock plug
            b(0.25, 0, 6, 2.5, 1.5, 3),                                          # hind paw
            b(0.25, 0, 5, 2.5, 1, 1)]),
    ]


def bones() -> list[Bone]:
    return [
        Bone("root", None, (0, 0, 0)),
        Bone("body", "root", (0, 12, -10), cubes=[
            box(-2, 6.5, -6.5, 4, 4.5, 15),     # core: one back line from the withers to the tail root
            box(-2.5, 5, -7, 5, 5.5, 6.5),      # chest
            box(-2, 4.5, -6, 4, 1, 5),          # keel of the chest, rounded off below
            box(-2.5, 5.5, 3, 5, 5, 6),         # rump
            box(-2, 6, 2, 4, 1, 1),             # belly rising into the rump
        ]),
        # cream chest bib: a rigid 45 degree chamfer across the chest's front-bottom corner. Sitting, it
        # faces straight forward: a lit cream chest
        Bone("chest_bib", "body", (0, 4, -5), rotation=(-45, 0, 0), cubes=[box(-2, 4, -8, 4, 2, 3, inflate=-0.05)]),
        Bone("head", "root", (0, 10, -9), cubes=[
            box(-3, 8, -12, 6, 4.5, 5),         # skull; its front is the flat face
            box(-2.5, 12, -11.5, 5, 1, 4),      # crown, half a pixel high
            box(-3.5, 8.5, -10.5, 7, 3, 2.5),   # cheek ruffs, half a pixel out on both sides
            box(-1.5, 8, -13.5, 3, 2, 2),       # muzzle
            box(-1, 7.5, -13, 2, 1, 2),         # chin
            box(-2, 6.5, -9, 4, 2.5, 3),        # neck, sunk into the chest
        ]),
        # low round ears on the corners of the crown: a wide shell with a narrower rim on top, and a
        # root sunk into the skull so a flicked ear never lifts off
        *[Bone(f"ear_{side}", "head", (s * 2, 12, -8.5), cubes=[
            box(s * 2.25 - 1.25, 12, -9.5, 2.5, 2, 1), box(s * 2.25 - 0.75, 13.5, -9.5, 1.5, 1, 1),
            box(s * 2.25 - 1.25, 11, -9.5, 2.5, 1, 1, inflate=-0.05)])
          for side, s in (("left", 1), ("right", -1))],
        *_leg_pair("left", 1),
        *_leg_pair("right", -1),
        # tail 8 + 4 + 2 + 2 px (the vanilla length); joints pivot on its centre line, plugs fill the bends
        Bone("tail", "root", (0, 9, 8), rotation=tuple(REST["tail"]), cubes=[box(-0.75, 1, 7.75, 1.5, 8, 1.5)]),
        Bone("tail_2", "tail", (0, 1, 8.5), rotation=tuple(REST["tail_2"]),
             cubes=[box(-0.75, -3, 7.75, 1.5, 4, 1.5, inflate=-0.02), box(-0.75, 0.5, 7.75, 1.5, 1, 1.5, inflate=-0.06)]),
        Bone("tail_3", "tail_2", (0, -3, 8.5), rotation=tuple(REST["tail_3"]),
             cubes=[box(-0.75, -5, 7.75, 1.5, 2, 1.5, inflate=-0.04), box(-0.75, -3.5, 7.75, 1.5, 1, 1.5, inflate=-0.08)]),
        Bone("tail_4", "tail_3", (0, -5, 8.5), rotation=tuple(REST["tail_4"]),
             cubes=[box(-0.75, -6.5, 7.75, 1.5, 1.5, 1.5, inflate=-0.06), box(-0.5, -7, 8, 1, 1, 1),
                    box(-0.75, -5.5, 7.75, 1.5, 1, 1.5, inflate=-0.1)]),
    ]


def post_geo(geo: dict) -> None:
    """Vanilla texel density with per-face UVs (the build only builds per-face UVs above density 1,
    the surface painter needs them). Every face rect then gets a 1 px border (filled with its own
    edge colours in ``details``), so no neighbouring texel can bleed in as a thin line at an edge."""
    hd = to_geo_hd(bones(), "geometry.living_ocelot", 2, bounds=(3, 2), sizes=(128, 256, 512))
    rects = [(f["uv_size"][0], f["uv_size"][1], f) for b in hd["minecraft:geometry"][0]["bones"]
             for c in b.get("cubes", []) for f in c["uv"].values()]
    rects.sort(key=lambda r: (-r[1], -r[0]))
    for size in (128, 256, 512):
        x = y = row = 0
        pos, ok = [], True
        for w, h, f in rects:
            if x + w + 2 > size:
                x, y, row = 0, y + row, 0
            if y + h + 2 > size:
                ok = False
                break
            pos.append((f, x + 1, y + 1))
            x, row = x + w + 2, max(row, h + 2)
        if ok:
            break
    for f, u, v in pos:
        f["uv"] = [u, v]
    desc = hd["minecraft:geometry"][0]["description"]
    desc["texture_width"] = desc["texture_height"] = size
    geo.clear()
    geo.update(hd)


def details(painter, geo: dict) -> None:
    """Dilate every face rect by 1 px into its padding (same colours at the edges: no UV bleeding)."""
    contact_shadow(painter, geo, radius=2.0)  # vanilla texel size: a 2 px reach is the same 4 px look
    img = painter.img
    for b in geo["minecraft:geometry"][0]["bones"]:
        for c in b.get("cubes", []):
            for f in c["uv"].values():
                (u, v), (w, h) = f["uv"], f["uv_size"]
                u, v, w, h = int(u), int(v), int(abs(w)), int(abs(h))
                for xx in range(-1, w + 1):
                    for yy in range(-1, h + 1):
                        if 0 <= xx < w and 0 <= yy < h:
                            continue
                        sx, sy = min(max(xx, 0), w - 1), min(max(yy, 0), h - 1)
                        img.putpixel((u + xx, v + yy), img.getpixel((u + sx, v + sy)))


# ---------------------------------------------------------------- texture (density 2)
BACK, COAT, FLANK, LOW = "#dca548", "#e8b95c", "#efc974", "#f3d694"          # back -> lower flank
CREAM, WHITE, CREAM_SH = "#f6e2b8", "#fff6e0", "#e6cb98"
DARK, RING, WARM = "#4b2c17", "#6e4120", "#c98238"      # stripes and tips, rosette rim, rosette centre
PINK, PINK_SH, NOSE = "#e8a78f", "#cf8573", "#c9695a"
EYE, EYE_LT, PUPIL, GLINT = "#5f9e2e", "#a5cf4a", "#17120d", "#fffdf2"
PAD = "#a8685a"

INK = {"b": BACK, "c": COAT, "f": FLANK, "l": LOW, "m": CREAM, "w": WHITE, "s": CREAM_SH, "D": DARK, "R": RING,
       "o": WARM, "p": PINK, "q": PINK_SH, "n": NOSE, "g": EYE, "G": EYE_LT, "P": PUPIL, "W": GLINT}

# half faces, outer edge -> centre line; rows top -> bottom (one letter = one texel)
FACE = ["cbbDbb",       # two forehead stripes that open towards the ears
        "cbDbbb",
        "cRRRcb",       # upper lid
        "wgWPcb",       # round eye: pupil with a glint, green iris outside and below
        "wgPPwc",
        "wGGGwc",
        "Rwwwww",       # cheek stripe; behind the muzzle towards the centre
        "mRwwww",
        "mmmmmm"]
MUZZLE = ["wwn",        # small nose
          "wwR",        # nose line
          "wsw",        # one soft whisker spot
          "mmm"]

# rosettes: rows top -> bottom, columns front -> back; open rings, never closed all round
ROSETTES = {"a": [".RRR.", "RoooR", "Rooo.", ".RR.R"],
            "b": ["RRR..", "RooR.", ".oooR", "R.RR."],
            "c": [".RR.", "RooR", "Ro..", ".RR."],
            "d": ["RR", "R."], "e": [".R", "RR"]}
# (kind, first z texel, top y texel): an upper chain and a lower chain set in the gaps, small spots below
FLANK_SPOTS = {
    1: [("d", -13, 20), ("a", -10, 20), ("b", -3, 20), ("a", 3, 20), ("c", 10, 19), ("d", 15, 20),
        ("c", -12, 15), ("e", -5, 14), ("d", 1, 15), ("c", 6, 15), ("e", 12, 14)],
    -1: [("b", -12, 20), ("a", -5, 19), ("b", 2, 20), ("a", 9, 20), ("e", 15, 19),
         ("e", -13, 15), ("c", -8, 15), ("d", -2, 14), ("e", 4, 14), ("d", 9, 15), ("e", 13, 14)],
}
LEG_SPOTS = {  # bone kind -> (kind, z texel, y texel)
    "leg_front": [("d", -10, 17), ("e", -8, 14), ("d", -10, 11)],
    "leg_front_lower": [("d", -9, 8), ("e", -9, 4)],
    "leg_back": [("c", 11, 16), ("e", 10, 11), ("d", 14, 11)],
    "leg_back_lower": [("d", 14, 5)],
}


def _t(v: float) -> int:
    """Texel index (density 2) of a model coordinate."""
    return math.floor(v * 2 + 1e-6)


def _spot(z: float, y: float, spots) -> str | None:
    tz, ty = _t(z), _t(y)
    for kind, z0, y0 in spots:
        rows = ROSETTES[kind]
        r, c = y0 - ty, tz - z0
        if 0 <= r < len(rows) and 0 <= c < len(rows[r]) and rows[r][c] != ".":
            return INK[rows[r][c]]
    return None


def _coat(y: float, z: float, belly: float) -> str:
    """Tawny back -> cream belly; the borders between two tones step in soft 2-texel tufts."""
    row = _t(y) + (1 if (_t(z) // 2) % 2 else 0)
    if _t(y) <= _t(belly):
        return CREAM
    if row <= _t(belly) + 2:
        return LOW
    if row >= 20:
        return BACK
    return COAT if row >= 17 else FLANK


def _body(x, y, z, n):
    side = 1 if x > 0 else -1
    belly = 5.0 if z < -0.5 else 6.5 if z < 3 else 5.5
    if n[1] > 0.5:                                  # back: two broken dark lines, a row of spots beside them
        c = _t(abs(x))
        if c == 1 and (_t(z) + (3 if x > 0 else 0)) % 6 < 4:
            return hexc(DARK)
        if c == 3 and (_t(z) + (1 if x > 0 else 4)) % 7 < 2:
            return hexc(RING)
        return hexc(BACK if c <= 2 else COAT)
    if n[1] < -0.5:
        return hexc(WHITE if z < -1 else CREAM)
    if n[2] < -0.5:                                 # chest front: cream throat inside the coat
        if y >= 10:
            return hexc(COAT)
        return hexc((WHITE if y >= 6.5 else CREAM) if abs(x) < 1.5 else FLANK if y > 7 else LOW)
    if n[2] > 0.5:                                  # rump: coat, pale below the tail
        if abs(x) < 1 and y < 8:
            return hexc(CREAM)
        if _t(y) == 17 and _t(abs(x)) in (2, 3):
            return hexc(RING)
        return hexc(_coat(y, x, 5.5))
    if y >= 6.5 or abs(x) > 2.1:
        spot = _spot(z, y, FLANK_SPOTS[side])
        if spot:
            return hexc(spot)
    return hexc(_coat(y, z, belly))


def _head(x, y, z, n):
    ax = abs(x)
    if y < 8 and z > -9.6:                          # neck
        return hexc(WHITE if n[2] < -0.5 or n[1] < -0.5 else LOW)
    if z < -12.01 or (n[2] < -0.5 and z < -12.4):   # muzzle and chin
        if n[2] < -0.5:
            if y < 8:
                return hexc(CREAM)
            return hexc(INK[MUZZLE[min(3, 19 - _t(y))][2 - min(2, _t(ax))] if z < -13.4 else "m"])
        if n[1] > 0.5:                              # bridge of the nose
            return hexc(NOSE if z < -13 and ax < 0.5 else COAT if ax < 1 else WHITE)
        return hexc(CREAM if y < 8.5 or n[1] < -0.5 else WHITE)
    if n[1] < -0.5:
        return hexc(CREAM)
    if n[2] < -0.5:
        if y >= 12.5:                               # front of the crown: the stripes run on
            return hexc(DARK if _t(ax) in (1, 3) else BACK)
        if z < -11.9:
            return hexc(INK[FACE[24 - _t(y)][5 - min(5, _t(ax))]])
        return hexc(CREAM if y < 10 else FLANK)     # front of the cheek ruff
    if n[1] > 0.5:
        if y > 12.9:                                # crown: four stripes running back over the head
            c = _t(ax)
            return hexc(DARK if (c == 1 and z < -8) or (c == 3 and -11 < z < -9) else BACK)
        return hexc(COAT)
    if n[2] > 0.5:
        return hexc(COAT if y > 9.5 else LOW)
    # sides: white cheek with the two dark stripes running back from the eye
    ty = _t(y)
    if ty >= 23:
        return hexc(BACK if ty >= 24 else COAT)
    if ty == 21 and z > -11.6:
        return hexc(RING if z < -8.5 else COAT)
    if ty == 18 and -11 < z < -8:
        return hexc(RING)
    if ty == 22:
        return hexc(COAT)
    if ty >= 19:
        return hexc(WHITE if z < -9.5 else FLANK)
    return hexc(CREAM)


def _ear(x, y, z, n):
    dx = abs(x) - 2.25                              # across the ear: -1.25 inner .. 1.25 outer edge
    if y < 12:                                      # root on the skull corner
        return hexc(COAT)
    if n[2] < -0.5:                                 # shell: pink inside a tan rim, pale tuft inside
        if y >= 14 or abs(dx) > 0.74:
            return hexc(BACK)
        if y < 12.5:
            return hexc(CREAM if dx < 0.25 else PINK_SH)
        return hexc(PINK if y < 13.5 else PINK_SH)
    if n[2] > 0.5 and 12.5 <= y < 13.5 and abs(dx) < 0.5:
        return hexc(CREAM)                          # the pale spot on the back of an ocelot's ear
    return hexc(DARK)


def _paw(front, x, y, z, n):
    toe = z < (-5.5 if front else 6.0)
    c = _t(abs(x) - 0.25)                           # 0 .. 4 across the paw
    if n[1] < -0.5:                                 # sole: beans and a heel pad
        row = _t(z - (-5.5 if front else 6.0))      # rows behind the toes
        return hexc(PAD if (toe and c in (0, 2, 4) and _t(z) % 2) or (row in (1, 2) and 1 <= c <= 3) else CREAM)
    if toe and n[2] < -0.5 and y < 0.5:
        return hexc(CREAM_SH if c in (1, 3) else CREAM)   # toe gaps only at the ground line
    return hexc(WHITE if n[1] > 0.5 or n[2] < -0.5 else CREAM)


def _leg(bone, x, y, z, n):
    front, lower = bone.startswith("leg_front"), bone.endswith("_lower")
    outer = n[0] * x > 0.5
    if lower and y < 1.5 + 1e-3 and (y < 1 or n[1] > 0.5 or abs(x) > 2.51 or abs(x) < 0.49 or z < (-5.01 if front else 6.49)
                                     or z > (-2.99 if front else 8.51)):
        return _paw(front, x, y, z, n)
    if n[1] < -0.5:
        return hexc(LOW)
    if outer:
        kind = ("leg_front" if front else "leg_back") + ("_lower" if lower else "")
        spot = _spot(z, y, LEG_SPOTS[kind])
        if spot:
            return hexc(spot)
    if not outer and abs(n[0]) > 0.5:
        return hexc(CREAM)
    if n[2] < -0.5 and lower:
        return hexc(CREAM)                          # pale front of the leg above the paw
    if n[1] > 0.5:
        return hexc(COAT)
    if y < 2.5:
        return hexc(CREAM if (_t(z) + _t(y)) % 4 == 0 or y < 2 else LOW)
    return hexc(LOW if y < 4 else FLANK if y < 9 else COAT)


def _tail(bone, x, y, z, n):
    k = 9 - y if bone == "tail" else 8 + (1 - y)    # length from the tail root: 0 .. 16
    kt = _t(k)                                      # texel rows along the tail
    under = n[2] < -0.5                             # the local -Z face is the underside at rest
    if kt >= 28:
        return hexc(DARK)
    if kt in (4, 5, 10, 11, 16, 17, 21, 22, 25):
        return hexc(LOW if under and kt < 20 else RING)
    if under:
        return hexc(CREAM)
    return hexc(BACK if n[2] > 0.5 else COAT)


def _paint(bone: str, p, n):
    x, y, z = p
    if bone == "body":
        return _body(x, y, z, n)
    if bone == "chest_bib":
        return hexc(WHITE)
    if bone == "head":
        return _head(x, y, z, n)
    if bone.startswith("ear_"):
        return _ear(x, y, z, n)
    if bone.startswith("leg_"):
        return _leg(bone, x, y, z, n)
    if bone.startswith("tail"):
        return _tail(bone, x, y, z, n)
    return None


# ---------------------------------------------------------------- animation helpers
ANIM_BONES = ("root", "body", "head", "ear_left", "ear_right", "leg_front_left", "leg_front_right",
              "leg_back_left", "leg_back_right", "leg_front_left_lower", "leg_front_right_lower",
              "leg_back_left_lower", "leg_back_right_lower", "tail", "tail_2", "tail_3", "tail_4")
LEGS = ("leg_front_left", "leg_front_right", "leg_back_left", "leg_back_right")
ZERO = [0.0, 0.0, 0.0]
EAR_TILT = {"ear_left": [0, 0, 10], "ear_right": [0, 0, -10]}


def _ease(a: float) -> float:
    return 0.5 - 0.5 * math.cos(math.pi * min(max(a, 0.0), 1.0))


def _add(*vs):
    return [sum(v[i] for v in vs) for i in range(3)]


def _default(bone: str, ch: str):
    return list(REST.get(bone, ZERO)) if ch == "rot" else list(ZERO)


def pose(**bones_):
    """Pose = {bone: {"rot": [...], "pos": [...]}}; keyword values are (rot,) or (rot, pos)."""
    out = {}
    for b, v in bones_.items():
        out[b] = {"rot": list(v[0])}
        if len(v) > 1:
            out[b]["pos"] = list(v[1])
    return out


def _merge(*poses):
    out: dict = {}
    for p in poses:
        for b, chans in p.items():
            out.setdefault(b, {}).update(chans)
    return out


def _timeline(keys):
    """keys = [(t, pose)], sorted: eased (ease-in-out) interpolation per bone and channel."""
    def f(bone, ch, t):
        def val(p):
            return p.get(bone, {}).get(ch, _default(bone, ch))
        if t <= keys[0][0]:
            return val(keys[0][1])
        for (t0, p0), (t1, p1) in zip(keys, keys[1:]):
            if t <= t1:
                a = _ease((t - t0) / (t1 - t0)) if t1 > t0 else 1.0
                v0, v1 = val(p0), val(p1)
                return [v0[i] + (v1[i] - v0[i]) * a for i in range(3)]
        return val(keys[-1][1])
    return f


def _bake(length: float, fn, fps: int = 20, bones_=ANIM_BONES) -> dict:
    """Sample fn(bone, ch, t) -> vec into rotation/position keyframes for every bone and channel."""
    steps = max(2, round(length * fps))
    out: dict = {}
    inner = fn

    def fn(b, ch, t):                       # noqa: F811 - the tip link curls on with the third link
        if b == "tail_4":
            v = inner("tail_3", ch, t)
            return [0.8 * v[0], 0.8 * v[1], v[2]] if ch == "rot" else list(ZERO)
        v = inner(b, ch, t)
        if ch == "rot" and b in EAR_TILT:       # the ears always stand a little outward, like a cat's
            v = _add(v, EAR_TILT[b])
        return v
    for b in bones_:
        for ch, key in (("rot", "rotation"), ("pos", "position")):
            pts = {round(length * i / steps, 4): fn(b, ch, length * i / steps) for i in range(steps + 1)}
            # every channel is keyed, even at rest: an action clip then fully replaces the
            # locomotion pose underneath (no sitting body left under a paw swat)
            out.setdefault(b, {})[key] = kf(pts)
    return out


def _bump(t: float, t0: float, dur: float) -> float:
    """0 -> 1 -> 0 over [t0, t0 + dur] (a twitch / flick)."""
    if t < t0 or t > t0 + dur:
        return 0.0
    return math.sin(math.pi * (t - t0) / dur)


def _sin(t: float, period: float, phase: float = 0.0) -> float:
    return math.sin(2 * math.pi * (t / period + phase))


# ---------------------------------------------------------------- key poses
STAND = pose(ear_left=([6, 0, 0],), ear_right=([6, 0, 0],),
             tail=([58, 0, 0],), tail_2=([52, 0, 0],), tail_3=([30, 0, 0],))   # tail curves up into a J
# vanilla CatModel sitting pose (body PI/4 and offsets), legs kept on the ground, tail curled round
SIT = pose(
    body=([-45, 0, 0], [0, 4, 5]),
    head=([0, 0, 0], [0, 3.3, 3]),             # head back on the chest top, the throat bridges to the chest
    # fore legs straight and vertical under the shoulders (the shoulder joint of the raised chest sits
    # right above them), paws together
    leg_front_left=([0, 0, 0], [0, 0.1, 0]), leg_front_right=([0, 0, 0], [0, 0.1, 0]),
    leg_front_left_lower=([0, 0, 0],), leg_front_right_lower=([0, 0, 0],),
    # haunches angled forward beside the rump, shank upright, hind paws flat under the knees
    # thighs lie forward along the sitting rump (hip at the rump's side), shanks upright, paws flat
    leg_back_left=([-90, 0, 0], [0, -3.5, -3.5]), leg_back_right=([-90, 0, 0], [0, -3.5, -3.5]),
    leg_back_left_lower=([90, 0, 0],), leg_back_right_lower=([90, 0, 0],),
    tail=([92, 70, 0], [0, -8, -2]), tail_2=([0, 0, -50],), tail_3=([0, 0, -55],),   # wrapped round the paws
    ear_left=([6, 0, 0],), ear_right=([6, 0, 0],),
)
LOOK_L = pose(head=([-4, 32, 0], [0, 3.3, 3]))
LOOK_R = pose(head=([-2, -30, -10], [0, 3.3, 3]))                       # curious head tilt
GROOM = pose(leg_front_left=([-62, 0, -6], [0, 0.1, 0]), leg_front_left_lower=([-58, 0, 0],),
             head=([30, 12, 8], [0, 3.6, 3]),
             ear_left=([-8, 0, 0],), ear_right=([-8, 0, 0],))


def _idle():
    L = 12.0
    sit_look_l, sit_look_r, sit_groom = _merge(SIT, LOOK_L), _merge(SIT, LOOK_R), _merge(SIT, GROOM)
    base = _timeline([(0.0, STAND), (0.9, STAND), (1.7, SIT), (2.3, SIT), (2.8, sit_look_l), (3.6, sit_look_l),
                      (4.1, SIT), (4.6, sit_groom), (6.2, sit_groom), (6.7, SIT), (7.1, sit_look_r),
                      (8.0, sit_look_r), (8.5, SIT), (9.4, STAND), (L, STAND)])
    sitting = _timeline([(0.0, {"w": {"rot": ZERO}}), (0.9, {"w": {"rot": ZERO}}), (1.7, {"w": {"rot": [1, 0, 0]}}),
                         (8.5, {"w": {"rot": [1, 0, 0]}}), (9.4, {"w": {"rot": ZERO}}), (L, {"w": {"rot": ZERO}})])

    def fn(b, ch, t):
        v = base(b, ch, t)
        if ch != "rot":
            return v
        s = sitting("w", "rot", t)[0]          # 0 standing .. 1 sitting
        stand = 1.0 - s
        if b == "head":
            # licking: small quick nods while the paw is up; standing: a slow look round
            lick = 5 * _sin(t, 0.4) * _ease((t - 4.6) / 0.3) * _ease((6.2 - t) / 0.3)
            v = _add(v, [lick + 2 * stand * _sin(t, 6), 14 * stand * _bump(t, 9.6, 2.4), 0])
        elif b == "ear_left":
            v = _add(v, [-30 * _bump(t, 0.35, 0.2) - 30 * _bump(t, 3.2, 0.22) - 30 * _bump(t, 10.6, 0.22), 0,
                         12 * _bump(t, 3.2, 0.22) + 10 * _bump(t, 0.35, 0.2)])
        elif b == "ear_right":
            v = _add(v, [-30 * _bump(t, 7.6, 0.22) - 30 * _bump(t, 11.2, 0.22), 0, -12 * _bump(t, 7.6, 0.22)])
        elif b == "tail":
            v = _add(v, [0, 6 * stand * _sin(t, 4.0), 0])
        elif b == "tail_2":
            v = _add(v, [0, -12 * stand * _sin(t, 4.0, 0.15), 0])        # slow S-curve while standing
        elif b == "tail_3":
            flick = _bump(t, 3.0, 0.5) + _bump(t, 5.4, 0.5) + _bump(t, 7.4, 0.5)
            curl = _bump(t, 0.1, 0.8) + _bump(t, 10.0, 1.4)            # the tip curls into a hook and lets go
            v = _add(v, [-25 * s * flick + 35 * stand * curl, 16 * stand * _sin(t, 4.0, 0.3), 0])
        elif b == "leg_front_left":
            v = _add(v, [-4 * _sin(t, 0.4) * _ease((t - 4.6) / 0.3) * _ease((6.2 - t) / 0.3), 0, 0])
        elif b == "body":
            v = _add(v, [0.6 * _sin(t, 3.0), 0, 0])                       # breathing
        return v
    return clip(L, _bake(L, fn, fps=15), loop=True)


TROT = {"leg_back_left": 0.5, "leg_front_right": 0.5, "leg_back_right": 0.0, "leg_front_left": 0.0}


def _planted(length: float, strides: int, fn, **gait) -> dict:
    """The baked clip with its leg tracks solved so the planted paws stay where they touch the ground
    (LivingOcelotEntity's ``umrClipGroundSpeed``); one solved stride is repeated ``strides`` times."""
    tracks = _bake(length, fn, fps=STEPS * strides / length)
    period = length / strides
    legs: dict = {"root": {ch: {t: v for t, v in keys.items() if float(t) <= period + 1e-6}
                           for ch, keys in tracks["root"].items()}}
    plant_walk(Rig(bones()), legs, {leg: f"{leg}_lower" for leg in LEGS}, period,
               bend={leg: -1 if "front" in leg else 1 for leg in LEGS}, steps=STEPS, **gait)
    for bone, channels in legs.items():
        for channel, keys in channels.items():
            tracks[bone][channel] = kf({float(t) + n * period: v for n in range(strides) for t, v in keys.items()})
    return clip(length, tracks, loop=True)


STEPS = 20                                  # keys per stride


def _walk():
    W, step = 0.84, 0.42                    # two strides per loop

    def fn(b, ch, t):
        ph = t / step
        if ch == "pos":
            if b == "body":
                return [0, 0.5 * abs(math.sin(2 * math.pi * ph)), 0]
            if b == "head":
                return [0, 0.5 * abs(math.sin(2 * math.pi * ph + 0.6)), 0]
            return list(ZERO)
        if b == "head":
            return [-3 + 1.5 * math.sin(4 * math.pi * ph), 4 * _sin(t, W), 0]
        if b in ("ear_left", "ear_right"):
            return [8, 0, 0]
        # tail raised with a hooked tip; a sway travels down the tail
        if b == "tail":
            return [102 + 3 * math.sin(4 * math.pi * ph), 6 * _sin(t, W), 0]
        if b == "tail_2":
            return [28, 10 * _sin(t, W, -0.12), 0]
        if b == "tail_3":
            return [-38 + 6 * math.sin(4 * math.pi * ph + 1.0), 14 * _sin(t, W, -0.25), 0]
        return _default(b, ch)
    return _planted(W, 2, fn, duty=0.5, stride=8.5, phases=TROT, fold=45)


# low stalk: body 1 px and head 2.5 px down (vanilla crouch is 1 / 2); legs splayed so paws stay down
# 2.6 cos(a) + 5 cos(a + b) = 6.6 (fore) and 4 cos(a) + 3 cos(a + b) = 6 (hind): the paws stay down
SNEAK_FRONT, SNEAK_FRONT_LO = 30.0, -60.0   # elbows back, forearms forward (shoulder joint at y 7.5)
SNEAK_BACK, SNEAK_BACK_LO = -35.0, 60.0     # knees forward, hocks back


def _sneak():
    S, step = 1.24, 0.62

    def fn(b, ch, t):
        ph = t / step
        if ch == "pos":
            if b == "body":
                return [0, 0, 0]
            if b == "head":
                return [0, -1.5, -0.5]
            return list(ZERO)
        if b == "body":
            return [0, 0, 1.5 * math.sin(2 * math.pi * ph)]
        if b == "head":
            return [-8, 3 * _sin(t, S), 0]           # chin level, eyes locked forward
        if b in ("ear_left", "ear_right"):
            return [-50, 0, 0]                        # flattened
        if b == "tail":
            return [72, 3 * _sin(t, S), 0]
        if b == "tail_2":
            return [14, 0, 0]
        if b == "tail_3":
            flick = _bump(t, 0.3, 0.2) - _bump(t, 0.5, 0.2) + _bump(t, 0.85, 0.15) - _bump(t, 1.0, 0.15)
            return [8, 28 * flick, 0]                 # the hunter's twitching tail tip
        return _default(b, ch)
    # legs bent all the time: the trunk comes down by itself, about a pixel
    return _planted(S, 2, fn, duty=0.6, stride=8.0, phases=TROT, fold=25, stance_knee=60.0)


# half-bound: the fore pair and the hind pair land almost together
BOUND = {"leg_front_left": 0.5, "leg_front_right": 0.43, "leg_back_left": 0.0, "leg_back_right": 0.93}


def _run():
    R, stride = 0.84, 0.42                  # two bounds per loop

    def fn(b, ch, t):
        ph = t / stride
        ext = -math.cos(2 * math.pi * ph)   # +1 stretched (flight), -1 gathered
        if ch == "pos":
            return list(ZERO)
        if b == "root":
            return [4 * math.sin(2 * math.pi * ph), 0, 0]
        if b == "head":
            return [-4 - 4 * math.sin(2 * math.pi * ph), 0, 0]
        if b in ("ear_left", "ear_right"):
            return [-40, 0, 0]
        if b == "tail":
            return [92 + 5 * ext, 0, 0]
        if b == "tail_2":
            return [-4 + 10 * math.sin(2 * math.pi * ph - 1.0), 0, 0]
        if b == "tail_3":
            return [-6 + 14 * math.sin(2 * math.pi * ph - 2.0), 0, 0]
        return _default(b, ch)
    return _planted(R, 2, fn, duty=0.2, stride=9.5, phases=BOUND, fold=65, stance_knee=12.0, hop=1.2)


# Java timing (LivingOcelotEntity): rear scratch = 24 ticks, paw contacts after 7 and 17 ticks
# (0.35 s, 0.85 s); pounce bite = 10 ticks, bite contact after 5 ticks (0.25 s). Hurt sound 0.36 s,
# death sound 0.85 s, vanilla death 20 ticks.
SCRATCH_HITS = (0.35, 0.85)
BITE_HIT = 0.25
EARS_BACK = pose(ear_left=([-50, 0, 0],), ear_right=([-50, 0, 0],))


def _lag(base, delays: dict):
    """Overlapping action: the listed bones follow the key poses a few frames late (clamped at 0)."""
    def fn(b, ch, t):
        return base(b, ch, max(0.0, t - delays.get(b, 0.0)))
    return fn


TAIL_LAG = {"tail": 0.03, "tail_2": 0.05, "tail_3": 0.07, "ear_left": 0.03, "ear_right": 0.04}


def _attack():
    """Rear scratch: rise onto the hind legs, two alternating swats on the Java contact ticks."""
    A = 1.2
    h1, h2 = SCRATCH_HITS
    rear = dict(root=([-14, 0, 0], [0, 0.8, 1.2]), body=([0, 0, 0],),
                leg_back_left=([-14, 0, 0],), leg_back_right=([-14, 0, 0],),
                leg_back_left_lower=([14, 0, 0],), leg_back_right_lower=([14, 0, 0],))
    up_l = _merge(EARS_BACK, pose(**rear, head=([-6, -10, 0],),
                                  leg_front_left=([-105, 0, -12],), leg_front_left_lower=([-60, 0, 0],),
                                  leg_front_right=([-20, 0, 0],), leg_front_right_lower=([10, 0, 0],),
                                  tail=([70, 0, 0],), tail_2=([30, -20, 0],), tail_3=([10, -30, 0],)))
    hit_l = _merge(EARS_BACK, pose(root=([4, 0, 0], [0, 0, -1.4]), head=([12, 10, 0], [0, -0.5, -0.5]),
                                   leg_front_left=([-28, 0, 10],), leg_front_left_lower=([18, 0, 0],),
                                   leg_front_right=([-10, 0, 0],),
                                   leg_back_left=([6, 0, 0],), leg_back_right=([6, 0, 0],),
                                   tail=([64, 0, 0],), tail_2=([24, 25, 0],), tail_3=([8, 35, 0],)))
    up_r = _merge(EARS_BACK, pose(**rear, head=([-6, 10, 0],),
                                  leg_front_right=([-105, 0, 12],), leg_front_right_lower=([-60, 0, 0],),
                                  leg_front_left=([-20, 0, 0],), leg_front_left_lower=([10, 0, 0],),
                                  tail=([70, 0, 0],), tail_2=([30, 20, 0],), tail_3=([10, 30, 0],)))
    hit_r = _merge(EARS_BACK, pose(root=([4, 0, 0], [0, 0, -1.4]), head=([12, -10, 0], [0, -0.5, -0.5]),
                                   leg_front_right=([-28, 0, -10],), leg_front_right_lower=([18, 0, 0],),
                                   leg_front_left=([-10, 0, 0],),
                                   leg_back_left=([6, 0, 0],), leg_back_right=([6, 0, 0],),
                                   tail=([64, 0, 0],), tail_2=([24, -25, 0],), tail_3=([8, -35, 0],)))
    settle = _merge(pose(ear_left=([-15, 0, 0],), ear_right=([-15, 0, 0],)), pose(root=([1, 0, 0], [0, 0, -0.4])))
    keys = [(0.0, STAND), (0.22, up_l), (h1 - 0.03, _merge(up_l, pose(leg_front_left=([-70, 0, 0],)))),
            (h1 + 0.02, hit_l), (h1 + 0.17, _merge(hit_l, pose(root=([0, 0, 0], [0, 0, -0.8])))),
            (h2 - 0.15, up_r), (h2 - 0.03, _merge(up_r, pose(leg_front_right=([-70, 0, 0],)))),
            (h2 + 0.02, hit_r), (h2 + 0.15, settle), (A - 0.08, STAND), (A, STAND)]
    return clip(A, _bake(A, _lag(_timeline(keys), TAIL_LAG), fps=40))


def _pounce():
    """Snap crouch, lunge, bite on the Java contact tick (0.25 s), land and absorb, settle."""
    P = 0.7
    crouch = pose(body=([0, 0, 0], [0, -1, 0]), head=([-8, 0, 0], [0, -2.5, -0.5]),
                  ear_left=([-35, 0, 0],), ear_right=([-35, 0, 0],),
                  leg_front_left=([SNEAK_FRONT, 0, 0], [0, -1, 0]), leg_front_right=([SNEAK_FRONT, 0, 0], [0, -1, 0]),
                  leg_back_left=([SNEAK_BACK, 0, 0], [0, -1, 0]), leg_back_right=([SNEAK_BACK, 0, 0], [0, -1, 0]),
                  leg_front_left_lower=([SNEAK_FRONT_LO, 0, 0],), leg_front_right_lower=([SNEAK_FRONT_LO, 0, 0],),
                  leg_back_left_lower=([SNEAK_BACK_LO, 0, 0],), leg_back_right_lower=([SNEAK_BACK_LO, 0, 0],),
                  tail=([80, 0, 0], [0, -1, 0]), tail_2=([6, 0, 0],), tail_3=([14, 0, 0],))
    gather = _merge(crouch, pose(root=([4, 0, 0], [0, -0.3, 0.5]),
                                 leg_back_left=([-45, 0, 0], [0, -1, 0]), leg_back_right=([-45, 0, 0], [0, -1, 0]),
                                 leg_back_left_lower=([70, 0, 0],), leg_back_right_lower=([70, 0, 0],),
                                 head=([-12, 0, 0], [0, -2.5, -0.5])))
    leap = pose(root=([-18, 0, 0], [0, 4.5, -2]), head=([-10, 0, 0],),
                ear_left=([-55, 0, 0],), ear_right=([-55, 0, 0],),
                leg_front_left=([-85, 0, 0],), leg_front_right=([-78, 0, 0],),
                leg_back_left=([65, 0, 0],), leg_back_right=([58, 0, 0],),
                leg_front_left_lower=([-8, 0, 0],), leg_front_right_lower=([-4, 0, 0],),
                leg_back_left_lower=([20, 0, 0],), leg_back_right_lower=([20, 0, 0],),
                tail=([98, 0, 0],), tail_2=([-6, 0, 0],), tail_3=([-4, 0, 0],))
    bite = pose(root=([10, 0, 0], [0, 2.2, -3]), head=([22, 0, 0], [0, -0.5, -0.8]),
                ear_left=([-60, 0, 0],), ear_right=([-60, 0, 0],),
                leg_front_left=([-55, 0, 6],), leg_front_right=([-50, 0, -6],),
                leg_front_left_lower=([30, 0, 0],), leg_front_right_lower=([30, 0, 0],),
                leg_back_left=([40, 0, 0],), leg_back_right=([36, 0, 0],),
                tail=([108, 0, 0],), tail_2=([14, 0, 0],), tail_3=([-10, 0, 0],))
    land = pose(root=([3, 0, 0], [0, -0.6, -3]), body=([0, 0, 0], [0, -0.6, 0]), head=([12, 0, 0], [0, -1.5, 0]),
                ear_left=([-25, 0, 0],), ear_right=([-25, 0, 0],),
                leg_front_left=([-12, 0, 0],), leg_front_right=([-12, 0, 0],),
                leg_back_left=([-12, 0, 0],), leg_back_right=([-12, 0, 0],),
                leg_front_left_lower=([26, 0, 0],), leg_front_right_lower=([26, 0, 0],),
                leg_back_left_lower=([32, 0, 0],), leg_back_right_lower=([32, 0, 0],),
                tail=([84, 0, 0],), tail_2=([22, 0, 0],), tail_3=([26, 0, 0],))
    base = _timeline([(0.0, STAND), (0.06, crouch), (0.11, gather), (0.18, leap),
                      (BITE_HIT, bite), (0.36, land), (0.48, _merge(land, pose(root=([0, 0, 0], [0, 0, -2])))),
                      (P, STAND)])

    def fn(b, ch, t):
        v = base(b, ch, t)
        if ch == "rot":
            if b == "body":
                v = _add(v, [0, 4 * _bump(t, 0.02, 0.1), 0])      # a quick hip shift as it loads
            elif b == "tail_3":
                v = _add(v, [0, 35 * _bump(t, 0.02, 0.12), 0])    # tail tip lashes before the launch
            elif b == "tail_2" and t > 0.3:
                v = _add(v, [0, 12 * _bump(t, 0.3, 0.3), 0])      # tail swings on after the landing
        return v
    return clip(P, _bake(P, fn, fps=40))


def _hurt():
    """A clear flinch: head ducks, ears flat, recoil away, tail flicks up and bristles."""
    H = 0.4
    hit = pose(root=([-8, 16, 6], [0, 0.6, 1.6]), body=([0, 0, 0], [0, -0.8, 0]),
               head=([32, -12, 0], [0, -2.2, 1.0]),
               ear_left=([-85, 0, 0],), ear_right=([-85, 0, 0],),
               leg_front_left=([-14, 0, 0],), leg_front_right=([-14, 0, 0],),
               leg_front_left_lower=([16, 0, 0],), leg_front_right_lower=([16, 0, 0],),
               leg_back_left=([-10, 0, 0],), leg_back_right=([-10, 0, 0],),
               leg_back_left_lower=([14, 0, 0],), leg_back_right_lower=([14, 0, 0],),
               tail=([120, 0, 0],), tail_2=([-30, 0, 0],), tail_3=([-20, 0, 0],))   # tail shoots up stiff
    back = pose(root=([2, -5, -1], [0, 0, 0.3]), head=([8, 5, 0], [0, -0.6, 0]),
                ear_left=([-55, 0, 0],), ear_right=([-55, 0, 0],),
                tail=([92, 0, 0],), tail_2=([10, 0, 0],), tail_3=([40, 0, 0],))
    keys = [(0.0, STAND), (0.06, hit), (0.16, hit), (0.27, back), (H - 0.08, STAND), (H, STAND)]
    return clip(H, _bake(H, _lag(_timeline(keys), TAIL_LAG), fps=40))


def _death():
    """Stagger, legs buckle, topple onto the side (20 ticks), tail goes limp; the end pose holds."""
    D = 1.0
    stagger = _merge(STAND, pose(root=([-6, 0, 6], [0, 0.3, 0.5]), head=([-14, 0, 8], [0, 0.4, 0]),
                                 ear_left=([-75, 0, 0],), ear_right=([-75, 0, 0],),
                                 tail=([96, 0, 0],), tail_2=([0, 0, 0],), tail_3=([0, 0, 0],)))
    buckle = pose(root=([4, 0, 14], [0, -1.6, 0]), head=([18, 0, 10], [0, -1, 0]),
                  ear_left=([-75, 0, 0],), ear_right=([-75, 0, 0],),
                  leg_front_left=([-30, 0, 0],), leg_front_right=([-30, 0, 0],),
                  leg_front_left_lower=([50, 0, 0],), leg_front_right_lower=([50, 0, 0],),
                  leg_back_left=([-40, 0, 0],), leg_back_right=([-40, 0, 0],),
                  leg_back_left_lower=([60, 0, 0],), leg_back_right_lower=([60, 0, 0],),
                  tail=([70, 0, 0],), tail_2=([10, 0, 0],), tail_3=([5, 0, 0],))
    side = pose(root=([0, 0, 90], [0, 2.2, 0]), head=([6, 0, -10],),
                ear_left=([-75, 0, 0],), ear_right=([-75, 0, 0],),
                # legs loose and a little bent, the upper pair lying over the lower one
                leg_front_left=([-22, 0, -6],), leg_front_right=([-34, 0, 4],),
                leg_front_left_lower=([42, 0, 0],), leg_front_right_lower=([50, 0, 0],),
                leg_back_left=([10, 0, -6],), leg_back_right=([22, 0, 4],),
                leg_back_left_lower=([36, 0, 0],), leg_back_right_lower=([44, 0, 0],),
                tail=([80, 0, 0],), tail_2=([22, 0, 0],), tail_3=([18, 0, 0],))   # tail curls on the ground
    settle = _merge(side, pose(root=([0, 0, 86], [0, 2.0, 0])))
    keys = [(0.0, STAND), (0.12, stagger), (0.34, buckle), (0.58, side), (0.7, settle), (D, side)]
    return clip(D, _bake(D, _lag(_timeline(keys), TAIL_LAG), fps=30))


def clips() -> dict:
    return {"idle": _idle(), "walk": _walk(), "sneak": _sneak(), "run": _run(),
            "attack": _attack(), "pounce": _pounce(), "hurt": _hurt(), "death": _death()}


SPEC = {
    "name": "Living Ocelot", "name_de": "Lebendiger Ozelot", "faction": "Living",
    "summary": "Ein scheuer, neugieriger Dschungel-Ozelot: goldenes Fell mit offenen Rosetten und hellem Bauch, ein runder Katzenkopf mit grünen Augen, Stirnstreifen und kurzen runden Ohren und ein langer geringelter Schwanz. Setzt sich hin und putzt sich, schleicht geduckt mit angelegten Ohren an, springt mit einem grossen Satz an und teilt schnelle Prankenhiebe aus.",
    "abilities": ["Anschleichen (geduckt)", "Sprint", "Sprungangriff (Pounce)", "Prankenhieb"],
    "sounds": [], "triggers": ["pounce"],
    "bones": bones, "clips": clips, "scale": 0.8, "bounds": (3, 2), "density": 2, "baked_light": False, "post_geo": post_geo,
    "clips_absolute": True,
    "materials": [("*", surface_material(_paint))], "details": details,
}
