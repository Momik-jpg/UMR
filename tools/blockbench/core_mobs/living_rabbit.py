"""Watchful Rabbit of UMR Core: the tilted slabs of the vanilla rabbit in our coats, with a pale bib and white scut."""
from __future__ import annotations

from core_mobs._quad import SIDES, carried, ramp
from core_mobs._vanilla import Kinds, face_uv, fall_clip, tone
from mobs.living_rabbit import COATS, DARK, PINK, SNOW
from umr_mob import Bone, box

KINDS = Kinds()


def bones() -> list[Bone]:
    out = [
        Bone("root", None, (0, 0, 0)),
        Bone("body", "root", (0, 4, 4)),
        Bone("trunk", "body", (0, 5, 8), rotation=(-20, 0, 0), cubes=[("coat", box(-3, 2, -2, 6, 5, 10))]),
        Bone("tail", "body", (0, 4, 7), rotation=(-20, 0, 0), cubes=[("scut", box(-1.5, 2.5, 7, 3, 3, 2))]),
        Bone("head", "body", (0, 8, -1), cubes=[("head", box(-2.5, 8, -6, 5, 4, 5)), ("nose", box(-0.5, 9.5, -6.5, 1, 1, 1))]),
    ]
    for side, s in SIDES:
        x = s * 3
        out += [Bone(f"ear_{side}", "head", (s * 1.5, 12, -1.5), rotation=(0, -15 * s, 0), cubes=[("ear", box(0.5 if s > 0 else -2.5, 12, -2, 2, 5, 1))]),
                Bone(f"leg_front_{side}", "body", (x, 7, -1), rotation=(-10, 0, 0), cubes=[("paw", box(x - 1, 0, -2, 2, 7, 2))]),
                Bone(f"leg_back_{side}", "body", (x, 6.5, 3.7)),
                Bone(f"haunch_{side}", f"leg_back_{side}", (x, 6.5, 3.7), rotation=(-20, 0, 0), cubes=[("haunch", box(x - 1, 2.5, 3.7, 2, 4, 5))]),
                Bone(f"leg_back_{side}_lower", f"leg_back_{side}", (x, 1, 6), cubes=[("foot", box(x - 1, 0, 0, 2, 1, 7))])]
    return KINDS.strip(out)


def painter(name: str):
    coat, belly, iris = COATS[name]
    fur, pale, dark = ramp(coat)[1:], ramp(belly), ramp(DARK)[1:]
    white = coat is SNOW
    base = 2.4 if white else 1.9

    def paint(kind, bone, p, n):
        x, y, z = p
        side = abs(n[0]) > 0.5
        if kind == "nose":
            return PINK
        if kind == "head":
            if side and 10 <= y < 11 and -5 <= z < -4:
                return iris
            if side and 10 <= y < 11 and z < -5:
                return "#ffffff" if not white else SNOW.ramp[2]
            if name == "_caerbannog" and n[2] < -0.5 and 0.5 < x < 1.5:
                return "#c98a86"
            if name in ("_toast", "_white_splotched") and (side and z > -5 and y > 9 or n[1] > 0.5 and abs(x) > 1.4):
                return tone(dark, p, n, 1.6, 3)
            if n[1] < -0.5 or n[2] < -0.5 and y < 10:
                return pale[-2]
            return tone(fur, p, n, base + 0.3, 4)
        if kind == "ear":
            if n[2] < -0.5 and y < 16 and (abs(x) < 1.5):
                return PINK
            return tone(dark if name in ("_toast", "_white_splotched") else fur, p, n, 1.6 if y < 16 else 0.8, 5)
        if kind == "scut":
            return SNOW.ramp[0 if n[1] > 0.5 or n[2] > 0.5 else 2]
        if kind in ("paw", "foot"):
            low = n[1] < -0.5 or kind == "paw" and y < 2
            return pale[-1 if not low else -2] if low else tone(fur, p, n, base, 6)
        if kind == "coat":
            if n[2] < -0.5 and abs(x) < 2 or n[1] < -0.5:
                return pale[-2]
            if name == "_white_splotched" and z > 1 + face_uv(p, n)[0] % 2 or name == "_toast" and z > 4:
                return tone(dark, p, n, 1.6, 7)
        elif name in ("_white_splotched", "_toast"):
            return tone(dark, p, n, 1.8, 7)
        return tone(fur, p, n, base + (0.3 if kind == "haunch" else 0), 8)
    return KINDS.material(paint)


def clips() -> dict:
    return {**carried("living_rabbit", bones(), ("death",)), "death": fall_clip(1.0, 3)}


SPEC = {"name": "Rabbit", "name_de": "Kaninchen", "bones": bones, "clips": clips, "materials": [("*", painter(""))],
        "texture_variants": {k: [("*", painter(k))] for k in COATS if k}, "min_contrast": (40, "a small animal with one coat colour")}
