"""Grave Steed (Grabross), the UMR rework of the zombie horse, in plain Minecraft blocks (density 2, faces -Z).

Vanilla's zombie horse is a green horse that never spawns. This one is a horse that lay in the ground: mossy green
hide in slabs over a real body, torn open at the flank and the shoulder so that ribs and spine show, a ragged mane, a
bare jawbone on one side and a loose strip of hide. ``saddle`` is optional.
"""
from __future__ import annotations

from mobs._farm import Coat, along, eye, legs, quad_clips, t
from mobs._fk_gait import eased
from mobs._folk import Kinds, tag
from mobs._form import finish, light
from surface import hash01, hexc
from umr_mob import Bone, box, clip

KINDS = Kinds()
HIDE = Coat("#8f9d7c", "#7b8b68", "#657554", "#4f5d42", "#394430")
MOSS = Coat("#667a3f", "#536735", "#42522b")
FLESH = Coat("#a8534c", "#8a3c39", "#692b2c", "#4a1d20")
BONE = Coat("#e6e2d2", "#cfc9b5", "#a9a28d", "#7d7665")
MANE = Coat("#3c4436", "#2d342a", "#20251e")
HOOF = Coat("#4c4a40", "#3a3830", "#2a2923")
LEATHER = Coat("#7a4a2c", "#643a22", "#4d2b18", "#381e10")
IRON = Coat("#a9a79d", "#7e7c73")
Z = [0, 0, 0]
NECK = 24


def bones() -> list[Bone]:
    out = [
        Bone("root", None, (0, 0, 0)),
        Bone("body", "root", (0, 16, 0), cubes=[
            *tag("hide", box(-4.5, 12, -10, 9, 9.5, 8)),                              # chest and shoulders
            *tag("hide", box(-4.5, 12.5, 3, 9, 9, 8.5)),                              # croup
            *tag("flesh", box(-3.5, 13, -2.5, 7, 7.5, 6)),                            # the open flank
            *tag("back", box(-4, 19, -2.5, 8, 2.5, 6)),
            *tag("rib", [box(3 if s > 0 else -4, 13, z, 1, 6.5, 1.5) for s in (1, -1) for z in (-1.5, 1)]),
            *tag("spur", [box(-0.5, 21, z, 1, 1, 1.5) for z in (-6, -2, 2, 6)])]),
        Bone("rag", "body", (4.5, 18, 6), cubes=tag("rag", box(4, 11.5, 4, 1, 6.5, 3))),
        Bone("saddle", "body", (0, 21, 0), cubes=[
            *tag("saddle", [box(-5, 20.75, -4.5, 10, 1.5, 9), box(-4, 22, -4.5, 8, 1, 1.5), box(-4, 22, 3, 8, 1.5, 1.5),
                            box(4.75, 14, -2.5, 1, 7.5, 5), box(-5.75, 14, -2.5, 1, 7.5, 5)]),
            *tag("iron", [box(5, 11.5, -1, 1, 3, 2), box(-6, 11.5, -1, 1, 3, 2)])]),
        Bone("neck", "body", (0, 18, -8), rotation=(NECK, 0, 0), cubes=[
            *tag("hide", [box(-2, 17, -12, 4, 15, 5.5), box(-2.5, 14.5, -12.5, 5, 8, 7)]), *tag("wound", box(-2.75, 18, -10.5, 1, 4, 3)),
            *tag("mane", [box(-0.75, 17, -6.5, 1.5, 16, 2), box(-1.25, 24, -6, 2.5, 6, 1.5)])]),
        Bone("head", "neck", (0, 31, -9), rotation=(-NECK + 42, 0, 0), cubes=[
            *tag("head", box(-3, 29, -13.5, 6, 6, 7)), *tag("snout", [box(-2, 30.5, -17, 4, 4, 4), box(-1.5, 30, -20.5, 3, 3.5, 5)]),
            *tag("bare", box(1, 29.5, -18.5, 1, 2, 5)), *tag("mane", [box(-1, 34.5, -13, 2, 1.5, 6), box(-1, 32, -14.25, 2, 3.5, 1.5)])]),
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
            b.cubes += tag("hoof", box(x - 1.75, 0, z - 2, 3.5, 2.5, 4))
    return KINDS.strip(out + walkers)


def paint(kind, bone, p, n):
    x, y, z = p
    a = along(p, n)
    up, down = n[1] > 0.5, n[1] < -0.5
    if kind == "saddle":
        return LEATHER(3 if y < 14.5 or (up and abs(x) > 4.5) else 0 if up else 1 + (y < 16), soft=False)
    if kind == "iron":
        return IRON(0 if up else 1, soft=False)
    if kind == "hoof":
        return HOOF(0 if up else 1 + (y < 0.5), soft=False)
    if kind == "mane":
        return MANE((0 if up else 0.7) + (t(a) + t(y) // 4) % 2 * 0.8, soft=False)
    if kind == "flesh":
        return FLESH((0 if up else 1) + (y < 15) + down, a, y)
    if kind == "wound":
        return FLESH(1 + (t(y) % 3 == 0), a, y) if y < 21.5 else BONE(1, soft=False)
    if kind in ("rib", "spur", "bare"):
        return BONE((0 if up else 1) + (kind == "rib" and y < 14) + down, soft=False)
    if kind == "teeth":
        return BONE(3 if t(a) % 2 else 0, soft=False)
    if kind == "back":
        return MOSS(0.4 + (y < 20), a, z) if up else HIDE(1.6 + 1.2 * (y < 20), a, y)
    if kind == "rag":
        return HIDE(2 + (y < 13.5), a, y)
    if kind == "ear":
        return hexc("#8a5a52") if n[2] < -0.5 and 35 < y < 36.5 and 1.5 < abs(x) < 2.5 else HIDE(1.8, x, y)
    if kind == "head":
        e = eye(p, n, top=34, front=-13.5, half=3, colours=("#140d0d", "#d8332a", HIDE.ramp[4]))
        if e:
            return e
        if abs(n[0]) > 0.5 and z < -11 and 32 < y < 34:                # the eye sits on the side, as on every horse
            return hexc("#d8332a" if -12.5 < z < -12 and y > 33 else "#140d0d") if z < -11.5 else HIDE(4, soft=False)
        return HIDE((0.5 if up else 1.4) + (y < 31), a, y)
    if kind == "snout":
        if n[2] < -0.5 and 31.5 < y < 32.5 and 0.5 < abs(x) < 1.5:
            return hexc("#1c211a")
        return HIDE((0.6 if up else 1.6) + (z < -19) * 1.2 + (y < 31), a, y)
    if kind == "jaw":
        return FLESH(2, soft=False) if up else HIDE(2.6, a, y) if x < 0.5 else BONE(1, soft=False)
    if kind == "shin":
        torn = y > 4 and hash01(t(a) // 2, t(y) // 4, len(bone)) > 0.8
        return BONE(1, soft=False) if torn else HIDE(2.4 + (y < 4), a, y)
    # hide: moss on the back, dark belly, a few torn slabs
    if up:
        return MOSS(0.5, x, z) if hash01(t(x) // 3, t(z) // 4, 2) > 0.4 else HIDE(0.6, x, z)
    torn = x > 0 and bone == "body" and ((z + 7) / 1.8) ** 2 + ((y - 18) / 1.6) ** 2 < 1 or x < 0 and bone == "body" and ((z - 8) / 2) ** 2 + ((y - 16) / 1.5) ** 2 < 1
    if torn:                                                          # one hole in the shoulder, one in the croup
        return FLESH(1.4, a, y)
    return HIDE(1.2 + (y < 17) * 0.8 + (y < 13.5) + down, a, y)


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
