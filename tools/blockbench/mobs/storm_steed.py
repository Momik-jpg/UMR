"""Storm Steed (Gewitterross), the UMR rework of the skeleton horse, in plain Minecraft blocks (density 2, faces -Z).

Vanilla paints ribs on a solid horse. This one is really made of bones: a spine with spurs, ribs you can look through,
shoulder blades, a pelvis, a long skull with a jaw, jointed legs with hooves. The lightning that made it still sits in
its eyes, and when a thunderstorm charges it, the bone ``charge`` lights up inside the ribs. ``saddle`` is optional too.
"""
from __future__ import annotations

from mobs._farm import Coat, along, legs, quad_clips, t
from mobs._fk_gait import eased
from mobs._folk import Kinds, tag
from mobs._form import finish, light
from surface import hash01, hexc
from umr_mob import Bone, box, clip

KINDS = Kinds()
BONE = Coat("#f1f0ea", "#dfddd4", "#c6c3b8", "#a5a196", "#7f7b72")
HOOF = Coat("#5c5a5e", "#46444a", "#333137")
HIDE = Coat("#8b4a26", "#74391b", "#5b2b13", "#43200e")
IRON = Coat("#b9bcc2", "#8d9098")
FLASH = ("#f4fdff", "#a9ecff", "#58c4f2")
Z = [0, 0, 0]
NECK = 20


def bones() -> list[Bone]:
    ribs = []
    for i, z in enumerate((-8, -5, -2, 1, 4)):
        low, out = (12, 12, 12.5, 13.5, 14.5)[i], (4, 4.5, 4.5, 4.5, 4)[i]
        for s in (1, -1):
            ribs += [box(out - 0.5 if s > 0 else -out - 0.5, low, z, 1, 19.5 - low, 1.5), box(0.5 if s > 0 else -out, 18.75, z, out - 0.5, 1, 1.5)]
            ribs.append(box(0.5 if s > 0 else -out, low - 0.5, z, out - 0.5, 1, 1.5))
    out = [
        Bone("root", None, (0, 0, 0)),
        Bone("body", "root", (0, 15, 0), cubes=[
            *tag("bone", box(-1.5, 18.5, -10, 3, 2.5, 21)), *tag("spur", [box(-0.5, 20.5, z, 1, 1.5, 1.5) for z in (-9, -6, 5, 8)]), *tag("rib", ribs),
            *tag("bone", [box(-1, 11, -8.5, 2, 1.5, 11), box(-4, 15, 6.5, 8, 4.5, 4.5), box(-3, 18, 7, 6, 2, 4)]),
            *tag("blade", [box(3.75, 13.5, -10, 1.5, 6, 4), box(-5.25, 13.5, -10, 1.5, 6, 4)])]),
        Bone("charge", "body", (0, 15, -2), cubes=tag("charge", [box(-1.5, 13.5, -5.5, 3, 4, 7), box(-2.5, 14.5, -4, 5, 2, 3)])),
        Bone("saddle", "body", (0, 21, 0), cubes=[
            *tag("saddle", [box(-5.5, 19.75, -4.5, 11, 1.5, 9), box(-4, 21, -4.5, 8, 1, 1.5), box(-4, 21, 3, 8, 1.5, 1.5), box(5, 13, -2.5, 1, 7.5, 5), box(-6, 13, -2.5, 1, 7.5, 5)]),
            *tag("iron", [box(5.25, 10.5, -1, 1, 3, 2), box(-6.25, 10.5, -1, 1, 3, 2)])]),
        Bone("neck", "body", (0, 18, -9), rotation=(NECK, 0, 0), cubes=[
            *tag("bone", [box(-1.5, 16.5, -11, 3, 16.5, 4), box(-2, 15.5, -11.5, 4, 8, 5)]), *tag("spur", [box(-1, y, -7.5, 2, 1.5, 1.5) for y in (18.5, 21.5, 24.5, 27.5, 30.5)])]),
        Bone("head", "neck", (0, 32, -9), rotation=(-NECK + 30, 0, 0), cubes=[
            *tag("skull", box(-2.5, 30, -13.5, 5, 5.5, 6.5)), *tag("snout", box(-2, 31, -20, 4, 3.5, 7)), *tag("teeth", box(-1.5, 30, -19.5, 3, 1.5, 3))]),
        Bone("jaw", "head", (0, 31, -9), cubes=[*tag("bone", [box(1, 29.5, -18, 1, 2, 9.5), box(-2, 29.5, -18, 1, 2, 9.5)]), *tag("teeth", box(-1.25, 29, -19.25, 2.5, 1.5, 2.5))]),
        Bone("tail", "body", (0, 19, 10.5), rotation=(30, 0, 0), cubes=tag("bone", box(-1, 13, 10, 2, 6.5, 1.5))),
        Bone("tail_2", "tail", (0, 13.5, 11), rotation=(-16, 0, 0), cubes=tag("bone", box(-0.5, 6.5, 10.5, 1, 7.5, 1))),
    ]
    for side, s in (("left", 1), ("right", -1)):
        out.append(Bone(f"ear_{side}", "head", (s * 1.75, 35, -8), rotation=(0, 0, s * -8), cubes=tag("bone", box(1 if s > 0 else -2.5, 34.5, -8.5, 1.5, 2.5, 1))))
    front = dict(z=-7.5, hip=14, knee=7.5, thigh=(2.5, 2.5), foot=(2, 2))
    walkers = legs(3.75, front, dict(front, z=8.5, hip=15.5, thigh=(2.5, 3)), kind="bone", shin="bone")
    for b in walkers:
        if b.name.endswith("_lower"):
            x, _, z = b.pivot
            b.cubes += [*tag("joint", box(x - 1.5, 6.5, z - 1.5, 3, 2.5, 3)), *tag("hoof", box(x - 1.75, 0, z - 2.25, 3.5, 2, 4))]
    return KINDS.strip(out + walkers)


def paint(kind, bone, p, n):
    x, y, z = p
    a = along(p, n)
    up, down = n[1] > 0.5, n[1] < -0.5
    if kind == "charge":
        zig = (t(a) + t(y) // 2) % 5
        return hexc(FLASH[0 if zig == 0 else 1 if zig < 3 else 2]), True
    if kind == "saddle":
        if y < 13.5 or (up and abs(x) > 5):
            return HIDE(3, soft=False)
        return HIDE(0 if up else 1 + (y < 15), soft=False)
    if kind == "iron":
        return IRON(0 if up else 1, soft=False)
    if kind == "hoof":
        return HOOF(0 if up else 1 + (y < 0.5), soft=False)
    if kind == "skull":
        if abs(n[0]) > 0.5 and 32 < y < 34 and -12.5 < z < -10:   # the eye socket with a spark in it
            return (hexc(FLASH[1]), True) if 32.5 < y < 33.5 and -12 < z < -11 else hexc("#1b1a20")
        return BONE((0 if up else 1) + (y < 31) + down, a, y)
    if kind == "snout":
        if n[2] < -0.5 and 32.5 < y < 33.5 and 0.5 < abs(x) < 1.5:
            return hexc("#2b292e")
        if abs(n[0]) > 0.5 and 32.5 < y < 33.5 and z < -18.5:
            return hexc("#2b292e")
        return BONE((0 if up else 1) + (y < 32), a, y)
    if kind == "teeth":
        return BONE(3 if t(a) % 2 else 0, soft=False) if not up and not down else BONE(2, soft=False)
    if kind in ("rib", "blade", "spur", "joint"):
        edge = {"rib": y < 14, "blade": y < 15, "spur": False, "joint": y < 7.5}[kind]
        return BONE((0 if up else 1) + edge + down, a, y)
    if bone in ("body", "neck", "tail", "tail_2") and not up and t(z if bone == "body" else y) % 6 == 0:
        return BONE(3, soft=False)                                    # the gaps between the vertebrae
    shade = 0.5 * (hash01(t(a), t(y) // 4, 6) > 0.75)
    return BONE((0 if up else 1) + down * 1.5 + shade, soft=False)


def clips() -> dict:
    out = quad_clips(bones(), walk=(1.0, 0.62, 11.0, 38), run=(0.46, 0.38, 17.0, 66), graze=(92, -28), tail=8, nod=3, tails=("tail", "tail_2"))
    r = 1.2                                             # rear: up on the hind legs, the fore hooves strike the air
    up = {0: Z, 0.3: [-38, 0, 0], 0.8: [-34, 0, 0], r: Z}
    rear = {"body": {"rotation": eased(up), "position": eased({0: Z, 0.3: [0, 2.5, 3], 0.8: [0, 2.2, 3], r: Z})},
            "neck": {"rotation": eased({0: Z, 0.3: [12, 0, 0], 0.8: [16, 0, 0], r: Z})}, "head": {"rotation": eased({0: Z, 0.3: [16, 0, 0], 0.55: [4, 0, 0], 0.8: [16, 0, 0], r: Z})},
            "jaw": {"rotation": eased({0: Z, 0.3: [22, 0, 0], 0.8: [18, 0, 0], r: Z})}, "tail": {"rotation": eased({0: Z, 0.3: [40, 0, 0], 0.8: [36, 0, 0], r: Z})}}
    for side, beat in (("left", 0.0), ("right", 0.12)):
        rear[f"leg_front_{side}"] = {"rotation": eased({0: Z, 0.28: [-34, 0, 0], 0.45 + beat: [-58, 0, 0], 0.62 + beat: [-30, 0, 0], r: Z})}
        rear[f"leg_front_{side}_lower"] = {"rotation": eased({0: Z, 0.28: [70, 0, 0], 0.45 + beat: [30, 0, 0], 0.62 + beat: [72, 0, 0], r: Z})}
        rear[f"leg_back_{side}"] = {"rotation": eased({0: Z, 0.3: [38, 0, 0], 0.8: [34, 0, 0], r: Z})}
    out["rear"] = clip(r, rear)
    a = 0.5                                             # attack: strikes down with a fore hoof, the hit lands at 0.12 s
    out["attack"] = clip(a, {"body": {"rotation": eased({0: Z, 0.05: [-12, 0, 0], 0.12: [5, 0, 0], a: Z}, 1)}, "neck": {"rotation": eased({0: Z, 0.12: [16, 0, 0], a: Z}, 1)},
                             "leg_front_left": {"rotation": eased({0: Z, 0.05: [-54, 0, 0], 0.12: [-30, 0, 0], a: Z}, 1)},
                             "leg_front_left_lower": {"rotation": eased({0: Z, 0.05: [64, 0, 0], 0.12: [6, 0, 0], a: Z}, 1)}, "head": {"rotation": eased({0: Z, 0.12: [-10, 0, 0], a: Z}, 1)}})
    return out


SPEC = {
    "name": "Storm Steed", "name_de": "Gewitterross", "faction": "Living",
    "summary": "Das überarbeitete Skelettpferd: echte Rippen, Wirbel und Schädel, Blitzfunken in den Augen. Es galoppiert über Wasser, "
               "lädt sich im Gewitter auf, und Untote lassen seinen Reiter in Ruhe.",
    "abilities": ["Galoppiert über Wasser", "Im Gewitter aufgeladen und schneller", "Untote greifen den Reiter nicht an", "Heilt mit Knochen"],
    "sounds": [], "triggers": ["rear", "attack"],
    "bones": bones, "clips": clips, "scale": 1.0, "bounds": (4, 3), "density": 2,
    "materials": [("*", KINDS.material(paint))],
    "post_geo": finish, "details": light(skip=("charge",), shadow=False),
}
