"""Living Pufferfish (Stachel-Kugelfisch; rebuilt body, face and skin, 27.12.2026).

Natural reference (a yellow pufferfish in the vanilla colours): a round ball of a fish with big eyes,
a small pouting mouth, the dorsal and anal fin set far back over a short tail stalk, fluttering
pectoral fins and spines all over the skin that stand up when it blows itself up.

Build (faces -Z, left = +X): the body is one cube, the eyes lie flat on the
flanks and never stick out, a small mouth, tail stalk and a fan tail plane. Solid spikes (a sturdy
foot and a slim point) stand on the skin and on its upper edges; they grow out of the skin in "half"
and "puff", where the body blows up 1.5x and 2.3x. One texel size (density 2): warm yellow back, white belly, a few olive
patches, teal fins with rays.
Rendered at 0.6; hitbox follows vanilla (0.35 -> 0.7).
"""
from __future__ import annotations

import math

from mobs import _fish
from mobs._marine_motion import loop_track
from mobs._form import egg, finish, light, loft
from mobs._soft import tx
from surface import hexc, surface_material
from umr_mob import Bone, box, clip, kf, mirror

BACK, SIDE, LOW, CREAM, BELLY = "#eeb02c", "#f8c945", "#fbdd78", "#fdf0c4", "#fffaee"
PATCH, PATCH_LT = "#86601f", "#b98a2c"
FIN = ["#7cc9cd", "#4fabb4", "#235f6a"]
LIP, GAP = "#c98438", "#e8b765"
SPINE, SPINE_SHADE, SPINE_ROOT, SPINE_TIP = "#f3e2b4", "#d9b36c", "#a86a1e", "#fffbea"

SPINE_REST = 1.0  # Momik: the spikes stay out at rest, puffing blows the whole body up
SPINE_BONES = ("spines_top", "spines_left", "spines_right", "spines_back", "spines_front",
               "spines_edge_left", "spines_edge_right", "spines_edge_front", "spines_edge_back")
SUNK = 0.5
# spikes on the skin: (bone, axis, sign, skin on that axis, the two other coordinates, tilt); axis 0 = x, 1 = y,
# 2 = z. The spikes on the upper edges stand on their own tilted bones and point outwards at 45 degrees.
SPIKES = [
    ("spines_top", 1, 1, 7.0, [(-1.5, -2.0), (1.5, -2.0), (0, -0.25), (-1.5, 1.75), (1.5, 1.75)], None),
    ("spines_left", 0, 1, 3.5, [(1.25, -2.5), (1.25, 2.5), (4.5, 2.25)], None),
    ("spines_right", 0, -1, -3.5, [(1.25, -2.5), (1.25, 2.5), (4.5, 2.25)], None),
    ("spines_back", 2, 1, 3.5, [(-2.25, 4.75), (2.25, 4.75), (-2.25, 1.25), (2.25, 1.25)], None),
    ("spines_front", 2, -1, -4.0, [(-2.25, 4.75), (2.25, 4.75), (-2.25, 1.0), (2.25, 1.0)], None),
    ("spines_edge_left", 1, 1, 6.75, [(3.25, -1.5), (3.25, 2.5)], (0, 0, 45)),
    ("spines_edge_right", 1, 1, 6.75, [(-3.25, -1.5), (-3.25, 2.5)], (0, 0, -45)),
    ("spines_edge_front", 1, 1, 6.75, [(-1.5, -3.75), (1.5, -3.75)], (45, 0, 0)),
    ("spines_edge_back", 1, 1, 6.75, [(-1.5, 3.25), (1.5, 3.25)], (-45, 0, 0)),
]


def _spike(ax: int, sign: int, skin: float, a: float, b: float) -> list:
    """A solid spike: a sturdy foot in the skin and a slim point (the same 1 px bar, drawn thicker and thinner)."""
    others = [d for d in range(3) if d != ax]
    out = []
    for start, length, inflate in ((-SUNK, 2.0, -0.12), (0.5, 2.5, -0.3)):
        origin, size = [0.0] * 3, [1.0] * 3
        origin[others[0]], origin[others[1]] = a - 0.5, b - 0.5
        size[ax] = length
        origin[ax] = skin + start if sign > 0 else skin - start - length
        out.append(box(*origin, *size, inflate=inflate))
    return out


SPINE_AXIS = {bone: (ax, sign, skin) for bone, ax, sign, skin, _, _ in SPIKES}


EYE_TOP, EYE_FRONT = 6.5, -3.5                              # upper and front edge of the big round eye


def bones() -> list[Bone]:
    left = [Bone("fin_pectoral_left", "body", (3, 3, 0.5), rotation=(0, -30, 0), cubes=[box(3, 1.5, 0.5, 2.5, 3, 0)])]
    spines = []
    for name, ax, sign, skin, roots, tilt in SPIKES:
        cubes = [c for a, b in roots for c in _spike(ax, sign, skin, a, b)]
        if tilt:                                            # stands on the edge, turned about it
            pivot = (0, skin, roots[0][1]) if tilt[0] else (roots[0][0], skin, 0)
            spines.append(Bone(name, "body", pivot, rotation=tilt, cubes=cubes))
        else:
            pivot = [0.0, 3.5, 0.0]
            pivot[ax] = skin                                # they grow out of the skin, not away from it
            spines.append(Bone(name, "body", tuple(pivot), cubes=cubes))
    return [
        Bone("root", None, (0, 3.5, 0)),
        Bone("body", "root", (0, 3.5, 0), cubes=[box(-3.5, 0, -4, 7, 7, 7.5)]),
        Bone("mouth", "body", (0, 2.5, -4), cubes=loft(egg(2.75, -4, 1.2, 0.85, 1.2, 2.4), 2, 3.5, -5, -3)),
        Bone("fin_dorsal", "body", (0, 6, 2.5), cubes=[box(0, 6, 1, 0, 2.5, 2.5)]),
        Bone("fin_anal", "body", (0, 1, 2.5), cubes=[box(0, -1.5, 1, 0, 2.5, 2.5)]),
        Bone("tail_stalk", "body", (0, 3.5, 3), cubes=loft(egg(3.5, 3, 1.4, 1.6, 2.8, 2.6), 2, 5, 2.5, 5.5)),
        Bone("tail", "tail_stalk", (0, 3.5, 5), cubes=[box(0, 1, 5, 0, 5, 3)]),
    ] + spines + left + mirror(left)


# olive patches on the back and flanks: (x, y, z, radius); points on the ball
PATCHES = [(0, 7, -0.8, 1.6), (2.6, 6.2, 1.8, 1.4), (-2.6, 6.4, 1.4, 1.5), (3.5, 5.6, 1.6, 1.2), (-3.5, 5.6, 1.8, 1.2),
           (0.8, 6, 3.2, 1.4)]

# The big round eye of a puffer, flat on the flank: an iris that shimmers from green (c) to teal (s) in a dark rim (d), a
# golden ring (g, l, t) round the pupil (P) with a blue sheen (b) and a glint (W).
# Rows top -> bottom, columns front -> back.
EYE = ["..ddddd..", ".dcccccd.", "dccgggccd", "dcgWPPgcd", "dcgPPPlcd", "dclPPbtcd", "dsslttssd", ".dsssssd.", "..ddddd.."]
EYE_COLOURS = {"d": "#6b4410", "c": "#8fcf6a", "s": "#2f9d8e", "g": "#ffd640", "l": "#ffe98a", "t": "#d8f0a0", "P": "#0a0a12",
               "b": "#2f55ad", "W": "#ffffff"}


def _body(p, n):
    x, y, z = p
    q = [(tx(v) + 0.5) / 2 for v in p]                      # texel centre
    if n[0] * x > 0.5 and abs(x) > 3.4:
        r, c = tx(EYE_TOP - y), tx(z - EYE_FRONT)
        if 0 <= r < 9 and 0 <= c < 9 and EYE[r][c] != ".":
            return hexc(EYE_COLOURS[EYE[r][c]])
    if n[1] < -0.5 and y < 3:
        return hexc(BELLY)
    for px, py, pz, r in PATCHES:
        d = math.dist(q, (px, py, pz))
        if d < r and y > 3.6:
            return hexc(PATCH if d < r - 0.45 else PATCH_LT)
    v = y + 0.3 * math.sin(math.atan2(x, z) * 5)          # a soft waving border round the ball
    return hexc(BELLY if v < 2 else CREAM if v < 2.8 else LOW if v < 3.8 else SIDE if v < 6 else BACK)


def _spike_colour(bone, p, n):
    """Golden where the spike leaves the skin, then sand and cream up to a pale point; one side shaded."""
    ax, sign, skin = SPINE_AXIS[bone]
    t = (p[ax] - skin) * sign
    if n[ax] * sign > 0.5:
        return hexc(SPINE_TIP if t > 1.5 else SPINE_ROOT)
    if t < 0.5:
        return hexc(SPINE_ROOT)
    if t < 1.0:
        return hexc(SPINE_SHADE)
    return hexc(SPINE_TIP if t > 2.2 else SPINE)


def _fin(t: float, ray: float):
    """Teal fin: rays along the fin, a darker rim. ``t`` 0 at the root .. 1 at the edge."""
    return hexc(FIN[2] if t > 0.75 else FIN[tx(ray) % 2])


def _paint(bone, p, n):
    x, y, z = p
    if bone.startswith("spines"):
        return _spike_colour(bone, p, n)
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
    attack["bones"].update({n: {"scale": kf({0: [SPINE_REST] * 3, 0.12: [1.5] * 3, 0.3: [1.35] * 3, 0.55: [SPINE_REST] * 3})} for n in SPINE_BONES})
    attack["bones"]["body"]["scale"] = kf({0: [1] * 3, 0.05: [0.92] * 3, 0.12: [1.25] * 3, 0.3: [1.18] * 3, 0.55: [1] * 3})  # it swells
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
    "post_geo": finish, "details": light(shadow=False, skip=("spines",)),
}
