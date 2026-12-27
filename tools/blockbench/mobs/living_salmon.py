"""Living Salmon (Wanderlachs, V2 after the UMR quality rules of living_axolotl/octopus).

Natural reference (Atlantic salmon, Salmo salar, male on the spawning run): a long, muscular
streamlined body, a small pointed head whose lower jaw grows into the hooked kype, black X-shaped
spots on a dark olive back, a copper-red flank with darker bars, a pale belly; the small adipose
fin of all salmonids between dorsal fin and tail, a deeply forked tail.

Build (faces -Z, left = +X): like living_cod every segment is a core with a narrower back ridge and
belly keel; a skull narrower than the body (streamlined), snout, hinged lower jaw with the kype
hook, gill covers, bulging eyes; body, body_back and the peduncle bend the body, the tail fin is a
forked plane. Texture at 1 texel per model pixel (eyes and snout/jaw front 2), light from above,
dark seams, deliberate X-spots and bars, plain friendly Minecraft eyes. Rendered at 0.68 (about 1.3 blocks long,
hitbox 0.7 x 0.4). Swims with a strong tail beat, leaps out of the water (clip "leap"), flops on land.
"""
from __future__ import annotations

import math

from surface import cell_spots, hash01, hexc, surface_material
from umr_mob import Bone, box, clip, kf, mirror, to_geo_hd
from mobs import _fish, _soft
from mobs._marine_motion import loop_track

BACK = ["#46583c", "#3a4a32", "#2e3c28", "#222e1e"]
FLANK = ["#d86a52", "#c4523e", "#a83f34", "#86302c"]
BRONZE = ["#9c8a56", "#857446", "#6a5c38"]
BELLY = ["#f4ece6", "#e4d6ce", "#cdbcb2"]
SPOT, BAR = "#141a10", "#7a2a28"
FIN = ["#7a5a44", "#62463a", "#4a342c", "#33231e"]
PUPIL, GLINT = "#0b0907", "#fbf6ec"
KYPE = "#c9b8a6"
EYE_RING = "#b89a48"


def bones() -> list[Bone]:
    left = [
        Bone("eye_left", "head", (1.5, 5.5, -7.5), cubes=[box(1, 4.5, -8.5, 1, 2, 2)]),
        Bone("fin_pectoral_left", "body", (2, 2.5, -4), rotation=(0, -35, 35), cubes=[box(2, 2.5, -4, 4, 0, 3)]),
        Bone("fin_pelvic_left", "body", (1, 0.5, 1), rotation=(0, 0, 25), cubes=[box(1, -1.5, 1, 0, 2, 3)]),
    ]
    return [
        Bone("root", None, (0, 4, 0)),
        Bone("body", "root", (0, 4, 0), cubes=[box(-2, 1, -5, 4, 6, 9), box(-1.5, 7, -4, 3, 1, 7), box(-1.5, 0, -4, 3, 1, 7)]),
        Bone("head", "body", (0, 4, -5), cubes=[box(-1.5, 1.5, -9, 3, 5, 4), box(-1, 6.5, -8, 2, 1, 3),
                                                box(-1, 3.5, -11, 2, 2, 2), box(-1, 0.5, -8, 2, 1, 3),
                                                        box(-1, 2, -5, 2, 4, 1)]),
        Bone("gill_cover", "head", (0, 4, -5.5), cubes=[box(-2, 1.5, -6, 4, 4, 1)]),
        Bone("jaw", "head", (0, 3, -8), cubes=[box(-1, 2.5, -11, 2, 1, 3), box(-0.5, 3, -12, 1, 1.5, 1)]),
        Bone("fin_dorsal", "body", (0, 8, 0), cubes=[box(0, 8, -2, 0, 4, 5)]),
        Bone("body_back", "body", (0, 4, 4), cubes=[box(-1.5, 1.5, 4, 3, 5, 6), box(-1, 6.5, 4, 2, 1, 4), box(-1, 0.5, 4, 2, 1, 5),
                                                             box(-1, 2, 3, 2, 4, 1)]),
        Bone("fin_adipose", "body_back", (0, 6.5, 9), cubes=[box(0, 6.5, 8, 0, 2, 2)]),
        Bone("fin_anal", "body_back", (0, 0.5, 7), cubes=[box(0, -1.5, 5.5, 0, 2, 4)]),
        Bone("peduncle", "body_back", (0, 4, 10), cubes=[box(-1, 2.5, 10, 2, 3, 3), box(-0.5, 3, 9, 1, 2, 1)]),
        Bone("tail", "peduncle", (0, 4, 13), cubes=[box(0, -1, 13, 0, 10, 6)]),
    ] + left + mirror(left)


def _face_density() -> dict:
    return _fish.eye_density({"head:north": 2, "jaw:north": 2, "head:east": 2, "head:west": 2})


def _post_geo(geo: dict) -> None:
    desc = geo["minecraft:geometry"][0]["description"]
    geo.clear()
    geo.update(to_geo_hd(bones(), desc["identifier"], density=2, bounds=(desc["visible_bounds_width"], desc["visible_bounds_height"]),
                         sizes=(64, 128, 256), face_density=_face_density()))
    _soft.pad_rects(geo, planes=False)


def _r(ramp, i):
    return hexc(ramp[max(0, min(len(ramp) - 1, i))])


def _i(v: float) -> int:
    return math.floor(v + 1e-4)


def _xspot(p) -> bool:
    """Black X-spots: a cross of texels around jittered centres, on the back and upper flank."""
    x, y, z = p
    d, cid = cell_spots((x * 0.9, y * 1.1, z * 0.9), 1.8, jitter=0.35, salt=5)
    if hash01(cid & 0xFFFF, 9) < 0.3:
        return False
    return d < 0.3


def _flank(p, n, top: float, bottom: float):
    x, y, z = p
    rel = (y - bottom) / max(0.5, top - bottom)
    if n[1] > 0:
        if _xspot(p):
            return hexc(SPOT)
        return _r(BACK, 1 if abs(x) < 0.6 else 2)
    if n[1] < 0:
        return _r(BELLY, 1 if abs(x) < 1 else 2)
    if n[2] != 0:
        return _r(BACK, 3) if rel > 0.6 else _r(FLANK, 3) if rel > 0.25 else _r(BELLY, 2)
    if rel > 0.7:
        if _xspot(p):
            return hexc(SPOT)
        return _r(BACK, 0 if rel < 0.85 else 1)
    if rel > 0.25:
        if _xspot(p) and rel > 0.55:
            return hexc(SPOT)
        bar = _i(z + 0.5) % 4 == 0 and rel > 0.35  # the darker spawning bars across the red flank
        if bar:
            return hexc(BAR)
        sheen = (_i(z) + _i(y) * 2) % 4 == 0
        return _r(FLANK, (0 if rel < 0.45 else 1) + (1 if sheen else 0))
    return _r(BELLY, 0 if rel < 0.12 else 1)


def _fin(bone, p, n):
    x, y, z = p
    if bone == "tail":  # deeply forked: two pointed lobes
        d = z - 13
        dy = y - 4
        half = 1.5 + d * 0.62
        fork = max(0.0, d - 3.0) * 0.6  # the cut between the lobes deepens towards the edge
        if abs(dy) > half or abs(dy) < fork or d > 5.8:
            return None
        if abs(dy) > half - 0.6 or abs(dy) < fork + 0.6:
            return _r(FIN, 3)
        ray = _i((dy / max(1.0, half)) * 5 + 5) % 2 == 0
        return _r(FIN, 1 if ray else 0) if d < 2.5 else _r(FIN, 2 if ray else 1)
    if bone.startswith("fin_pectoral"):
        far = abs(x) - 2
        if far > 3.6 - (z + 4) * 0.45:
            return None
        return _r(FIN, 3) if far > 2.8 - (z + 4) * 0.45 else _r(FIN, 1 if _i(z) % 2 == 0 else 0)  # one ray per pixel (no moire)
    if bone == "fin_adipose":  # small, fleshy, round
        u = (z - 8) / 2
        if y - 6.5 > 2 * (1 - (u - 0.4) ** 2 * 3):
            return None
        return _r(BACK, 1)
    if bone == "fin_dorsal":  # trapezoid, leading edge higher
        u = (z + 2) / 5
        h = 4 * (1 - 0.55 * u)
        t = (y - 8) / max(0.5, h)
    elif bone == "fin_anal":
        u = (z - 5.5) / 4
        h = 2 * (1 - 0.4 * u)
        t = (0.5 - y) / max(0.5, h)
    elif bone.startswith("fin_pelvic"):
        u = (z - 1) / 3
        h = 2 * (1 - u * 0.6)
        t = (0.5 - y) / max(0.5, h)
    else:
        return None
    if t > 1.0 or h <= 0.3:
        return None
    if t > 0.72:
        return _r(FIN, 3)
    return _r(FIN, (1 if _i(z) % 2 == 0 else 0) + (1 if t > 0.45 else 0))


def _eye(p, n):
    x, y, z = p
    if n[0] == 0:
        return _r(BACK, 1) if n[1] > 0 else _r(BRONZE, 2)
    u, v = (z + 8.5) / 2, (6.5 - y) / 2
    return hexc(_fish.eye_pixel(u, v, skin=BACK[0] if v < 0.5 else BRONZE[0], ring=EYE_RING,
                                pupil=PUPIL, glint=GLINT))


def _head(bone, p, n):
    x, y, z = p
    if bone == "gill_cover":
        if n[0] != 0:
            if z > -5.5:
                return _r(BACK, 3)  # rear edge
            if 3.5 < y < 4.5 and z < -5.75:
                return hexc(SPOT)  # the dark gill-cover spot
            return _r(BRONZE, 0) if y > 4 else _r(FLANK, 1) if y > 2.5 else _r(BELLY, 1)
        return _r(BACK, 2) if n[1] > 0 else _r(BELLY, 2) if n[1] < 0 else _r(BRONZE, 2)
    if bone == "jaw":  # pale kype, dark gape
        if n[1] > 0:
            return _r(BELLY, 2) if z > -11 else hexc(KYPE)  # skin tone inside: no red stripe
        if n[2] < 0:
            return hexc(KYPE)
        return hexc(KYPE) if y < 3 or z < -11 else _r(BELLY, 2)
    if n[1] > 0:
        return _r(BACK, 1 if abs(x) < 0.6 else 2)
    if n[1] < 0:
        return _r(BELLY, 1)
    if n[2] < 0:
        if z < -10.9:
            return _r(BRONZE, 1) if y < 5.0 else _r(BACK, 1)  # plain skin, mouth only on the sides
        return _r(BRONZE, 2)
    if n[2] > 0:
        return _r(BACK, 3)
    # no painted mouth: the hinged jaw under the snout shapes it
    if y > 5.0:  # olive crown, bronze cheek, pale throat
        return _r(BACK, 0)
    if y > 2.5:
        return _r(BRONZE, 0 if z < -9 else 1)
    return _r(BELLY, 0)


def _pattern(bone, p, n):
    if bone.startswith("fin") or bone == "tail":
        return _fin(bone, p, n)
    if bone.startswith("eye"):
        return _eye(p, n)
    if bone in ("head", "gill_cover", "jaw"):
        return _head(bone, p, n)
    if bone == "body":
        return _flank(p, n, 8.0, 0.0)
    if bone == "body_back":
        return _flank(p, n, 7.5, 0.5)
    return _flank(p, n, 5.5, 2.5)


def _paint(bone, p, n):
    """The pattern with stronger colours, scales on the flank and a shaded gill edge (half-pixel detail)."""
    fin = bone.startswith("fin") or bone == "tail"
    if fin and n[1 if bone.startswith("fin_pectoral") else 0] == 0:
        return None  # a fin is one plane: its rim has no faces
    c = _pattern(bone, p, n)
    if c is None or bone.startswith("eye"):
        return c
    k = 1.0
    if bone in ("body", "body_back", "peduncle") and n[0] != 0 and p[1] > 1.5:
        k = _fish.scale_row(p[2], p[1])
    elif fin and _fish.texel(p[1] if bone == "tail" else p[2]) % 2 == 0:
        k = 0.92
    return _fish.colour(c, light=k * 1.05, saturation=1.22)


def _breath(period: float) -> dict:
    return {"jaw": {"rotation": loop_track(period, lambda t: [5 + 5 * math.sin(2 * math.pi * t / period), 0, 0])},
            "gill_cover": {"scale": loop_track(period, lambda t: [1 + 0.06 * math.sin(2 * math.pi * t / period - 0.6), 1, 1])}}


def clips() -> dict:
    fins = ("fin_pectoral_left", "fin_pectoral_right")
    idle = _fish.swim(1.4, 12, fin_beat=18, fins=fins, extra=_breath(1.4))
    idle["peduncle"] = {"rotation": loop_track(1.4, lambda t: [0, 9 * _fish._w(t / 1.4, -0.3), 0])}
    walk = _fish.swim(0.5, 28, fin_beat=6, fin_fold=40, bob=0.2, fins=fins, extra=_breath(0.5))
    walk["peduncle"] = {"rotation": loop_track(0.5, lambda t: [0, 18 * _fish._w(t / 0.5, -0.3), 0])}
    leap = {"root": {"rotation": kf({0: [0, 0, 0], 0.15: [-35, 0, 0], 0.5: [0, 0, 8], 0.85: [30, 0, 0], 1.0: [0, 0, 0]})},
            "body_back": {"rotation": kf({0: [0, 0, 0], 0.1: [0, 28, 0], 0.2: [0, -28, 0], 0.3: [0, 15, 0], 0.5: [0, -5, 0], 1.0: [0, 0, 0]})},
            "peduncle": {"rotation": kf({0: [0, 0, 0], 0.1: [0, 20, 0], 0.2: [0, -20, 0], 0.3: [0, 10, 0], 1.0: [0, 0, 0]})},
            "tail": {"rotation": kf({0: [0, 0, 0], 0.1: [0, 45, 0], 0.2: [0, -45, 0], 0.3: [0, 30, 0], 0.5: [0, -10, 0], 1.0: [0, 0, 0]})}}
    attack = _fish.dart()
    attack["bones"]["jaw"] = {"rotation": kf({0: [0, 0, 0], 0.06: [34, 0, 0], 0.13: [0, 0, 0], 0.4: [0, 0, 0], 0.46: [8, 0, 0], 0.55: [0, 0, 0]})}
    return {"idle": clip(1.4, idle, loop=True), "walk": clip(0.5, walk, loop=True),
            "flop": _fish.flop(drop=2.0), "leap": clip(1.0, leap), "attack": attack,
            "hurt": _fish.hurt(jaw="jaw"), "death": _fish.death(jaw="jaw")}


SPEC = {
    "name": "Living Salmon", "name_de": "Wanderlachs", "faction": "Living",
    "summary": "Atlantischer Lachs im Laichkleid: kleiner spitzer Kopf mit Hakenkiefer und Kiemendeckel-Fleck, gerundeter Körper aus Kern, Rückengrat und Bauchkiel, olivgrüner Rücken mit schwarzen X-Flecken, kupferrote Flanken mit Streifen, Fettflosse und tief gegabelte Schwanzflosse. Klettert Wasserfälle hoch, springt aus dem Wasser und legt Rogen.",
    "abilities": ["Klettert Wasserfälle hoch, schwimmt gegen die Strömung", "Lachssprung aus dem Wasser", "Lachsrogen: neue Lachse ausbrüten"],
    "sounds": [],
    "bones": bones, "clips": clips, "scale": 0.68, "bounds": (2, 1),
    "fix_zfight": False,  # overlapping faces carry the same colour; shrinking them would open slits
    "density": 1, "post_geo": _post_geo, "details": _soft.fill_borders,
    "materials": [("*", surface_material(_paint))],
    "contact_shadow": {"radius": 2.0},  # contact shadow of the cubes baked into the texture
}
