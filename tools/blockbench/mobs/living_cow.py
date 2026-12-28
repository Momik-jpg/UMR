"""Alpine Cow (Almkuh), the UMR rework of the vanilla cow, in plain Minecraft blocks (density 2, faces -Z).

The vanilla cow is a box with a flat face. This one keeps its size and plan and gains a muzzle with a wet nose and a
jaw that chews, a neck, high withers, ears that stand out sideways, curved horns with a forelock, jointed legs, an
udder and a tail with a tuft. Coats: brown and white (temperate), black and white (``_black``), red Highland with long
fringe (cold) and pale zebu (warm). ``bell`` is the leather strap with a golden bell that a player hangs on her.
"""
from __future__ import annotations

from mobs._farm import Coat, along, eye, legs, quad_clips, t
from mobs._folk import Kinds, tag
from mobs._form import finish, light
from mobs._pelt import band, hair, tooth
from surface import hexc
from umr_mob import Bone, box

KINDS = Kinds()
WHITE = Coat("#fbf7ee", "#efe8da", "#ddd3c0", "#c3b7a1")
COATS = {  # coat light -> dark, patches (or None), muzzle light -> dark
    "": (Coat("#7a5236", "#69442b", "#573722", "#452a1a", "#342013"), WHITE, Coat("#eab8ac", "#d59c92", "#a56e68")),
    "_black": (Coat("#4a4648", "#39363a", "#2b292d", "#201e22", "#161517"), WHITE, Coat("#eab8ac", "#d59c92", "#a56e68")),
    "_cold": (Coat("#c8763a", "#b5622b", "#9b4f21", "#7f3e1a", "#612e13"), None, Coat("#d6a596", "#bd877a", "#8f5d54")),
    "_warm": (Coat("#efe3cd", "#e0d0b4", "#cbb796", "#ae9878", "#8b765a"), None, Coat("#6f655e", "#564d48", "#3b3431")),
}
HORN = ("#efe4c8", "#d3c19a", "#5f5140")
GOLD, STRAP = ("#fff0a0", "#f2c63c", "#c98f1e", "#8a5b12"), ("#8c3024", "#6b2119")


def parts() -> list[Bone]:
    """Bones with tagged cubes; the Myceling Cow builds on them."""
    out = [
        Bone("root", None, (0, 0, 0)),
        Bone("body", "root", (0, 15, 0), cubes=[*tag("coat", [box(-6, 11, -9, 12, 10, 18), box(-4.5, 20, -8, 9, 2, 7), box(-4.5, 20, 3.5, 9, 1.5, 5)]),
                                               *tag("udder", box(-2.5, 9.5, 2.5, 5, 2, 5.5))]),
        Bone("neck", "body", (0, 18, -8), cubes=[*tag("coat", [box(-3, 14, -12, 6, 8.5, 5), box(-2, 11.5, -11.5, 4, 4, 4)])]),
        Bone("bell", "neck", (0, 14, -10.5), cubes=[*tag("strap", box(-3.5, 13, -11, 7, 9.5, 2)), *tag("bell", box(-1.5, 10, -12, 3, 3.5, 3)),
                                                   *tag("bell", box(-0.5, 9, -11, 1, 1.5, 1))]),
        Bone("head", "neck", (0, 19.5, -11), cubes=[
            *tag("head", box(-3.5, 17, -16, 7, 7, 6)), *tag("muzzle", box(-3, 16.5, -19, 6, 4, 4)),
            *tag("lock", box(-2, 22.5, -16.5, 4, 2.5, 4))]),
        Bone("jaw", "head", (0, 17, -14.5), cubes=tag("jaw", box(-2.5, 15.5, -18.5, 5, 1.5, 5))),
        Bone("tail", "body", (0, 20, 9), rotation=(-8, 0, 0), cubes=tag("coat", box(-0.5, 12.5, 8.5, 1, 8, 1))),
        Bone("tail_2", "tail", (0, 13, 9), rotation=(6, 0, 0), cubes=tag("tuft", box(-1, 8.5, 8, 2, 5, 2))),
    ]
    for side, s in (("left", 1), ("right", -1)):
        def b(a, y, z, w, h, d):
            return box(a if s > 0 else -(a + w), y, z, w, h, d)  # noqa: B023
        out += [Bone(f"ear_{side}", "head", (s * 3.5, 21.5, -11.5), rotation=(0, 0, s * 14), cubes=tag("ear", b(3, 20.5, -12.5, 4, 2, 1.5))),
                Bone(f"horn_{side}", "head", (s * 3, 23.5, -12.5), cubes=[*tag("horn", [b(3, 22.5, -13.5, 3, 1.5, 1.5), b(5, 23, -13.5, 1.5, 2, 1.5)]),
                                                                        *tag("tip", b(5, 24.5, -14, 1, 2, 1))])]
    front = dict(z=-6, hip=12.5, knee=6, thigh=(4, 4.5), foot=(3.5, 3.5))
    return out + legs(3.75, front, dict(front, z=6.5, thigh=(4, 5)))


def bones() -> list[Bone]:
    return KINDS.strip(parts())


def _patch(p, n) -> bool:
    """Large hand-placed white patches: a saddle over the shoulders, the belly, one on each flank."""
    x, y, z = p
    jag = tooth(along(p, n), 2)
    side = 1 if x > 0 else -1
    if n[1] < -0.5 or y < 12.5 + jag:
        return True
    if abs(n[2]) > 0.5:
        return y < 14.5 + jag
    spots = ((-3.5, 21, 3.5, 6), (6.5, 14, 3, 3.5)) if side > 0 else ((-2, 20.5, 4, 5), (5.5, 15, 3, 3))
    if n[1] > 0.5:
        return abs(z - spots[0][0]) < 3.5 - 0.5 * tooth(x, 3)
    return any(((z - cz) / rz) ** 2 + ((y + 0.5 * jag - cy) / ry) ** 2 < 1 for cz, cy, rz, ry in spots)


def _painter(name: str):
    coat, white, skin = COATS[name]
    long_hair = name == "_cold"

    def fur(k, a, b, p, n):
        return hair(coat, k, a, b, 5, 0.9 if long_hair else 0.35)

    def paint(kind, bone, p, n):
        x, y, z = p
        a = along(p, n)
        if kind == "strap":
            return hexc(STRAP[t(y) % 2 if abs(n[0]) > 0.5 else 0]) if t(y) % 6 else hexc(GOLD[1])
        if kind == "bell":
            return hexc(GOLD[3 if n[1] < -0.5 or y < 10 else 0 if n[1] > 0.5 or (n[2] < -0.5 and -1 < x < -0.5) else 2 if y < 11 else 1])
        if kind == "udder":
            return hexc("#c98681" if n[1] < -0.5 and t(x) % 4 == 0 and t(z) % 5 == 0 else "#eab8ac" if y > 10.2 else "#d59c92")
        if kind in ("horn", "tip"):
            return hexc(HORN[2 if kind == "tip" and y > 25.5 else 0 if n[1] > 0.5 or kind == "tip" else 1])
        if kind == "muzzle":
            if n[2] < -0.5 and 18.5 < y < 20 and 1 < abs(x) < 2:
                return skin(2, soft=False)
            if z < -17.5 or n[1] < -0.5:
                return skin((n[2] < -0.5 and y < 17.5) + (n[1] < -0.5), soft=False)
            return (white or coat)(0.6 + (y < 18), soft=False)
        if kind == "jaw":
            return hexc("#8c4a4e") if n[1] > 0.5 else skin(1, soft=False)
        if kind == "head":
            e = eye(p, n, top=22, front=-16, half=3.5, colours=("#15100d", "#fbf7ee", coat.ramp[4]))
            if e:
                return e
            if white and n[2] < -0.5 and abs(x) < 1:      # a blaze down the face
                return white(0.5, soft=False)
            return fur((0 if n[1] > 0.5 else 1) + (y < 19.5 - 0.5 * tooth(a, 3)), a, y, p, n)
        if kind == "lock":
            return fur(0.3 + (y < 23.5) * 0.7 + (n[1] < 0.5), x, y, p, n) if not white else white(0.5 + (y < 23.5 - 0.5 * tooth(a, 1)), soft=False)
        if kind == "ear":
            return hexc("#d59c92") if n[2] < -0.5 and 21 <= y < 22 and abs(x) < 6 else coat(1, soft=False)
        if kind == "tuft":
            return (white or coat)((0.6 if white else 2.4) + (t(x) + t(z)) % 2, soft=False)
        if kind == "coat" and not bone.startswith("leg"):
            if white and _patch(p, n):
                return hair(white, 0 if n[1] > 0.5 else 1 + (n[1] < -0.5), a, y, 8, 0.2 * (abs(n[1]) < 0.5))
            return fur(int(abs(x) > 3.5 + 0.5 * tooth(z, 4)) if n[1] > 0.5 else 3 if n[1] < -0.5 else 1 + band(y, a, (17, 13.5), 1), a, y if abs(n[1]) < 0.5 else z, p, n)
        if n[1] < -0.5 or y < 1.5:                     # hoof with its cleft
            return hexc("#1d1613") if n[2] < -0.5 and t(abs(x) - 2) == 3 else hexc("#4a3a30" if y > 0.5 else "#392c25")
        if white and y < 6.5 - 0.5 * tooth(a, 6):
            return white(1 + (y < 3), soft=False)
        return fur(1 + (y < 8.5 - tooth(a, 2)), a, y, p, n)
    return KINDS.material(paint)


def clips() -> dict:
    return quad_clips(bones(), walk=(1.1, 0.64, 9.0, 36), run=(0.52, 0.4, 13.0, 58), graze=(58, 16), tail=9, nod=3, tails=("tail", "tail_2"))


SPEC = {
    "name": "Alpine Cow", "name_de": "Almkuh", "faction": "Living",
    "summary": "Die überarbeitete Kuh: Maul und Kiefer, gebogene Hörner, abstehende Ohren und vier Felle je nach Klima. "
               "Mit einer Glocke wird sie zur Leitkuh, der die Herde folgt; satt gefressen düngt sie die Felder.",
    "abilities": ["Leitkuh: mit Glocke folgt ihr die Herde", "Gefüttert düngt sie Pflanzen in der Nähe", "Vier Felle je nach Klima"],
    "sounds": [], "triggers": ["graze"],
    "bones": bones, "clips": clips, "scale": 1.0, "bounds": (3, 2.5), "density": 2,
    "materials": [("*", _painter(""))],
    "texture_variants": {name: [("*", _painter(name))] for name in ("_black", "_cold", "_warm")},
    "post_geo": finish, "details": light(skip=("bell",)),
}
