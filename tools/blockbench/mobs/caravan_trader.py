"""Caravan Trader (Karawanenhändler), the UMR rework of the wandering trader, in plain Minecraft blocks (density 2, -Z).

Keeps who he is, the blue hood and coat with red and gold trim, green shirt, long nose and green eyes, but he now looks
like someone who walks from biome to biome: a tall leather pack with a rolled rug and side pockets, and a walking staff
with a lantern on its hook. The staff hangs on the right hand and is turned back upright by its own bone, so it stands on
the ground whatever the arm does; ``hand_left`` is the empty grip for the potion or milk he drinks.
"""
from __future__ import annotations

from mobs._farm import Coat, along, t
from mobs._fk_gait import Rig, eased, lift_root, plant_walk
from mobs._folk import Kinds, folds, pixels, tag
from mobs._form import finish, light
from surface import hexc
from umr_mob import Bone, box, clip, cycle, kf, wave

KINDS = Kinds()
BLUE = Coat("#4d6aa6", "#405a94", "#334a80", "#283c6a", "#1d2c51")
GREEN = Coat("#4d6344", "#3f5338", "#33442d", "#273522")
RED = Coat("#9a2a20", "#7f1c16", "#64120f", "#4a0c0b")
GOLD = Coat("#f2c04a", "#d99c2e", "#aa7320")
HIDE = Coat("#8b5a3a", "#74482d", "#5e3923", "#492b1a", "#371f13")
SKIN = Coat("#bd7e5f", "#ab6d50", "#935a41", "#784632")
CLOTH = Coat("#5b4133", "#4b3429", "#3c2920", "#2e1f18")
WOOD = Coat("#8f6b43", "#775636", "#5e4229")
IRON = Coat("#6b7080", "#525767", "#3d414f")
FACE = ("dddddddd", "ssssssss", "sbbbbbss", "ssssssss", "sswwggss", "sswwggss", "ssssssss", "ssssssss")
Z = [0, 0, 0]
ARM, ELBOW = -18, -52                                   # the resting staff arm


def bones() -> list[Bone]:
    out = [
        Bone("root", None, (0, 0, 0)),
        Bone("body", "root", (0, 12, 0), cubes=[
            *tag("shirt", box(-4, 12, -3, 8, 12, 6)), *tag("belt", box(-4.25, 12, -3.25, 8.5, 2, 6.5)), *tag("gold", box(-1, 11.75, -3.75, 2, 2.5, 1)),
            *tag("coat", [box(1.5, 13, -3.75, 3.25, 11, 7.5), box(-4.75, 13, -3.75, 3.25, 11, 7.5), box(-4, 13, 2, 8, 11, 1.75)])]),
        Bone("coat_back", "body", (0, 14, 3), cubes=tag("hem", box(-4.75, 4, 1.75, 9.5, 10, 2))),
        Bone("head", "body", (0, 24, 0), cubes=[
            *tag("face", box(-4, 24.5, -4, 8, 8.5, 7.5)), *tag("nose", box(-1, 25, -6, 2, 4, 2.5)),
            *tag("hood", [box(-4.75, 33, -4.75, 9.5, 2, 9.5), box(-4.75, 24, 3, 9.5, 10, 1.75), box(3.5, 24, -4.75, 1.25, 10, 8.5), box(-4.75, 24, -4.75, 1.25, 10, 8.5)]),
            *tag("scarf", box(-4.25, 23, -5, 8.5, 2.5, 8.5))]),
        Bone("hood_tip", "head", (0, 33, 4), rotation=(-8, 0, 0), cubes=tag("hood", [box(-3, 28.5, 4, 6, 6, 2.5), box(-2, 26.5, 5, 4, 5, 2.5)])),
        Bone("pack", "body", (0, 22, 3.5), cubes=[
            *tag("pack", box(-4.5, 11, 3.5, 9, 11, 5.5)), *tag("flap", box(-5, 18.5, 3.25, 10, 4, 6.25)), *tag("pocket", box(-3, 12, 8.5, 6, 5, 2)),
            *tag("pocket", [box(4, 12, 4.5, 2.25, 5, 3.5), box(-6.25, 12, 4.5, 2.25, 5, 3.5)])]),
        Bone("rug", "pack", (0, 22.5, 6), cubes=tag("rug", box(-6, 22.5, 4, 12, 3.5, 4))),
        Bone("pot", "pack", (6.5, 18, 6.5), cubes=[*tag("iron", box(5.5, 14, 5, 2.5, 4, 3.5)), *tag("strap", box(5, 17.5, 6.5, 1.5, 1, 1))]),
    ]
    for side, s in (("left", 1), ("right", -1)):
        def b(a, y, z, w, h, d):
            return box(a if s > 0 else -(a + w), y, z, w, h, d)  # noqa: B023
        staff = s < 0
        out += [
            Bone(f"coat_{side}", "body", (s * 3, 14, -1), cubes=tag("hem", b(1.5, 4, -3.75, 3.25, 10, 6.25))),
            Bone(f"arm_{side}", "body", (s * 6.25, 22.5, 0), rotation=(ARM if staff else 0, 0, s * -2), cubes=tag("sleeve", b(4.5, 16, -2, 3.75, 8, 4))),
            Bone(f"arm_{side}_lower", f"arm_{side}", (s * 6.25, 17, 0), rotation=(ELBOW if staff else -8, 0, 0), cubes=[
                *tag("cuff", b(4.25, 12.5, -2.25, 4.25, 5, 4.5)), *tag("hand", b(5, 10.5, -1.5, 2.75, 3, 3))]),
            Bone(f"leg_{side}", "root", (s * 2, 12, 0), cubes=tag("trousers", b(0.25, 5.5, -2, 3.5, 7, 4))),
            Bone(f"leg_{side}_lower", f"leg_{side}", (s * 2, 6, 0), cubes=[*tag("boot", b(0, 0, -2.25, 4, 5, 4.5)), *tag("trousers", b(0.25, 4.5, -2, 3.5, 2, 4)),
                                                                          *tag("boot", b(0, 0, -3.5, 4, 2, 2))])]
    out += [Bone("hand_left", "arm_left_lower", (6.25, 11, -1.5)), Bone("hand_right", "arm_right_lower", (-6.25, 11, -1.5)),
            Bone("staff", "arm_right_lower", (-6.25, 11.5, 0), rotation=(-ARM - ELBOW, 0, 0), cubes=[
                *tag("wood", [box(-6.75, -4.5, -0.5, 1, 36.5, 1), box(-6.75, 31, -4.5, 1, 1, 4.5)]), *tag("goldband", box(-7, 28.5, -0.75, 1.5, 1, 1.5))]),
            Bone("lantern", "staff", (-6.25, 31, -4), cubes=[*tag("iron", [box(-6.75, 29.5, -4.5, 1, 2, 1), box(-7.75, 28.5, -5.5, 3, 1.5, 3), box(-8.25, 24, -6, 4, 1, 4)]),
                                                            *tag("light", box(-7.75, 24.5, -5.5, 3, 4.5, 3))])]
    return KINDS.strip(out)


def paint(kind, bone, p, n):
    x, y, z = p
    a = along(p, n)
    up, down = n[1] > 0.5, n[1] < -0.5
    front = n[2] < -0.5
    if kind == "face":
        if not front:
            return SKIN(2, soft=False)
        c = pixels(FACE, p, 32.5, 4)
        return hexc({"d": "#4e2c1f", "b": "#3b2218", "w": "#f4efe6", "g": "#2f9e3f"}[c]) if c != "s" else SKIN(0 if y > 28 else 1, soft=False)
    if kind == "nose":
        return SKIN(0 if front and y > 26.5 else 2 if down or y < 26 else 1, soft=False)
    if kind in ("hood", "coat", "sleeve", "cuff", "hem"):
        if kind == "hood" and front and z < -4.5:                      # gold rim round the face, a red band above the brow
            if y > 33:
                return (GOLD if y < 33.5 else RED if y < 34.5 else BLUE)(0 if y < 33.5 else 1, soft=False)
            return GOLD(1, soft=False) if abs(x) < 4 else BLUE(1, soft=False)
        if kind == "hood" and bone == "head" and not up and not down and 30.5 < y < 32.5:
            return RED(1 + (y < 31), soft=False)                       # the band runs round the hood
        if kind == "coat" and front and abs(x) < 2:
            return GOLD(1, soft=False)
        if kind == "hem":
            if front and abs(x) < 2:
                return GOLD(1, soft=False)
            if y < 6 and not down:
                return (GOLD if y < 4.5 else RED)(1, soft=False)
        if kind == "cuff" and y < 14 and not up:
            return (GOLD if y < 13 else RED)(1, soft=False)
        if up:
            return BLUE(0, soft=False)
        fold = folds(a + 20 * n[0], y, 3, 3.0) if kind in ("coat", "hem", "sleeve") else 0
        return BLUE((1 if y > 17 or kind == "cuff" else 2) - fold + down, soft=False)
    if kind == "scarf":
        return RED(0 if up else 1 + (t(y) % 3 == 0) + down, soft=False)
    if kind == "shirt":
        if front and abs(x) < 0.5:
            return hexc("#2b1d16")
        return GREEN(0 if y > 20 else 1, soft=False)
    if kind == "belt":
        return HIDE(4, soft=False)
    if kind in ("gold", "goldband"):
        return GOLD(0 if up or front else 1, soft=False)
    if kind in ("pack", "flap", "pocket"):
        strap = kind != "pocket" and 2 < abs(x) < 3 and not down and abs(n[0]) < 0.5
        if strap:
            return GOLD(1, soft=False) if kind == "flap" and 18.5 < y < 19.5 and n[2] > 0.5 else HIDE(4, soft=False)
        if kind == "pocket":
            return HIDE(1 if up or y > 15.5 else 3 if 15 < y < 15.5 else 2, soft=False)
        return HIDE((0 if up else 1) if kind == "flap" else 2 + (y < 12.5), soft=False) if not (kind == "flap" and y < 19 and not up) else HIDE(3, soft=False)
    if kind == "rug":
        if abs(n[0]) > 0.5:                                             # the rolled end: rings round the middle
            r = max(abs(y - 24.25), abs(z - 6))
            return (GOLD if 0.5 < r < 1 else RED)(1, soft=False)
        if 2.5 < abs(x) < 3.5:
            return HIDE(4, soft=False)
        return (GOLD if 4.5 < abs(x) < 5 else RED)(1 if not up else 0, soft=False)
    if kind == "iron":
        return IRON(0 if up else 1 + (down or kind == "iron" and t(y) % 7 == 0), soft=False)
    if kind == "light":
        if t(a * 1.0) % 6 == 0 or down:
            return IRON(1, soft=False)
        return hexc("#ffe7a0" if 25.5 < y < 27.5 else "#f7b945"), True
    if kind == "strap":
        return HIDE(3, soft=False)
    if kind == "wood":
        return WOOD(0 if up else 1 + (t(y) % 9 == 0), soft=False)
    if kind == "trousers":
        return CLOTH(1 + (y < 7), soft=False)
    if kind == "boot":
        return HIDE(3 if y < 1 else 1 if y > 4 or up else 2, soft=False)
    return SKIN(1 + down, soft=False)                                  # hands


def clips() -> dict:
    rig = Rig(bones())
    legs = {f"leg_{s}": f"leg_{s}_lower" for s in ("left", "right")}

    def arm(up: dict, low: dict | None = None) -> dict:
        """Staff arm keys (pitch only); the staff turns back by the same amount and stays upright."""
        low = low or {k: 0 for k in up}
        return {"arm_right": {"rotation": eased({k: [v, 0, 0] for k, v in up.items()})}, "arm_right_lower": {"rotation": eased({k: [low[k], 0, 0] for k in up})},
                "staff": {"rotation": eased({k: [-v - low[k], 0, 0] for k, v in up.items()})}}

    def sway(p, amp, beats=1):
        return {"lantern": {"rotation": cycle(p, 16, lambda ph: [amp * wave(beats * ph, 0.2), 0, amp * 0.6 * wave(beats * ph)])},
                "pot": {"rotation": cycle(p, 16, lambda ph: [amp * 0.6 * wave(beats * ph, 0.4), 0, 0])}}

    p = 6.0                                             # idle: breathes, looks round, shifts the pack up his shoulders once
    idle = {"body": {"rotation": eased({0: Z, 1.5: [1.2, 0, 0], 3.0: Z, 4.0: Z, 4.2: [7, 0, 0], 4.45: [-3, 0, 0], 4.8: Z, p: Z})},
            "pack": {"position": kf({0: Z, 4.1: Z, 4.3: [0, 1.1, 0], 4.5: [0, -0.3, 0], 4.7: Z, p: Z})},
            "head": {"rotation": eased({0: Z, 0.8: [0, 24, 0], 1.9: [0, 24, 0], 2.3: [0, -22, 0], 3.4: [2, -22, 0], 3.9: Z, p: Z})},
            "hood_tip": {"rotation": cycle(p, 24, lambda ph: [2 * wave(2 * ph), 0, 2 * wave(ph)])},
            "arm_left": {"rotation": cycle(p, 24, lambda ph: [2 * wave(2 * ph), 0, -2 - 1 * wave(2 * ph)])}, "staff": {"rotation": eased({0: Z, 4.2: Z, 4.3: [-5, 0, 0], 4.8: Z, p: Z})},
            **sway(p, 3, 3)}

    def gait(period, duty, stride, fold, lean, swing):
        c = {"body": {"rotation": cycle(period, 16, lambda ph: [lean, 4 * wave(ph), 1.5 * wave(ph, 0.25)])},
             "head": {"rotation": cycle(period, 16, lambda ph: [-lean * 0.8, -4 * wave(ph), -1.5 * wave(ph, 0.25)])},
             "arm_left": {"rotation": cycle(period, 16, lambda ph: [swing * wave(ph), 0, -3])}, "arm_left_lower": {"rotation": cycle(period, 16, lambda ph: [-swing * 0.5 - swing * 0.4 * wave(ph), 0, 0])},
             "arm_right": {"rotation": cycle(period, 16, lambda ph: [-8 * wave(ph), 0, 0])}, "staff": {"rotation": cycle(period, 16, lambda ph: [-lean + 14 * wave(ph), 0, 0])},
             "coat_back": {"rotation": cycle(period, 16, lambda ph: [-lean - 5 - 5 * wave(2 * ph), 0, 0])},
             "coat_left": {"rotation": cycle(period, 16, lambda ph: [-lean + 9 * wave(ph, 0.5), 0, 0])}, "coat_right": {"rotation": cycle(period, 16, lambda ph: [-lean + 9 * wave(ph), 0, 0])},
             "pack": {"position": cycle(period, 16, lambda ph: [0, 0.35 * wave(2 * ph), 0])}, "hood_tip": {"rotation": cycle(period, 16, lambda ph: [-lean * 0.5 + 4 * wave(2 * ph, 0.2), 0, 0])},
             **sway(period, 9 + lean * 0.5)}
        plant_walk(rig, c, legs, period, duty=duty, stride=stride, fold=fold, bend={leg: 1 for leg in legs}, steps=20, phases={"leg_left": 0.0, "leg_right": 0.5})
        return clip(period, c, loop=True)

    def left(up: dict, low: dict) -> dict:
        return {"arm_left": {"rotation": eased(up)}, "arm_left_lower": {"rotation": eased(low)}}

    w = 1.6                                             # greet: lifts the left hand and waves, bows his head
    greet = {**left({0: Z, 0.3: [-20, 0, -115], 1.3: [-20, 0, -115], w: Z}, {0: Z, 0.3: [0, 0, -40], 0.5: [0, 0, 5], 0.7: [0, 0, -40], 0.9: [0, 0, 5], 1.1: [0, 0, -40], 1.3: [0, 0, -10], w: Z}),
             "head": {"rotation": eased({0: Z, 0.35: [-4, 0, 6], 1.2: [-4, 0, 6], w: Z})}, "body": {"rotation": eased({0: Z, 0.35: [-3, 0, -3], 1.2: [-3, 0, -3], w: Z})}, **sway(w, 5)}
    tr = 1.4                                            # trade: a short bow, the open hand held out
    trade = {**left({0: Z, 0.3: [-58, -12, 0], 1.0: [-58, -12, 0], tr: Z}, {0: Z, 0.3: [-28, 0, 0], 1.0: [-28, 0, 0], tr: Z}), "body": {"rotation": eased({0: Z, 0.3: [14, 0, 0], 0.6: [14, 0, 0], 0.9: Z, tr: Z})},
             "head": {"rotation": eased({0: Z, 0.3: [10, 0, 0], 0.6: [10, 0, 0], 0.9: Z, tr: Z})}, "staff": {"rotation": eased({0: Z, 0.3: [-14, 0, 0], 0.6: [-14, 0, 0], 0.9: Z, tr: Z})}, **sway(tr, 6)}
    d = 1.6                                             # drink: the left hand brings the bottle to the mouth
    drink = {**left({0: Z, 0.25: [-88, 30, 0], 1.4: [-88, 30, 0], d: Z}, {0: Z, 0.25: [-58, 0, 0], 1.4: [-62, 0, 0], d: Z}),
             "head": {"rotation": eased({0: Z, 0.3: [-14, 0, 0], 0.6: [-18, 0, 0], 0.9: [-14, 0, 0], 1.2: [-18, 0, 0], 1.4: [-14, 0, 0], d: Z})}, **sway(d, 3)}
    # attack: a push with the staff, the hit lands at 0.12 s
    attack = {**arm({0: 0, 0.05: 14, 0.12: -46, 0.25: -40, 0.5: 0}, {0: 0, 0.05: -16, 0.12: 34, 0.25: 26, 0.5: 0}), "body": {"rotation": eased({0: Z, 0.05: [-4, -10, 0], 0.12: [10, 14, 0], 0.25: [8, 10, 0], 0.5: Z}, 1)}}
    attack["staff"] = {"rotation": eased({0: Z, 0.05: Z, 0.12: [34, 0, 0], 0.25: [30, 0, 0], 0.5: Z}, 1)}
    hurt = {"body": {"rotation": kf({0: Z, 0.07: [-9, 5, 3], 0.18: [3, -2, -1], 0.3: Z})}, "head": {"rotation": kf({0: Z, 0.07: [-9, -6, 0], 0.3: Z})}, "arm_left": {"rotation": kf({0: Z, 0.07: [-30, 0, -14], 0.3: Z})},
            "lantern": {"rotation": kf({0: Z, 0.07: [30, 0, 0], 0.18: [-18, 0, 0], 0.3: Z})}}
    death = {"root": {"rotation": eased({0: Z, 0.35: [0, 0, 30], 0.6: [0, 0, 90], 0.72: [0, 0, 85], 1.0: [0, 0, 90]}), "position": kf({0: Z, 1.0: Z})},
             "head": {"rotation": eased({0: Z, 0.3: [-14, 0, 0], 0.6: [8, 0, 10], 1.0: [4, 0, 6]})}, **left({0: Z, 0.4: [-40, 0, -30], 1.0: [-20, 0, -12]}, {0: Z, 0.4: [-30, 0, 0], 1.0: [-10, 0, 0]}),
             "rug": {"rotation": eased({0: Z, 0.6: [0, 0, 0], 0.75: [0, 0, 10], 1.0: [0, 0, 6]})}}
    lift_root(rig, death, 1.0, skip=("staff", "lantern"))
    return {"idle": clip(p, idle, loop=True), "walk": gait(1.0, 0.62, 13, 34, 4, 22), "run": gait(0.62, 0.45, 18, 60, 11, 40), "greet": clip(w, greet), "trade": clip(tr, trade),
            "drink": clip(d, drink), "attack": clip(0.5, attack), "hurt": clip(0.3, hurt), "death": clip(1.0, death, loop="hold_on_last_frame")}


SPEC = {
    "name": "Caravan Trader", "name_de": "Karawanenhändler", "faction": "Living",
    "summary": "Der überarbeitete fahrende Händler: Rucksack, Teppichrolle und Wanderstab mit Laterne. Er meldet sich bei der Ankunft, "
               "bringt Waren passend zum Biom, kauft auch Fundstücke an und gibt treuen Kunden Rabatt.",
    "abilities": ["Waren passend zum Biom", "Kauft Fundstücke an", "Treuerabatt", "Meldet seine Ankunft"],
    "sounds": [], "triggers": ["greet", "trade", "drink", "attack"],
    "bones": bones, "clips": clips, "scale": 0.94, "bounds": (2, 3), "density": 2,
    "materials": [("*", KINDS.material(paint))],
    "post_geo": finish, "details": light(shadow=False),
}
