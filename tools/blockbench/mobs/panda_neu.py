"""Giant panda built from nothing (2026-12-15), to compare against living_panda.

Momik asked for clean-sheet models: shape and texture are new here; only the clip choreography
(FK gait, sit, lie, roll, sneeze ...) is reused, because the entity plays the same clip names.

Shape (Ailuropoda melanoleuca): a compact, pear-shaped bear whose shoulders stand higher than the
rounded rump, short thick legs, a huge round head that is widest low at the cheeks (the chewing
muscles), a domed forehead, a short broad muzzle that drops off the face, round ears on the corners
of the crown. Every mass is a rounded block, so the cross-sections step round in 1 px.

Texture (2 texels per px), painted from scratch: creamy white that turns warm grey in the shadow,
sooty black with a brown sheen on top. Black covers the ears, the eye patches (teardrops that slant
down and out), the saddle band over the shoulders that runs down into the forelegs and the chest,
and the hind legs up to the thigh. Short coarse hair as sparse strands along the flow. Contact
shadow from the cubes on top. Gene variants differ only in the face and the brown palette.
Faces -Z, left = +X.
"""
from __future__ import annotations

import math

from mobs import living_panda as _clips_src
from mobs._fk_gait import Rig
from mobs._neu import fix_zfight
from mobs.polar_bear_neu import _clump, _rb
from surface import hash01, hexc, surface_material
from umr_mob import Bone, box, mirror

D = 2
PALETTES = {   # light ramp (cream -> shadow), dark ramp (sheen -> deep)
    "black": (("#fbf9f1", "#f0ece0", "#e1dacb", "#cbc2b0", "#a9a091", "#8a8275"),
              ("#5a5550", "#403c3a", "#2d2a2a", "#201e1f", "#151415")),
    "brown": (("#f2e5cd", "#e6d5b7", "#d4bf9e", "#bca383", "#9a8166", "#7b6650"),
              ("#91694a", "#765338", "#5e412c", "#4a3322", "#372518")),
}
GENES = ("normal", "lazy", "worried", "playful", "aggressive", "weak", "brown")
NOSE, NOSE_HI, LIP, GUM, TONGUE = "#121114", "#5c5a62", "#3a2d2e", "#8d4f55", "#d36c79"
EYE, GLINT, PAD, PAD_HI, CLAW, SNOT = "#050506", "#e8edf0", "#111013", "#2c2a2f", "#8f877a", "#a9dcef"

LEG_X, FRONT_Z, BACK_Z = 4.5, -7.0, 6.5


def _paw(zc: float, lx: float = 4.5) -> list:
    """Plantigrade paw for the left leg (centre x 4.5): a round palm, four toes in a fan (middle two
    reach furthest), a fur cuff over the ankle."""
    o = lx - 4.5
    return [box(1.5 + o, 0, zc - 3, 6, 2, 6),
            box(1.5 + o, 0, zc - 4, 1.5, 1.5, 1), box(3 + o, 0, zc - 4.5, 1.5, 1.5, 1.5),
            box(4.5 + o, 0, zc - 4.5, 1.5, 1.5, 1.5), box(6 + o, 0, zc - 4, 1.5, 1.5, 1),
            box(1.25 + o, 2, zc - 3, 6.5, 1, 6)]


def _legs(front_z, back_z, hip_y, knee_y, lx, thick):
    """Left legs: upper column with an inner band, a muscle mass, lower leg, paw. ``thick`` widens
    the columns (style C is chubbier)."""
    out = []
    for label, parent, zc in (("front", "body", front_z), ("back", "hips", back_z)):
        upper = f"leg_{label}_left"
        x0, w = lx - 3 - thick / 2, 6 + thick
        h = hip_y + 0.5 - (knee_y - 1.5)
        dz = 0 if label == "front" else 0.5
        t2 = thick / 2
        ub = [box(x0, knee_y - 1.5, zc - 3 - dz - t2, w, h, 6 + 2 * dz + thick),
              box(x0 + 0.5, knee_y - 1, zc - 3.5 - dz - t2, w - 1, h - 1, 7 + 2 * dz + thick, inflate=-0.05)]
        mass = box(x0 + w, knee_y + 1, zc - 3 - dz / 2, 1, 6, 6 + dz)
        lw = 5.5 + thick / 2
        out += [Bone(upper, parent, (lx, hip_y, zc), cubes=ub),
                Bone(f"{'shoulder' if label == 'front' else 'thigh'}_left", upper, (lx, hip_y, zc), cubes=[mass]),
                Bone(f"{upper}_lower", upper, (lx, knee_y, zc),
                     cubes=[box(lx - lw / 2, 1.5, zc - lw / 2, lw, knee_y + 0.5 - 1.5, lw),
                            box(lx - lw / 2 + 0.5, 2.5, zc - lw / 2 - 0.5, lw - 1, knee_y - 3.5, lw + 1, inflate=-0.05)]),
                Bone(f"paw_{label}_left", f"{upper}_lower", (lx, 2, zc), cubes=_paw(zc, lx))]
    return out


def bones(style: str = "a") -> list[Bone]:
    if style == "a":          # natural: high shoulders, round rump, head widest at the cheeks
        core = [
            Bone("root", None, (0, 10, 0)),
            Bone("body", "root", (0, 13, 6), cubes=_rb(7, 8.5, 19, -12.5, -1) + _rb(7.5, 8, 18.5, -4, 3, ridge=False)),
            Bone("hips", "body", (0, 13, 6), cubes=_rb(7, 8.5, 17.5, 2.5, 12) + [box(-5, 10, 12, 10, 6, 1)]),
            Bone("head", "body", (0, 14, -11), cubes=[
                box(-7, 10.5, -21, 14, 6.5, 8), box(-6, 9.5, -20.5, 12, 8.5, 7.5, inflate=-0.05),
                box(-5.5, 18, -20, 11, 1.5, 6.5),
                box(-5.5, 11, -14, 11, 6, 2)]),          # nape plug: the seam to the shoulders stays shut
            Bone("snout", "head", (0, 12.5, -21), cubes=[box(-3, 10, -24, 6, 3.5, 3.5), box(-1.5, 13.5, -23, 3, 1, 2.5)]),
            Bone("jaw", "head", (0, 11, -21), cubes=[box(-2.5, 9.5, -23.5, 5, 1, 2.5)]),
            Bone("tail", "hips", (0, 15.5, 12.5), rotation=(-25, 0, 0), cubes=[box(-1.5, 14, 12.5, 3, 2.5, 1.5)]),
        ]
        left = [Bone("ear_left", "head", (5, 19.5, -16.5), rotation=(0, 0, -12),
                     cubes=[box(3.5, 18.5, -17, 3.5, 3.5, 1.5), box(4, 22, -17, 2.5, 1, 1.5, inflate=-0.05)])]
        left += _legs(FRONT_Z, BACK_Z, 14, 8, LEG_X, 0)
    elif style == "b":        # Minecraft style: one long block body, a square head, clean silhouettes
        core = [
            Bone("root", None, (0, 10, 0)),
            Bone("body", "root", (0, 13, 6), cubes=_rb(8, 8, 18, -12, 0)),
            Bone("hips", "body", (0, 13, 6), cubes=_rb(7, 8.5, 17.5, -0.5, 12)),
            Bone("head", "body", (0, 14, -11), cubes=[
                box(-6.5, 9.5, -20.5, 13, 9, 8.5), box(-5.5, 18.5, -19.5, 11, 1, 6.5),
                box(-5.5, 10.5, -13, 11, 7, 1.5)]),
            Bone("snout", "head", (0, 12.5, -20.5), cubes=[box(-3.5, 10, -23.5, 7, 4, 3)]),
            Bone("jaw", "head", (0, 11, -20.5), cubes=[box(-2.5, 9, -23, 5, 1, 2)]),
            Bone("tail", "hips", (0, 16, 12), rotation=(-20, 0, 0), cubes=[box(-1.5, 14, 12, 3, 3, 2)]),
        ]
        left = [Bone("ear_left", "head", (5, 19.5, -16), cubes=[box(3.5, 18, -17, 4, 4, 2)])]
        left += _legs(-7.5, 7, 13.5, 7.5, 4.25, 0)
    else:                     # character / plush: a huge round head, a short round body, stubby legs
        core = [
            Bone("root", None, (0, 10, 0)),
            Bone("body", "root", (0, 11, 4), cubes=_rb(8, 6, 17, -9.5, 0) + _rb(9.5, 5, 16.5, -5, 2.5, ridge=False)),
            Bone("hips", "body", (0, 11, 4), cubes=_rb(8.5, 6, 16, 2, 9.5) + [box(-6, 7.5, 9.5, 12, 7, 1)]),
            Bone("body_layer", "body", (0, 11, 4), cubes=[box(-8, 5.5, -8, 16, 2.5, 15, inflate=0.4)]),
            Bone("head", "body", (0, 13, -8.5), cubes=[
                box(-8.5, 8.5, -20, 17, 8, 10), box(-7.5, 7.5, -19.5, 15, 12, 9.5, inflate=-0.05),
                box(-6.5, 19.5, -18.5, 13, 1.5, 7.5), box(-6, 9, -11, 12, 8, 1.5),
                box(-9.5, 9, -17.5, 1, 4.5, 6), box(8.5, 9, -17.5, 1, 4.5, 6)]),   # fluffy cheek tufts
            Bone("snout", "head", (0, 11, -20), cubes=[box(-3, 8, -22.5, 6, 3.5, 3), box(-1.5, 11.5, -21.5, 3, 1, 2)]),
            Bone("jaw", "head", (0, 9, -20), cubes=[box(-2, 7, -22, 4, 1, 2)]),
            Bone("tail", "hips", (0, 13.5, 9), rotation=(-25, 0, 0), cubes=[box(-2, 11.5, 9.5, 4, 3, 2)]),
        ]
        left = [Bone("ear_left", "head", (6, 20.5, -15), rotation=(0, 0, -15),
                     cubes=[box(4.5, 19.5, -15.75, 5, 4.5, 2), box(5, 24, -15.75, 4, 1, 2, inflate=-0.05)])]
        left += _legs(-5, 5, 10, 5.5, 4.75, 1)
    return fix_zfight(core + left + mirror(left))


# ---------------------------------------------------------------- texture
_BOX: dict[str, dict] = {}
# landmarks per style: eye (bottom y, inner x), face plane, top of the back, saddle shift along z,
# hind-leg centre, top of the muzzle (nose leather cube), height of the chest's white throat
LM = {"a": dict(eye_y=15.0, eye_x=2.75, face=-20.4, top=18.4, sz=0.0, hz=6.5, nose=13.4, throat=13.5, patch=(1.95, 1.55, 2)),
      "b": dict(eye_y=15.0, eye_x=2.75, face=-20.4, top=18.4, sz=0.5, hz=7.0, nose=99.0, throat=13.0, patch=(2.1, 1.6, 6)),
      "c": dict(eye_y=14.0, eye_x=3.25, face=-19.9, top=17.4, sz=3.0, hz=5.0, nose=11.4, throat=11.0, patch=(2.6, 1.9, 2))}


def _cube(style: str, bone: str, p):
    if style not in _BOX:
        _BOX[style] = {b.name: [(o, tuple(o[i] + s[i] for i in range(3))) for o, s, *_ in b.cubes]
                       for b in bones(style)}
    boxes = _BOX[style][bone]
    for lo, hi in boxes:
        if all(lo[i] - 1e-4 <= p[i] <= hi[i] + 1e-4 for i in range(3)):
            return lo, hi
    return boxes[0]


def _t(v: float) -> int:
    return math.floor(v * D + 1e-6)


class Painter:
    def __init__(self, gene: str, style: str = "a"):
        self.gene, self.style, self.m = gene, style, LM[style]
        self.light, self.dark = PALETTES["brown" if gene == "brown" else "black"]

    def L(self, i: int):
        return hexc(self.light[max(0, min(len(self.light) - 1, i))])

    def K(self, i: int):
        return hexc(self.dark[max(0, min(len(self.dark) - 1, i))])

    # -- where the black is (body coordinates), with a ragged edge per texel
    def _saddle(self, p, n, a: int) -> bool:
        """Shoulder band: narrow over the back, widening down the sides into the forelegs and over
        the chest front below the throat."""
        x, y, z = p
        j = (hash01(a, _t(y), 17) - 0.5) * 1.2
        if n[2] < 0:                                     # chest front: black below the white throat
            return y < self.m["throat"] + j
        top = min(1.0, max(0.0, (y - 9) / 10))           # 0 at the belly, 1 on the back
        z0, z1 = -13.5 + 3.5 * top + self.m["sz"], -1.5 - 3 * top + self.m["sz"]
        return z0 + j < z < z1 + j

    def _hind(self, p, n, a: int) -> bool:
        """Black hind legs reach up onto the thigh, in a curve that is highest over the knee."""
        x, y, z = p
        if n[0] == 0:
            return n[2] < 0 and abs(x) > 2 and y < 10
        j = (hash01(a, _t(y), 19) - 0.5) * 1.2
        lim = 11.5 - 0.2 * (z - self.m["hz"]) ** 2
        return y < lim + j

    def _fur(self, p, n, black: bool, salt: int):
        x, y, z = p
        if self.style == "b":            # Minecraft style: flat fields, a lighter top, a 1-texel rim
            if n[1] > 0:
                return self.K(0) if black else self.L(0)
            if n[1] < 0:
                return self.K(3) if black else self.L(3)
            a = _t(z) if n[0] != 0 else _t(x)
            dith = hash01(a, _t(y), salt) < 0.12
            return (self.K if black else self.L)((1 if y > 13 else 2) + (1 if dith else 0))
        if n[1] > 0:
            ledge = 0 if y >= self.m["top"] else 1
            c = _clump(_t(x), -_t(z), salt, 4, 6)
            return self.K(ledge + max(0, c)) if black else self.L(ledge + max(0, c))
        if n[1] < 0:
            return self.K(3) if black else self.L(4 if abs(x) < 4 else 3)
        a = _t(z) if n[0] != 0 else _t(x)
        c = _clump(a, _t(y), salt, 3, 5)
        if black:
            return self.K((1 if y > 15 else 2) + c)
        return self.L((0 if y > 16.5 else 1 if y > 12 else 2) + c)

    # -- head
    def _face(self, p, n, lo, hi):
        x, y, z = p
        ax, row, col = abs(x), _t(y), _t(abs(x))
        g = self.gene
        if n[1] > 0:
            return self.L(0 if y > 19.4 else 1)
        if n[1] < 0:
            return self.L(4)
        if n[2] < 0 and lo[2] <= self.m["face"]:                  # the face
            # eye patch: a teardrop centred beside the eye, slanting down and out
            ey, ex = self.m["eye_y"], self.m["eye_x"]
            u, v = ax - ex - 0.9, y - ey - 0.15
            c, s = math.cos(-0.75), math.sin(-0.75)
            du, dv = u * c + v * s, -u * s + v * c
            pa, pb, pe = self.m["patch"]
            patch = abs(du / pa) ** pe + abs(dv / pb) ** pe < 1.0
            eye_r, eye_c = (_t(ey + 0.1), _t(ey + 0.6)), (_t(ex + 0.05), _t(ex + 0.55))
            if row in eye_r and col in eye_c:
                if g == "lazy" and row == eye_r[1]:
                    return self.K(1)                     # heavy upper lid
                if row == eye_r[1] and (col == eye_c[0] or self.style == "c"):
                    return hexc(GLINT) if col == eye_c[0] else self.K(0)
                return hexc(EYE)
            # brows above the patch: worried tilt up inwards, aggressive down inwards
            if g in ("worried", "aggressive") and row == _t(ey + 2.4) + (
                    (1 if col <= eye_c[0] else 0) if g == "worried" else (0 if col <= eye_c[0] else 1)) \
                    and eye_c[0] - 2 <= col <= eye_c[1] + 2:
                return self.K(2)
            if patch:
                return self.K(1 if dv > 0.6 else 2)
            if g == "weak" and row == _t(10.6) and col == _t(0.3):
                return hexc(SNOT)
            return self.L(0 if y > ey + 1.3 else 1 if y > 12.5 else 2)
        if n[2] > 0:
            return self.L(2)
        a = _t(z)
        return self.L((0 if y > 17 else 1 if y > 13 else 2) + _clump(a, _t(y), 71, 4, 5))

    def _snout(self, bone, p, n, lo, hi):
        x, y, z = p
        ax = abs(x)
        if bone == "jaw":
            if n[1] > 0:
                return hexc(GUM)
            if n[2] < 0:
                if self.gene == "playful" and ax < 1.1:
                    return hexc(TONGUE)
                return hexc(LIP) if ax < 2.1 else self.L(2)
            return self.L(3)
        if lo[1] >= self.m["nose"]:                                # top of the muzzle: the nose leather sits here
            if n[2] < 0 or (n[1] > 0 and z < -22.4):
                return hexc(NOSE_HI) if n[1] > 0 and _t(ax) == 1 else hexc(NOSE)
            return self.L(1)
        if n[2] < 0:
            top = max(h for lo2, h in [(lo[1], hi[1])])
            if (y > top - 1 and ax < (1.6 if self.m["nose"] > 50 else 1.1)) or (self.m["nose"] > 50 and y > top - 2 and ax < 0.6):                      # the nose leather wraps over the front edge
                return hexc(NOSE)
            if _t(ax) == 0 and lo[1] + 0.5 < y < hi[1] - 1:
                return self.L(3)                         # the groove under the nose
            return self.L(1)
        if n[1] < 0:
            return self.L(3)
        return self.L(1 if y > 12.5 else 2)

    def _paw(self, p, n, lo, hi):
        x, y, z = p
        toe = hi[1] - lo[1] < 2
        if n[1] < 0:
            return hexc(PAD) if toe or abs(abs(x) - LEG_X) < 2 else hexc(PAD_HI)
        if toe and n[2] < 0:
            return hexc(CLAW) if _t(y) == 0 else self.K(2)
        if n[1] > 0:
            return self.K(1 if not toe else 2)
        return self.K(3 if _t(y) <= 1 else 2)

    def paint(self, bone: str, p, n):
        lo, hi = _cube(self.style, bone, p)
        if bone in ("snout", "jaw"):
            return self._snout(bone, p, n, lo, hi)
        if bone == "head":
            return self._face(p, n, lo, hi)
        if bone.startswith("ear_"):
            if n[2] < 0 and lo[1] < 19 and 1 <= _t(hi[1]) - 1 - _t(p[1]) <= 3:
                return self.K(3)                         # the cup of the ear
            return self.K(0 if n[1] > 0 else 1)
        if bone.startswith("paw_"):
            return self._paw(p, n, lo, hi)
        if bone == "tail":
            return self.L(1 if n[1] > 0 else 2)
        if bone.startswith(("leg_", "shoulder", "thigh")):
            return self._fur(p, n, True, 51 if "back" in bone or bone.startswith("thigh") else 53)
        a = _t(p[2]) if n[0] != 0 else _t(p[0])
        if bone == "hips":
            black = n[1] <= 0 and n[2] <= 0 and self._hind(p, n, a)
            return self._fur(p, n, black, 21)
        return self._fur(p, n, self._saddle(p, n, a), 11)


def material(gene: str, style: str = "a"):
    return [("*", surface_material(Painter(gene, style).paint))]


# ---------------------------------------------------------------- animation
def _legs_table(style: str) -> dict:
    """Sole of every paw (heel and toe on the ground) read from the built paw cubes."""
    out = {}
    paws = {b.name: b for b in bones(style)}
    for k in ("front", "back"):
        for sd in ("left", "right"):
            palm = paws[f"paw_{k}_{sd}"].cubes[0]
            x = palm[0][0] + palm[1][0] / 2
            out[f"leg_{k}_{sd}"] = (f"leg_{k}_{sd}_lower", f"paw_{k}_{sd}", (x, 0, palm[0][2] - 1), (x, 0, palm[0][2] + palm[1][2]))
    return out


def make_spec(style: str) -> dict:
    name = {"a": "naturgetreu", "b": "Minecraft-Stil", "c": "Charakter"}[style]

    def _bones():
        return bones(style)

    def _clips():
        saved = (_clips_src._RIG, _clips_src.LEGS)
        _clips_src._RIG, _clips_src.LEGS = Rig(bones(style)), _legs_table(style)
        try:
            return _clips_src.clips()
        finally:
            _clips_src._RIG, _clips_src.LEGS = saved

    return {
        "name": f"Panda ({style.upper()})", "name_de": f"Panda {style.upper()} ({name})", "faction": "Living",
        "summary": f"Vergleichsmodell: Panda von null, Fassung {style.upper()} ({name}).", "abilities": [], "sounds": [],
        "triggers": ["sneeze"], "bones": _bones, "clips": _clips, "scale": 1.0, "bounds": (3, 2.5), "density": D,
        "animation_prefix": "living_panda",
        "materials": material("normal", style),
        "texture_variants": {f"_{g}": material(g, style) for g in GENES if g != "normal"},
        "contact_shadow": {"radius": 4.0},
        "form_check": {"trunk": ["body", "hips"], "paws": "paw_",
                       "joints": {f"leg_{k}_{s}": (f"leg_{k}_{s}_lower", f"paw_{k}_{s}")
                                  for k in ("front", "back") for s in ("left", "right")},
                       **({"masses": {"leg_front_left": "body", "leg_front_right": "body",
                                      "leg_back_left": "hips", "leg_back_right": "hips"}} if style == "a" else {})},
    }


SPEC = make_spec("a")
