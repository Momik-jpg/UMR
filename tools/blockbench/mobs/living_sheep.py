"""Woolly Sheep (Wollschaf), the UMR rework of the vanilla sheep, in plain Minecraft blocks (density 2, faces -Z).

The vanilla sheep wears its wool as a slightly larger white brick. Here the wool is a fleece of its own: a big block
over the trunk, trousers, a cap with a forelock; the locks are painted as soft hanging curls. Every ``*_fleece`` bone is painted in near
white, the renderer tints it with the wool colour and hides it on a shorn sheep. ``thick_fleece`` is the heavy winter
wool a well-grazed sheep puts on, ``horn_*`` the curled horns of the rams.
"""
from __future__ import annotations

from mobs._farm import Coat, along, eye, legs, quad_clips, t
from mobs._folk import Kinds, tag
from mobs._form import finish, light
from surface import hash01, hexc
from umr_mob import Bone, box, clip, kf

KINDS = Kinds()
WOOL = Coat("#ffffff", "#ffffff", "#f3f1ec", "#e2ded7", "#c9c4bb")
SKIN = Coat("#ecd9c4", "#dfc7ae", "#cdb196", "#b3957b", "#92765f")       # face, ears, legs and the clipped body
HORN = ("#d9c49a", "#bfa677", "#97804f")


def bones() -> list[Bone]:
    out = [
        Bone("root", None, (0, 0, 0)),
        Bone("body", "root", (0, 14, 0), cubes=tag("skin", box(-4, 11, -8, 8, 7.5, 16))),
        Bone("body_fleece", "body", (0, 14, 0), cubes=tag("wool", [box(-5.5, 10, -8.5, 11, 9.5, 17.5), box(-4.5, 19, -7.5, 9, 1.5, 15),
                                                                  box(-4, 11, -10, 8, 8, 2)])),
        Bone("thick_fleece", "body", (0, 14, 0), cubes=tag("wool", [box(-6.5, 9, -9, 13, 11, 19), box(-5.5, 19.5, -8, 11, 2.5, 16)])),
        Bone("neck", "body", (0, 17, -8), cubes=tag("skin", box(-2, 14, -11, 4, 6, 4.5))),
        Bone("neck_fleece", "neck", (0, 17, -8), cubes=tag("wool", box(-3.5, 13.5, -11, 7, 7.5, 4))),
        Bone("head", "neck", (0, 19, -10), cubes=[*tag("head", box(-2.5, 16.5, -15, 5, 6, 6)), *tag("muzzle", box(-2, 16, -17, 4, 4, 3))]),
        Bone("head_fleece", "head", (0, 21, -11), cubes=tag("wool", [box(-3, 20.5, -14, 6, 3.5, 5.5), box(-2, 21.5, -15.5, 4, 2, 2)])),
        Bone("jaw", "head", (0, 16.5, -14), cubes=tag("jaw", box(-1.5, 15, -16.5, 3, 1.5, 4))),
        Bone("tail", "body", (0, 17, 8), rotation=(-12, 0, 0), cubes=tag("skin", box(-1, 13, 7.5, 2, 4.5, 1.5))),
        Bone("tail_fleece", "tail", (0, 17, 8), cubes=tag("wool", box(-1.5, 12.5, 8, 3, 5.5, 2.5))),
    ]
    for side, s in (("left", 1), ("right", -1)):
        def b(a, y, z, w, h, d):
            return box(a if s > 0 else -(a + w), y, z, w, h, d)  # noqa: B023
        out += [Bone(f"ear_{side}", "head", (s * 2.5, 20.5, -11.5), rotation=(0, 0, s * -18), cubes=tag("ear", b(2, 19.5, -12.5, 3.5, 1.5, 1.5))),
                # a ram's horn: up, back and round to the front again
                Bone(f"horn_{side}", "head", (s * 3, 22, -11), cubes=tag("horn", [b(2.5, 21.5, -13, 2, 2.5, 4), b(3, 18.5, -10.5, 2, 4.5, 2),
                                                                                b(3.5, 17.5, -13.5, 1.5, 2, 4)]))]
    leg = dict(hip=12, knee=6, thigh=(3, 3.5), foot=(2.5, 2.5))
    quad = legs(2.75, dict(leg, z=-5.5), dict(leg, z=5.5), kind="skin")
    for b in [q for q in quad if not q.name.endswith("_lower")]:
        x, _, zc = b.pivot
        quad.append(Bone(f"{b.name}_fleece", b.name, b.pivot, cubes=tag("wool", box(x - 2.25, 6.5, zc - 2.5, 4.5, 5, 5))))
    return KINDS.strip(out + quad)


def _lock(a: float, b: float, salt: int) -> int:
    """Wool in soft hanging locks five texels wide and six high, every other row shifted: +1 on the lower end of a
    lock, -1 on its crest, a few locks stay calm."""
    ta, tb = t(a), t(b)
    row = tb // 6
    ta += (row % 2) * 3
    if hash01(ta // 5, row, salt) > 0.78:
        return 0
    da, db = ta % 5, tb % 6
    return 1 if (db == 0 and da in (1, 2, 3)) or (db == 1 and da in (0, 4)) else -1 if db == 4 and da in (1, 2) else 0


def _paint(kind, bone, p, n):
    x, y, z = p
    a = along(p, n)
    if kind == "wool":
        if n[1] < -0.5:
            return WOOL(3, soft=False)
        if n[1] > 0.5:
            return WOOL(0 + max(0, _lock(x, z + 40, 3)), soft=False)
        low = bone.startswith("leg") or bone == "tail_fleece"
        return WOOL(1 + (y < 14.5) + (low and y < 9) + _lock(a, y, 5), soft=False)
    if kind == "horn":
        return hexc(HORN[2 if (t(y) + t(z)) % 4 == 0 else 0 if n[1] > 0.5 else 1])
    if kind == "head":
        e = eye(p, n, top=20.5, front=-15, half=2.5, colours=("#17110e", "#ffffff", SKIN.ramp[3]))
        return e or SKIN((0 if n[1] > 0.5 else 1) + (y < 18) * 0.7, a, y)
    if kind == "muzzle":
        if n[2] < -0.5 and y > 18.5 and abs(x) < (1 if y > 19.5 else 0.5):  # small nose with the split lip, no snout
            return hexc("#c98f84" if y > 19.5 else "#8a5a52")
        return SKIN(0.4 + (n[1] < -0.5) * 2, a, y)
    if kind == "jaw":
        return hexc("#a8605c") if n[1] > 0.5 else SKIN(1, soft=False)
    if kind == "ear":
        return hexc("#d9a294") if n[2] < -0.5 and y > 20 else SKIN(1.4, x, y)
    if kind == "shin":
        if n[1] < -0.5 or y < 1.5:
            return hexc("#2b221c") if n[2] < -0.5 and t(abs(x) - 1.5) == 2 else hexc("#4b3d33")
        return SKIN(1.6 + (y < 3), a, y)
    # the clipped body: smooth with faint shear lines
    return SKIN((0 if n[1] > 0.5 else 3 if n[1] < -0.5 else 1) + (t(y if abs(n[1]) < 0.5 else z) % 5 == 0), soft=False)


def clips() -> dict:
    out = quad_clips(bones(), walk=(0.95, 0.62, 8.0, 36), run=(0.48, 0.4, 11.0, 56), graze=(56, 18), tail=12, nod=3)
    z = [0, 0, 0]                                       # attack: the ram's butt, head down, the blow lands at 0.12 s
    neck, head = {0: z, 0.05: [-16, 0, 0], 0.12: [34, 0, 0], 0.2: [26, 0, 0], 0.45: z}, {0: z, 0.05: [10, 0, 0], 0.12: [30, 0, 0], 0.2: [24, 0, 0], 0.45: z}
    has_neck = any(b.name == "neck" for b in bones())
    out["attack"] = clip(0.45, {**({"neck": {"rotation": kf(neck)}} if has_neck else {}), "head": {"rotation": kf(head)},
                                "body": {"rotation": kf({0: z, 0.05: [-5, 0, 0], 0.12: [6, 0, 0], 0.45: z}), "position": kf({0: z, 0.05: [0, 0, 1], 0.12: [0, 0, -2.5], 0.45: z})}})
    return out


SPEC = {
    "name": "Woolly Sheep", "name_de": "Wollschaf", "faction": "Living",
    "summary": "Das überarbeitete Schaf: echtes Vlies mit Locken, das beim Scheren verschwindet, Widder mit gedrehten Hörnern. "
               "Grast es ungeschoren weiter, wächst ihm dicke Winterwolle, die beim Scheren deutlich mehr hergibt.",
    "abilities": ["Dicke Winterwolle: mehr Ertrag nach langem Grasen", "Widder stossen Angreifer weg", "Alle 16 Wollfarben"],
    "sounds": [], "triggers": ["graze", "attack"],
    "bones": bones, "clips": clips, "scale": 1.0, "bounds": (3, 2.5), "density": 2,
    "materials": [("*", KINDS.material(_paint))],
    "post_geo": finish, "details": light(),
    "min_contrast": (60, "white wool that the renderer tints with the dye colour"),
}
