"""Living Tropical Fish, shape A (Riff-Fisch, the small vanilla shape: kob, sunstreak, snooper, dasher,
brinely, spotty).

Natural reference: small reef fish such as wrasses, damselfish and clownfish: a short, round body,
a blunt head with a small mouth, one long low dorsal fin, a small anal fin, paddling pectoral fins
and a fan tail with two lobes.

Build (faces -Z, left = +X): body core with a back ridge and belly keel, head with brow and short
snout, gill covers that stand out from the skull, bulging eyes; the body bends in body, body_back,
peduncle and the tail fin plane. Fins are cut-out planes with rays. Texture at 2 texels per model
pixel: a greyscale body tinted with the vanilla base colour, one mask per vanilla pattern tinted
with the pattern colour and an untinted face layer (see _tropical.py). Rendered at 0.45.
"""
from __future__ import annotations

from umr_mob import Bone, box, mirror, to_geo_hd
from mobs import _fish, _soft, _tropical

EYE = (4.75, -5.35, 1.5)  # top, front, size of the outer eye face
TAIL_MID = 3.0


def bones() -> list[Bone]:
    left = [
        Bone("eye_left", "head", (1.5, 4, -4.6), cubes=[box(1.52, 3.25, -5.35, 0, 1.5, 1.5)]),
        Bone("fin_pectoral_left", "body", (1.5, 2.5, -2), rotation=(0, -30, 30), cubes=[box(1.5, 2.5, -2, 3, 0, 2)]),
        Bone("fin_pelvic_left", "body", (0.8, 0, -2), rotation=(0, 0, 10), cubes=[box(0.8, -1.5, -2.5, 0, 2, 4)]),
    ]
    return [
        Bone("root", None, (0, 3, 0)),
        Bone("body", "root", (0, 3, 0), cubes=[box(-1.5, 0.5, -3, 3, 5, 6), box(-1, 5.5, -2, 2, 1, 4), box(-1, -0.5, -2, 2, 1, 4)]),
        Bone("head", "body", (0, 3, -3), cubes=[box(-1.5, 1, -6, 3, 4, 3), box(-1, 5, -5, 2, 1, 2), box(-1, 1.5, -7, 2, 3, 1)]),
        Bone("gill_cover", "head", (0, 3, -3), cubes=[box(-1.75, 1, -3.4, 3.5, 4, 1)]),
        Bone("fin_dorsal", "body", (0, 6.5, -1), cubes=[box(0, 4.5, -2.5, 0, 5, 8)]),
        Bone("body_back", "body", (0, 3, 3), cubes=[box(-1, 1, 3, 2, 4, 2), box(-1, 1.5, 5, 2, 3, 1)]),
        Bone("fin_anal", "body_back", (0, 1, 4), cubes=[box(0, -1, 3, 0, 2, 3)]),
        Bone("peduncle", "body_back", (0, 3, 6), cubes=[box(-0.5, 1.5, 6, 1, 3, 2)]),
        Bone("tail", "peduncle", (0, 3, 8), cubes=[box(0, -0.5, 8, 0, 7, 4)]),
    ] + left + mirror(left)


def _back_top(z: float) -> float:
    """Top of the back under the dorsal fin (ridge, body, rear body, peduncle)."""
    return 6.5 if -2 <= z < 2 else 5.5 if z < 3 else 5.0 if z < 5 else 4.5


def fin_shape(bone: str, p, n):
    """0 at the fin base .. 1 at its edge, None outside the outline (cut out)."""
    x, y, z = p
    if bone == "tail":  # fan with two rounded lobes and a shallow notch
        d, dy = z - 8, y - TAIL_MID
        half = 1.3 + d * 0.65
        rear = 3.0 + 1.0 * min(1.0, abs(dy) / max(0.5, half))
        if abs(dy) > half or d > rear:
            return None
        return max(d / rear, abs(dy) / half)
    if bone == "fin_dorsal":  # long, low, highest in the middle; it grows out of the back all along
        u = (z + 2.5) / 8
        h = 2.8 * (1 - (u - 0.5) ** 2 * 2.6)
        base = _back_top(z)  # Momik: the fin floated over the rear body with a gap
        if y < base:
            return None
        tip = 6.5 + h
        h = tip - base
        t = (y - base) / max(0.3, h)
    elif bone == "fin_anal":
        u = (z - 3) / 3
        h = 2 * (1 - (u - 0.4) ** 2 * 2.5)
        t = (1 - y) / max(0.3, h)
    elif bone.startswith("fin_pectoral"):
        far = abs(x) - 1.5
        limit = 2.8 - (z + 2) * 0.6
        t = far / max(0.3, limit)
        h = limit
    elif bone.startswith("fin_pelvic"):
        return _tropical.swept_fin(y, z, top=0.5, z0=-2.5, depth=1.8, length=3.6)
    else:
        return None
    if t > 1.0 or h <= 0.3:
        return None
    return t


def mouth(x: float, y: float, z: float, n) -> str | None:
    """No painted mouth: the snout's shape shows it (painted lines read as stripes under water)."""
    return None


SHAPE = _tropical.Shape(bones(), EYE, mouth, fin_shape)
SHAPE.tail_mid = TAIL_MID


def _post_geo(geo: dict) -> None:
    desc = geo["minecraft:geometry"][0]["description"]
    geo.clear()
    geo.update(to_geo_hd(bones(), desc["identifier"], density=2, bounds=(desc["visible_bounds_width"], desc["visible_bounds_height"]),
                         sizes=(64, 128, 256), face_density=_tropical.eye_density()))
    _soft.pad_rects(geo, planes=False)


SPEC = {
    "name": "Living Tropical Fish", "name_de": "Riff-Fisch", "faction": "Living",
    "summary": "Kleiner Rifffisch (Vanilla-Form A): runder Körper mit Rückengrat und Bauchkiel, stumpfer Kopf, lange niedrige Rückenflosse, Fächerschwanz. Alle 16 × 16 Vanilla-Farben und die sechs Muster bleiben erhalten. Führt als Riff-Lotse zu vergrabenen Schätzen und putzt Taucher.",
    "abilities": ["Riff-Lotse: führt mit Seegras zum nächsten vergrabenen Schatz", "Putzerfisch: Schwarm lindert Gift und Abbaulähmung", "Bunte Schuppen: lässt Farbstoff seiner Grundfarbe fallen"],
    "sounds": [],
    "bones": bones, "clips": lambda: _tropical.clips(1.2, 0.45, 24), "scale": 0.45, "bounds": (1, 1),
    "fix_zfight": False,  # overlapping faces carry the same colour; shrinking them would open slits
    "density": 1, "post_geo": _post_geo, "details": _soft.fill_borders,
    "min_contrast": (60, "greyscale body tinted with the vanilla base colour; light on purpose so dark dyes stay readable"),
    "materials": [("*", _tropical.base_material(SHAPE))],
    "texture_variants": _tropical.variants(SHAPE, _tropical.small_patterns(SHAPE), EYE),
    "triggers": ["guide", "nibble"],
    "contact_shadow": {"radius": 2.0},  # contact shadow of the cubes baked into the texture
}
