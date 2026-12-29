"""Mirror Mage of UMR Core: the vanilla illusioner in his blue robe with coloured dots, with a small mirror on the chest.

He keeps his arms crossed (``arms_crossed``) until he fights; then the two free arms (``arm_*``) take the bow."""
from __future__ import annotations

import math

from core_mobs._vanilla import Kinds, Z, clip, fall_clip, hurt_clip, rot, rows, sway, tone, walk_clip
from surface import hash01
from umr_mob import Bone, box, cycle, wave

KINDS = Kinds()
SKIN = ("#777d7d", "#858b8b", "#8f9595", "#989e9e", "#a2a8a8")
BLUE = ("#0c3150", "#0e497a", "#115085", "#145791", "#1a609c")
DARK = ("#262d2f", "#2f383a", "#3a4345", "#454e50")
DOTS = {"p": "#64519a", "t": "#2a7f77", "w": "#7ea0b4"}
SEAM = "#0a2740"
FACE = ("........", "........", "........", "........", "........", "bbb..bbb", ".we..ew.", ".k....k.", "..mmmm..", "..mmmm..")
HOOD = ("########", "########", "########", "##.... #".replace(" ", "#"), "#......#", "#......#", "#......#", "........", "........", "........", "........", "........")
GLASS = (".gg.", "gwsg", "gssg", ".gg.")


def bones() -> list[Bone]:
    out = [
        Bone("root", None, (0, 0, 0)),
        Bone("body", "root", (0, 24, 0), cubes=[("trunk", box(-4, 12, -3, 8, 12, 6)), ("robe", box(-4, 4, -3, 8, 20, 6, 0.5))]),
        Bone("mirror", "body", (0, 19, -3.5), cubes=[("glass", box(-2, 15, -4.5, 4, 4, 1))]),
        Bone("head", "body", (0, 24, 0), cubes=[("head", box(-4, 24, -4, 8, 10, 8)), ("nose", box(-1, 23, -6, 2, 4, 2)), ("hood", box(-4, 22, -4, 8, 12, 8, 0.45))]),
        Bone("arms_crossed", "body", (0, 21, -1), rotation=(-43, 0, 0), cubes=[
            ("sleeve", box(-8, 15, -3, 4, 8, 4)), ("sleeve", box(4, 15, -3, 4, 8, 4)), ("cuffs", box(-4, 15, -3, 8, 4, 4))]),
    ]
    for side, s in (("left", 1), ("right", -1)):
        out.append(Bone(f"arm_{side}", "body", (s * 5, 22, 0), cubes=[("arm", box(4 if s > 0 else -8, 12, -2, 4, 12, 4))]))
        out.append(Bone(f"leg_{side}", "root", (s * 2, 12, 0), cubes=[("leg", box(0 if s > 0 else -4, 0, -2, 4, 12, 4))]))
    out.append(Bone("hand_right", "arm_right", (-5, 10, 0)))
    return KINDS.strip(out)


def dotted(p, n, salt: int):
    """Rows of single dots, every third texel, one colour a row like on the vanilla robe."""
    y, a = math.floor(p[1]), math.floor(p[0] if abs(n[2]) > 0.5 else p[2]) + 16
    if abs(n[1]) < 0.5 and y % 3 == 0 and (a + (y // 3) * 2) % 5 == 0 and hash01(a, y, salt) > 0.12:
        return DOTS["pt"[(y // 3 + a // 5) % 2]]
    return None


def paint(kind, bone, p, n):
    x, y, z = p
    side, front = abs(n[0]) > 0.5, n[2] < -0.5
    if kind == "head":
        c = rows(FACE, p, 34) if front else "."
        return {"b": "#363636", "w": "#f4f6f6", "e": "#2f6b3c", "k": "#7b8181", "m": "#5a6262"}.get(c) or tone(SKIN, p, n, 2.6 if y > 28 else 2.0, 31, rough=0.6)
    if kind == "nose":
        return tone(SKIN, p, n, 1.0 if y < 25 else 1.7, 33, rough=0.4)
    if kind == "hood":
        if n[1] < -0.5:
            return None
        if n[1] > 0.5:
            return tone(BLUE, p, n, 2.2, 35, rough=0.6)
        if front:
            here = rows(HOOD, p, 34)
            if here != "#":
                return None
            edge = "." in (rows(HOOD, (x + 1, y), 34), rows(HOOD, (x - 1, y), 34), rows(HOOD, (x, y - 1), 34)) and abs(x) < 4
            return DOTS["w"] if edge and (math.floor(x) + math.floor(y)) % 3 == 0 else BLUE[1] if edge else tone(BLUE, p, n, 2.4, 35, rough=0.6)
        low = 22 + (max(0, math.floor(-z)) if side else 0)    # longer at the neck than at the cheeks
        if y < low:
            return None
        if y < low + 1:
            return BLUE[0]
        if y < low + 2 and math.floor(x if not side else z) % 3 == 0:
            return DOTS["w"]
        return tone(BLUE, p, n, 2.4 if y > 28 else 2.0, 35, rough=0.6)
    if kind == "robe":
        if n[1] < -0.5:
            return None
        if n[1] > 0.5:
            return BLUE[3]
        a = math.floor(x if not side else z)
        if y < 5 + (hash01(a, 7, 5 if side else 6) > 0.6):
            return None if y < 5 and hash01(a, 9, 5) > 0.5 else BLUE[0]
        if front and abs(x) < 1:
            return SEAM if x < 0 else BLUE[1]
        if front and 1 < abs(x) < 2:
            return DOTS["w"] if math.floor(y) % 3 == 0 else BLUE[2]
        return dotted(p, n, 41) or tone(BLUE, p, n, 2.6 if y > 14 else 2.0, 43, rough=0.6)
    if kind == "glass":                                     # a silver mirror in a brass ring
        if n[2] > 0.5:
            return None
        c = rows(GLASS, p, 19, 2)
        if front:
            return {"g": "#a9843a" if y < 17 else "#d1a94c", "s": "#a7c4cf", "w": "#eef7fa"}.get(c)
        return "#8a6a2c" if (16 <= y < 18 or abs(x) < 1) else None
    if kind in ("sleeve", "arm"):
        low = 15 if kind == "sleeve" else 12
        if kind == "arm" and y < 14:
            return tone(SKIN, p, n, 1.7, 45, rough=0.5)
        if abs(n[1]) < 0.5 and y < low + (1 if kind == "sleeve" else 3):
            return BLUE[0]
        return dotted(p, n, 47) or tone(BLUE, p, n, 2.6, 49, rough=0.6)
    if kind == "cuffs":
        if abs(x) < 2:
            return tone(SKIN, p, n, 1.4 + (math.floor(x) % 2) * 0.8, 51, rough=0.3)
        return BLUE[1] if abs(x) < 3 else dotted(p, n, 53) or tone(BLUE, p, n, 2.2, 53, rough=0.6)
    if kind == "leg" and y < 2:
        return "#6b6b6b" if y >= 1 and front else "#454545"
    return tone(DARK, p, n, 1.8, 55, rough=0.6)


def clips() -> dict:
    aim = {"arm_right": [-90, -6, 0], "arm_left": [-90, 38, 0]}
    draw = clip(1.25, {"arm_right": rot({0: Z, 0.2: aim["arm_right"], 1.0: aim["arm_right"], 1.05: [-96, -6, 0], 1.25: Z}),
                       "arm_left": rot({0: Z, 0.2: aim["arm_left"], 1.0: aim["arm_left"], 1.05: [-86, 26, 0], 1.25: Z}), "head": rot({0: Z, 1.25: Z})})
    # the vanilla spell: both arms up at the sides, the hands circling
    cast = {f"arm_{side}": rot({0: Z, 0.15: [0, 0, -s * 135], **{0.15 + i * 0.1: [14 * wave(i / 4 + (0 if s > 0 else 0.25)), 0, -s * 135] for i in range(1, 9)}, 1.2: Z})
            for side, s in (("left", 1), ("right", -1))}
    strike = {f"arm_{side}": rot({0: Z, 0.08: [-80, 0, 0], 0.15: [-40, s * 6, 0], 0.5: Z}) for side, s in (("left", 1), ("right", -1))}
    breathe = {"arms_crossed": {"rotation": cycle(4.0, 8, lambda ph: [1.2 * wave(ph), 0, 0])}}
    return {"idle": clip(4.0, {**sway(4.0), **breathe, "head": rot({0: Z, 4.0: Z})}, loop=True),
            "walk": walk_clip(0.9, 26, 20), "run": walk_clip(0.62, 46, 34), "draw": draw,
            "cast": clip(1.2, {**cast, "head": rot({0: Z, 1.2: Z})}), "attack": clip(0.5, {**strike, "head": rot({0: Z, 0.5: Z})}),
            "hurt": hurt_clip(), "death": fall_clip()}


SPEC = {"name": "Mirror Mage", "name_de": "Spiegelmagier", "bones": bones, "clips": clips, "bounds": (3, 3), "materials": [("*", KINDS.material(paint))],
        "min_contrast": (60, "the blue robe of the vanilla illusioner")}
