"""Husk of UMR Core: the vanilla husk, with dry roots that climbed from one leg over the chest to the other arm.

The roots say that he heals and grabs from the ground. The axe is the item he really holds."""
from __future__ import annotations

from core_mobs._vanilla import Kinds, Z, biped, clip, fall_clip, hurt_clip, idle_clip, rot, rows, tone, torn, walk_clip
from umr_mob import Bone, box

KINDS = Kinds()
SKIN = ("#3b2f1b", "#463a27", "#524835", "#5e523d", "#6a5d4a")
CLOTH = ("#9e8b60", "#b09864", "#bfa56e", "#cfb479", "#e0c78e")
ROOT = ("#5b4427", "#755934", "#8f7145")
FACE = ("cccccccc", "cc....cc", "c......c", "........", ".ee..ee.", "........", "..dddd..", "........")


def bones() -> list[Bone]:
    b = biped(arms=-80, legs_cloth=False)
    b["arm_left"].cubes += [("root", box(3, 15, -3, 6, 1, 6)), ("root", box(3, 19, -3, 6, 1, 6)), ("root", box(8, 11, 1, 1, 8, 1))]
    b["leg_right"].cubes += [("root", box(-5, 3, -3, 5, 1, 6)), ("root", box(-5, 6, -3, 5, 1, 6)), ("root", box(-5, 0, 2, 1, 7, 1))]
    b["body"].cubes += [("root", box(-4, 12, -3, 1, 5, 1)), ("root", box(-3, 16, -3, 2, 1, 1)), ("root", box(-1, 16, -3, 1, 4, 1)), ("root", box(0, 19, -3, 4, 1, 1))]
    return KINDS.strip(list(b.values()))


def paint(kind, bone, p, n):
    x, y, z = p
    if kind == "root":
        return tone(ROOT, p, n, 1.0, 41, (2, 1))
    if kind == "head":
        c = rows(FACE, p, 32) if n[2] < -0.5 else "."
        return {"e": "#17120b", "d": SKIN[0]}.get(c) or tone(SKIN, p, n, 2.0, 43)
    if kind == "hat":                                            # the pale cloth over the head, open at the face
        if n[1] < -0.5:
            return None
        if n[2] < -0.5:
            return tone(CLOTH, p, n, 2.2, 47) if rows(FACE, p, 32) == "c" else None
        return tone(CLOTH, p, n, 2.0, 47) if n[1] > 0.5 or torn(p, n, 25 if n[2] > 0.5 else 26 + (z < 0) * 2, 2, 49) else None
    if kind == "cloth":
        keep = torn(p, n, 12 if bone == "body" else 16, 3 if bone == "body" else 2, 53)
        if bone == "body" and n[2] < -0.5 and y > 21 and abs(x) < 23 - y:
            keep = False
        return tone(CLOTH, p, n, 2.0 if y > 15 else 1.0, 59, (1, 4)) if keep else None
    if bone.startswith("leg") and y > 3:
        return tone(SKIN[:4], p, n, 0.8, 61, (1, 3))
    return tone(SKIN, p, n, 1.9, 67)


def clips() -> dict:
    attack = clip(0.9, {                                         # the blow lands at 0.3 s
        "arm_right": rot({0: Z, 0.12: [-60, 0, 0], 0.2: [-75, 0, 0], 0.3: [28, 0, 0], 0.45: [24, 0, 0], 0.9: Z}),
        "arm_left": rot({0: Z, 0.2: [-12, 0, 0], 0.3: [14, 0, 0], 0.9: Z}),
        "body": rot({0: Z, 0.2: [-6, 0, 0], 0.3: [12, 0, 0], 0.45: [10, 0, 0], 0.9: Z}), "head": rot({0: Z, 0.2: [4, 0, 0], 0.3: [-9, 0, 0], 0.9: Z})})
    return {"idle": idle_clip(5.0), "walk": walk_clip(), "attack": attack, "hurt": hurt_clip(), "death": fall_clip(1.19)}


SPEC = {"name": "Husk", "name_de": "Wüstenzombie", "bones": bones, "clips": clips, "materials": [("*", KINDS.material(paint))],
        "min_contrast": (55, "the quiet tones of the vanilla husk")}
