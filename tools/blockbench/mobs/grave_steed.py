"""Grave Steed (Grabross), the UMR rework of the zombie horse, in plain Minecraft blocks (density 2, faces -Z).

Vanilla's zombie horse is a green horse that never spawns. This one is a horse that lay in the ground: mossy green
hide in slabs over a real body, torn open at the flank and the shoulder so that ribs and spine show, a ragged mane, a
bare jawbone on one side and a loose strip of hide. ``saddle`` is optional.
"""
from __future__ import annotations

from mobs._farm import Coat, along, legs, quad_clips, t
from mobs._fk_gait import eased
from mobs._folk import Kinds, tag
from mobs._form import finish, light
from mobs._pelt import band, hair, tooth
from surface import hexc
from umr_mob import Bone, box, clip

KINDS = Kinds()
HIDE = Coat("#86a684", "#6f916f", "#58795b", "#425f48", "#2e4535")
MOSS = Coat("#8aa83f", "#6f8f34", "#54702a")
FLESH = Coat("#a8534c", "#8a3c39", "#692b2c", "#4a1d20")
BONE = Coat("#e6e2d2", "#cfc9b5", "#a9a28d", "#7d7665")
MANE = Coat("#34403a", "#25302b", "#18201d")
HOOF = Coat("#4c4a40", "#3a3830", "#2a2923")
LEATHER = Coat("#7a4a2c", "#643a22", "#4d2b18", "#381e10")
IRON = Coat("#a9a79d", "#7e7c73")
Z = [0, 0, 0]
NECK = 24


def bones() -> list[Bone]:
    out = [
        Bone("root", None, (0, 0, 0)),
        Bone("body", "root", (0, 16, 0), cubes=[
            *tag("hide", [box(-4.5, 12, -10, 9, 9.5, 7.5), box(-3, 13, -11.5, 6, 6, 2)]),        # shoulders and breast
            *tag("hide", [box(-4.5, 12.5, 4, 9, 9, 7.5), box(-3.5, 21, 5, 7, 1, 5.5)]),          # croup
            *tag("flesh", box(-3, 13, -3, 6, 7.5, 8)),                                # the open flank
            *tag("back", box(-4, 19.5, -3, 8, 2, 7.5)),
            *tag("rib", [box(3 if s > 0 else -4, 12.5, z, 1, 7.5, 1) for s in (1, -1) for z in (-2, 0, 2)]),
            *tag("rib", [box(-3.5, 12, z, 7, 1, 1) for z in (-2, 0, 2)]),
            *tag("spur", [box(-0.5, 21, z, 1, 1.5, 1.5) for z in (-8, -5, 4, 8)]),
            *tag("moss", [box(-4.75, 20.5, -9, 3, 1.5, 4), box(2, 20.5, 7.5, 3, 1.5, 3.5), box(-4.75, 18.5, -8, 1, 2.5, 2)])]),
        Bone("rag", "body", (4.5, 18, 6), cubes=tag("rag", box(4, 11.5, 4, 1, 6.5, 3))),
        Bone("saddle", "body", (0, 21, 0), cubes=[
            *tag("saddle", [box(-5, 20.75, -4.5, 10, 1.5, 9), box(-4, 22, -4.5, 8, 1, 1.5), box(-4, 22, 3, 8, 1.5, 1.5),
                            box(4.75, 14, -2.5, 1, 7.5, 5), box(-5.75, 14, -2.5, 1, 7.5, 5)]),
            *tag("iron", [box(5, 11.5, -1, 1, 3, 2), box(-6, 11.5, -1, 1, 3, 2)])]),
        Bone("neck", "body", (0, 18, -8), rotation=(NECK, 0, 0), cubes=[
            *tag("hide", [box(-2, 17, -12, 4, 15, 5.5), box(-2.5, 14.5, -12.5, 5, 8, 7)]), *tag("wound", box(-2.75, 18, -10.5, 1, 4, 3)),
            *tag("mane", [box(-0.75, 17, -6.5, 1.5, 16, 2), box(-1, 26, -5, 2, 5, 1.5), box(-1, 19.5, -5, 2, 4, 1.5), box(-3, 24, -8, 1.5, 7, 2), box(-3, 19, -7.5, 1.5, 4, 1.5)])]),
        Bone("head", "neck", (0, 31, -9), rotation=(-NECK + 42, 0, 0), cubes=[
            *tag("head", box(-3, 29, -13.5, 6, 6, 7)), *tag("snout", [box(-2, 30.5, -17, 4, 4, 4), box(-1.5, 30, -20.5, 3, 3.5, 5)]),
            *tag("bare", box(1, 29.5, -18.5, 1, 2, 5)), *tag("mane", [box(-1, 34.5, -13, 2, 1.5, 6), box(-1.5, 31.5, -14.25, 2, 4, 1.5)])]),
        Bone("jaw", "head", (0, 30, -9), cubes=[*tag("jaw", box(-1.5, 28.5, -18, 3, 2, 8)), *tag("teeth", box(-1.25, 30, -17.75, 2.5, 1, 2.5))]),
        Bone("tail", "body", (0, 20, 11), rotation=(26, 0, 0), cubes=tag("mane", box(-1, 13, 10.5, 2, 8, 2))),
        Bone("tail_2", "tail", (0, 13.5, 11.5), rotation=(-14, 0, 0), cubes=tag("mane", box(-1.5, 6, 10, 3, 8, 3))),
    ]
    for side, s in (("left", 1), ("right", -1)):
        out.append(Bone(f"ear_{side}", "head", (s * 2, 34.5, -8), rotation=(0, 0, s * (-8 if s > 0 else 20)),
                        cubes=tag("ear", box(1 if s > 0 else -3, 34.5, -8.5, 2, 3.5 if s > 0 else 2.5, 1))))
    front = dict(z=-7.5, hip=13.5, knee=7, thigh=(3.5, 4), foot=(2.5, 2.5))
    walkers = legs(2.75, front, dict(front, z=8, hip=14.5, thigh=(3.5, 4.5)), kind="hide", shin="shin")
    for b in walkers:
        if b.name.endswith("_lower"):
            x, _, z = b.pivot
            b.cubes += tag("hoof", box(x - 1.75, 0, z - 2.25, 3.5, 2, 4)) + tag("feather", box(x - 1.75, 1.5, z - 1.5, 3.5, 2, 3.5))
    return KINDS.strip(out + walkers)


def paint(kind, bone, p, n):
    x, y, z = p
    a, ax = along(p, n), abs(x)
    up, down = n[1] > 0.5, n[1] < -0.5
    if kind == "saddle":
        return LEATHER(3 if y < 14.5 or (up and abs(x) > 4.5) else 0 if up else 1 + (y < 16), soft=False)
    if kind == "iron":
        return IRON(0 if up else 1, soft=False)
    if kind == "hoof":
        return HOOF(0 if up else 1 + (y < 0.5), soft=False)
    if kind == "mane":
        return MANE(0 if up else 1 + (t(a) % 2 == 0 or y < 17.5), soft=False)
    if kind == "flesh":
        return FLESH(3 if down or t(a) % 4 == 0 else 1 + (y < 16 - 0.5 * tooth(a, 2)), soft=False)
    if kind == "wound":
        return FLESH(1 + (t(y) % 3 == 0), soft=False) if y < 21.5 else BONE(1, soft=False)
    if kind in ("rib", "spur", "bare"):
        return BONE((0 if up else 1) + (kind == "rib" and y < 14) + down, soft=False)
    if kind == "teeth":
        return BONE(3 if t(a) % 2 else 0, soft=False)
    if kind == "moss":
        return MOSS(int(not up and y < 21 or up and (t(x) // 2 + t(z) // 2) % 3 == 0) + down, soft=False)
    if kind == "back":                                                # its lower edge hangs in rags over the ribs
        return HIDE(int(ax > 2.5 + 0.5 * tooth(z, 2)) if up else 1 + (y < 20.5 - 0.5 * tooth(a, 4)) * 2 + down, soft=False)
    if kind == "rag":
        return hair(HIDE, 2 + (y < 13.5 - 0.5 * tooth(a, 1)), a, y, 3)
    if kind == "feather":
        return MANE(0 if up else 1 + (y < 2.5 - 0.5 * tooth(a, 1)), soft=False)
    if kind == "ear":
        return hexc("#a8655c") if n[2] < -0.5 and 35 < y < 36.5 and 1.5 < ax < 2.5 else HIDE(1, soft=False)
    skull = x > 0.5 + 0.5 * tooth(y if abs(n[1]) < 0.5 else z, 3)     # the left half of the face is bare bone
    if kind == "head":
        if abs(n[0]) > 0.5 and -12.5 <= z < -10 and 31.5 <= y < 34:   # the eye sits on the side, as on every horse
            if -12 <= z < -10.5 and 32 <= y < 33.5:
                return hexc("#ff6a3c" if -11.5 <= z < -11 and y >= 32.5 else "#c3231c" if not skull or y < 32.5 else "#1a1012")
            return BONE(3, soft=False) if skull else HIDE(4, soft=False)
        if n[2] < -0.5 and 31.5 <= y < 33 and ax > 2:
            return hexc("#1a1012")
        if skull:
            return BONE((0 if up else 1) + (y < 31) + (t(z) == -16 and abs(n[0]) > 0.5) + down, soft=False)
        return hair(HIDE, (0 if up else 1) + (y < 31.5 - 0.5 * tooth(a, 3)), a, y, 2)
    if kind == "snout":
        if (n[2] < -0.5 and 0.5 < ax < 1.5 or abs(n[0]) > 0.5 and z < -19.5) and 31.5 < y < 32.5:
            return hexc("#14100f")
        if skull:
            return BONE(3 if abs(n[0]) > 0.5 and y < 31 and t(z) % 2 else 0 if up else 1, soft=False)
        return HIDE((0 if up else 1) + (z < -18.5 - 0.5 * tooth(y, 1)) + (y < 31), soft=False)
    if kind == "jaw":
        return FLESH(2, soft=False) if up else BONE(1 + down, soft=False) if x > 0 else HIDE(2, soft=False)
    if kind == "shin":
        if bone in ("leg_front_left_lower", "leg_back_right_lower") and 3.5 < y < 7 - 0.5 * tooth(a, 5):
            return BONE(1 + (y < 4.5), soft=False)                    # two shins are worn down to the bone
        return hair(HIDE, 2 + (y < 5.5 - tooth(a, 1)), a, y, 4)
    # hide: calm green with a dark belly and legs; it ends in rags over the ribs
    if up:
        return HIDE(int(ax > 2.5 + 0.5 * tooth(z, 2)), soft=False)
    if bone == "body" and abs(n[0]) > 0.5 and (-3.5 < z < -2 or 4 < z < 5) and tooth(y, 6) > 0.75:
        return FLESH(3, soft=False)
    return hair(HIDE, 1 + band(y, a, (17, 13.5), 1) + down + bone.startswith("leg"), a, y, 1)


def clips() -> dict:
    out = quad_clips(bones(), walk=(1.05, 0.63, 10.5, 36), run=(0.48, 0.38, 16.0, 62), graze=(92, -28), tail=7, nod=4, tails=("tail", "tail_2"))
    r = 1.2                                             # rear: up on the hind legs, the fore hooves strike the air
    rear = {"body": {"rotation": eased({0: Z, 0.3: [-38, 0, 0], 0.8: [-34, 0, 0], r: Z}), "position": eased({0: Z, 0.3: [0, 2.5, 3], 0.8: [0, 2.2, 3], r: Z})},
            "neck": {"rotation": eased({0: Z, 0.3: [12, 0, 0], 0.8: [16, 0, 0], r: Z})}, "head": {"rotation": eased({0: Z, 0.3: [16, 0, 0], 0.55: [4, 0, 0], 0.8: [16, 0, 0], r: Z})},
            "jaw": {"rotation": eased({0: Z, 0.3: [22, 0, 0], 0.8: [18, 0, 0], r: Z})}, "tail": {"rotation": eased({0: Z, 0.3: [40, 0, 0], 0.8: [36, 0, 0], r: Z})}}
    for side, beat in (("left", 0.0), ("right", 0.12)):
        rear[f"leg_front_{side}"] = {"rotation": eased({0: Z, 0.28: [-34, 0, 0], 0.45 + beat: [-58, 0, 0], 0.62 + beat: [-30, 0, 0], r: Z})}
        rear[f"leg_front_{side}_lower"] = {"rotation": eased({0: Z, 0.28: [70, 0, 0], 0.45 + beat: [30, 0, 0], 0.62 + beat: [72, 0, 0], r: Z})}
        rear[f"leg_back_{side}"] = {"rotation": eased({0: Z, 0.3: [38, 0, 0], 0.8: [34, 0, 0], r: Z})}
    out["rear"] = clip(r, rear)
    return out


SPEC = {
    "name": "Grave Steed", "name_de": "Grabross", "faction": "Living",
    "summary": "Das überarbeitete Zombiepferd, das es in 1.20.1 nur per Befehl gab: Es kommt nachts mit einem Zombiereiter. Ohne Reiter lässt es "
               "sich zähmen, heilt mit verrottetem Fleisch und ist nachts schneller.",
    "abilities": ["Kommt nachts mit einem Zombiereiter", "Zähmbar, sobald der Reiter fällt", "Heilt mit verrottetem Fleisch", "Nachts schneller"],
    "sounds": [], "triggers": ["rear"],
    "bones": bones, "clips": clips, "scale": 1.0, "bounds": (4, 3), "density": 2,
    "materials": [("*", KINDS.material(paint))],
    "post_geo": finish, "details": light(shadow=False),
}
