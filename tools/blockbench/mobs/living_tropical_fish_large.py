"""Living Tropical Fish, shape B (Riff-Fisch, the tall vanilla shape: flopper, stripey, glitter,
blockfish, betty, clayfish).

Natural reference: tall, flat reef fish such as angelfish, tangs and butterflyfish: a deep disc of
a body, a short head with a small pointed mouth, a high dorsal sail and an anal fin that sweep back
towards the tail, long pelvic fins and a slightly notched tail.

Build (faces -Z, left = +X): same rig as shape A (living_tropical_fish.py) so both share the
behaviour; the body is a deep core with ridge and keel, the fins are cut-out planes with rays.
Texture at 2 texels per model pixel: greyscale body tinted with the vanilla base colour, a mask per
vanilla pattern tinted with the pattern colour and an untinted face layer (see _tropical.py).
Rendered at 0.45.
"""
from __future__ import annotations

from umr_mob import Bone, box, mirror, to_geo_hd
from mobs import _fish, _soft, _tropical

EYE = (6.25, -4.75, 1.5)  # top, front, size of the outer eye face
TAIL_MID = 4.0


def bones() -> list[Bone]:
    left = [
        Bone("eye_left", "head", (1.5, 5.5, -4), cubes=[box(1.52, 4.75, -4.75, 0, 1.5, 1.5)]),
        Bone("fin_pectoral_left", "body", (1.5, 3, -2), rotation=(0, -30, 30), cubes=[box(1.5, 3, -2, 3, 0, 2)]),
        Bone("fin_pelvic_left", "body", (0.8, 0, -1.5), rotation=(0, 0, 10), cubes=[box(0.8, -3.5, -2, 0, 4, 5)]),
    ]
    return [
        Bone("root", None, (0, 4, 0)),
        Bone("body", "root", (0, 4, 0), cubes=[box(-1.5, 0, -3, 3, 8, 7), box(-1, 8, -2, 2, 1, 5), box(-1, -1, -2, 2, 1, 5)]),
        Bone("head", "body", (0, 4, -3), cubes=[box(-1.5, 1.5, -5, 3, 5, 2), box(-1, 6.5, -4, 2, 1, 1), box(-1, 2.5, -6, 2, 3, 1)]),
        Bone("gill_cover", "head", (0, 4, -3), cubes=[box(-1.75, 1.5, -3, 3.5, 5, 1)]),
        Bone("fin_dorsal", "body", (0, 8.5, -1), cubes=[box(0, 6, -2, 0, 7.5, 8)]),
        Bone("body_back", "body", (0, 4, 4), cubes=[box(-1, 1, 4, 2, 6, 1), box(-1, 2, 5, 2, 4, 1)]),
        Bone("fin_anal", "body_back", (0, 0, 2), cubes=[box(0, -4.5, -1, 0, 5, 8)]),
        Bone("peduncle", "body_back", (0, 4, 6), cubes=[box(-0.5, 2.5, 6, 1, 3, 2)]),
        Bone("tail", "peduncle", (0, 4, 8), cubes=[box(0, 0.5, 8, 0, 7, 4)]),
    ] + left + mirror(left)


def fin_shape(bone: str, p, n):
    """0 at the fin base .. 1 at its edge, None outside the outline (cut out)."""
    x, y, z = p
    if bone == "tail":  # a broad fan, the rear edge slightly notched
        d, dy = z - 8, y - TAIL_MID
        half = 1.5 + d * 0.5
        rear = 3.2 + 0.7 * min(1.0, abs(dy) / max(0.5, half))
        if abs(dy) > half or d > rear:
            return None
        return max(d / rear, abs(dy) / half)
    if bone == "fin_dorsal":  # a sail: rises to the back, the tip sweeps over the peduncle
        u = (z + 2) / 8
        base = 8.5 if z < 3.5 else 8.5 - (z - 3.5) * 0.9
        h = 4.8 * (0.35 + 0.75 * u) if u < 0.7 else 4.8 * (0.875 - (u - 0.7) * 2.2)
        tip = base + h
        base = min(base, 9.0 if -2 <= z < 3 else 8.0 if z < 4 else 7.0 if z < 5 else 6.0)  # grows out of the back, no gap
        h = tip - base
        if y < base:
            return None
        t = (y - base) / max(0.3, h)
    elif bone == "fin_anal":  # its mirror below
        u = (z + 1) / 8
        top = 0.0 if z < 3.5 else (z - 3.5) * 0.8
        h = 4.2 * (0.35 + 0.75 * u) if u < 0.7 else 4.2 * (0.875 - (u - 0.7) * 2.2)
        if y > top:
            return None
        t = (top - y) / max(0.3, h)
    elif bone.startswith("fin_pectoral"):
        far = abs(x) - 1.5
        limit = 2.8 - (z + 2) * 0.6
        t = far / max(0.3, limit)
        h = limit
    elif bone.startswith("fin_pelvic"):  # long, thin, trailing back
        return _tropical.swept_fin(y, z, top=0.5, z0=-2.0, depth=3.6, length=4.8, width=1.2)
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
    "name": "Living Tropical Fish (tall)", "name_de": "Riff-Fisch (hoch)", "faction": "Living",
    "summary": "Hoher, flacher Rifffisch (Vanilla-Form B): tiefer Scheibenkörper, kurzer Kopf mit kleinem spitzem Maul, hohe Rückenflosse und Afterflosse, die nach hinten schwingen, lange Bauchflossen. Alle Vanilla-Farben und sechs Muster bleiben erhalten.",
    "abilities": ["Riff-Lotse: führt mit Seegras zum nächsten vergrabenen Schatz", "Putzerfisch: Schwarm lindert Gift und Abbaulähmung", "Bunte Schuppen: lässt Farbstoff seiner Grundfarbe fallen"],
    "sounds": [],
    "bones": bones, "clips": lambda: _tropical.clips(1.4, 0.5, 20), "scale": 0.45, "bounds": (1, 1),
    "fix_zfight": False,  # overlapping faces carry the same colour; shrinking them would open slits
    "density": 1, "post_geo": _post_geo, "details": _soft.fill_borders,
    "animation_prefix": "living_tropical_fish",  # same clip names as shape A: the entity keeps one animation set
    "min_contrast": (60, "greyscale body tinted with the vanilla base colour; light on purpose so dark dyes stay readable"),
    "materials": [("*", _tropical.base_material(SHAPE))],
    "texture_variants": _tropical.variants(SHAPE, _tropical.large_patterns(SHAPE), EYE),
    "triggers": ["guide", "nibble"],
    "contact_shadow": {"radius": 2.0},  # contact shadow of the cubes baked into the texture
}
