"""Mirror Mage (Spiegelmagier), the UMR rework of the illusioner, in plain Minecraft blocks (density 2, faces -Z).

He keeps what makes him: the grey illager face with one brow, long nose and green eyes, and the deep blue robe with
little coloured stars. New are a tall bent hood, a wide collar, sleeves that open towards the hand, a robe in four
panels that swings, and the hand mirror that floats at his shoulder and spins when he conjures his images.
"""
from __future__ import annotations

from mobs._farm import Coat, along, t
from mobs._fk_gait import Rig, eased, lift_root, plant_walk
from mobs._folk import Kinds, folds, pixels, tag
from mobs._form import finish, light
from surface import hash01, hexc
from umr_mob import Bone, box, clip, cycle, kf, wave

KINDS = Kinds()
BLUE = Coat("#2a72ab", "#1d5f97", "#164f82", "#103f6b", "#0b2f52")
SILVER = Coat("#d5dfe6", "#a9b8c4", "#7d8d9b")
SKIN = Coat("#a7adac", "#949b9b", "#7f8686", "#676e6f")
DARK = Coat("#4a4f55", "#3b4046", "#2d3136", "#212428")
GOLD = Coat("#e7c25c", "#c79a37", "#94701f")
GLASS = ("#e9fbff", "#b8e8f7", "#83c9e6")
STARS = ("#8fb7d1", "#4d9a7f", "#8a63ab")
FACE = ("ssssssss", "ssssssss", "bbbbbbss", "sssbbbss", "sswwggss", "ssdwggss", "ssssssss", "ssssssss")
Z = [0, 0, 0]


def bones() -> list[Bone]:
    out = [
        Bone("root", None, (0, 0, 0)),
        Bone("body", "root", (0, 12, 0), cubes=[
            *tag("robe", box(-4.25, 12, -3, 8.5, 12, 6)), *tag("belt", box(-4.5, 12, -3.25, 9, 2, 6.5)), *tag("buckle", box(-1.25, 11.75, -3.75, 2.5, 2.5, 1)),
            *tag("collar", box(-5.25, 21, -3.75, 10.5, 3, 7.5))]),
        Bone("robe_back", "body", (0, 12.5, 2.5), cubes=tag("hem", box(-4.5, 2, 1, 9, 10.5, 2.5))),
        Bone("head", "body", (0, 24, 0), cubes=[
            *tag("face", box(-4, 24, -4, 8, 9.5, 7.5)), *tag("nose", box(-1, 24.5, -6, 2, 4, 2.5)),
            *tag("hood", [box(-4.75, 32, -4.75, 9.5, 2.5, 9.5), box(-4.75, 23.5, 3, 9.5, 10, 1.75), box(3.5, 23.5, -3.5, 1.25, 10, 7.5), box(-4.75, 23.5, -3.5, 1.25, 10, 7.5)])]),
        Bone("hood_mid", "head", (0, 34, 0.5), rotation=(-14, 0, 0), cubes=tag("hood", box(-3.5, 33.5, -3, 7, 4, 7))),
        Bone("hood_tip", "hood_mid", (0, 37, 1), rotation=(-30, 0, 0), cubes=[*tag("hood", box(-2, 36.5, -1, 4, 4.5, 4)), *tag("star", box(-1, 40.5, 0, 2, 2, 2))]),
        Bone("mirror", "body", (9.5, 25, 1), rotation=(0, -20, 0), cubes=[
            *tag("frame", [box(7, 22.5, 0.5, 5, 7, 1), box(9, 19.5, 0.5, 1, 3.5, 1), box(8.5, 29, 0.5, 2, 1.5, 1)]), *tag("glass", box(7.75, 23.25, 0.25, 3.5, 5.5, 1.5))]),
    ]
    for side, s in (("left", 1), ("right", -1)):
        def b(a, y, z, w, h, d):
            return box(a if s > 0 else -(a + w), y, z, w, h, d)  # noqa: B023
        out += [
            Bone(f"robe_{side}", "body", (s * 2.5, 12.5, -1), cubes=tag("hem", b(0.25, 2, -3.5, 4.5, 10.5, 5.5))),
            Bone(f"arm_{side}", "body", (s * 6, 22.5, 0), rotation=(0, 0, s * -4), cubes=tag("sleeve", b(4.25, 16.5, -2, 4, 7.5, 4))),
            Bone(f"arm_{side}_lower", f"arm_{side}", (s * 6.25, 17, 0), rotation=(-14, 0, 0), cubes=[
                *tag("cuff", b(3.75, 12, -2.75, 5, 5.5, 5.5)), *tag("hand", b(4.75, 10, -1.5, 3, 3, 3))]),
            Bone(f"leg_{side}", "root", (s * 2, 12, 0), cubes=tag("trousers", b(0.25, 5.5, -2, 3.5, 7, 4))),
            Bone(f"leg_{side}_lower", f"leg_{side}", (s * 2, 6, 0), cubes=[*tag("boot", b(0, 0, -2.25, 4, 4.5, 4.5)), *tag("trousers", b(0.25, 4, -2, 3.5, 2.5, 4)),
                                                                          *tag("boot", b(0, 0, -3.5, 4, 2, 2))]),
            Bone(f"hand_{side}", f"arm_{side}_lower", (s * 6.25, 11, 0))]
    return KINDS.strip(out)


def _star(a, y, seed):
    """Sparse single stars on a loose grid, in the three colours of the vanilla robe."""
    ca, cy = t(a) // 5, t(y) // 5
    h = hash01(ca, cy, seed)
    if h < 0.62 and t(a) % 5 == 1 + int(h * 5) and t(y) % 5 == 1 + int(h * 50) % 3:
        return hexc(STARS[int(h * 1000) % 3])
    return None


def paint(kind, bone, p, n):
    x, y, z = p
    a = along(p, n)
    up, down = n[1] > 0.5, n[1] < -0.5
    front = n[2] < -0.5
    if kind == "face":
        if not front:
            return SKIN(2, soft=False)
        c = pixels(FACE, p, 32, 4)
        return hexc({"b": "#2c3133", "w": "#f1f4f2", "g": "#2f8f4a", "d": "#6b7272"}[c]) if c in "bwgd" else SKIN(0.5 if y > 28 else 1, soft=False)
    if kind == "nose":
        return SKIN(0 if front and y > 26 else 2 if down or y < 25.5 else 1, soft=False)
    if kind == "hood":
        if bone == "head" and front and z < -4.5:                      # silver rim above the brow
            return SILVER(1, soft=False) if y < 33 else BLUE(1, soft=False)
        if bone == "head" and front and abs(x) > 3.5:
            return SILVER(1, soft=False)
        s = None if up or down else _star(a, y, 3)
        return s or BLUE(0 if up else 3 if down else 1 + (y < 27), soft=False)
    if kind == "star":
        return hexc("#f4e7a4" if up or front else "#d9c46c")
    if kind == "collar":
        return SILVER(1, soft=False) if y < 21.5 and not down else BLUE(0 if up else 1, soft=False)
    if kind in ("robe", "hem", "sleeve", "cuff"):
        if front and kind in ("robe", "hem") and abs(x) < 0.75:
            return BLUE(4, soft=False)
        if kind == "hem" and y < 3 and not up:
            return SILVER(1 + down, soft=False)
        if kind == "cuff" and y < 13 and not up:
            return hexc("#0b2f52") if down else SILVER(1, soft=False)
        s = None if up or down else _star(a + 20 * n[0], y, 11 + (kind == "hem"))
        return s or BLUE(0 if up else (1 if y > 17 or kind == "cuff" else 2) - folds(a + 20 * n[0], y, 3, 3.0) + down, soft=False)
    if kind == "belt":
        return DARK(1, soft=False)
    if kind in ("buckle", "frame"):
        return GOLD(0 if up or front else 1 + down, soft=False)
    if kind == "glass":
        d = t(x) + t(y)
        return hexc(GLASS[0 if d % 7 in (0, 1) else 1 if y > 26 else 2]), True
    if kind == "trousers":
        return DARK(1 + (y < 7), soft=False)
    if kind == "boot":
        return DARK(3 if y < 1 else 1 if up else 2, soft=False)
    return SKIN(1 + down, soft=False)


def clips() -> dict:
    rig = Rig(bones())
    legs = {f"leg_{s}": f"leg_{s}_lower" for s in ("left", "right")}

    def floating(p, beats=1, spin=0):
        return {"mirror": {"position": cycle(p, 16, lambda ph: [0, 0.9 * wave(beats * ph), 0]), "rotation": cycle(p, 16, lambda ph: [0, 14 * wave(beats * ph, 0.3), 3 * wave(beats * ph)])}}

    p = 5.0
    idle = {"body": {"rotation": cycle(p, 20, lambda ph: [1.2 * wave(2 * ph), 0, 0])},
            "head": {"rotation": eased({0: Z, 0.9: [2, 22, 0], 2.0: [2, 22, 0], 2.5: [0, -20, 4], 3.7: [0, -20, 4], 4.3: Z, p: Z})},
            "arm_left": {"rotation": cycle(p, 20, lambda ph: [3 * wave(2 * ph), 0, -2])}, "arm_right": {"rotation": cycle(p, 20, lambda ph: [-3 * wave(2 * ph), 0, 2])},
            "hood_tip": {"rotation": cycle(p, 20, lambda ph: [4 * wave(2 * ph), 0, 5 * wave(ph)])}, **floating(p, 2)}

    def gait(period, duty, stride, fold, lean, swing):
        c = {"body": {"rotation": cycle(period, 16, lambda ph: [lean, 4 * wave(ph), 0])}, "head": {"rotation": cycle(period, 16, lambda ph: [-lean * 0.8, -4 * wave(ph), 0])},
             "robe_back": {"rotation": cycle(period, 16, lambda ph: [-lean + 6 + 4 * wave(2 * ph), 0, 0])},
             "robe_left": {"rotation": cycle(period, 16, lambda ph: [-lean + swing * 0.55 * wave(ph, 0.5), 0, 0])}, "robe_right": {"rotation": cycle(period, 16, lambda ph: [-lean + swing * 0.55 * wave(ph), 0, 0])},
             "arm_left": {"rotation": cycle(period, 16, lambda ph: [swing * wave(ph), 0, -3])}, "arm_right": {"rotation": cycle(period, 16, lambda ph: [swing * wave(ph, 0.5), 0, 3])},
             "hood_tip": {"rotation": cycle(period, 16, lambda ph: [-lean + 7 * wave(2 * ph, 0.2), 0, 4 * wave(ph)])}, **floating(period)}
        plant_walk(rig, c, legs, period, duty=duty, stride=stride, fold=fold, bend={leg: 1 for leg in legs}, steps=20, phases={"leg_left": 0.0, "leg_right": 0.5})
        return clip(period, c, loop=True)

    d = 1.25                                            # draw: raises the bow, pulls, lets go at 1.0 s (vanilla's 20 ticks)
    draw = {"arm_right": {"rotation": eased({0: Z, 0.2: [-86, 8, 0], 1.02: [-86, 8, 0], d: Z})}, "arm_right_lower": {"rotation": eased({0: Z, 0.2: [14, 0, 0], 1.02: [14, 0, 0], d: Z})},
            "arm_left": {"rotation": eased({0: Z, 0.2: [-84, 34, 0], 0.9: [-76, 6, 0], 1.0: [-76, 6, 0], 1.05: [-70, -26, 0], d: Z})},
            "arm_left_lower": {"rotation": eased({0: Z, 0.2: [-10, 0, 0], 0.9: [-62, 0, 0], 1.0: [-62, 0, 0], 1.05: [-30, 0, 0], d: Z})},
            "body": {"rotation": eased({0: Z, 0.25: [0, -10, 0], 1.0: [0, -10, 0], d: Z})}, "head": {"rotation": eased({0: Z, 0.25: [0, 10, 0], 1.0: [0, 10, 0], d: Z})}}
    c = 1.2                                             # cast: both hands up, the mirror comes before him and spins
    cast = {"arm_left": {"rotation": eased({0: Z, 0.25: [-30, 0, -118], 0.9: [-24, 0, -130], c: Z})}, "arm_right": {"rotation": eased({0: Z, 0.25: [-30, 0, 118], 0.9: [-24, 0, 130], c: Z})},
            "arm_left_lower": {"rotation": eased({0: Z, 0.25: [-20, 0, 0], 0.9: [-10, 0, 0], c: Z})}, "arm_right_lower": {"rotation": eased({0: Z, 0.25: [-20, 0, 0], 0.9: [-10, 0, 0], c: Z})},
            "body": {"rotation": eased({0: Z, 0.25: [-6, 0, 0], 0.9: [-8, 0, 0], c: Z})}, "head": {"rotation": eased({0: Z, 0.25: [-10, 0, 0], 0.9: [-12, 0, 0], c: Z})},
            "mirror": {"position": eased({0: Z, 0.3: [-9.5, 0, -11], 0.9: [-9.5, 1, -11], c: Z}), "rotation": kf({0: Z, 0.3: [0, 180, 0], 0.9: [0, 900, 0], c: [0, 1080, 0]})},
            "hood_tip": {"rotation": eased({0: Z, 0.3: [14, 0, 0], 0.9: [10, 0, 0], c: Z})}}
    a = 0.5
    attack = {"arm_right": {"rotation": eased({0: Z, 0.05: [-96, 0, 0], 0.12: [-60, 0, 0], a: Z}, 1)}, "body": {"rotation": eased({0: Z, 0.12: [6, 12, 0], a: Z}, 1)}}
    hurt = {"body": {"rotation": kf({0: Z, 0.07: [-9, 5, 3], 0.18: [3, -2, -1], 0.3: Z})}, "head": {"rotation": kf({0: Z, 0.07: [-10, -6, 0], 0.3: Z})},
            "mirror": {"rotation": kf({0: Z, 0.07: [20, 0, 24], 0.18: [-10, 0, -10], 0.3: Z})}, "arm_left": {"rotation": kf({0: Z, 0.07: [-26, 0, -14], 0.3: Z})}}
    death = {"root": {"rotation": eased({0: Z, 0.35: [-24, 0, 0], 0.62: [-90, 0, 0], 0.72: [-85, 0, 0], 1.0: [-90, 0, 0]}), "position": kf({0: Z, 1.0: Z})},
             "head": {"rotation": eased({0: Z, 0.3: [14, 0, 0], 1.0: [4, 10, 0]})}, "arm_left": {"rotation": eased({0: Z, 0.4: [-50, 0, -50], 1.0: [0, 0, -46]})},
             "arm_right": {"rotation": eased({0: Z, 0.4: [-50, 0, 50], 1.0: [0, 0, 40]})}, "mirror": {"position": eased({0: Z, 0.5: [0, 1, 0], 1.0: [0, 0, 0]}), "scale": kf({0: [1, 1, 1], 0.55: [1, 1, 1], 0.7: [0, 0, 0], 1.0: [0, 0, 0]})}}
    lift_root(rig, death, 1.0, skip=("mirror", "hood_mid", "hood_tip"))
    return {"idle": clip(p, idle, loop=True), "walk": gait(1.0, 0.62, 12, 32, 3, 22), "run": gait(0.6, 0.45, 17, 56, 9, 38), "draw": clip(d, draw), "cast": clip(c, cast),
            "attack": clip(a, attack), "hurt": clip(0.3, hurt), "death": clip(1.0, death, loop="hold_on_last_frame")}


SPEC = {
    "name": "Mirror Mage", "name_de": "Spiegelmagier", "faction": "Living",
    "summary": "Der überarbeitete Illusionist: hohe Kapuze, Sternenrobe und ein schwebender Spiegel. Seine Trugbilder stehen wirklich da "
               "und schiessen mit, aber nur der echte Magier wirft einen Schatten.",
    "abilities": ["Vier Trugbilder zum Anfassen", "Tauscht den Platz mit einem Trugbild", "Nur der Echte wirft einen Schatten", "Lässt Spiegelscherben fallen"],
    "sounds": [], "triggers": ["draw", "cast", "attack"],
    "bones": bones, "clips": clips, "scale": 0.94, "bounds": (3, 3), "density": 2,
    "materials": [("*", KINDS.material(paint))],
    "post_geo": finish, "details": light(shadow=False),
}
