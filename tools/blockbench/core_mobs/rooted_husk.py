"""Husk of UMR Core: the body of the vanilla husk in the clothes of our desert nomad.

Indigo turban with a brass brooch, scarf and sash over the sand-coloured robe; his left arm and left leg have turned
to bark and root antlers grow out of the turban: he heals and grabs from the ground. The axe is the item he holds."""
from __future__ import annotations

from core_mobs._vanilla import Kinds, Z, biped, clip, face_uv, fall_clip, hurt_clip, idle_clip, rot, rows, tone, torn, walk_clip
from umr_mob import Bone, box

KINDS = Kinds()
SKIN = ("#3b2f1b", "#463a27", "#524835", "#5e523d", "#6a5d4a")
CLOTH = ("#9e8b60", "#b09864", "#bfa56e", "#cfb479", "#e0c78e")
BARK = ("#3f2915", "#54381d", "#6b4826", "#825a32")
LEAF = ("#33691a", "#427d22", "#55982d", "#6cb13b")
INDIGO = ("#27325c", "#33427a", "#415292", "#5467aa")
FACE = ("cccccccc", "cc....cc", "c......c", ".dd..dd.", ".eg..ge.", "...dd...", ".mmmmmm.", "........")


def bones() -> list[Bone]:
    b = biped(arms=-80)
    b["leg_left"].cubes += [("bark", box(0.5, 0, -4, 1, 1, 2)), ("bark", box(3, 0, -3, 2, 1, 1)), ("bark", box(2, 0, 2, 1, 1, 3))]      # root toes
    b["body"].cubes += [("indigo", box(-3, 9, -3, 2, 6, 1))]                                                  # the end of the sash
    b["head"].cubes += [("brooch", box(-1, 29, -5, 2, 2, 1)), ("indigo", box(-1, 21, 4, 2, 9, 1))]
    for s in (1, -1):
        def m(x, y, z, w, h, d):
            return box(x if s > 0 else -(x + w), y, z, w, h, d)  # noqa: B023
        tall = 4 if s > 0 else 3                                                                              # antlers of unequal length
        b["head"].cubes += [("bark", m(2, 32, -1, 2, tall, 2)), ("bark", m(4, 34, -1, 2, 1, 1)), ("leaf", m(5, 35, -1.5, 2, 2, 2))]
        if s > 0:
            b["head"].cubes.append(("leaf", m(1.5, 36, -1.5, 3, 2, 3)))
    return KINDS.strip(list(b.values()))


def _wound(p, n):
    """Cloth wound round in bands that climb a little."""
    u, v, _ = face_uv(p, n)
    band = (v + (u // 4) % 2) % 3
    return INDIGO[(0, 2, 3)[band]] if abs(n[1]) < 0.5 else INDIGO[1 + (u + v) % 3 // 2 + (v % 3 == 0)]


def paint(kind, bone, p, n):
    x, y, z = p
    front, up, down = n[2] < -0.5, n[1] > 0.5, n[1] < -0.5
    u, _, _ = face_uv(p, n)
    if kind == "bark":
        return tone(BARK, p, n, 1.7, 41, (1, 3))
    if kind == "leaf":
        return tone(LEAF, p, n, 1.8, 42, (1, 1), 1.4)
    if kind == "indigo":
        return INDIGO[3 if y < 10 or up else 1 + u % 2]
    if kind == "brooch":
        return "#2c7a3a" if front and x < 0 and y > 30 else "#f2cf66" if up or y > 30 else "#c89a35"
    if kind == "head":
        c = rows(FACE, p, 32) if front else "."
        if n[0] > 0.5 and z > -3 + (y < 26):                                 # bark creeps over the left cheek
            return tone(BARK, p, n, 1.6, 44, (1, 3))
        return {"e": "#17120b", "g": "#8fdc4a", "d": "#2c2214", "m": "#1f170d"}.get(c) or tone(SKIN, p, n, 2.0, 43)
    if kind == "hat":                                                        # the turban, and the pale cloth hanging from it
        if down:
            return None
        if y > 29 - (abs(x) > 3 or not front):
            return _wound(p, n)
        return tone(CLOTH, p, n, 2.0, 47) if not front and torn(p, n, 25 if n[2] > 0.5 else 27, 2, 49) else None
    if kind == "cloth":
        if bone == "body":
            if y > 22 - (front and abs(x) < 3) - (front and abs(x) < 2) - (front and abs(x) < 1) or up:
                return _wound(p, n)
            if 13 <= y < 15:
                return INDIGO[1 + (y < 14) + (u % 4 == 0)]
            return None if down else tone(CLOTH, p, n, 2.2 if y > 17 else 1.6, 59, (1, 4))
        if bone == "arm_left":                                               # moss on the shoulder of the bark arm
            return tone(LEAF, p, n, 1.4, 63, (1, 1), 1.4) if up or y > 21.5 - u % 3 else tone(CLOTH, p, n, 2.0, 59, (1, 4)) if torn(p, n, 18, 2, 53) else None
        if bone.startswith("arm"):
            return None if y < 17 or down else INDIGO[2] if y < 18 else tone(CLOTH, p, n, 2.0, 59, (1, 4))
        return tone(CLOTH, p, n, 1.4, 59, (1, 4)) if torn(p, n, 7, 2, 55) and not down else None
    if bone.endswith("_left") and kind == "skin":
        return tone(BARK, p, n, 1.6, 65, (1, 4))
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
