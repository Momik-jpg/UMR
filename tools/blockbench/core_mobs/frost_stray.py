"""Stray of UMR Core: the body of the vanilla stray in the clothes of our frost king.

Deep grey hood with the ice crown, white fur on collar, cuffs and hem, an open robe with a gold clasp and belt, ice
crystals on both shoulders, ice boots and a quiver. He holds the real bow. The captain of the raid wears dark blue."""
from __future__ import annotations

from core_mobs._vanilla import Kinds, Z, biped, clip, fall_clip, hurt_clip, idle_clip, rot, rows, tone, torn, walk_clip
from umr_mob import Bone, box

KINDS = Kinds()
BONE = ("#6a8183", "#839594", "#9fb0af", "#bccac9", "#dbe6e5")
CLOAK = ("#2f4043", "#3a4d51", "#475c60", "#566d70")
CAPTAIN = ("#1d2f4a", "#263d5f", "#314d75", "#3f6190")
ICE = ("#1f5fae", "#2f86d2", "#5cb4ea", "#a5dcf6", "#e4f6fc")
FUR = ("#b7c6cd", "#d3dfe3", "#edf4f5")
GOLD = ("#a87722", "#dba63a", "#f6d778")
FACE = ("ssssssss", "s.hhhh.s", "shh..hhs", "sddhhdds", "sdwhhwds", "s.hkkh.s", "smmmmmms", "s.hhhh.s")


def bones() -> list[Bone]:
    b = biped(arm=2, leg=2, hat=0.5, legs_cloth=True)
    b["head"].cubes += [("brow", box(-5, 31, -6, 10, 2, 4)), ("brow", box(-5, 24, -6, 1, 7, 2)), ("brow", box(4, 24, -6, 1, 7, 2)), ("point", box(-2, 26, 4, 4, 5, 2)), ("point", box(-1, 23, 5, 2, 4, 1))]
    b["body"].cubes += [("fur", box(-5, 22, -3, 10, 2, 6)), ("fur", box(-4, 10, -2, 8, 2, 4, 0.5)), ("clasp", box(-1, 15, -3, 2, 2, 1))]
    b["body"].cubes += [("ice", box(x, 10 - n, -3, 1, n, 1)) for x, n in ((-4, 2), (-2, 3), (1, 2), (3, 4))]
    extra = [Bone("crown", "head", (0, 32, -3), (-6, 0, 0), [("ice", box(-1, 32, -4, 2, 7, 2)), ("ice", box(-0.5, 39, -3.5, 1, 1, 1))]),
             Bone("quiver", "body", (0, 18, 3), (0, 0, 28), [("quiver", box(-1.5, 13, 2, 3, 8, 3)), ("shaft", box(-1, 21, 3, 1, 3, 1)), ("shaft", box(0.5, 21, 2.5, 1, 2, 1))])]
    for side, s in (("left", 1), ("right", -1)):
        def m(x, y, z, w, h, d):
            return box(x if s > 0 else -(x + w), y, z, w, h, d)  # noqa: B023
        extra += [Bone(f"crown_{side}", "head", (s * 2, 32, -3), (-6, 0, 16 * s), [("ice", m(1.5, 32, -4, 2, 5, 2)), ("ice", m(2, 37, -3.5, 1, 1, 1))]),
                  Bone(f"crown_{side}_outer", "head", (s * 4, 32, -1), (0, 0, 30 * s), [("ice", m(3, 31, -2, 2, 4, 2))]),
                  Bone(f"spikes_{side}", "body", (s * 5, 23, 0), (0, 0, 32 * s), [("ice", m(4.5, 23, -1.5, 2, 5, 2)), ("ice", m(6, 22, 0.5, 1, 3, 1)), ("ice", m(4.5, 23, 0.5, 1, 3, 1))])]
        b[f"arm_{side}"].cubes.append(("fur", m(3.5, 15, -1.5, 3, 2, 3)))
        b[f"leg_{side}"].cubes += [("boot", m(0.5, 0, -2, 3, 3, 4)), ("fur", m(0.5, 3, -1.5, 3, 1, 3))]
    return KINDS.strip([*b.values(), *extra])


def paint(cloak):
    def paint_(kind, bone, p, n):
        x, y, z = p
        front, up, down = n[2] < -0.5, n[1] > 0.5, n[1] < -0.5
        if kind == "ice":                                        # dark at the root, nearly white at the tip
            if bone == "body":                                   # icicles hang: the tip is below
                return ICE[3 if y > 9 else 4]
            low, high = {"crown": (32, 40), "crow": (31, 38), "spik": (22, 28)}["crown" if bone == "crown" else bone[:4]]
            step = min(4, max(0, int((y - low) / (high - low) * 4.6)))
            return ICE[4 if up else max(0, step - (n[0] > 0.5))]
        if kind == "fur":
            return FUR[2] if up else tone(FUR, p, n, 1.4 if not down else 0.4, 90, (1, 1), 1.3)
        if kind == "clasp":
            return ICE[2] if front and x * (y - 16) > 0 and y > 16 else GOLD[2 if up or y > 16 else 1 if front else 0]
        if kind == "quiver":
            return GOLD[1] if 14 <= y < 15 or 19 <= y < 20 else "#1a1c24" if up else ("#3a3b50", "#4a4c66")[int(x + 9) % 2]
        if kind == "shaft":
            return ICE[4 if y > 22.5 else 2]
        if kind == "boot":
            return ICE[0 if down or y < 1 else 3 if up else 2 if y > 2 else 1]
        if kind == "brow":
            if abs(n[0]) > 0.5 and n[0] * x < 0:                # the inside of the hood lies in the shadow
                return cloak[0]
            return cloak[3] if front or up else cloak[0] if down else cloak[2]
        if kind == "point":
            return FUR[1] if y < 24 else tone(cloak, p, n, 1.6, 92, (1, 3))
        if kind == "head":
            c = rows(FACE, p, 32) if front else "."
            face = {"d": "#10181d", "k": "#55686b", "m": "#22313a", "s": "#46585c", "h": BONE[2], ".": BONE[1], "w": "#d8f6ff"}
            return face[c] if front else tone(BONE, p, n, 3.0, 71)
        if kind == "hat":
            if down:
                return None
            if front:
                return cloak[3 if y > 26 else 2] if abs(x) > 3 or y > 31 else None
            return tone(cloak, p, n, 1.6, 73, (1, 3)) if up or torn(p, n, 24.5, 1, 75) else None
        if kind == "cloth":
            if bone == "body":
                if 12 <= y < 14:                                 # belt with buckle
                    return GOLD[2 if y > 13 else 1] if front and abs(x) < 1 else "#3b2732"
                if y < 12 or front and abs(x) < 1 + (y > 18) + (y > 20):
                    return None
                return FUR[1] if front and y > 17 and abs(x) < 2 + (y > 18) + (y > 20) else tone(cloak, p, n, 1.7, 85, (1, 4))
            if bone.startswith("arm"):
                return tone(cloak, p, n, 1.7, 85, (1, 4)) if y > 16 else None
            return tone(cloak, p, n, 1.0, 85, (1, 4)) if torn(p, n, 7, 2, 81) else None
        if bone == "body" and abs(n[1]) < 0.5:                  # ribs with dark gaps and the breastbone
            if y < 14 or (abs(n[2]) > 0.5 and abs(x) < 1 and int(y) % 2):
                return BONE[3 + (y > 18)]
            return BONE[3] if int(y) % 2 else "#25343a"
        return tone(BONE, p, n, 2.8, 87)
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
