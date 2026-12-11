"""Living Pufferfish (Stachel-Kugelfisch, V2 after the UMR quality rules of living_axolotl/octopus).

Natural reference (a yellow pufferfish in the vanilla colours): a stubby, round-fronted body with
big bulging eyes high on the head, a small beak mouth with fused teeth, the dorsal and anal fin set
far back over a short tail stalk, fluttering pectoral fins behind the gill openings and small
spines all over the skin that stand up when it blows itself up.

Build (faces -Z, left = +X): body core with a narrower crown and belly and a rounded forehead plate
(no box silhouette), beak with lips, bulging eyes, tail stalk and a fan tail plane; the spines are
six groups of short spikes that lie in the skin (scaled in) and stand up in "half" and "puff",
where the body blows up 1.5x and 2.3x. Texture at 1 texel per model pixel (eyes 4, face 2): yellow
with olive saddle bands and dots on the back, a white belly, teal fins with dark rays, exact eyes.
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
EYE_RING, IRIS, PUPIL, GLINT = "#2a3a24", "#6fb07a", "#0b0a08", "#fbf8ee"
BEAK, LIP, TOOTH = "#b07a3a", "#8a5a28", "#f4ead0"
LIP_PALE, GAP, TOOTH_SEAM = "#d89a3a", "#2a1a10", "#c9bc98"
SPINE, SPINE_TIP = "#f4ecc8", "#b89a50"

SPINE_REST = 0.35
SPINE_BONES = ("spines_top", "spines_bottom", "spines_left", "spines_right", "spines_back", "spines_front")


def bones() -> list[Bone]:
    left = [
        Bone("eye_left", "body", (2.5, 5, -1.5), cubes=[box(2.5, 4, -2.5, 1, 2, 2)]),
        Bone("fin_pectoral_left", "body", (3, 3, 0.5), rotation=(0, -30, 0), cubes=[box(3, 1.5, 0.5, 2, 3, 0)]),
        Bone("spines_left", "body", (0, 3.5, 0), cubes=[box(3, 3, -1.5, 1, 1, 1), box(3, 1.5, 1, 1, 1, 1), box(3, 4.5, 1.5, 1, 1, 1)]),
    ]
    return [
        Bone("root", None, (0, 3.5, 0)),
        Bone("body", "root", (0, 3.5, 0), cubes=[box(-3, 1, -3, 6, 5, 6), box(-2.5, 6, -2.5, 5, 1, 5),
                                                 box(-2.5, 0, -2.5, 5, 1, 5), box(-2.5, 1.5, -4, 5, 4, 1)]),
        Bone("mouth", "body", (0, 2.5, -4), cubes=[box(-1, 2, -5, 2, 2, 1)]),
        Bone("fin_dorsal", "body", (0, 6, 2.5), cubes=[box(0, 6, 1.5, 0, 2, 2)]),
        Bone("fin_anal", "body", (0, 1, 2.5), cubes=[box(0, -1, 1.5, 0, 2, 2)]),
        Bone("tail_stalk", "body", (0, 3.5, 3), cubes=[box(-1, 2.5, 3, 2, 2, 2)]),
        Bone("tail", "tail_stalk", (0, 3.5, 5), cubes=[box(0, 1, 5, 0, 5, 3)]),
        Bone("spines_top", "body", (0, 3.5, 0), cubes=[box(-1.5, 7, -1.5, 1, 1, 1), box(0.5, 7, -0.5, 1, 1, 1), box(-1, 7, 1, 1, 1, 1)]),
        Bone("spines_bottom", "body", (0, 3.5, 0), cubes=[box(-1.5, -1, -1, 1, 1, 1), box(0.5, -1, 0.5, 1, 1, 1)]),
        Bone("spines_back", "body", (0, 3.5, 0), cubes=[box(-2.5, 4.5, 3, 1, 1, 1), box(1.5, 1.5, 3, 1, 1, 1)]),
        Bone("spines_front", "body", (0, 3.5, 0), cubes=[box(-2, 5, -4, 1, 1, 1), box(1, 5, -4, 1, 1, 1)]),
    ] + left + mirror(left)


def _face_density() -> dict:
    return _fish.eye_density({"mouth:north": 4, "body:north": 2})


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


def _eye(p, n):
    x, y, z = p
    if n[0] == 0:
        return _r(BODY, 2) if n[1] >= 0 else _r(BELLY, 1)
    u, v = (z + 2.5) / 2, (6 - y) / 2
    return hexc(_fish.eye_pixel(u, v, skin=BODY[1] if v < 0.5 else BODY[0], lid=BODY[3], ring=EYE_RING,
                                iris=(EYE_RING, IRIS, "#a8d8a0"), pupil=PUPIL, glint=GLINT))


def _mouth(p, n):
    x, y, z = p
    if n[2] >= 0:
        return _r(BODY, 1) if n[1] >= 0 else _r(BELLY, 1)
    # 8 x 8 texels on the front: round pale lips, two white beak plates (fused teeth), a dark gap
    u, v = (x + 1) / 2, (4 - y) / 2
    d = math.hypot(u - 0.5, v - 0.5) * 2
    if d > 1.0:
        return _r(BODY, 1)
    if d > 0.62:  # thick pouting lips
        return hexc(LIP_PALE) if v < 0.7 else hexc(LIP)
    if 0.45 < v < 0.6:
        return hexc(GAP)
    # the four fused teeth that give puffers their name (Tetraodontidae): two plates above, two below
    if abs(u - 0.5) < 0.07:
        return hexc(TOOTH_SEAM)
    return hexc(TOOTH)


def _paint(bone, p, n):
    x, y, z = p
    if bone.startswith("spines"):
        outward = {"spines_top": n[1] > 0, "spines_bottom": n[1] < 0, "spines_back": n[2] > 0,
                   "spines_front": n[2] < 0}.get(bone, n[0] != 0)
        return hexc(SPINE_TIP if outward else SPINE)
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
    hurt = _fish.hurt()
    hurt["bones"].update({n: {"scale": kf({0: [SPINE_REST] * 3, 0.1: [1.0] * 3, 0.3: [SPINE_REST] * 3})} for n in SPINE_BONES})
    death = _fish.death(lift=1.0)
    death["bones"].update({n: {"scale": kf({0: [SPINE_REST] * 3, 1.5: [SPINE_REST] * 3})} for n in SPINE_BONES})
    attack = _fish.dart(rear="tail_stalk")
    attack["bones"].update({n: {"scale": kf({0: [SPINE_REST] * 3, 0.1: [1.1] * 3, 0.4: [SPINE_REST] * 3})} for n in SPINE_BONES})
    return {"idle": clip(1.2, idle, loop=True),
            "walk": clip(0.5, walk, loop=True),
            "half": clip(1.0, _puff(1.5, 1.5, 0.75, 1.0), loop=True),
            "puff": clip(1.0, _puff(2.3, 4.0, 1.0, 1.0), loop=True),
            "flop": flop, "attack": attack, "hurt": hurt, "death": death}


SPEC = {
    "name": "Living Pufferfish", "name_de": "Stachel-Kugelfisch", "faction": "Living",
    "summary": "Kugelfisch in Vanilla-Gelb: runde Stirn, grosse Glupschaugen, Schnabelmaul mit Zahnplatte, olivgrüne Sattelbänder und Punkte, weisser Bauch, türkise Flossen weit hinten. Bläht sich in zwei Stufen auf und stellt sechs Gruppen Stacheln mit dunklen Spitzen auf.",
    "abilities": ["Bläht sich gegen Monster auf (Stachelstoss)", "Verschont Spieler, die ihn nicht angreifen", "Giftstacheln (Schere oder Jagd) als Wurfwaffe"],
    "sounds": [],
    "bones": bones, "clips": clips, "scale": 0.6, "bounds": (1.5, 1.5),
    "density": 1, "post_geo": _post_geo,
    "materials": [("*", surface_material(_paint))],
}
