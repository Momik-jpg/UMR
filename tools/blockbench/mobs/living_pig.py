"""Truffle Pig (Trüffelschwein), the UMR rework of the vanilla pig, in plain Minecraft blocks (density 2, faces -Z).

Keeps the vanilla pig's plan, a pink barrel on short legs with a flat snout, and adds what the old model lacks:
a high back over the shoulders, heavy jowls, a snout that stands out with a wet disc, floppy ears, trotters with a
cleft and a curled tail. Three coats by climate: pink (temperate), red-brown with a dark face (warm) and the woolly
cream Mangalitza with grey skin (cold). The saddle is a bone of its own, shown only on a saddled pig.
"""
from __future__ import annotations

from mobs._farm import Coat, along, eye, legs, quad_clips, t
from mobs._folk import Kinds, tag
from mobs._form import finish, light
from mobs._pelt import band, disc, hair, tooth
from surface import hexc
from umr_mob import Bone, box

KINDS = Kinds()
COATS = {  # coat light -> dark, snout light -> dark, trotter
    "": (Coat("#f8c3bd", "#f2afab", "#e89a99", "#d98588", "#c26f75"), Coat("#f5a3a3", "#e58a8e", "#c96c74"), "#7d5450"),
    "_warm": (Coat("#c98052", "#b56b41", "#9d5834", "#824629", "#66351f"), Coat("#8f5a45", "#744434", "#573025"), "#3a231b"),
    "_cold": (Coat("#f3e6c9", "#e6d3ab", "#d5bc8d", "#bfa273", "#a08458"), Coat("#8d807b", "#746863", "#59504c"), "#3f3936"),
}
LEATHER, STRAP, IRON = ("#8a4a26", "#74391c", "#5a2a14"), "#46210f", "#b9b9b9"


def bones() -> list[Bone]:
    out = [
        Bone("root", None, (0, 0, 0)),
        Bone("body", "root", (0, 9, 0), cubes=tag("coat", [box(-5, 5, -8, 10, 9, 16), box(-4, 13, -7, 8, 2, 10),
                                                        box(-5.5, 6, -7, 11, 7.5, 4.5), box(-5.5, 5.5, 2.5, 11, 8, 6)])),   # shoulders, hams
        Bone("saddle", "body", (0, 14, 0), cubes=[*tag("strap", box(-5.25, 4.75, -2, 10.5, 9.5, 2)),
                                                 *tag("saddle", [box(-4.5, 14, -5, 9, 1.5, 7.5), box(-3, 15, 1, 6, 1.5, 1.5)])]),
        Bone("head", "body", (0, 11, -7), cubes=[*tag("head", [box(-4, 7.5, -14, 8, 8, 8), box(-3, 15, -13, 6, 1, 6)]), *tag("jowl", box(-4.5, 6.5, -12, 9, 4.5, 5)),
                                                *tag("snout", box(-2.5, 8, -17, 5, 4, 3.5))]),
        Bone("jaw", "head", (0, 8, -13), cubes=tag("jaw", box(-2, 7, -16, 4, 1.5, 4))),
        Bone("tail", "body", (0, 11.5, 8), cubes=tag("tail", [box(-0.5, 11, 7.5, 1, 1, 2), box(-0.5, 11.5, 8.5, 2, 1, 1), box(0.5, 10, 8.5, 1, 2, 1)])),
    ]
    for side, s in (("left", 1), ("right", -1)):       # ears that flop down over the temples
        x = 3.5 if s > 0 else -5
        out.append(Bone(f"ear_{side}", "head", (s * 4, 15, -11), rotation=(-14, 0, s * -16), cubes=tag("ear", [
            box(x, 12, -13, 1.5, 3.5, 4), box(x, 11, -13, 1.5, 1.5, 2.5)])))
    leg = dict(hip=6.5, knee=3, thigh=(4, 4.5), foot=(3.5, 3.5))
    return KINDS.strip(out + legs(3, dict(leg, z=-5), dict(leg, z=5.5)))


def _painter(name: str):
    coat, skin, hoof = COATS[name]
    woolly, warm = name == "_cold", name == "_warm"

    def fur(k, a, b):
        if woolly:                                     # rows of locks, each with a dark lower edge
            row = t(b) // 5
            return coat(k + (t(b) % 5 == int((t(a) + 3 * (row % 2)) % 6 < 3)), soft=False)
        return hair(coat, k, a, b, 1, 0.14)

    def paint(kind, bone, p, n):
        x, y, z = p
        a = along(p, n)
        if kind == "strap":
            return hexc(IRON if abs(n[0]) > 0.5 and 8 < y < 9.5 else STRAP)
        if kind == "saddle":
            return hexc(LEATHER[2 if n[1] < -0.5 or y < 14.5 else 0 if n[1] > 0.5 and abs(x) < 3 and z < 0 else 1])
        if kind in ("coat", "tail"):
            if n[1] > 0.5:
                return fur(int(abs(x) > 3.5 + 0.5 * tooth(z, 2)), x, z)
            if n[1] < -0.5:
                return coat(3, soft=False)
            if name == "" and any(disc(z - c, y - h, r) for c, h, r in ((5.5, 11, 1.5), (-5, 9, 1))) and abs(n[0]) > 0.5:
                return coat(2, soft=False)                                  # two dusky spots on each side
            return fur(1 + band(y, a, (9, 7.5) if warm else (7.5,), 1), a, y)
        if kind in ("head", "jowl"):
            if kind == "head":
                e = eye(p, n, top=13, front=-14, half=4, colours=("#1c1212", "#ffffff", coat.ramp[3]))
                if e:
                    return e
            if n[1] < -0.5:
                return coat(3, soft=False)
            if warm and z < -10.5 - 0.5 * tooth(y, 2) and y < 12:
                return skin(int(y < 9), soft=False)
            if kind == "head" and n[2] < -0.5 and 13 < y < 13.5 and abs(x) > 2.5:
                return coat(3, soft=False)                                  # the brow over the small eyes
            if n[2] < -0.5 and 11 < y < 11.5 and abs(x) > 2.5 and kind == "jowl":
                return coat(0, soft=False)
            return fur(0 if n[1] > 0.5 else 1 + (y < 8.5 - 0.5 * tooth(a, 3)), a, y if n[1] < 0.5 else z)
        if kind == "snout":
            if n[2] < -0.5:                            # the wet disc with two nostrils
                if 9.5 < y < 11 and 0.5 < abs(x) < 1.5:
                    return skin(2, soft=False)
                return skin(1 if y < 8.5 or abs(x) > 2 else 0, soft=False)
            return skin(1, soft=False) if z < -16 else skin(0, soft=False) if woolly or warm else coat(1 + (y < 9.5), soft=False)
        if kind == "jaw":
            return hexc("#8e3d46") if n[1] > 0.5 else skin(1, soft=False)
        if kind == "ear":
            if n[0] * x < 0 and y < 14.5:
                return skin(1, soft=False)
            return coat(1 + band(y, a, (13, 11.5), 2), soft=False)
        if n[1] < -0.5 or y < 1.5:                     # trotter with its cleft
            cleft = n[2] < -0.5 and t(abs(x) - 1.25) == 3
            return hexc("#2a1a18") if cleft else hexc(hoof)
        if warm:
            return coat(3 + (y < 3.5 - 0.5 * tooth(a, 2)), soft=False)
        return hexc("#8d6a57" if t(a) % 3 else "#7b5a49") if y < 2 + 0.5 * tooth(a, 4) and not woolly else fur(1 + (y < 4.5 - 0.5 * tooth(a, 2)), a, y)
    return KINDS.material(paint)


def clips() -> dict:
    out = quad_clips(bones(), walk=(0.7, 0.62, 5.5, 34), run=(0.42, 0.42, 8.0, 50), graze=(0, 34), tail=16, nod=2.5)
    # rooting for truffles is the graze clip with the snout pushed through the soil
    from mobs._fk_gait import eased
    from umr_mob import clip
    z = [0, 0, 0]
    dig = {0.3: [36, 0, 0], 0.55: [26, 12, 0], 0.75: [38, 4, 0], 1.0: [26, -12, 0], 1.2: [38, -4, 0], 1.45: [26, 10, 0], 1.65: [38, 0, 0], 1.85: [10, 0, 0]}
    out["dig"] = clip(2.2, {
        "head": {"rotation": eased({0: z, **dig, 2.2: z}), "position": eased({0: z, 0.3: [0, -1, 0], 0.55: [0, -0.5, -1], 0.75: [0, -1, 0.5],
                                                                            1.0: [0, -0.5, -1], 1.2: [0, -1, 0.5], 1.45: [0, -0.5, -1], 1.65: [0, -1, 0.5], 1.85: z, 2.2: z})},
        "body": {"rotation": eased({0: z, 0.3: [4, 0, 0], 1.65: [4, 0, 0], 1.85: [-2, 0, 0], 2.2: z})},
        "tail": {"rotation": eased({t_ / 10: [0, 0, 24 * (-1) ** i * (0 < i < 11)] for i, t_ in enumerate((0, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22))})},
        "ear_left": {"rotation": eased({0: z, 0.3: [0, 0, 14], 1.7: [0, 0, 14], 2.2: z})},
        "ear_right": {"rotation": eased({0: z, 0.3: [0, 0, -14], 1.7: [0, 0, -14], 2.2: z})},
        "jaw": {"rotation": eased({0: z, 1.8: z, 1.95: [14, 0, 0], 2.05: [2, 0, 0], 2.2: z})}})
    return out


SPEC = {
    "name": "Truffle Pig", "name_de": "Trüffelschwein", "faction": "Living",
    "summary": "Das überarbeitete Schwein: Schlappohren, abgesetzter Rüssel, Ringelschwanz und drei Felle je nach Klima. "
               "Gefüttert wühlt es Trüffel aus dem Waldboden, seine Würfe haben zwei bis vier Ferkel.",
    "abilities": ["Wühlt nach dem Füttern Trüffel aus", "Würfe mit 2 bis 4 Ferkeln", "Drei Felle je nach Klima"],
    "sounds": [], "triggers": ["dig", "graze"],
    "bones": bones, "clips": clips, "scale": 1.0, "bounds": (2.5, 2), "density": 2,
    "materials": [("*", _painter(""))],
    "texture_variants": {name: [("*", _painter(name))] for name in ("_warm", "_cold")},
    "post_geo": finish, "details": light(skip=("saddle",)),
    "min_contrast": (60, "a light, even coat like the vanilla pig's"),
}
