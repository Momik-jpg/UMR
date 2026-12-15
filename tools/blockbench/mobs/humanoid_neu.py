"""Humanoid mobs built from nothing (2026-12-15) in three styles: coral drowned, frost stray, rooted
husk. The rig (bone names, pivots, rest rotations) is taken from the current mob so its clips play
unchanged; every cube and every texel is new.

A naturgetreu: a body with real proportions on the Minecraft scale: chest and narrower waist, slim
  arms with forearm and hand, thigh, calf and foot, a skull with brow and nose; accessories rebuilt
  from their slots with a tapered second cube; shaded cloth, skin and material ramps, worn edges.
B Minecraft-Stil: the vanilla zombie/skeleton blocks (8 x 8 x 8 head, 8 x 12 x 4 body, 4-wide or
  2-wide limbs), accessories as single blocks, flat colours with the vanilla face.
C Charakter: a big round head with big eyes, chunky limbs, big hands and feet, accessories a size
  bigger.
"""
from __future__ import annotations

import math

from mobs import coral_drowned, frost_stray, rooted_husk
from mobs._neu import fix_zfight
from surface import hash01, hexc, surface_material
from umr_mob import Bone, box

D = 2
SRC = {"coral_drowned": coral_drowned, "frost_stray": frost_stray, "rooted_husk": rooted_husk}
BASE = ("body", "head", "arm_left", "arm_right", "forearm_left", "forearm_right", "hand_left", "hand_right",
        "leg_left", "leg_right", "shin_left", "shin_right")

PAL = {
    "coral_drowned": dict(skin=["#8fc4b0", "#5f9c8a", "#3e7466"], top=["#4fb2c4", "#2f8fa0", "#1e6370"],
                          low=["#6a5ca0", "#4a3d74", "#30284e"], shoe=["#5f9c8a", "#3e7466", "#28524a"],
                          eye="#7af8ff", eye_glow=True, mouth="#1f3c34"),
    "frost_stray": dict(skin=["#eef6fa", "#c8dce6", "#8fa8b6"], top=["#5f7c88", "#3c5560", "#26383f"],
                        low=["#5f7c88", "#3c5560", "#26383f"], shoe=["#c8dce6", "#8fa8b6", "#5f7480"],
                        eye="#9fe8ff", eye_glow=True, mouth="#26383f", bony=True),
    "rooted_husk": dict(skin=["#d9c48c", "#b89f6a", "#8a744a"], top=["#8a7448", "#6d5a3a", "#4a3c26"],
                        low=["#7c6a44", "#5c4c30", "#3e3220"], shoe=["#5a4630", "#3e3020", "#2a2016"],
                        eye="#f0b040", eye_glow=False, mouth="#3e3020"),
}
ACC = {  # accessory material by name keyword: ramp light -> dark
    "coral_branch": ["#ff8aa8", "#e85a80", "#b03a5c"], "coral_head": ["#ff8aa8", "#e85a80", "#b03a5c"],
    "coral_tube": ["#c08aff", "#9a5ae0", "#6a38a8"], "coral_fan": ["#ffb070", "#f08a40", "#c06420"],
    "brain_coral": ["#ff9ad0", "#e070b0", "#a84a80"], "starfish": ["#ffb050", "#f08a30", "#b85e18"],
    "kelp": ["#6ab848", "#4a9030", "#2e6420"], "bandana": ["#e05050", "#b83434", "#802222"],
    "rope": ["#d8c08a", "#b89c64", "#8a7244"], "belt": ["#7a5a3a", "#5a4028", "#3a2818"],
    "collar": ["#4fb2c4", "#2f8fa0", "#1e6370"], "shirt_rag": ["#4fb2c4", "#2f8fa0", "#1e6370"],
    "rag_leg": ["#6a5ca0", "#4a3d74", "#30284e"],
    "ice": ["#e8faff", "#a8e4ff", "#5ab4e0"], "frost": ["#e8faff", "#a8e4ff", "#5ab4e0"], "hem_ice": ["#e8faff", "#a8e4ff", "#5ab4e0"],
    "hood": ["#5f7c88", "#3c5560", "#26383f"], "cloak": ["#5f7c88", "#3c5560", "#26383f"],
    "quiver": ["#9a6a40", "#74502e", "#4e341c"], "bow_string": ["#f4f4f0", "#d8d8d0", "#b0b0a8"],
    "bow": ["#a87c4a", "#7c5a32", "#523a1e"], "jaw": ["#eef6fa", "#c8dce6", "#8fa8b6"],
    "robe": ["#8a7448", "#6d5a3a", "#4a3c26"], "sash": ["#a84a2a", "#80381e", "#582614"],
    "veil": ["#d8c8a0", "#b8a67c", "#8a7a58"], "wrap": ["#d8c8a0", "#b8a67c", "#8a7a58"],
    "sapling_leaves": ["#7cc850", "#58a030", "#3a7420"], "sapling": ["#7a5a3a", "#5a4028", "#3a2818"],
    "antler": ["#a08060", "#7a5c40", "#54402a"], "axe": ["#c8ccd0", "#8a9096", "#5a6066"],
    "shoulder_moss": ["#7cb048", "#5a8a30", "#3e6420"], "heel_root": ["#7a5a3a", "#5a4028", "#3a2818"],
}


def _f(v: float) -> int:
    return math.floor(v * D + 1e-6)


def _sn(v: float) -> float:
    return round(v * 2) / 2


def _base_cubes(name, b, style, bony, old):
    """New cubes for the body parts, laid out from the rig pivots."""
    px, py, pz = b.pivot
    s = 1 if px > 0 else -1
    if name == "body":
        if style == "b":
            return [box(-4, 12, -2, 8, 12, 4)] if not bony else [box(-4, 12, -2, 8, 12, 4)]
        if style == "a":
            return [box(-4, 18, -2.25, 8, 6, 4.5), box(-3.5, 12, -1.75, 7, 6, 3.5)]
        return [box(-4.5, 12, -2.5, 9, 12, 5), box(-4, 13, -3, 8, 6, 1)]
    if name == "head":
        if style == "b":
            return [box(-4, 24, -4, 8, 8, 8)]
        if style == "a":
            return [box(-3.5, 24, -3.5, 7, 8, 7), box(-3, 28, -4.5, 6, 1, 1), box(-0.5, 26, -4.5, 1, 2, 1),
                    box(-1.5, 23, -1.5, 3, 1, 3)]
        return [box(-5, 24, -5, 10, 9, 10), box(-4, 33, -4, 8, 1, 8)]
    kids = {n: x for n, x in old.items() if x.parent == name}
    if name.startswith("arm_"):
        cx = s * 6
        fy = next((k.pivot[1] for k in kids.values() if k.name.startswith("forearm")), 17)
        w = {"a": 3, "b": 4 if not bony else 2, "c": 4}[style]
        if bony and style == "a":
            w = 2
        cubes = [box(cx - w / 2, fy, -w / 2, w, 24 - fy, w)]
        if style == "a" and not bony:
            cubes.append(box(cx - 2, 22, -2, 4, 2, 4))              # deltoid cap
        if style == "c":
            cubes.append(box(cx - 2.5, 21.5, -2.5, 5, 2.5, 5))
        return cubes
    if name.startswith("forearm_"):
        cx = s * 6
        hy = next((k.pivot[1] for k in kids.values() if k.name.startswith("hand")), None)
        bot = hy if hy is not None else 12
        w = {"a": 2.5 if not bony else 2, "b": 4 if not bony else 2, "c": 4}[style]
        cubes = [box(cx - w / 2, bot, -w / 2, w, py - bot, w)]
        if hy is None:                                              # no hand bone: the hand sits on the forearm
            hw = {"a": 3, "b": w, "c": 5}[style]
            cubes.append(box(cx - hw / 2, bot - 2.5, -hw / 2, hw, 2.5, hw))
        return cubes
    if name.startswith("hand_"):
        cx = s * 6
        hw = {"a": 3, "b": 4 if not bony else 2, "c": 5}[style]
        return [box(cx - hw / 2, py - 3, -hw / 2, hw, 3, hw)]
    if name.startswith("leg_"):
        cx = s * 2
        sy = next((k.pivot[1] for k in kids.values() if k.name.startswith("shin")), 6)
        w = {"a": 4 if not bony else 2, "b": 4 if not bony else 2, "c": 4.5}[style]
        return [box(cx - w / 2, sy, -w / 2, w, 12 - sy, w)]
    if name.startswith("shin_"):
        cx = s * 2
        if style == "b":
            w = 4 if not bony else 2
            return [box(cx - w / 2, 0, -w / 2, w, py, w)]
        if style == "a":
            w = 3.5 if not bony else 2
            return [box(cx - w / 2, 1, -w / 2, w, py - 1, w), box(cx - 2, 0, -3, 4, 1, 5)]
        return [box(cx - 2.25, 2, -2.25, 4.5, py - 2, 4.5), box(cx - 2.5, 0, -3.5, 5, 2, 6)]
    return []


def _acc_cubes(b, style):
    """Accessories: the slot of the old cubes, rebuilt per style."""
    out = []
    if not b.cubes:
        return out
    if style == "b":                                  # every slot cube snapped to whole pixels, flat
        for c in b.cubes:
            (ox, oy, oz), sz = c[0], c[1]
            sz = [0 if v < 0.01 else max(1, round(v)) for v in sz]
            out.append(box(round(ox), round(oy), round(oz), *sz))
        return out
    k = 1.0 if style == "a" else 1.2
    px, py, pz = b.pivot
    for c in b.cubes:
        (ox, oy, oz), (sx, sy, sz) = c[0], c[1]
        sx, sy, sz = (0 if s < 0.01 else max(1, _sn(s * k)) for s in (sx, sy, sz))
        if style == "c":
            ox, oy, oz = px + (ox - px) * k, py + (oy - py) * k, pz + (oz - pz) * k
        out.append(box(_sn(ox), _sn(oy), _sn(oz), sx, sy, sz))
        if style == "a" and min(s for s in (sx, sy, sz)) >= 2 and max(sx, sy, sz) >= 3:
            # taper: a second, narrower cube on the far end gives the slot a shaped silhouette
            ax = max(range(3), key=lambda i: (sx, sy, sz)[i])
            o, sz3 = [_sn(ox), _sn(oy), _sn(oz)], [sx, sy, sz]
            o2, s2 = list(o), list(sz3)
            for i in range(3):
                if i != ax:
                    o2[i] += 0.5
                    s2[i] -= 1
            s2[ax] = 1
            o2[ax] = o[ax] - 1 if o[ax] + sz3[ax] / 2 < (px, py, pz)[ax] else o[ax] + sz3[ax]
            out.append(box(*o2, *s2))
    return out


def bones(mob: str = "coral_drowned", style: str = "a") -> list[Bone]:
    old = {b.name: b for b in SRC[mob].bones()}
    bony = PAL[mob].get("bony", False)
    out = []
    for name, b in old.items():
        if name == "root":
            cubes = []
        elif name in BASE:
            cubes = _base_cubes(name, b, style, bony, old)
        else:
            cubes = _acc_cubes(b, style)
        out.append(Bone(name, b.parent, b.pivot, rotation=b.rotation, cubes=cubes))
    return fix_zfight(out)


# ---------------------------------------------------------------- texture
_BOX: dict = {}


def _cube(key, bone, p):
    if key not in _BOX:
        _BOX[key] = {b.name: [(c[0], tuple(c[0][i] + c[1][i] for i in range(3))) for c in b.cubes] for b in bones(*key)}
    for lo, hi in _BOX[key][bone]:
        if all(lo[i] - 1e-4 <= p[i] <= hi[i] + 1e-4 for i in range(3)):
            return lo, hi
    return _BOX[key][bone][0]


class Painter:
    def __init__(self, mob, style):
        self.m, self.s, self.p = mob, style, PAL[mob]

    def shade(self, ramp, p, n, lo, hi):
        """Lit top, mid sides, dark bottom; A adds worn texels and a dark bottom edge."""
        x, y, z = p
        if n[1] > 0:
            i = 0
        elif n[1] < 0:
            i = 2
        else:
            i = 1
            if self.s != "b" and y < lo[1] + 0.5 and hi[1] - lo[1] > 2:
                i = 2
        if self.s == "a":
            a = _f(z) if n[0] != 0 else _f(x)
            b = _f(y) if n[1] == 0 else _f(z)
            h = hash01(a // 2, b // 2, len(ramp[0]) + int(abs(n[0]) * 3 + abs(n[2]) * 5))
            if h < 0.12 and i == 1:
                i = 0 if h < 0.05 else 2
        return hexc(ramp[i])

    def face(self, p, lo, hi):
        x, y, z = p
        ax = abs(x)
        top = hi[1]
        if self.s == "c":
            ey0, ey1, ex0, ex1 = top - 6, top - 3, 1.0, 3.5
        elif self.s == "a":
            ey0, ey1, ex0, ex1 = 28 - 1.5, 28, 1.0, 2.5
        else:
            ey0, ey1, ex0, ex1 = 28, 29, 1.0, 3.0
        if ey0 <= y < ey1 and ex0 <= ax < ex1:
            if self.s == "c" and y >= ey1 - 1 and ax < ex0 + 1:
                return hexc("#ffffff")
            if self.p.get("bony") or self.s == "b" or self.p["eye_glow"]:
                inner = (ax < ex0 + 1) if self.s == "b" else (y < ey0 + 0.5 or self.s == "c")
                col = hexc(self.p["eye"]) if (inner or self.s != "b") else hexc("#101010")
                if self.p.get("bony") and not (self.s == "c" and inner):
                    col = hexc("#101418") if not inner else hexc(self.p["eye"])
                return (col, True) if self.p["eye_glow"] and col == hexc(self.p["eye"]) else col
            return hexc("#101010") if ax < ex0 + 0.5 or self.s == "c" else hexc(self.p["eye"])
        my = {"a": 25.0, "b": 25.5, "c": top - 7.5}[self.s]
        if _f(y) == _f(my) and ax < (2.0 if self.s != "c" else 1.5):
            return hexc(self.p["mouth"])
        if self.p.get("bony") and self.s != "c" and _f(y) == _f(my) - 1 and ax < 2 and _f(x) % 2 == 0:
            return hexc(self.p["mouth"])                            # skull teeth gaps
        if self.s == "c" and _f(y) == _f(my + 1) and 2.5 <= ax < 4:
            return hexc("#e88aa8") if self.m != "frost_stray" else hexc("#a8d8f0")  # cheeks
        return None

    def base(self, bone, p, n, lo, hi):
        x, y, z = p
        pal = self.p
        if bone == "head":
            if n[2] < 0 and z <= lo[2] + 1e-3 and hi[0] - lo[0] >= 6:
                f = self.face(p, lo, hi)
                if f:
                    return f
            if self.m == "frost_stray" and (y > 29 or n[1] > 0) and self.s != "c":
                return self.shade(pal["top"], p, n, lo, hi)          # hood over the skull
            return self.shade(pal["skin"], p, n, lo, hi)
        if bone == "body":
            if self.m == "frost_stray" and self.s == "a":
                ribs = n[2] < 0 and 15 <= y < 22 and _f(y) % 3 == 0 and abs(x) < 3
                if ribs:
                    return hexc("#8fa8b6")
            if y < 13.5 and self.m != "rooted_husk":
                return self.shade(ACC["belt"], p, n, lo, hi)
            if self.m == "coral_drowned" and self.s != "b" and n[2] < 0 and hash01(_f(x) // 2, _f(y) // 2, 5) < 0.12:
                return self.shade(pal["skin"], p, n, lo, hi)          # torn shirt shows the skin
            return self.shade(pal["top"], p, n, lo, hi)
        if bone.startswith("arm_"):
            if y > 20.5 and not pal.get("bony"):
                return self.shade(pal["top"], p, n, lo, hi)          # sleeve
            return self.shade(pal["skin"], p, n, lo, hi)
        if bone.startswith("forearm_") or bone.startswith("hand_"):
            return self.shade(pal["skin"], p, n, lo, hi)
        if bone.startswith("leg_"):
            return self.shade(pal["low"] if not pal.get("bony") else pal["skin"], p, n, lo, hi)
        if bone.startswith("shin_"):
            if y < (1 if self.s == "a" else 2 if self.s == "c" else 1.5):
                return self.shade(pal["shoe"], p, n, lo, hi)
            if pal.get("bony"):
                return self.shade(pal["skin"], p, n, lo, hi)
            return self.shade(pal["low"] if y > 3.5 else pal["skin"], p, n, lo, hi)
        return self.shade(pal["skin"], p, n, lo, hi)

    def acc(self, bone, p, n, lo, hi):
        for key in sorted(ACC, key=len, reverse=True):
            if key in bone:
                ramp = ACC[key]
                if key in ("ice", "frost", "hem_ice") and self.s != "b":
                    c = self.shade(ramp, p, n, lo, hi)
                    return (c, True) if hash01(_f(p[0] + p[2]), _f(p[1]), 3) < 0.15 else c
                return self.shade(ramp, p, n, lo, hi)
        return self.shade(self.p["top"], p, n, lo, hi)

    def paint(self, bone, p, n):
        lo, hi = _cube((self.m, self.s), bone, p)
        if bone in BASE:
            return self.base(bone, p, n, lo, hi)
        return self.acc(bone, p, n, lo, hi)


_DE = {"coral_drowned": "Korallen-Ertrunkener", "frost_stray": "Froststreuner", "rooted_husk": "Wurzel-Wüstenzombie"}


def make_spec(mob: str, style: str) -> dict:
    label = {"a": "naturgetreu", "b": "Minecraft-Stil", "c": "Charakter"}[style]
    old = SRC[mob].SPEC
    spec = {
        "name": f"{mob} ({style.upper()})", "name_de": f"{_DE[mob]} {style.upper()} ({label})", "faction": old.get("faction", "Living"),
        "summary": f"Vergleichsmodell: {_DE[mob]} von null, Fassung {style.upper()} ({label}).",
        "abilities": [], "sounds": [], "bones": lambda: bones(mob, style), "clips": SRC[mob].clips,
        "scale": old.get("scale", 1.0), "bounds": old.get("bounds", (2, 3)), "density": D, "animation_prefix": mob,
        "materials": [("*", surface_material(Painter(mob, style).paint))],
        "min_contrast": (80, "humanoid in muted cloth"),
    }
    if old.get("triggers"):
        spec["triggers"] = old["triggers"]
    return spec


SPEC = make_spec("coral_drowned", "a")
