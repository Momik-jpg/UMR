"""Living Pufferfish (Stachel-Kugelfisch, V2 after the UMR quality rules of living_axolotl/octopus).

Natural reference (a yellow pufferfish in the vanilla colours): a stubby, round-fronted body with
big bulging eyes high on the head, a small round pouting mouth, the dorsal and anal fin set
far back over a short tail stalk, fluttering pectoral fins behind the gill openings and small
spines all over the skin that stand up when it blows itself up.

Build (faces -Z, left = +X): body core with a narrower crown and belly and a rounded forehead plate
(no box silhouette), round mouth with lips, bulging eyes, tail stalk and a fan tail plane; the spines are
20 pointed spikes (two crossed planes each, a 4 x 8 texel triangle) stick out of the skin and grow in "half" and "puff",
where the body blows up 1.5x and 2.3x. Texture at 1 texel per model pixel (eyes and mouth 2): yellow
with olive saddle bands and dots on the back, a white belly, teal fins with dark rays, round eyes with a gold-green iris and a tall pupil.
Rendered at 0.6; hitbox follows vanilla (0.35 -> 0.7).
"""
from __future__ import annotations

import math

from surface import cell_spots, hash01, hexc, surface_material
from umr_mob import Bone, box, clip, kf, mirror, to_geo_hd
from mobs import _fish
from mobs._marine_motion import loop_track

BODY = ["#fbe27a", "#f2cc3e", "#e0b02a", "#c08e1c"]
BELLY = ["#fcf8e8", "#efe6c8", "#d9cca4"]
SADDLE, DOT = "#7a6420", "#5c4a16"
FIN = ["#62b4c0", "#3f9aa8", "#2a6e7a", "#1c4c56"]
EYE_RING, PUPIL, GLINT = "#3e5422", "#0c0a08", "#fbf8ee"
IRIS, IRIS_LOW = "#b8c04a", "#8a9a34"
LIP = "#c08030"
LIP_PALE, GAP = "#d8963a", "#f0c070"  # no black mouth: a closed pout
SPINE, SPINE_SHADE, SPINE_TIP = "#f6efd2", "#c9b06a", "#7e5e22"

SPINE_REST = 1.0  # Momik: the spikes stay out at rest, puffing blows the whole body up
SPINE_BONES = ("spines_top", "spines_left", "spines_right", "spines_back", "spines_front")


SPINE_LEN = 2.0
# spike roots on the skin: (bone, axis, sign, base on that axis, the two other coordinates)
# axis 0 = x, 1 = y, 2 = z; the root sits 0.3 inside the skin so no gap shows at an angle
SPIKES = [
    ("spines_top", 1, 1, 6.7, [(-1.5, -1.5), (1.5, -1.5), (0, 0), (-1.5, 1.5), (1.5, 1.5)]),
    ("spines_left", 0, 1, 2.7, [(5.3, 1.6), (1.8, -1.6), (2.0, 2.2), (5.6, -0.6)]),
    ("spines_right", 0, -1, -2.7, [(5.3, 1.6), (1.8, -1.6), (2.0, 2.2), (5.6, -0.6)]),
    ("spines_back", 2, 1, 2.7, [(-2.0, 5.2), (2.0, 5.2), (-2.0, 1.8), (2.0, 1.8)]),
    ("spines_front", 2, -1, -3.7, [(-2.0, 5.0), (2.0, 5.0), (-2.0, 2.0), (2.0, 2.0)]),
]


def _spike_planes():
    """Every spike as two crossed zero-thick planes (a 4 x 8 texel triangle each): bone -> [(origin, size, axis, sign, lateral)]."""
    out = {}
    for bone, ax, sign, base, roots in SPIKES:
        others = [d for d in range(3) if d != ax]
        for a, b in roots:
            centre = {others[0]: a, others[1]: b}
            lo = base if sign > 0 else base - SPINE_LEN
            for flat in others:  # the plane is flat along `flat`, wide along the other one
                wide = others[0] if flat == others[1] else others[1]
                origin, size = [0.0] * 3, [0.0] * 3
                origin[ax], size[ax] = lo, SPINE_LEN
                origin[wide], size[wide] = centre[wide] - 0.5, 1
                origin[flat], size[flat] = centre[flat], 0
                out.setdefault(bone, []).append((tuple(origin), tuple(size), ax, sign, wide, base))
    return out


SPIKE_PLANES = _spike_planes()


def bones() -> list[Bone]:
    left = [
        Bone("eye_left", "body", (2.5, 5, -1.5), cubes=[box(2.5, 4, -2.5, 1, 2, 2)]),
        Bone("fin_pectoral_left", "body", (3, 3, 0.5), rotation=(0, -30, 0), cubes=[box(3, 1.5, 0.5, 2, 3, 0)]),
    ]
    spines = [Bone(name, "body", (0, 3.5, 0), cubes=[box(*o, *sz) for o, sz, *_ in planes])
              for name, planes in SPIKE_PLANES.items()]
    return [
        Bone("root", None, (0, 3.5, 0)),
        Bone("body", "root", (0, 3.5, 0), cubes=[box(-3, 1, -3, 6, 5, 6), box(-2.5, 6, -2.5, 5, 1, 5),
                                                 box(-2.5, 0, -2.5, 5, 1, 5), box(-2.5, 1.5, -4, 5, 4, 1)]),
        Bone("mouth", "body", (0, 2.5, -4), cubes=[box(-1, 2, -5, 2, 2, 1)]),
        Bone("fin_dorsal", "body", (0, 6, 2.5), cubes=[box(0, 6, 1.5, 0, 2, 2)]),
        Bone("fin_anal", "body", (0, 1, 2.5), cubes=[box(0, -1, 1.5, 0, 2, 2)]),
        Bone("tail_stalk", "body", (0, 3.5, 3), cubes=[box(-1, 2.5, 3, 2, 2, 2)]),
        Bone("tail", "tail_stalk", (0, 3.5, 5), cubes=[box(0, 1, 5, 0, 5, 3)]),
    ] + spines + left + mirror(left)


def _face_density() -> dict:
    fd = {f"{b}:{f}": 4 for b in SPIKE_PLANES for f in ("west", "east", "north", "south", "up", "down")}
    fd.update({"mouth:north": 2, "body:north": 2})
    return _fish.eye_density(fd)


def _post_geo(geo: dict) -> None:
    desc = geo["minecraft:geometry"][0]["description"]
    geo.clear()
    geo.update(to_geo_hd(bones(), desc["identifier"], density=1, bounds=(desc["visible_bounds_width"], desc["visible_bounds_height"]),
                         sizes=(64, 128, 256), face_density=_face_density()))


def _r(ramp, i):
    return hexc(ramp[max(0, min(len(ramp) - 1, i))])


def _i(v: float) -> int:
    return math.floor(v + 1e-4)


def _saddle(x: float, z: float) -> bool:
    """Two olive saddle bands across the back."""
    return any(abs(z - c) < 0.5 for c in (-1.5, 1.5))


def _dot(p) -> bool:
    d, cid = cell_spots((p[0] * 1.6, p[1] * 1.6, p[2] * 1.6), 1.5, jitter=0.4, salt=21)
    return d < 0.22 and hash01(cid & 0xFFFF, 1) > 0.35


def _body(p, n):
    x, y, z = p
    if n[1] < 0:
        return _r(BELLY, 1 if abs(x) < 1.5 else 2)
    if n[1] > 0:  # crown: saddles and dots, light from above
        if _saddle(x, z) and abs(x) < 2.6:
            return hexc(SADDLE)
        return hexc(DOT) if _dot(p) else _r(BODY, 0 if abs(x) < 1.5 else 1)
    if n[2] < 0:  # face plate / forehead, 2 texels per pixel
        if y < 2.0:
            return _r(BELLY, 0)
        if abs(x) > 2.6 or y > 5.6:
            return _r(BODY, 2)
        return _r(BODY, 0 if y > 3.5 else 1)
    if n[2] > 0:
        return _r(BODY, 3) if y > 2 else _r(BELLY, 2)
    # flanks: yellow, saddles run down the upper flank, white belly below, a dark seam at the gill slit
    if y < 2.2:
        return _r(BELLY, 0 if y < 1.2 else 1)
    if abs(z + 0.3) < 0.3 and 2.5 < y < 4.5:
        return _r(BODY, 3)  # gill opening in front of the pectoral fin
    if y > 4.5 and _saddle(x, z):
        return hexc(SADDLE)
    if y > 3.5 and _dot(p):
        return hexc(DOT)
    return _r(BODY, 1 if y > 3.5 else 2 if y < 2.8 else 1)


def _round_eye(u: float, v: float) -> str:
    """6 x 6 texels: a round bulging eye (cut corners), dark olive rim, gold-green iris, a tall black pupil and a glint."""
    iu, iv = min(5, int(u * 6)), min(5, int(v * 6))
    cu, cv = iu - 2.5, iv - 2.5
    r = (cu * cu + cv * cv) ** 0.5
    if r > 3.0:
        return BODY[1] if iv < 3 else BODY[0]
    if r > 2.2:
        return EYE_RING
    if (iu, iv) == (1, 1):
        return GLINT
    if iu in (2, 3) and 1 <= iv <= 4:
        return PUPIL
    return IRIS if iv < 3 else IRIS_LOW


def _eye(p, n):
    x, y, z = p
    if n[0] == 0:
        return _r(BODY, 2) if n[1] >= 0 else _r(BELLY, 1)
    u, v = (z + 2.5) / 2, (6 - y) / 2
    return hexc(_round_eye(u, v))


def _mouth(p, n):
    x, y, z = p
    if n[2] >= 0:
        return _r(BODY, 1) if n[1] >= 0 else _r(BELLY, 1)
    # 4 x 4 texels on the front: a small closed pout, orange lips around a light centre
    iu, iv = min(3, _i((x + 1) * 2)), min(3, _i((4 - y) * 2))
    edge_u, edge_v = iu in (0, 3), iv in (0, 3)
    if edge_u and edge_v:
        return _r(BODY, 1)
    if edge_u or edge_v:
        return hexc(LIP_PALE) if iv < 3 else hexc(LIP)
    return hexc(GAP)


def _spike(bone, p):
    """A pointed spike: cream blade tapering to a single tip texel, a darker gold root in the skin."""
    for origin, size, ax, sign, wide, base in SPIKE_PLANES[bone]:
        if all(origin[d] - 0.01 <= p[d] <= origin[d] + size[d] + 0.01 for d in range(3)):
            t = (p[ax] - base) * sign / SPINE_LEN          # 0 at the root, 1 at the tip
            w = abs(p[wide] - (origin[wide] + 0.5))       # 0 on the centre line, 0.5 at the plane edge
            if w > 0.5 * (1.0 - t) + 0.13:
                return None
            if t < 0.25:
                return hexc(SPINE_TIP)
            return hexc(SPINE if w < 0.2 or t > 0.7 else SPINE_SHADE)
    return None


def _paint(bone, p, n):
    x, y, z = p
    if bone.startswith("spines"):
        return _spike(bone, p)
    if bone.startswith("eye"):
        return _eye(p, n)
    if bone == "mouth":
        return _mouth(p, n)
    if bone == "tail_stalk":
        return _r(BODY, 1) if n[1] >= 0 and y > 3 else _r(BELLY, 1)
    if bone == "tail":  # fan tail with rays and a dark rim
        d = z - 5
        dy = y - 3.5
        half = 1.2 + d * 0.5
        if abs(dy) > half or d > 2.8:
            return None
        if d > 2.2 or abs(dy) > half - 0.5:
            return _r(FIN, 3)
        return _r(FIN, 1 if _i(dy * 2 + 6) % 2 == 0 else 0)
    if bone.startswith("fin_pectoral"):
        far = abs(x) - 3  # a rounded paddle with rays and a dark trailing rim
        if abs(y - 3) > 1.5 - far * 0.35:
            return None
        return _r(FIN, 2) if far > 1.5 else _r(FIN, 0 if _i(y * 2) % 2 else 1)
    if bone in ("fin_dorsal", "fin_anal"):
        base = 6 if bone == "fin_dorsal" else 1
        t = abs(y - base) / 2
        if t > 1 - (z - 1.5) * 0.25:
            return None
        return _r(FIN, 3) if t > 0.6 else _r(FIN, 1 if _i(z * 2) % 2 else 0)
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
    attack["bones"].update({n: {"scale": kf({0: [SPINE_REST] * 3, 0.1: [1.35] * 3, 0.4: [SPINE_REST] * 3})} for n in SPINE_BONES})
    return {"idle": clip(1.2, idle, loop=True),
            "walk": clip(0.5, walk, loop=True),
            "half": clip(1.0, _puff(1.5, 1.5, 1.15, 1.0), loop=True),
            "puff": clip(1.0, _puff(2.3, 4.0, 1.25, 1.0), loop=True),
            "flop": flop, "attack": attack, "hurt": hurt, "death": death}


SPEC = {
    "name": "Living Pufferfish", "name_de": "Stachel-Kugelfisch", "faction": "Living",
    "summary": "Kugelfisch in Vanilla-Gelb: runde Stirn, grosse Glupschaugen, Schnabelmaul mit Zahnplatte, olivgrüne Sattelbänder und Punkte, weisser Bauch, türkise Flossen weit hinten. Bläht sich in zwei Stufen auf und stellt sechs Gruppen Stacheln mit dunklen Spitzen auf.",
    "abilities": ["Bläht sich gegen Monster auf (Stachelstoss)", "Verschont Spieler, die ihn nicht angreifen", "Giftstacheln (Schere oder Jagd) als Wurfwaffe"],
    "sounds": [],
    "bones": bones, "clips": clips, "scale": 0.6, "bounds": (1.5, 1.5),
    "density": 1, "post_geo": _post_geo,
    "materials": [("*", surface_material(_paint))],
    "contact_shadow": {"radius": 2.0},  # contact shadow of the cubes baked into the texture
}
