"""Watchful Rabbit (Wachkaninchen), the UMR rework of the vanilla rabbit, in plain Minecraft blocks (density 2, -Z).

The vanilla rabbit is a set of tilted slabs. This one is built from its real masses: a round rump on big folded hind
legs with long feet, a slim fore body, a cheeky head with a muzzle, tall ears in two links and a white scut. It keeps the
eight vanilla coats. ``thump`` is the alarm: rabbits really do drum with a hind foot when danger is near.
"""
from __future__ import annotations

from mobs._farm import Coat, along, t
from mobs._fk_gait import eased
from mobs._folk import Kinds, tag
from mobs._form import finish, light
from mobs._pelt import Face, band, hair, tooth
from surface import hexc
from umr_mob import Bone, box, clip, cycle, kf, wave

KINDS = Kinds()
BELLY = Coat("#f7f1e6", "#e9dfce", "#d3c6b1")
SNOW = Coat("#ffffff", "#f1efec", "#dedad5", "#c4bfb9", "#a9a39c")
COATS = {
    "": (Coat("#a88b6c", "#967a5c", "#81674b", "#69523b", "#523f2d"), BELLY, "#17110d"),
    "_white": (SNOW, SNOW, "#c22b35"),
    "_black": (Coat("#4a4549", "#3b373b", "#2e2b2f", "#232124", "#19171a"), Coat("#5a5458", "#4a4549", "#3b373b"), "#0c0a0b"),
    "_white_splotched": (SNOW, SNOW, "#17110d"),
    "_gold": (Coat("#f0cd83", "#e2b768", "#cc9e50", "#ad823d", "#8b672f"), BELLY, "#17110d"),
    "_salt": (Coat("#b9b2a8", "#a49c92", "#8d857b", "#746d64", "#5d564f"), BELLY, "#17110d"),
    "_toast": (SNOW, SNOW, "#17110d"),
    "_caerbannog": (SNOW, SNOW, "#e0101c"),
}
DARK = Coat("#4a4549", "#3b373b", "#2e2b2f", "#232124", "#19171a")
PINK = "#e2a49a"
Z = [0, 0, 0]
FACE = Face(10.5, "    R", "   RE", "   RE", "    R")
SIDE = {**{(c, 0): "R" for c in range(3)}, (0, 1): "E", (1, 1): "W", (0, 2): "E", (1, 2): "E", (2, 1): "R", (2, 2): "R",
        **{(c, 3): "R" for c in range(3)}}


def bones() -> list[Bone]:
    out = [
        Bone("root", None, (0, 0, 0)),
        Bone("body", "root", (0, 4, 4), cubes=[*tag("coat", [box(-3, 1.5, 0, 6, 7, 6.5), box(-2.5, 8, 1, 5, 1, 4.5)]), *tag("coat", box(-2.5, 2.5, -4.5, 5, 5.5, 6)),
                                                        *tag("bib", box(-1.5, 3, -5.5, 3, 4, 1.5))]),
        Bone("tail", "body", (0, 5, 6), cubes=tag("scut", box(-1.5, 4, 5.5, 3, 3, 2))),
        Bone("head", "body", (0, 7, -4), cubes=[*tag("head", box(-2.5, 6, -9, 5, 5, 5.5)), *tag("cheek", box(-3, 6, -8, 6, 2.5, 3.5)), *tag("muzzle", box(-1.5, 6, -10, 3, 2.5, 2))]),
    ]
    for side, s in (("left", 1), ("right", -1)):
        def b(a, y, z, w, h, d):
            return box(a if s > 0 else -(a + w), y, z, w, h, d)  # noqa: B023
        out += [
            Bone(f"ear_{side}", "head", (s * 1.25, 10.5, -5), rotation=(-10, 0, s * 8), cubes=tag("ear", b(0.25, 10, -5.5, 2, 4, 1))),
            Bone(f"ear_tip_{side}", f"ear_{side}", (s * 1.25, 14, -5), rotation=(-6, 0, 0), cubes=tag("ear", b(0.25, 13.5, -5.5, 2, 3, 1))),
            Bone(f"leg_front_{side}", "body", (s * 1.5, 4, -3), cubes=[*tag("coat", b(0.5, 0.5, -4, 1.5, 4.5, 1.5)), *tag("paw", b(0.25, 0, -5, 2, 1, 2.5))]),
            Bone(f"leg_back_{side}", "body", (s * 3, 4.5, 4), cubes=tag("haunch", [b(2, 1, 0.5, 2, 5, 5.5), b(2.5, 5.5, 1.5, 1, 1.5, 4)])),
            Bone(f"leg_back_{side}_lower", f"leg_back_{side}", (s * 3, 1, 5), cubes=tag("paw", b(2, 0, -2, 2, 1.5, 7.5)))]
    return KINDS.strip(out)


def _painter(name: str):
    coat, belly, iris = COATS[name]

    def fur(p, k, a, b):
        x, y, z = p
        if name == "_white_splotched":                 # Dutch: dark rump and saddle, dark ears and eye patches
            if z > 0.5 + 0.5 * tooth(a, 3) or (z < -4.6 and abs(x) > 1 and y > 7.5):
                return DARK(k, soft=False)
        if name == "_toast" and ((z < -4.6 and (abs(x) > 1.2 and y > 7)) or z > 3 + 0.5 * tooth(a, 1)):
            return DARK(k, soft=False)
        return hair(coat, min(k, 1) if coat is SNOW else k, a, b, 1, 0.22)

    def paint(kind, bone, p, n):
        x, y, z = p
        a = along(p, n)
        b = z if abs(n[1]) > 0.5 else y
        if kind == "head":
            mark = FACE(x, y) if n[2] < -0.5 else SIDE.get((t(z + 9), t(10.5 - y))) if abs(n[0]) > 0.5 else None
            if mark:                                   # big dark eyes on the sides of the head, in a pale ring
                return hexc(iris if mark == "E" else "#ffffff" if mark == "W" else belly.ramp[0] if coat is not SNOW else SNOW.ramp[2])
            if name == "_caerbannog" and n[2] < -0.5 and 1 < x < 1.5 and 7 < y < 10.5:
                return hexc("#c98a86")                 # the old scar
            return belly(1, soft=False) if n[1] < -0.5 or y < 6.5 else fur(p, 0 if n[1] > 0.5 else 1, a, b)
        if kind == "bib":
            return belly(band(y, a, (5,), 2), soft=False)
        if kind == "cheek":
            return belly(1, soft=False) if y < 7 + 0.5 * tooth(a, 2) else fur(p, 0 if n[1] > 0.5 else 1, a, b)
        if kind == "muzzle":
            if n[2] < -0.5 and y > 7.5 and abs(x) < 1:
                return hexc(PINK if y > 8 or abs(x) < 0.5 else "#b8746c")
            return belly(0 if n[1] > 0.5 or y > 7 else 1, soft=False)
        if kind == "ear":
            if n[2] < -0.5 and 0.7 < abs(x) < 1.8 and y < 16:
                return hexc(PINK if y > 12 else "#cf8f86")
            dark = name in ("_white_splotched", "_toast")
            return (DARK if dark else coat)(1 + 2 * (y > 15 + 0.5 * tooth(x, 1, 1)), soft=False)
        if kind == "scut":
            return SNOW(0 if n[1] > 0.5 or y < 5.5 else 1, soft=False) if n[1] < 0.5 else fur(p, 1, a, b)
        if kind == "paw":
            return belly(1 + (n[2] < -0.5 and t(x) % 2 == 0), soft=False) if n[2] < -0.5 or n[1] < -0.5 else fur(p, 1.4, a, b)
        if kind == "coat" and (n[1] < -0.5 or y < 3 and not bone.startswith("leg") or n[2] < -0.5 and not bone.startswith("leg") and abs(x) < 1.5):
            return belly(1, soft=False)
        if n[1] > 0.5:
            return fur(p, int(abs(x) > 1.5 + 0.5 * tooth(z, 2)) if kind == "coat" else 0, a, b)
        return fur(p, (1 if kind == "haunch" else 2) + (y < 3.5 - 0.5 * tooth(a, 2)) - (kind != "haunch" and y > 6.5 - 0.5 * tooth(a, 1)), a, b)
    return KINDS.material(paint)


def clips() -> dict:
    def ears(fn, tip=0.4):
        out = {}
        for side, s in (("left", 1), ("right", -1)):
            keys = fn(s)
            out[f"ear_{side}"] = {"rotation": keys}
            out[f"ear_tip_{side}"] = {"rotation": {k: [v * tip for v in vec] for k, vec in keys.items()}}
        return out

    def feet(front, back, lower):
        return {**{f"leg_front_{s}": {"rotation": front} for s in ("left", "right")}, **{f"leg_back_{s}": {"rotation": back} for s in ("left", "right")},
                **{f"leg_back_{s}_lower": {"rotation": lower} for s in ("left", "right")}}

    # idle (5 s): fast breath and a twitching nose, ears that turn one by one; for a moment it sits up and listens
    p = 5.0
    up = {0: Z, 1.8: Z, 2.1: [-38, 0, 0], 3.4: [-38, 0, 0], 3.75: Z, p: Z}
    still = kf({0: Z, 1.8: Z, 2.1: [38, 0, 0], 3.4: [38, 0, 0], 3.75: Z, p: Z})
    hang = kf({0: Z, 1.8: Z, 2.1: [-14, 0, 0], 3.4: [-14, 0, 0], 3.75: Z, p: Z})
    idle = {"body": {"rotation": eased(up), "scale": cycle(0.5, 5, lambda ph: [1 + 0.01 * wave(ph), 1, 1])},
            "head": {"rotation": eased({0: Z, 0.6: [2, 12, 0], 1.3: [2, 12, 0], 1.8: Z, 2.1: [34, 0, 0], 2.5: [34, 26, 0], 2.9: [34, -26, 0], 3.4: [34, 0, 0], 3.75: Z, p: Z})},
            **ears(lambda s: kf({0: Z, 0.7: Z, 0.8: [0, s * 30, 8], 1.1: [0, s * 30, 8], 1.2: Z, 2.1: [8, 0, s * -6], 3.4: [8, 0, s * -6], 4.1: Z, 4.2: [-26, 0, 0], 4.35: Z, p: Z})),
            "tail": {"rotation": kf({0: Z, 4.4: Z, 4.48: [14, 0, 0], 4.56: Z, 4.64: [14, 0, 0], 4.75: Z, p: Z})},
            **feet(hang, still, Z)}
    idle["leg_back_left_lower"] = idle["leg_back_right_lower"] = {"rotation": kf({0: Z, p: Z})}

    # hop (0.5 s, one vanilla jump): crouch, both hind legs kick, the body stretches, fore paws land first
    h = 0.5
    hop = {"body": {"rotation": eased({0: [6, 0, 0], 0.08: [-16, 0, 0], 0.22: [2, 0, 0], 0.36: [14, 0, 0], h: [6, 0, 0]}, 1)},
           "head": {"rotation": eased({0: [-4, 0, 0], 0.08: [8, 0, 0], 0.22: [-2, 0, 0], 0.36: [-12, 0, 0], h: [-4, 0, 0]}, 1)},
           **ears(lambda s: eased({0: [-10, 0, 0], 0.1: [-44, 0, 0], 0.3: [-34, 0, 0], 0.4: [6, 0, 0], h: [-10, 0, 0]}, 1)),
           "tail": {"rotation": eased({0: Z, 0.1: [-24, 0, 0], 0.36: [16, 0, 0], h: Z}, 1)},
           **feet(eased({0: [10, 0, 0], 0.1: [46, 0, 0], 0.24: [-58, 0, 0], 0.36: [-24, 0, 0], h: [10, 0, 0]}, 1),
                  eased({0: [-8, 0, 0], 0.09: [52, 0, 0], 0.2: [60, 0, 0], 0.34: [-30, 0, 0], 0.42: [-22, 0, 0], h: [-8, 0, 0]}, 1),
                  eased({0: Z, 0.09: [34, 0, 0], 0.2: [26, 0, 0], 0.34: [8, 0, 0], h: Z}, 1))}

    # thump (1 s): upright, ears high, the left hind foot drums three times
    th = 1.0
    thump = {"body": {"rotation": eased({0: Z, 0.12: [-20, 0, 0], 0.8: [-20, 0, 0], th: Z})}, "head": {"rotation": eased({0: Z, 0.12: [18, 0, 0], 0.8: [18, 0, 0], th: Z})},
             **ears(lambda s: eased({0: Z, 0.1: [16, 0, s * -6], 0.8: [16, 0, s * -6], th: Z})), **feet(kf({0: Z, 0.12: [-8, 0, 0], 0.8: [-8, 0, 0], th: Z}), kf({0: Z, 0.12: [20, 0, 0], 0.8: [20, 0, 0], th: Z}), Z)}
    beat = {0: Z}
    for i in range(3):
        beat.update({0.14 + 0.22 * i: [-30, 0, 0], 0.22 + 0.22 * i: [4, 0, 0]})
    thump["leg_back_left_lower"] = {"rotation": kf({**beat, 0.8: Z, th: Z})}
    thump["leg_back_right_lower"] = {"rotation": kf({0: Z, th: Z})}

    # dig (1.6 s): the fore paws scrape in turn, head down
    d = 1.6
    dig = {"body": {"rotation": eased({0: Z, 0.2: [16, 0, 0], 1.4: [16, 0, 0], d: Z})}, "head": {"rotation": eased({0: Z, 0.2: [14, 0, 0], 0.8: [18, 8, 0], 1.4: [14, 0, 0], d: Z})},
           **ears(lambda s: eased({0: Z, 0.2: [-30, 0, 0], 1.4: [-30, 0, 0], d: Z})), **feet(Z, kf({0: Z, 0.2: [-16, 0, 0], 1.4: [-16, 0, 0], d: Z}), kf({0: Z, d: Z}))}
    for k, s in enumerate(("left", "right")):
        dig[f"leg_front_{s}"] = {"rotation": kf({0: Z, **{0.2 + 0.1 * i: [-50 if (i + k) % 2 else 34, 0, 0] for i in range(13)}, d: Z})}
    hurt = {"body": {"rotation": kf({0: Z, 0.07: [-10, 6, 6], 0.18: [4, -3, -2], 0.3: Z})}, "head": {"rotation": kf({0: Z, 0.07: [-10, -8, 0], 0.3: Z})},
            **ears(lambda s: kf({0: Z, 0.06: [-50, 0, 0], 0.3: Z}))}
    death = {"root": {"rotation": eased({0: Z, 0.35: [0, 0, 50], 0.55: [0, 0, 92], 0.7: [0, 0, 87], 1.0: [0, 0, 90]}), "position": eased({0: Z, 0.55: [0, 3, 0], 1.0: [0, 3, 0]})},
             "head": {"rotation": eased({0: Z, 0.3: [-18, 0, 0], 0.7: [14, 0, 0], 1.0: [10, 0, 0]})}, **ears(lambda s: eased({0: Z, 0.4: [-30, 0, 0], 1.0: [-24, 0, 0]})),
             **feet(eased({0: Z, 0.5: [-30, 0, 0], 1.0: [-24, 0, 0]}), eased({0: Z, 0.5: [26, 0, 0], 1.0: [30, 0, 0]}), eased({0: Z, 0.5: [20, 0, 0], 1.0: [24, 0, 0]}))}
    attack = {"body": {"rotation": kf({0: Z, 0.05: [-20, 0, 0], 0.12: [14, 0, 0], 0.35: Z})}, "head": {"rotation": kf({0: Z, 0.05: [-24, 0, 0], 0.12: [22, 0, 0], 0.35: Z})},
              **ears(lambda s: kf({0: Z, 0.06: [-60, 0, 0], 0.35: Z}))}
    out = {"idle": clip(p, idle, loop=True), "walk": clip(h, hop, loop=True), "thump": clip(th, thump), "dig": clip(d, dig), "attack": clip(0.35, attack),
           "hurt": clip(0.3, hurt), "death": clip(1.0, death, loop="hold_on_last_frame")}
    for c in out.values():                              # a constant track is keyed at both ends
        for tr in c["bones"].values():
            for ch, v in tr.items():
                if isinstance(v, list):
                    tr[ch] = kf({0: v, c["animation_length"]: v})
    return out


SPEC = {
    "name": "Watchful Rabbit", "name_de": "Wachkaninchen", "faction": "Living",
    "summary": "Das überarbeitete Kaninchen: runder Körper, grosse Hinterläufe, bewegliche Ohren und acht Fellfarben. "
               "Mit Karotten gezähmt klopft es bei Gefahr und verrät Monster in der Nähe; es stirbt nicht mehr an den eigenen Sprüngen.",
    "abilities": ["Klopfalarm: Monster in der Nähe leuchten", "Gräbt seinem Freund Fundstücke aus", "Weniger Fallschaden, mehr Leben"],
    "sounds": [], "triggers": ["thump", "dig", "attack"],
    "bones": bones, "clips": clips, "scale": 0.7, "bounds": (2, 2), "density": 2,
    "materials": [("*", _painter(""))],
    "texture_variants": {name: [("*", _painter(name))] for name in COATS if name},
    "post_geo": finish, "details": light(shadow=False),
    "min_contrast": (60, "a small animal with one coat colour"),
}
