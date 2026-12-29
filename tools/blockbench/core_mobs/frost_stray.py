"""Stray of UMR Core: the vanilla stray in his torn grey cloak, with the crown of ice crystals and the fur trim of our stray.

He holds the real bow. The captain of the raid wears a dark blue cloak instead of a grey one."""
from __future__ import annotations

from core_mobs._vanilla import Kinds, Z, biped, clip, fall_clip, hurt_clip, idle_clip, rot, rows, tone, torn, walk_clip
from surface import hash01
from umr_mob import Bone, box

KINDS = Kinds()
BONE = ("#6a8183", "#839594", "#94a5a4", "#a9b8b7", "#c5d6d5")
CLOAK = ("#394e4f", "#465b5c", "#576c6d", "#617677")
CAPTAIN = ("#25364a", "#2e435b", "#3a526c", "#47607b")
ICE = ("#8fc0dc", "#b3d4e3", "#e2f3fa")
CRYSTAL = ("#2f6fb0", "#4a93d0", "#7dbbe6", "#c4e6f7")
FUR = ("#b4c1c4", "#ccd6d8", "#e4ebeb")
FACE = ("........", "........", "........", ".dd..dd.", ".dd..dd.", "...dd...", ".mmmmmm.", "bbbbbbbb")


def bones() -> list[Bone]:
    b = biped(arm=2, leg=2, hat=0.5, legs_cloth=True)
    b["body"].cubes += [("ice", box(-3, 10, -3, 1, 3, 1)), ("ice", box(0, 11, -3, 1, 2, 1)), ("ice", box(2, 9, -3, 1, 4, 1))]
    b["arm_left"].cubes += [("ice", box(4, 24, -1, 1, 3, 1)), ("ice", box(5, 24, 0, 1, 2, 1)), ("ice", box(6, 22, -1, 1, 3, 1))]
    for x, z, tall in ((-4, -3, 3), (-2, -4, 4), (0, -4, 6), (2, -4, 4), (3, -2, 3)):                    # the crown, tallest in front
        b["head"].cubes += [("crystal", box(x, 32, z, 2 if x in (0, -4) else 1, tall, 1))]
    b["body"].cubes += [("fur", box(-4, 22, -2, 8, 2, 4, 0.6))]
    return KINDS.strip(list(b.values()))


def paint(cloak):
    def paint_(kind, bone, p, n):
        x, y, z = p
        if kind == "ice":
            return ICE[2 if n[1] > 0.5 else 0 if n[0] < -0.5 else 1]
        if kind == "crystal":
            top = 32 + (6 if -0.1 < x < 2.1 and z < -2.9 else 3)
            return CRYSTAL[3 if n[1] > 0.5 or y > top - 1 else 0 if y < 33.1 else 2 if n[2] < -0.5 or n[0] < -0.5 else 1]
        if kind == "fur":
            return tone(FUR, p, n, 1.4, 90, (1, 1), 1.4) if abs(n[1]) < 0.5 or n[1] > 0.5 and abs(x) > 3.9 else FUR[1] if n[1] > 0.5 else None
        if kind == "head":
            c = rows(FACE, p, 32) if n[2] < -0.5 else "."
            return {"d": "#2c3a3b", "b": BONE[4], "m": "#5d7173"}.get(c) or tone(BONE, p, n, 2.6, 71)
        if kind == "hat":
            if n[1] < -0.5:
                return None
            if n[2] < -0.5 and (y < 31 and abs(x) > 3 or 30 < y < 31) and torn(p, n, 25, 2, 75):
                return tone(FUR, p, n, 1.4, 91, (1, 1), 1.4)
            if n[2] < -0.5:
                return tone(cloak, p, n, 1.4, 73, (1, 3)) if y > 30 or (abs(x) > 3 and torn(p, n, 27, 2, 75)) else None
            return tone(cloak, p, n, 1.6, 73, (1, 3)) if n[1] > 0.5 or torn(p, n, 24, 3, 75) else None
        if kind == "cloth":
            keep = {"body": torn(p, n, 12, 3, 77), "arm_": torn(p, n, 17, 2, 79), "leg_": torn(p, n, 8, 2, 81)}[bone[:4]]
            if bone == "body" and abs(n[2]) > 0.5 and 14 < y < 20 and hash01(int(x + 9), int(y), 83) < 0.08:
                keep = False
            return tone(cloak, p, n, 1.6, 85, (1, 4)) if keep else None
        if bone == "body" and abs(n[1]) < 0.5:                  # ribs with dark gaps and the breastbone
            if y < 14 or (abs(n[2]) > 0.5 and abs(x) < 1):
                return BONE[2 + (y > 18)]
            return BONE[3] if int(y) % 2 else "#4c5f60"
        return tone(BONE, p, n, 2.2, 87)
    return paint_


def clips() -> dict:
    up = {"arm_right": [-90, -6, 0], "arm_left": [-90, 34, 0]}   # like a vanilla skeleton: both arms at the bow
    attack = clip(1.5, {"arm_right": rot({0: Z, 0.25: up["arm_right"], 1.0: up["arm_right"], 1.05: [-96, -6, 0], 1.2: up["arm_right"], 1.5: Z}),
                        "arm_left": rot({0: Z, 0.25: up["arm_left"], 1.0: up["arm_left"], 1.05: [-86, 22, 0], 1.2: up["arm_left"], 1.5: Z}), "head": rot({0: Z, 1.5: Z})})
    volley = clip(1.7, {"arm_right": rot({0: Z, 0.4: [-150, -6, 0], 0.9: [-150, -6, 0], 0.95: [-157, -6, 0], 1.3: [-150, -6, 0], 1.7: Z}),
                        "arm_left": rot({0: Z, 0.4: [-150, 34, 0], 0.9: [-150, 34, 0], 0.95: [-144, 22, 0], 1.3: [-150, 34, 0], 1.7: Z}),
                        "head": rot({0: Z, 0.4: [-32, 0, 0], 1.3: [-32, 0, 0], 1.7: Z})})
    return {"idle": idle_clip(), "walk": walk_clip(arms=26), "attack": attack, "volley": volley, "hurt": hurt_clip(0.45), "death": fall_clip()}


SPEC = {"name": "Stray", "name_de": "Eiswanderer", "bones": bones, "clips": clips, "materials": [("*", KINDS.material(paint(CLOAK)))],
        "texture_variants": {"_raid": [("*", KINDS.material(paint(CAPTAIN)))]}, "min_contrast": (55, "the quiet tones of the vanilla stray")}
