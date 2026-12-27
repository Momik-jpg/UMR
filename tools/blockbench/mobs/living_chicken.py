"""Farm Chicken (Hofhuhn), the UMR rework of the vanilla chicken, in plain Minecraft blocks (density 2, faces -Z).

Hens keep the small white bird; the body now has a breast and a raised tail, the beak is a beak, wings lie against the
flanks. ``rooster_*`` bones (tall comb, sickle tail, hackle) show only on roosters, ``chick_*`` bones only on chicks: a
round yellow ball with a big head instead of a shrunken hen (drawn at half size like every baby).
Plumages: white (temperate), red-gold with a dark tail (``_warm``), slate blue (``_cold``).
"""
from __future__ import annotations

from mobs._farm import Coat, along, t
from mobs._fk_gait import Rig, eased, lift_root, plant_walk
from mobs._folk import Kinds, tag
from mobs._form import finish, light
from surface import hexc
from umr_mob import Bone, box, clip, cycle, kf, wave

KINDS = Kinds()
PLUMES = {  # body light -> dark, hackle light -> dark, tail light -> dark
    "": (Coat("#ffffff", "#f3f1ec", "#dfdcd5", "#c3bfb7"), Coat("#fbf3dc", "#efe2bf", "#d8c79c"), Coat("#e9e6df", "#cfcbc3", "#aeaaa2")),
    "_warm": (Coat("#c9793a", "#b3642b", "#964f20", "#753b17"), Coat("#f0b84a", "#dc9c33", "#b97a22"), Coat("#3d5a4a", "#2a4136", "#1c2c25")),
    "_cold": (Coat("#8e99a6", "#78838f", "#626c78", "#4c545f"), Coat("#5b6470", "#4a525d", "#3a414a"), Coat("#454c57", "#353b44", "#272c33")),
}
CHICK = Coat("#ffe98a", "#fbd95f", "#edc146", "#cf9f33")
BEAK, LEG, COMB = ("#f7c34a", "#dc9a2c", "#a86f1d"), ("#eab04a", "#cc8c31", "#9c6622"), ("#e8322e", "#c51f22", "#8f1518")
EYE = "#120d0c"
Z = [0, 0, 0]


def bones() -> list[Bone]:
    out = [
        Bone("root", None, (0, 0, 0)),
        Bone("body", "root", (0, 7, 0), cubes=tag("plume", [box(-3, 5, -4, 6, 5.5, 8), box(-2.5, 4.5, -5, 5, 5, 2)])),
        Bone("tail", "body", (0, 9, 3.5), rotation=(-18, 0, 0), cubes=tag("tail", [box(-2, 8, 3, 4, 3, 3), box(-1.5, 10, 4, 3, 2.5, 2)])),
        Bone("rooster_tail", "tail", (0, 11, 4.5), cubes=tag("sickle", [box(-1, 11, 4, 2, 4, 2), box(-1, 13.5, 5, 2, 2, 3), box(-1, 11, 7, 2, 3.5, 1.5)])),
        Bone("head", "body", (0, 9.5, -4), cubes=[*tag("head", box(-2, 9, -6.5, 4, 6.5, 3.5)), *tag("beak", box(-1, 12, -8.5, 2, 1.5, 2.5)),
                                                 *tag("wattle", box(-1, 10, -7.5, 2, 2, 1.5)), *tag("comb", box(-0.5, 15, -6.5, 1, 1.5, 3))]),
        Bone("rooster_comb", "head", (0, 15, -5), cubes=[*tag("comb", [box(-0.5, 15, -7.5, 1, 2.5, 5), box(-0.5, 17, -5.5, 1, 1, 3.5)]),
                                                        *tag("wattle", box(-1, 9, -7.5, 2, 3, 1.5))]),
        Bone("rooster_hackle", "head", (0, 10, -4.5), cubes=tag("hackle", box(-2.5, 8, -7, 5, 4, 4.5))),
        # the chick: head, body and wing buds hang on the hen's bones, so every clip moves both
        Bone("chick_body", "body", (0, 5, 0), cubes=tag("chick", [box(-3.5, 3, -4, 7, 6, 7), box(-1.5, 6, 2.5, 3, 2, 2)])),
        Bone("chick_head", "head", (0, 8, -4), cubes=[*tag("chickhead", box(-3, 7.5, -7.5, 6, 6, 6)), *tag("beak", box(-1, 9, -9, 2, 1.5, 2))]),
    ]
    for side, s in (("left", 1), ("right", -1)):
        def b(a, y, z, w, h, d):
            return box(a if s > 0 else -(a + w), y, z, w, h, d)  # noqa: B023
        out += [Bone(f"wing_{side}", "body", (s * 3, 10, -0.5), cubes=tag("wing", [b(2.75, 6, -3, 1, 4, 5.5), b(2.75, 7, 2, 1, 2.5, 2)])),
                Bone(f"chick_wing_{side}", f"wing_{side}", (s * 3.5, 7.5, -0.5), cubes=tag("chick", b(3.25, 4.5, -2, 1, 3, 3.5))),
                Bone(f"leg_{side}", "body", (s * 1.5, 5.5, 0.5), cubes=tag("shank", box(s * 1.5 - 0.5, 2.5, 0, 1, 3.5, 1))),
                Bone(f"leg_{side}_lower", f"leg_{side}", (s * 1.5, 3, 0.5), cubes=[
                    *tag("shank", box(s * 1.5 - 0.5, 0.5, 0, 1, 2.5, 1)), *tag("toes", box(s * 1.5 - 1.25, 0, -2, 2.5, 1, 3))])]
    return KINDS.strip(out)


def _painter(name: str):
    body, hackle, tail = PLUMES[name]

    def feather(coat, k, a, y):
        """Rows of feather tips: the lower edge of every second feather is a tone darker."""
        row = t(y) // 3
        return coat(k + (t(y) % 3 == 0 and (t(a) + row) % 3 != 0), soft=False)

    def paint(kind, bone, p, n):
        x, y, z = p
        a = along(p, n)
        up, down = n[1] > 0.5, n[1] < -0.5
        if kind == "plume":
            return body(0.4 if up else 2.4, soft=False) if up or down else feather(body, 0 if y > 8.5 else 1, a, y)
        if kind == "wing":
            return body(1 if up else 2 + (t(y) % 3 == 0 and z > -2) if abs(n[0]) > 0.5 and y < 8.5 else 1, soft=False)
        if kind in ("tail", "sickle"):
            return tail((0 if up else 1) + (t(a) % 3 == 0), soft=False)
        if kind == "hackle":
            return hackle((0 if up or y > 10.5 else 1) + (t(y) + t(a) % 2 * 2 < t(9)), soft=False)
        if kind == "head":
            if 13 < y < 14 and (abs(n[0]) > 0.5 and -6 < z < -5 or n[2] < -0.5 and abs(x) > 1.5 and False):
                return hexc(EYE if y < 13.5 or z < -5.5 else "#ffffff")
            return (hackle if name else body)(0 if up or y > 13 else 1, soft=False)
        if kind == "chickhead":
            if abs(n[0]) > 0.5 and 10 < y < 11.5 and -6.5 < z < -5.5:
                return hexc("#ffffff" if y > 11 and z > -6 else EYE)
            return CHICK(0 if up else 1 + (y < 9) + (down), a, y)
        if kind == "chick":
            return CHICK(0 if up else 1.4 + (y < 4.5) + down, a, y)
        if kind == "beak":
            return hexc(BEAK[0 if up else 2 if down or t(y) % 3 == 0 else 1])
        if kind in ("comb", "wattle"):
            return hexc(COMB[0 if up else 2 if down else 1])
        return hexc(LEG[0 if up else 2 if down or (kind == "toes" and n[2] < -0.5 and t(x + 10) % 2) else 1])
    return KINDS.material(paint)


def clips() -> dict:
    rig = Rig(bones())
    legs = {f"leg_{s}": f"leg_{s}_lower" for s in ("left", "right")}

    def wings(fn):
        return {f"wing_{side}": {"rotation": fn(s)} for side, s in (("left", 1), ("right", -1))}

    # idle (5 s): jerky looks, two pecks at the ground, a wing ruffle
    p = 5.0
    looks = {0: Z, 0.5: Z, 0.58: [0, 26, 4], 1.2: [0, 26, 4], 1.28: [0, -20, 0], 1.8: [0, -20, 0], 1.88: Z, 2.2: Z, 2.32: [72, 0, 0], 2.42: [54, 0, 0],
             2.52: [74, 0, 0], 2.64: [50, 0, 0], 2.74: [72, 0, 0], 2.95: Z, 3.6: Z, 3.68: [0, 0, 18], 4.3: [0, 0, 18], 4.38: Z, p: Z}
    idle = {"body": {"rotation": kf({0: Z, 2.2: Z, 2.32: [16, 0, 0], 2.74: [16, 0, 0], 2.95: Z, p: Z})}, "head": {"rotation": kf(looks)},
            "tail": {"rotation": cycle(p, 20, lambda ph: [3 * wave(2 * ph), 0, 4 * wave(4 * ph)])},
            **wings(lambda s: kf({0: Z, 3.9: Z, 3.98: [0, 0, s * -26], 4.06: [0, 0, s * -6], 4.14: [0, 0, s * -24], 4.25: Z, p: Z}))}

    def gait(period, duty, stride, fold, lean, flap):
        c = {"body": {"rotation": cycle(period, 16, lambda ph: [lean, 0, 3 * wave(ph)])},
             # the head stays behind and snaps forward, twice per cycle
             "head": {"rotation": cycle(period, 16, lambda ph: [-lean, 0, -3 * wave(ph)]), "position": cycle(period, 16, lambda ph: [0, 0, -0.7 * wave(2 * ph, 0.1)])},
             "tail": {"rotation": cycle(period, 16, lambda ph: [4 * wave(2 * ph), 0, 5 * wave(ph)])},
             **wings(lambda s: cycle(period, 16, lambda ph: [0, 0, s * (-flap + -flap * 0.6 * wave(2 * ph))]))}
        plant_walk(rig, c, legs, period, duty=duty, stride=stride, fold=fold, bend={leg: -1 for leg in legs}, steps=20,
                   phases={"leg_left": 0.0, "leg_right": 0.5})
        return clip(period, c, loop=True)

    # flap: falling, both wings beat fast, the legs hang
    f = 0.2
    flap = {"body": {"rotation": cycle(f, 4, lambda ph: [-8, 0, 0])}, "head": {"rotation": cycle(f, 4, lambda ph: [6, 0, 0])},
            "tail": {"rotation": cycle(f, 4, lambda ph: [-12, 0, 0])}, **wings(lambda s: cycle(f, 8, lambda ph: [0, 0, s * (-62 - 42 * wave(ph))])),
            **{f"leg_{s}": {"rotation": cycle(f, 4, lambda ph: [22, 0, 0])} for s in ("left", "right")}}

    # crow (2.2 s): the rooster stretches up, beats his wings, throws the head back and calls
    crow = {"body": {"rotation": eased({0: Z, 0.35: [-14, 0, 0], 0.7: [-26, 0, 0], 1.7: [-28, 0, 0], 2.2: Z})},
            "head": {"rotation": eased({0: Z, 0.35: [20, 0, 0], 0.7: [-18, 0, 0], 0.95: [-26, 0, 3], 1.2: [-22, 0, -3], 1.45: [-28, 0, 2], 1.7: [-20, 0, 0], 2.2: Z}),
                     "position": eased({0: Z, 0.7: [0, 1, 0], 1.7: [0, 1.2, 0], 2.2: Z})},
            "tail": {"rotation": eased({0: Z, 0.7: [22, 0, 0], 1.7: [24, 0, 0], 2.2: Z})},
            **wings(lambda s: kf({0: Z, 0.15: [0, 0, s * -80], 0.25: [0, 0, s * -20], 0.35: [0, 0, s * -85], 0.47: [0, 0, s * -20], 0.6: [0, 0, s * -60], 0.8: [0, 0, s * -10],
                                  1.7: [0, 0, s * -12], 2.2: Z})),
            **{f"leg_{s}": {"rotation": eased({0: Z, 0.35: [14, 0, 0], 0.7: [26, 0, 0], 1.7: [28, 0, 0], 2.2: Z})} for s in ("left", "right")}}
    # attack (0.4 s): a hopping peck
    attack = {"body": {"rotation": kf({0: Z, 0.05: [-10, 0, 0], 0.12: [24, 0, 0], 0.22: [16, 0, 0], 0.4: Z})},
              "head": {"rotation": kf({0: Z, 0.05: [-20, 0, 0], 0.12: [44, 0, 0], 0.22: [20, 0, 0], 0.4: Z})},
              **wings(lambda s: kf({0: Z, 0.08: [0, 0, s * -70], 0.2: [0, 0, s * -25], 0.4: Z}))}
    hurt = {"body": {"rotation": kf({0: Z, 0.07: [-8, 6, 5], 0.18: [3, -3, -2], 0.3: Z})}, "head": {"rotation": kf({0: Z, 0.07: [-16, -10, 6], 0.3: Z})},
            **wings(lambda s: kf({0: Z, 0.06: [0, 0, s * -80], 0.14: [0, 0, s * -20], 0.22: [0, 0, s * -55], 0.3: Z}))}
    death = {"root": {"rotation": eased({0: Z, 0.4: [0, 0, 60], 0.6: [0, 0, 92], 0.8: [0, 0, 88], 1.0: [0, 0, 90]}), "position": kf({0: Z, 1.0: Z})},
             "head": {"rotation": eased({0: Z, 0.3: [-24, 0, 0], 0.7: [30, 0, 0], 1.0: [26, 0, 0]})},
             **wings(lambda s: eased({0: Z, 0.2: [0, 0, s * -90], 0.35: [0, 0, s * -20], 0.6: [0, 0, s * -30], 1.0: [0, 0, s * -8]}))}
    lift_root(rig, death, 1.0, skip=("rooster_", "chick_"))
    return {"idle": clip(p, idle, loop=True), "walk": gait(0.5, 0.58, 4.5, 60, 0, 0), "run": gait(0.3, 0.45, 6.0, 80, 14, 16),
            "flap": clip(f, flap, loop=True), "crow": clip(2.2, crow), "attack": clip(0.4, attack), "hurt": clip(0.3, hurt),
            "death": clip(1.0, death, loop="hold_on_last_frame")}


SPEC = {
    "name": "Farm Chicken", "name_de": "Hofhuhn", "faction": "Living",
    "summary": "Das überarbeitete Huhn: echte Küken, Hähne mit Kamm und Sichelschwanz und drei Gefieder je nach Klima. "
               "Der Hahn kräht bei Sonnenaufgang, das schwächt Untote ringsum; Hennen picken Silberfische und Endermiten weg.",
    "abilities": ["Hahnenschrei schwächt Untote am Morgen", "Jagt Silberfische und Endermiten", "Eigene Kükenform", "Drei Gefieder je nach Klima"],
    "sounds": [], "triggers": ["crow", "attack"],
    "bones": bones, "clips": clips, "scale": 0.8, "bounds": (2, 2), "density": 2,
    "materials": [("*", _painter(""))],
    "texture_variants": {name: [("*", _painter(name))] for name in ("_warm", "_cold")},
    "post_geo": finish, "details": light(shadow=False),
}
