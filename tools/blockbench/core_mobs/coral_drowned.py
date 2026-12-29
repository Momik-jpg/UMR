"""Drowned of UMR Core: the vanilla drowned in his torn brown clothes, with one small coral on the shoulder.

The coral says that he belongs to the reef and can call the current (surge, bend). Everything else stays vanilla."""
from __future__ import annotations

from core_mobs._vanilla import Kinds, biped, borrowed, fall_clip, hurt_clip, idle_clip, rows, slap_clip, tone, torn, walk_clip
from surface import hash01
from umr_mob import Bone, box

KINDS = Kinds()
SKIN = ("#27514b", "#315a55", "#3f6563", "#4f706b", "#5a8a80")
RAGS = ("#4b3324", "#583d2b", "#644631", "#75563a")
ALGAE = ("#23610a", "#2a7a0c", "#338a10")
CORAL = ("#9c3f74", "#bd5490", "#d777ac")
FACE = ("........", "........", "........", "dd....dd", "cwc..cwc", "ccc..ccc", "..dddd..", "........")
JOINTS = ("root", "body", "head", "arm_left", "arm_right", "leg_left", "leg_right")


def bones() -> list[Bone]:
    b = biped(arms=-80)
    coral = Bone("coral", "body", (5, 24, 0), cubes=[("coral", box(4, 23, 0, 2, 3, 2)), ("coral", box(6, 25, 0, 1, 2, 1)), ("coral", box(3, 25, 1, 1, 3, 1))])
    return KINDS.strip([*b.values(), coral])


def paint(kind, bone, p, n):
    x, y, z = p
    if kind == "coral":
        return CORAL[2 if n[1] > 0.5 else 0 if n[1] < -0.5 or hash01(int(x * 2), int(y), 5) < 0.3 else 1]
    if kind == "head":
        if n[2] < -0.5:
            c = rows(FACE, p, 32)
            if c != ".":
                return {"d": SKIN[0], "c": "#2f9ba6", "w": "#8ff1d7"}[c]
        return tone(SKIN, p, n, 1.8, 3)
    if kind == "hat":                                            # algae on the crown, hanging down in uneven strands
        if n[1] < -0.5:
            return None
        if n[1] > 0.5:
            return tone(ALGAE, p, n, 1.0, 7) if hash01(int(x + 9), int(z + 9), 21) < 0.72 else None
        return tone(ALGAE, p, n, 1.0, 7) if torn(p, n, 28 if n[2] < -0.5 else 26, 4, 9) else None
    if kind == "cloth":
        if bone == "body":
            hole = hash01(int(x + 9) // 2, int(y) // 2, int(n[2]), 31) < 0.12 and 14 < y < 21
            collar = y > 22 and abs(x) < 2 and n[2] < -0.5
            keep = not hole and not collar and torn(p, n, 12, 3, 5)
        elif bone.startswith("arm"):
            keep = torn(p, n, 16.5, 3, 11)
        else:
            keep = torn(p, n, 5, 3, 13)
        return tone(RAGS, p, n, 1.4, 17, (1, 3)) if keep else None
    if bone.startswith("leg") and y > 7:
        return tone(RAGS, p, n, 0.6, 17, (1, 3))
    return tone(SKIN, p, n, 1.7, 23)


def clips() -> dict:
    return {"idle": idle_clip(), "walk": walk_clip(), "attack": slap_clip(0.5, 0.2),
            "surge": borrowed("coral_drowned", "surge", JOINTS, ("root",)), "bend": borrowed("coral_drowned", "bend", JOINTS, ("root",)),
            "hurt": hurt_clip(), "death": fall_clip()}


SPEC = {"name": "Drowned", "name_de": "Ertrunkener", "bones": bones, "clips": clips, "materials": [("*", KINDS.material(paint))],
        "min_contrast": (35, "the quiet tones of the vanilla drowned")}
