"""Living Pufferfish (Stachel-Kugelfisch; rebuilt body, face and skin, 27.12.2026).

Natural reference (a yellow pufferfish in the vanilla colours): a round ball of a fish with big eyes,
a small pouting mouth, the dorsal and anal fin set far back over a short tail stalk, fluttering
pectoral fins and spines all over the skin that stand up when it blows itself up.

Build (faces -Z, left = +X): the body is one round ball (mobs/_form.py), the eyes lie flat on the
flanks and never stick out, a small mouth, tail stalk and a fan tail plane; 18
pointed spikes (two crossed planes each) stick out of the skin and grow in "half" and "puff", where the
body blows up 1.5x and 2.3x. One texel size (density 2): warm yellow back, white belly, a few olive
patches, teal fins with rays.
Rendered at 0.6; hitbox follows vanilla (0.35 -> 0.7).
"""
from __future__ import annotations

import math

from mobs import _fish
from mobs._marine_motion import loop_track
from mobs._form import dilate, egg, finish, loft, round_light
from mobs._soft import tx
from surface import hexc, surface_material
from umr_mob import Bone, box, clip, kf, mirror

BACK, SIDE, LOW, CREAM, BELLY = "#eeb02c", "#f8c945", "#fbdd78", "#fdf0c4", "#fffaee"
PATCH, PATCH_LT = "#86601f", "#b98a2c"
FIN = ["#7cc9cd", "#4fabb4", "#235f6a"]
RING, PUPIL, GLINT = "#fff6d6", "#1b1512", "#ffffff"
LIP, GAP = "#ee9a5c", "#8a4630"
SPINE, SPINE_SHADE, SPINE_ROOT = "#f6eac6", "#dcc38a", "#d99a2c"

SPINE_REST = 1.0  # Momik: the spikes stay out at rest, puffing blows the whole body up
SPINE_BONES = ("spines_top", "spines_left", "spines_right", "spines_back", "spines_front")
SPINE_LEN, SPINE_W, SUNK = 2.5, 1.5, 0.8
# spike roots on the skin: (bone, axis, sign, skin on that axis, the two other coordinates)
# axis 0 = x, 1 = y, 2 = z; the root sits SUNK px inside the ball so no gap shows on its curve
SPIKES = [
    ("spines_top", 1, 1, 7.0, [(-1.5, -1.5), (1.5, -1.5), (0, 0), (-1.5, 1.5), (1.5, 1.5)]),
    ("spines_left", 0, 1, 3.5, [(5.4, 1.2), (1.6, -1.8), (1.6, 2.0)]),
    ("spines_right", 0, -1, -3.5, [(5.4, 1.2), (1.6, -1.8), (1.6, 2.0)]),
    ("spines_back", 2, 1, 3.5, [(-2.0, 5.2), (2.0, 5.2), (-2.0, 1.8), (2.0, 1.8)]),
    ("spines_front", 2, -1, -3.5, [(0, 5.6), (-2.0, 1.4), (2.0, 1.4)]),
]


def _spike_planes():
    """Every spike as two crossed zero-thick planes: bone -> [(origin, size, axis, sign, wide axis, root)]."""
    out = {}
    for bone, ax, sign, skin, roots in SPIKES:
        others = [d for d in range(3) if d != ax]
        base = skin - sign * SUNK
        for a, b in roots:
            centre = {others[0]: a, others[1]: b}
            for flat in others:  # the plane is flat along `flat`, wide along the other one
                wide = others[0] if flat == others[1] else others[1]
                origin, size = [0.0] * 3, [0.0] * 3
                origin[ax], size[ax] = (base if sign > 0 else base - SPINE_LEN), SPINE_LEN
                origin[wide], size[wide] = centre[wide] - SPINE_W / 2, SPINE_W
                origin[flat], size[flat] = centre[flat], 0
                out.setdefault(bone, []).append((tuple(origin), tuple(size), ax, sign, wide, base))
    return out


SPIKE_PLANES = _spike_planes()


# a ball, a little longer than high, that runs out into the tail stalk; flat where the eyes lie
_ball = egg(3.5, -0.25, 4.0, 3.6, 3.9, 2.3, back=4.0)
EYE_Y, EYE_Z = 4.25, -1.75


def _body_half(y, z):
    return 3.5 if abs(y - EYE_Y) < 1.25 and abs(z - EYE_Z) < 1.25 else _ball(y, z)


def bones() -> list[Bone]:
    left = [Bone("fin_pectoral_left", "body", (3, 3, 0.5), rotation=(0, -30, 0), cubes=[box(3, 1.5, 0.5, 2.5, 3, 0)])]
    spines = [Bone(name, "body", (0, 3.5, 0), cubes=[box(*o, *sz) for o, sz, *_ in planes])
              for name, planes in SPIKE_PLANES.items()]
    return [
        Bone("root", None, (0, 3.5, 0)),
        Bone("body", "root", (0, 3.5, 0), cubes=loft(_body_half, -0.5, 7.5, -4.5, 4)),
        Bone("mouth", "body", (0, 2.5, -4), cubes=loft(egg(2.75, -4, 1.2, 0.85, 1.2, 2.4), 2, 3.5, -5, -3)),
        Bone("fin_dorsal", "body", (0, 6, 2.5), cubes=[box(0, 6, 1, 0, 2.5, 2.5)]),
        Bone("fin_anal", "body", (0, 1, 2.5), cubes=[box(0, -1.5, 1, 0, 2.5, 2.5)]),
        Bone("tail_stalk", "body", (0, 3.5, 3), cubes=loft(egg(3.5, 3, 1.4, 1.6, 2.8, 2.6), 2, 5, 2.5, 5.5)),
        Bone("tail", "tail_stalk", (0, 3.5, 5), cubes=[box(0, 1, 5, 0, 5, 3)]),
    ] + spines + left + mirror(left)


# olive patches on the back and flanks: (x, y, z, radius); points on the ball
PATCHES = [(0, 7, -0.8, 1.6), (2.6, 6.2, 1.8, 1.4), (-2.6, 6.4, 1.4, 1.5), (3.5, 5.6, 1.6, 1.2), (-3.5, 5.6, 1.8, 1.2),
           (0.8, 6, 3.2, 1.4)]

EYE = [".ooo.", "oWEEo", "oWEEo", "oEEEo", ".ooo."]         # rows top -> bottom, columns front -> back


def _body(p, n):
    x, y, z = p
    q = [(tx(v) + 0.5) / 2 for v in p]                      # texel centre
    if n[0] * x > 0.5 and abs(x) > 3.4:                     # big round eye, flat on the flank
        r, c = tx(EYE_Y + 1.25 - y), tx(z - EYE_Z + 1.25)
        if 0 <= r < 5 and 0 <= c < 5 and EYE[r][c] != ".":
            return hexc({"o": RING, "E": PUPIL, "W": GLINT}[EYE[r][c]])
    if n[1] < -0.5 and y < 3:
        return hexc(BELLY)
    for px, py, pz, r in PATCHES:
        d = math.dist(q, (px, py, pz))
        if d < r and y > 3.6:
            return hexc(PATCH if d < r - 0.45 else PATCH_LT)
    v = y + 0.3 * math.sin(math.atan2(x, z) * 5)          # a soft waving border round the ball
    return hexc(BELLY if v < 2 else CREAM if v < 2.8 else LOW if v < 3.8 else SIDE if v < 6 else BACK)


def _spike(bone, p):
    """A pointed spike: a cream blade that tapers to one texel, golden where it leaves the skin."""
    for origin, size, ax, sign, wide, base in SPIKE_PLANES[bone]:
        if all(origin[d] - 0.01 <= p[d] <= origin[d] + size[d] + 0.01 for d in range(3)):
            row = tx((p[ax] - base) * sign)                 # 0 at the root .. 4 at the tip
            side = abs(p[wide] - (origin[wide] + SPINE_W / 2)) > 0.25
            if side and row > 1:
                return None
            return hexc(SPINE_ROOT if row < 1 else SPINE_SHADE if side else SPINE)
    return None


def _fin(t: float, ray: float):
    """Teal fin: rays along the fin, a darker rim. ``t`` 0 at the root .. 1 at the edge."""
    return hexc(FIN[2] if t > 0.75 else FIN[tx(ray) % 2])


def _paint(bone, p, n):
    x, y, z = p
    if bone.startswith("spines"):
        return _spike(bone, p)
    if bone == "mouth":
        if n[2] < -0.5:
            r, c = tx(3.5 - y), tx(abs(x))
            return hexc(GAP if r == 1 and c < 1 else LIP)
        return hexc(SIDE if y > 2.5 else LOW)
    if bone == "tail_stalk":
        return hexc(SIDE if y > 3.5 else LOW if y > 2.5 else CREAM)
    if bone == "tail":  # fan tail with rays and a dark rim
        d, dy = z - 5, y - 3.5
        half = 1.25 + d * 0.5
        if abs(dy) > half:
            return None
        return _fin(1.0 if d > 2.5 or abs(dy) > half - 0.4 else 0.0, dy + 10)
    if bone.startswith("fin_pectoral"):
        far = abs(x) - 3  # a rounded paddle
        if abs(y - 3) > 1.6 - far * 0.3:
            return None
        return _fin(far / 2.5, y)
    if bone in ("fin_dorsal", "fin_anal"):
        t = (y - 6 if bone == "fin_dorsal" else 1 - y) / 2.5
        if t > 1 - max(0.0, 2.0 - z) * 0.45:
            return None
        return _fin(t, z)
    return _body(p, n)


def _light(painter, geo):
    round_light(painter, geo, 1.1, skip=("spines",), warm=0.5)
    dilate(painter, geo)


def _spines(scale: float, period: float, jitter: float = 0.0) -> dict:
    return {name: {"scale": loop_track(period, lambda t, i=i: [scale + jitter * _fish._w(t / period, i * 0.2)] * 3)}
            for i, name in enumerate(SPINE_BONES)}


def _puff(scale: float, lift: float, spine: float, period: float) -> dict:
    out = _fish.swim(period, 6, rear="tail_stalk", fin_beat=40, extra=_spines(spine, period, 0.04))
    out["body"]["scale"] = loop_track(period, lambda t: [scale * (1 + 0.03 * _fish._w(t / period))] * 3)
    out["body"]["position"] = loop_track(period, lambda t: [0, lift + 0.2 * _fish._w(t / period, 0.25), 0])
    return out


def clips() -> dict:
    idle = _fish.swim(1.2, 18, rear="tail_stalk", fin_beat=45, extra=_spines(SPINE_REST, 1.2))
    idle["mouth"] = {"scale": loop_track(1.2, lambda t: [1, 1 + 0.15 * max(0.0, math.sin(2 * math.pi * t / 1.2)), 1])}
    walk = _fish.swim(0.5, 30, rear="tail_stalk", fin_beat=50, extra=_spines(SPINE_REST, 0.5))
    flop = _fish.flop(rear=None, drop=0.5, height=2.0)
    flop["bones"].update(_spines(SPINE_REST, flop["animation_length"]))
    hurt = _fish.hurt(rear="tail_stalk", peduncle=None, gill=None)
    hurt["bones"].update({n: {"scale": kf({0: [SPINE_REST] * 3, 0.1: [1.3] * 3, 0.3: [SPINE_REST] * 3})} for n in SPINE_BONES})
    death = _fish.death(lift=1.0, rear="tail_stalk")
    death["bones"].update({n: {"scale": kf({0: [SPINE_REST] * 3, 1.5: [SPINE_REST] * 3})} for n in SPINE_BONES})
    attack = _fish.dart(rear="tail_stalk")
    attack["bones"].update({n: {"scale": kf({0: [SPINE_REST] * 3, 0.1: [1.35] * 3, 0.4: [SPINE_REST] * 3})} for n in SPINE_BONES})
    return {"idle": clip(1.2, idle, loop=True),
            "walk": clip(0.5, walk, loop=True),
            "half": clip(1.0, _puff(1.5, 1.5, 1.15, 1.0), loop=True),
            "puff": clip(1.0, _puff(2.3, 4.0, 1.25, 1.0), loop=True),
            "flop": flop, "attack": attack, "hurt": hurt, "death": death}


SPEC = {
    "name": "Living Pufferfish", "name_de": "Stachel-Kugelfisch", "faction": "Living",
    "summary": "Kugelfisch in Vanilla-Gelb: runder Körper, grosse Augen, kleiner Schmollmund, olivgrüne Flecken auf dem Rücken, weisser Bauch, türkise Flossen weit hinten. Bläht sich in zwei Stufen auf und stellt seine Stacheln auf.",
    "abilities": ["Bläht sich gegen Monster auf (Stachelstoss)", "Verschont Spieler, die ihn nicht angreifen", "Giftstacheln (Schere oder Jagd) als Wurfwaffe"],
    "sounds": [],
    "bones": bones, "clips": clips, "scale": 0.6, "bounds": (1.5, 1.5),
    "density": 2, "min_contrast": (60, "a bright yellow fish; the dark tones are only in the eyes and patches"),
    "materials": [("*", surface_material(_paint))],
    "post_geo": finish, "details": _light,
}
