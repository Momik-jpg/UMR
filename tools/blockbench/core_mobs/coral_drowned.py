"""Drowned of UMR Core: the body of the vanilla drowned in the clothes of our reef sailor.

Red spotted headscarf, faded striped shirt, torn brown trousers, algae in the neck. Corals on the head and the shoulder
say that he belongs to the reef and can call the current (surge, bend)."""
from __future__ import annotations

from core_mobs._vanilla import Kinds, biped, borrowed, face_uv, fall_clip, hurt_clip, idle_clip, rows, slap_clip, tone, torn, walk_clip
from surface import hash01
from umr_mob import Bone, box

KINDS = Kinds()
SKIN = ("#27514b", "#315a55", "#3f6563", "#4f706b", "#5a8a80")
RAGS = ("#4b3324", "#583d2b", "#644631", "#75563a")
ALGAE = ("#23610a", "#2a7a0c", "#338a10")
SCARF = ("#8f2323", "#ab2e2b", "#c23a34")
WHITE = ("#a9b5ae", "#c3cdc4", "#d8dfd4")
NAVY = ("#1f2f4d", "#28395c")
TUBE = ("#2a3f9c", "#3a55bd", "#5674d8")
CORAL = ("#9c3f74", "#bd5490", "#d777ac")
FACE = ("........", "........", "........", ".dd..dd.", ".cw..wc.", "...nn...", ".mmmmmm.", "........")
JOINTS = ("root", "body", "head", "arm_left", "arm_right", "leg_left", "leg_right")


def bones() -> list[Bone]:
    b = biped(arms=-80)
    coral = Bone("coral", "body", (5, 24, 0), cubes=[("coral", box(4, 23, 0, 2, 3, 2)), ("coral", box(6, 25, 0, 1, 2, 1)), ("coral", box(3, 25, 1, 1, 3, 1))])
    b["head"].cubes += [("coral", box(1, 32, -1, 1, 5, 1)), ("coral", box(2, 34, -1, 1, 1, 1)), ("coral", box(3, 34, -1, 1, 3, 1)), ("coral", box(0, 35, -1, 1, 1, 1)),
                        ("tube", box(-3, 32, 0, 2, 3, 2)), ("tube", box(-1, 32, 1, 1, 2, 1)), ("knot", box(-1, 26, 4, 2, 4, 1))]
    return KINDS.strip([*b.values(), coral])


def paint(kind, bone, p, n):
    x, y, z = p
    if kind == "coral":
        return CORAL[2 if n[1] > 0.5 else 0 if n[1] < -0.5 or hash01(int(x * 2), int(y), 5) < 0.3 else 1]
    if kind == "tube":
        return "#1b2866" if n[1] > 0.5 and x < -2 and z < 1 else TUBE[2 if n[1] > 0.5 or y > 34 else 1 if n[0] < -0.5 or n[2] < -0.5 else 0]
    if kind == "knot":
        return SCARF[1 if y > 28 or x < 0 else 0]
    if kind == "head":
        if n[2] < -0.5:
            c = rows(FACE, p, 32)
            if c != ".":
                return {"d": "#17342f", "c": "#1f7f8c", "w": "#a4ffe6", "n": SKIN[4], "m": "#12272a"}[c]
        return tone(SKIN, p, n, 1.8, 3)
    if kind == "hat":                                            # the spotted scarf, algae hanging out below it
        if n[1] < -0.5:
            return None
        if n[1] > 0.5 or y > 29:
            u, v, _ = face_uv(p, n)
            return WHITE[2] if v % 2 == 0 and (u + v // 2 * 2) % 4 == 1 else SCARF[2 if n[1] > 0.5 else 0 if y < 30 else 1]
        return tone(ALGAE, p, n, 1.0, 7) if n[2] > -0.5 and torn(p, n, 27, 4, 9) and hash01(int(x + 9), int(z + 9), 21) < 0.7 else None
    if kind == "cloth":
        if bone == "body":
            hole = hash01(int(x + 9) // 2, int(y) // 2, int(n[2]), 31) < 0.12 and 14 < y < 21
            collar = y > 22 and abs(x) < 2 and n[2] < -0.5
            keep = not hole and not collar and torn(p, n, 12, 3, 5)
        elif bone.startswith("arm"):
            keep = torn(p, n, 16.5, 3, 11)
        else:
            keep = torn(p, n, 5, 3, 13)
        if not keep or bone.startswith("leg"):
            return tone(RAGS, p, n, 1.4, 17, (1, 3)) if keep else None
        return RAGS[0 if y < 13 else 1] if bone == "body" and y < 14 else NAVY[y > 17] if int(y) % 3 == 0 else tone(WHITE, p, n, 1.3 if y > 17 else 0.7, 18, (2, 1))
    if bone.startswith("leg") and y > 7:
        return tone(RAGS, p, n, 0.6, 17, (1, 3))
    return tone(SKIN, p, n, 1.7, 23)


def clips() -> dict:
    return {"idle": idle_clip(), "walk": walk_clip(), "attack": slap_clip(0.5, 0.2),
            "surge": borrowed("coral_drowned", "surge", JOINTS, ("root",)), "bend": borrowed("coral_drowned", "bend", JOINTS, ("root",)),
            "hurt": hurt_clip(), "death": fall_clip()}


SPEC = {"name": "Drowned", "name_de": "Ertrunkener", "bones": bones, "clips": clips, "materials": [("*", KINDS.material(paint))],
        "min_contrast": (35, "the quiet tones of the vanilla drowned")}
