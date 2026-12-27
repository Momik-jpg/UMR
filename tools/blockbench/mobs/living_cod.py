"""Living Cod (Schwarm-Kabeljau, V2 after the UMR quality rules of living_axolotl/octopus).

Natural reference (Atlantic cod, Gadus morhua): a heavy, deep-bellied fish with a big head, an
overhanging upper jaw (the chin barbel is left out on purpose); three rounded dorsal fins and two anal fins, a
broad, almost square tail; olive-brown back with dense leopard spots that fade into a sand flank,
the pale lateral line that arches over the pectoral fin, a cream belly.

Build (faces -Z, left = +X): every body segment is a core with a narrower back ridge and belly
keel, so the cross-section is rounded instead of a box; skull with a forehead step, snout, hinged
lower jaw, gill covers that stand out from the skull, bulging eyes; the body bends in two segments
(body, body_back) plus the peduncle and a tail fin plane. Fins are cut-out planes with rays.
Texture at 1 texel per model pixel (eyes and snout/jaw front 2), painted by rules: light from above,
darker seams and undersides, deliberate spots and lateral line, plain friendly Minecraft eyes.
Rendered at 0.62 (about 1.1 blocks long, hitbox 0.7 x 0.45).
"""
from __future__ import annotations

import math

from surface import cell_spots, hash01, hexc, surface_material
from umr_mob import Bone, box, clip, kf, mirror, to_geo_hd
from mobs import _fish, _soft
from mobs._marine_motion import loop_track

# ramps light -> dark
BACK = ["#7b6c44", "#6a5c38", "#58492b", "#463a21"]
FLANK = ["#cdb680", "#bba36c", "#a68e5a", "#8e784a"]
BELLY = ["#f2ecd6", "#e6dcc0", "#d6caa8"]
SPOT, SPOT_DARK = "#5a4a28", "#443720"
LINE, LINE_SHADE = "#f4eed8", "#d8cca6"
FIN = ["#a48c5c", "#8c764a", "#6e5c38", "#4e4028"]
PUPIL, GLINT = "#0d0b07", "#fbf8ee"
EYE_RING = "#b8943c"


def bones() -> list[Bone]:
    left = [
        Bone("eye_left", "head", (2, 5, -6.5), cubes=[box(1.5, 4, -7.5, 1, 2, 2)]),
        Bone("fin_pectoral_left", "body", (2, 3.5, -3), rotation=(0, -35, 30), cubes=[box(2, 3.5, -3, 4, 0, 3)]),
        Bone("fin_pelvic_left", "body", (1, 0.5, -3), rotation=(0, 0, 25), cubes=[box(1, -1.5, -3.5, 0, 2, 3)]),
    ]
    return [
        Bone("root", None, (0, 4, 0)),
        Bone("body", "root", (0, 4, 0), cubes=[box(-2, 1, -4, 4, 6, 8), box(-1.5, 7, -3, 3, 1, 6), box(-1.5, 0, -3, 3, 1, 6)]),
        Bone("head", "body", (0, 4, -4), cubes=[box(-2, 1.5, -8, 4, 5, 4), box(-1.5, 6.5, -7, 3, 1, 3),
                                                box(-1.5, 3, -10, 3, 3, 2), box(-1.5, 0.5, -7, 3, 1, 3),
                                                        box(-1.5, 2, -4, 3, 4, 1)]),
        Bone("gill_cover", "head", (0, 4, -4.5), cubes=[box(-2.5, 1.5, -5, 5, 4, 1)]),
        Bone("jaw", "head", (0, 3, -7), cubes=[box(-1.5, 2, -9.5, 3, 1, 2.5)]),
        Bone("fin_dorsal_front", "body", (0, 8, -1), cubes=[box(0, 8, -3, 0, 4, 5)]),
        Bone("body_back", "body", (0, 4, 4), cubes=[box(-1.5, 1.5, 4, 3, 5, 5), box(-1, 6.5, 4, 2, 1, 4), box(-1, 0.5, 4, 2, 1, 4),
                                                             box(-1, 2, 3, 2, 4, 1)]),
        Bone("fin_dorsal_mid", "body_back", (0, 7.5, 6), cubes=[box(0, 7.5, 4, 0, 3, 4)]),
        Bone("fin_anal_front", "body_back", (0, 0.5, 6), cubes=[box(0, -1.5, 4, 0, 2, 4)]),
        Bone("peduncle", "body_back", (0, 4, 9), cubes=[box(-1, 2.5, 9, 2, 3, 3), box(-0.5, 3, 8, 1, 2, 1)]),
        Bone("fin_dorsal_back", "peduncle", (0, 5.5, 10), cubes=[box(0, 5.5, 9, 0, 2, 3)]),
        Bone("fin_anal_back", "peduncle", (0, 2.5, 10), cubes=[box(0, 0.5, 9, 0, 2, 3)]),
        Bone("tail", "peduncle", (0, 4, 12), cubes=[box(0, 0, 12, 0, 8, 6)]),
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


def _spot(p) -> int:
    """0 = no spot, 1 = spot, 2 = spot core (dense leopard spots, bigger on the back)."""
    d, cid = cell_spots((p[0] * 1.1, p[1] * 1.25, p[2] * 1.1), 1.7, jitter=0.4, salt=11)
    if hash01(cid & 0xFFFF, 3) < 0.2:
        return 0
    return 2 if d < 0.22 else 1 if d < 0.36 else 0


def _line_y(z: float) -> float:
    """The lateral line: high over the pectoral fin, then down to mid-height towards the tail."""
    return 5.2 - 1.4 * min(1.0, max(0.0, (z + 3) / 10))


def _flank(p, n, top: float, bottom: float):
    x, y, z = p
    rel = (y - bottom) / max(0.5, top - bottom)  # 0 belly .. 1 back
    if n[1] > 0:  # back seen from above: darkest olive, spotted, a lit midline
        s = _spot(p)
        if s:
            return hexc(SPOT_DARK if s == 2 else SPOT)
        return _r(BACK, 1 if abs(x) < 0.6 else 2)
    if n[1] < 0:  # underside: cream, shaded towards the seams
        return _r(BELLY, 1 if abs(x) < 1 else 2)
    if n[2] != 0:  # cross-section seams between segments read darker
        return _r(FLANK, 3) if rel > 0.3 else _r(BELLY, 2)
    if abs(y - _line_y(z)) < 0.5 and rel > 0.25:
        return hexc(LINE if _i(z) % 3 else LINE_SHADE)
    if rel > 0.68:
        s = _spot(p)
        if s:
            return hexc(SPOT_DARK if s == 2 else SPOT)
        return _r(BACK, 0 if rel < 0.82 else 1)
    if rel > 0.22:
        s = _spot(p) if rel > 0.4 else 0
        if s:
            return hexc(SPOT)
        # scale rows: every fourth texel a shade darker, staggered (fine scale sheen)
        sheen = (_i(z) + _i(y) * 2) % 4 == 0
        return _r(FLANK, (1 if rel > 0.5 else 0) + (1 if sheen else 0))
    return _r(BELLY, 0 if rel < 0.1 else 1)


def _fin_shape(bone: str, y: float, z: float):
    """Position 0..1 from base to edge inside each fin outline, None outside (cut out)."""
    if bone == "fin_dorsal_front":  # rounded, highest in front
        u = (z + 3) / 5
        h = 4 * (1 - (u - 0.35) ** 2 * 1.6)
        t = (y - 8) / max(0.5, h)
    elif bone == "fin_dorsal_mid":
        u = (z - 4) / 4
        h = 3 * (1 - (u - 0.4) ** 2 * 2.0)
        t = (y - 7.5) / max(0.5, h)
    elif bone == "fin_dorsal_back":
        u = (z - 9) / 3
        h = 2 * (1 - (u - 0.4) ** 2 * 2.2)
        t = (y - 5.5) / max(0.5, h)
    elif bone in ("fin_anal_front", "fin_anal_back"):
        z0, top, length = (4, 0.5, 4) if bone == "fin_anal_front" else (9, 2.5, 3)
        u = (z - z0) / length
        h = 2 * (1 - (u - 0.45) ** 2 * 2.2)
        t = (top - y) / max(0.5, h)
    elif bone.startswith("fin_pelvic"):
        u = (z + 3.5) / 3
        h = 2 * (1 - u * 0.6)
        t = (0.5 - y) / max(0.5, h)
    else:
        return None
    if t > 1.0 or h <= 0.3:
        return None
    return t


def _fin(bone, p, n):
    x, y, z = p
    if bone == "tail":  # broad, almost square, slightly concave edge; rays fan from the peduncle
        d = z - 12
        half = 1.6 + d * 0.48
        dy = y - 4
        notch = 0.6 if abs(dy) < 1.2 else 0.0
        if abs(dy) > half or d > 5.5 - notch:
            return None
        if d > 4.6 - notch or abs(dy) > half - 0.6:
            return _r(FIN, 3)
        ray = _i((dy / max(1.0, half)) * 4 + 4) % 2 == 0
        return _r(FIN, 1 if ray else 0) if d < 2.5 else _r(FIN, 2 if ray else 1)
    if bone.startswith("fin_pectoral"):
        far = abs(x) - 2
        if far > 3.6 - (z + 3) * 0.4:
            return None
        ray = _i(z) % 2 == 0  # one ray per pixel: half-pixel rays read as a grid (moire) in the client
        return _r(FIN, 3) if far > 2.8 - (z + 3) * 0.4 else _r(FIN, 1 if ray else 0)
    t = _fin_shape(bone, y, z)
    if t is None:
        return None
    if t > 0.72:
        return _r(FIN, 3)  # dark rim
    ray = _i(z) % 2 == 0
    return _r(FIN, (1 if ray else 0) + (1 if t > 0.45 else 0))


def _eye(p, n):
    x, y, z = p
    if n[0] == 0:
        return _r(BACK, 2) if n[1] > 0 else _r(FLANK, 2)  # the skin around the bulge
    u, v = (z + 7.5) / 2, (6 - y) / 2
    return hexc(_fish.eye_pixel(u, v, skin=BACK[1] if v < 0.5 else FLANK[1], ring=EYE_RING,
                                pupil=PUPIL, glint=GLINT))


def _head(bone, p, n):
    x, y, z = p
    if bone == "gill_cover":
        if n[0] != 0:
            if z > -4.5:
                return _r(FLANK, 3)  # rear edge of the gill cover: a dark seam
            return _r(BACK, 0) if y > 4.5 else _r(FLANK, 1) if y > 2.5 else _r(BELLY, 1)
        if n[1] > 0:
            return _r(BACK, 2)
        if n[1] < 0:
            return _r(BELLY, 2)
        return _r(FLANK, 2)
    if bone == "jaw":
        if n[1] > 0:
            return _r(BELLY, 2)  # inside of the jaw in skin tone: no red stripe when it breathes
        if n[2] < 0:  # the lower jaw sits back under the overhanging snout
            return _r(FLANK, 1) if y > 2.5 else _r(BELLY, 1)
        return _r(BELLY, 1) if n[1] < 0 else _r(FLANK, 1) if y > 2.5 else _r(BELLY, 0)
    # skull, forehead step, snout, throat
    if n[1] > 0:
        s = _spot(p)
        return hexc(SPOT) if s == 2 else _r(BACK, 1 if abs(x) < 0.8 else 2)
    if n[1] < 0:
        return _r(BELLY, 1)
    if n[2] < 0:
        if z < -9.9:  # snout tip: plain skin, the mouth is only drawn along the sides
            return _r(FLANK, 1) if y < 3.5 else _r(FLANK, 0) if y < 5.0 else _r(BACK, 1)
        return _r(FLANK, 2)
    if n[2] > 0:
        return _r(FLANK, 3)
    # no painted mouth: the hinged jaw under the snout shapes it
    if y > 5.0:  # cheeks: olive crown, sand cheek, cream throat
        return _r(BACK, 0 if y < 6 else 1)
    if y > 2.5:
        return _r(FLANK, 0 if z < -8 else 1)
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
    return _flank(p, n, 5.5, 2.5)  # peduncle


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
    return {"jaw": {"rotation": loop_track(period, lambda t: [6 + 6 * math.sin(2 * math.pi * t / period), 0, 0])},
            "gill_cover": {"scale": loop_track(period, lambda t: [1 + 0.06 * math.sin(2 * math.pi * t / period - 0.6), 1, 1])}}


def clips() -> dict:
    fins = ("fin_pectoral_left", "fin_pectoral_right")
    idle = _fish.swim(1.6, 14, fin_beat=22, fins=fins, extra=_breath(1.6))
    idle["peduncle"] = {"rotation": loop_track(1.6, lambda t: [0, 9 * _fish._w(t / 1.6, -0.3), 0])}
    walk = _fish.swim(0.6, 26, fin_beat=8, fin_fold=35, bob=0.15, fins=fins, extra=_breath(0.6))
    walk["peduncle"] = {"rotation": loop_track(0.6, lambda t: [0, 16 * _fish._w(t / 0.6, -0.3), 0])}
    attack = _fish.dart()
    attack["bones"]["jaw"] = {"rotation": kf({0: [0, 0, 0], 0.06: [34, 0, 0], 0.13: [0, 0, 0], 0.4: [0, 0, 0], 0.46: [8, 0, 0], 0.55: [0, 0, 0]})}
    return {"idle": clip(1.6, idle, loop=True), "walk": clip(0.6, walk, loop=True),
            "flop": _fish.flop(drop=2.0), "attack": attack, "hurt": _fish.hurt(jaw="jaw"), "death": _fish.death(jaw="jaw")}


SPEC = {
    "name": "Living Cod", "name_de": "Schwarm-Kabeljau", "faction": "Living",
    "summary": "Atlantischer Kabeljau: schwerer Kopf mit Kinnbartel und Kiemendeckeln, gerundeter Körper aus Kern, Rückengrat und Bauchkiel, drei Rücken- und zwei Afterflossen, fast gerade Schwanzflosse; olivbrauner Rücken mit Leopardenflecken, helle Seitenlinie, cremefarbener Bauch. Schwimmt in Schwärmen, die sich um Angelhaken sammeln.",
    "abilities": ["Schwarm sammelt sich um den Angelhaken", "Schwarmfang: doppelt so schneller Biss und Bonusfisch", "Lebertran"],
    "sounds": [],
    "bones": bones, "clips": clips, "scale": 0.62, "bounds": (2, 1),
    "fix_zfight": False,  # overlapping faces carry the same colour; shrinking them would open slits
    "density": 1, "post_geo": _post_geo, "details": _soft.fill_borders,
    "materials": [("*", surface_material(_paint))],
    "contact_shadow": {"radius": 2.0},  # contact shadow of the cubes baked into the texture
}
