"""Cod, salmon and tropical fish built from nothing (2026-12-15) in three styles each, to compare
against living_cod / living_salmon / living_tropical_fish. One generator for all three species:
a fish is a row of body segments (head, body, body_back, peduncle) plus fin planes; the clips are
the old species' clips (same bone names and pivots).

A naturgetreu: every segment a core with a narrower back ridge and belly keel (rounded section),
  a skull with forehead step, overhanging snout and hinged jaw, gill covers standing out, cut-out
  fins with rays; species colouring (cod: leopard spots and the pale lateral line; salmon: spawning
  dress with black X spots and copper flanks; reef fish: orange with white bars).
B Minecraft-Stil: plain boxes per segment, square fins, flat colours, a 1-texel glint eye.
C Charakter: a big round head with big eyes, a short chubby body, rounded fins.
Faces -Z, left = +X.
"""
from __future__ import annotations

import math

from mobs import _fish, _tropical, living_cod, living_salmon
from mobs._neu import fix_zfight
from surface import hash01, hexc, surface_material
from umr_mob import Bone, box, mirror

D = 2

# segment: (bone, parent, pivot z, z0, z1, half width, top, bottom); y centre = SP["cy"]
SP = {
    "cod": dict(cy=4, head=(-8, -4, 2, 6.5, 1.5), segs=[("body", -4, 4, 2, 7, 1), ("body_back", 4, 9, 1.5, 6.5, 1.5),
                                                        ("peduncle", 9, 12, 1, 5.5, 2.5)],
                tail=(12, 6, 8), dorsal=[(-3, 5, 4), (4, 4, 3), (9, 3, 2)], anal=[(4, 4, 2), (9, 3, 2)], adipose=False,
                back=["#7b6c44", "#6a5c38", "#58492b", "#463a21"], flank=["#cdb680", "#bba36c", "#a68e5a", "#8e784a"],
                belly=["#f2ecd6", "#e6dcc0"], spot="#4f4024", fin=["#a48c5c", "#8c764a", "#6e5c38"], ring="#b8943c",
                pattern="spots", scale=0.62, bounds=(2, 1)),
    "salmon": dict(cy=4, head=(-9, -5, 1.5, 6.5, 1.5), segs=[("body", -5, 4, 2, 7, 1), ("body_back", 4, 10, 1.5, 6.5, 1.5),
                                                             ("peduncle", 10, 13, 1, 5.5, 2.5)],
                   tail=(13, 6, 10), dorsal=[(-2, 5, 4)], anal=[(5.5, 4, 2)], adipose=True,
                   back=["#46583c", "#3a4a32", "#2e3c28", "#222e1e"], flank=["#d86a52", "#c4523e", "#a83f34", "#86302c"],
                   belly=["#f4ece6", "#e4d6ce"], spot="#141a10", fin=["#7a5a44", "#62463a", "#4a342c"], ring="#b89a48",
                   pattern="xspots", scale=0.68, bounds=(2, 1)),
    "tropical": dict(cy=3, head=(-6, -3, 1.5, 5, 1), segs=[("body", -3, 3, 1.5, 5.5, 0.5), ("body_back", 3, 6, 1, 5, 1),
                                                           ("peduncle", 6, 8, 0.5, 4.5, 1.5)],
                     tail=(8, 4, 7), dorsal=[(-2.5, 8, 3)], anal=[(3, 3, 2)], adipose=False,
                     back=["#e0601c", "#c84e14", "#a83c10", "#86300c"], flank=["#f48a2c", "#e8741e", "#d06018", "#b04e12"],
                     belly=["#fbe0b8", "#f0c898"], spot="#fbf6ee", fin=["#f6a050", "#e07a2a", "#2a1a14"], ring="#e8b040",
                     pattern="bars", scale=0.45, bounds=(1, 1)),
}
EYE_DARK, GLINT = "#0c0a08", "#fbf8ee"


def _f(v: float) -> int:
    return math.floor(v * D + 1e-6)


def _seg_cubes(style, z0, z1, w, top, bot):
    if style == "b":
        return [box(-w, bot, z0, 2 * w, top - bot, z1 - z0)]
    rid = [box(-(w - 0.5), top, z0 + 1, 2 * w - 1, 1, max(1, z1 - z0 - 2))] if w > 1 else []
    keel = [box(-(w - 0.5), bot - 1, z0 + 1, 2 * w - 1, 1, max(1, z1 - z0 - 2))] if w > 1 else []
    return [box(-w, bot, z0, 2 * w, top - bot, z1 - z0)] + rid + keel


def geometry(species, style):
    s = SP[species]
    cy = s["cy"]
    hz0, hz1, hw, ht, hb = s["head"]
    segs = list(s["segs"])
    k = 1.0
    if style == "c":                                   # big head, short chubby body
        k = 0.75
        hz0, hw, ht, hb = hz0 - 1.5, hw + 0.5, ht + 1, hb - 0.5
        segs = [(n, round(z0 * k * 2) / 2 if z0 > 0 else z0, round(z1 * k * 2) / 2, w + (0.5 if n == "body" else 0),
                 t + (0.5 if n == "body" else 0), b - (0.5 if n == "body" else 0)) for n, z0, z1, w, t, b in segs]
    return s, cy, (hz0, hz1, hw, ht, hb), segs, k


def bones(species: str = "cod", style: str = "a") -> list[Bone]:
    s, cy, (hz0, hz1, hw, ht, hb), segs, k = geometry(species, style)
    head = _seg_cubes("b" if style == "b" else "a", hz0, hz1, hw, ht, hb)
    if style != "b":
        head = [box(-hw, hb + 1, hz0, 2 * hw, ht - hb - 1, hz1 - hz0),                  # skull above the jaw
                box(-hw + 0.5, ht, hz0 + 1, 2 * hw - 1, 1, hz1 - hz0 - 1),             # forehead step
                box(-hw, hb, hz0 + 1, 2 * hw, 1, hz1 - hz0 - 1)]                       # cheeks / throat
    jaw_l = 2.5 if species != "salmon" else 3
    out = [Bone("root", None, (0, cy, 0)),
           Bone("body", "root", (0, cy, 0), cubes=_seg_cubes(style, *segs[0][1:])),
           Bone("head", "body", (0, cy, hz1), cubes=head),
           Bone("gill_cover", "head", (0, cy, hz1 - 0.5),
                cubes=[box(-hw - 0.5, hb + 0.5, hz1 - 1, 2 * hw + 1, ht - hb - 1, 1)] if style != "b" else
                [box(-hw - 0.5, hb + 1, hz1 - 1, 2 * hw + 1, ht - hb - 2, 1)]),
           Bone("jaw", "head", (0, hb + 1.5, hz0 + 1),
                cubes=[box(-hw + 0.5, hb, hz0 + 1 - jaw_l, 2 * hw - 1, 1, jaw_l)])]
    par = "body"
    for name, z0, z1, w, t, b in segs[1:]:
        out.append(Bone(name, par, (0, cy, z0), cubes=_seg_cubes(style, z0, z1, w, t, b)))
        par = name
    tz, tl, th = s["tail"]
    tz = segs[-1][2]
    tl = tl * (0.85 if style == "c" else 1)
    out.append(Bone("tail", "peduncle", (0, cy, tz), cubes=[box(0, cy - th / 2, tz, 0, th, tl)]))
    top = segs[0][4]
    bot = segs[0][5]
    for i, (z0, L, h) in enumerate(s["dorsal"]):
        z0 = z0 * k if z0 > 0 else z0
        parent = "body" if z0 < segs[0][2] - 1 else "body_back" if z0 < segs[1][2] - 1 else "peduncle"
        name = "fin_dorsal" if i == 0 else f"fin_dorsal_{i}"
        ytop = {n: t for n, _, _, _, t, _ in segs}[parent] + (1 if style != "b" and parent != "peduncle" else 0)
        out.append(Bone(name, parent, (0, ytop, z0 + L / 2), cubes=[box(0, ytop - 0.5, z0, 0, h * (1.15 if style == "c" else 1), L * k)]))
    for i, (z0, L, h) in enumerate(s["anal"]):
        z0 = z0 * k
        parent = "body_back" if z0 < segs[1][2] - 0.5 else "peduncle"
        name = "fin_anal" if i == 0 else f"fin_anal_{i}"
        yb = {n: b for n, _, _, _, _, b in segs}[parent] - (1 if style != "b" and parent != "peduncle" else 0)
        out.append(Bone(name, parent, (0, yb, z0 + L / 2), cubes=[box(0, yb - h + 0.5, z0, 0, h, L * k)]))
    if s["adipose"]:
        z0 = segs[1][2] - 2 * k
        out.append(Bone("fin_adipose", "body_back", (0, segs[1][4], z0 + 1), cubes=[box(0, segs[1][4] + 0.5, z0, 0, 1.5, 2)]))
    # eyes on the skull sides, pectoral and pelvic fins
    es = 2 if style != "c" else 3
    ey = (ht + hb) / 2 + (0.5 if style == "b" else 0.75)
    ez = hz0 + 1.5 if style != "c" else hz0 + 1.25
    pz = hz1 + 0.5
    left = [Bone("eye_left", "head", (hw, ey, ez + es / 2), cubes=[box(hw - 0.5, ey - es / 2, ez, 1, es, es)]),
            Bone("fin_pectoral_left", "body", (segs[0][3], cy - 0.5, pz), rotation=(0, -35, 30),
                 cubes=[box(segs[0][3], cy - 0.5, pz, 4 if style != "c" else 4.5, 0, 3 if style != "c" else 3.5)]),
            Bone("fin_pelvic_left", "body", (1, bot, pz + 1), rotation=(0, 0, 25),
                 cubes=[box(1, bot - 2, pz + 0.5, 0, 2, 3)])]
    return fix_zfight(out + left + mirror(left))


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
    def __init__(self, species, style):
        self.sp, self.st, self.s = species, style, SP[species]
        _, self.cy, self.head, self.segs, self.k = geometry(species, style)
        self.top = max(t for _, _, _, _, t, _ in self.segs) + 1
        self.bot = min(b for _, _, _, _, _, b in self.segs) - 1

    def ramp(self, name, i):
        r = self.s[name]
        return hexc(r[max(0, min(len(r) - 1, i))])

    def pattern(self, p, n, v):
        """Species marking on the flank. v: 0 at the back line .. 1 at the belly."""
        x, y, z = p
        pat = self.s["pattern"]
        Z, Y = _f(z), _f(y)
        if pat == "bars":                                    # white bars with a dark edge (clownfish)
            bars = (-2.25, 1.5, 6.25) if self.st != "c" else (-2.25, 1.25, 4.75)
            for bz in bars:
                d = abs(z - bz * (self.k if bz > 0 else 1))
                if d < (0.75 if self.st != "b" else 1.0):
                    return hexc(self.s["spot"])
                if self.st == "a" and d < 1.25:
                    return self.ramp("fin", 2)
            return None
        if v > 0.75:
            return None
        if self.st == "b":
            if (Z // 2 + Y // 2) % 4 == 0 and Z % 2 == 0 and Y % 2 == 0 and v < 0.5:
                return hexc(self.s["spot"])
            return None
        cs = 3 if self.st == "a" else 5
        ca, cb = Z // cs, Y // cs
        if hash01(ca, cb, 7 if pat == "spots" else 13) < (0.55 if v < 0.45 else 0.25):
            ox, oy = 1 + int(hash01(ca, cb, 1) * (cs - 2)), 1 + int(hash01(ca, cb, 2) * (cs - 2))
            a, b = Z % cs - ox, Y % cs - oy
            hit = (a, b) == (0, 0) or (pat == "spots" and self.st == "c" and abs(a) + abs(b) == 1) or \
                  (pat == "xspots" and abs(a) == abs(b) == 1 and v < 0.5)
            if hit:
                return hexc(self.s["spot"])
        return None

    def skin(self, bone, p, n, lo, hi):
        x, y, z = p
        if n[1] > 0:
            return self.ramp("back", 1 if self.st != "b" else 0)
        if n[1] < 0:
            return self.ramp("belly", 1)
        v = (self.top - y) / max(1e-6, self.top - self.bot)
        if self.sp == "cod" and self.st == "a" and abs(y - (self.cy + 1.5 - 0.1 * max(0, z))) < 0.26 and bone != "head":
            return hexc("#f4eed8")                             # pale lateral line
        if bone != "head" and n[2] == 0:
            m = self.pattern(p, n, v)
            if m:
                return m
        if v < 0.25:
            return self.ramp("back", 1)
        if v < 0.4 and self.st != "b":
            return self.ramp("back", 0)
        if v < 0.72:
            return self.ramp("flank", 0 if v < 0.55 else 1)
        return self.ramp("belly", 0 if v < 0.86 or self.st == "b" else 1)

    def fin(self, bone, p, n, lo, hi):
        x, y, z = p
        if bone == "tail":
            L = hi[2] - lo[2]
            d, dy = (z - lo[2]) / L, (y - self.cy) / ((hi[1] - lo[1]) / 2)
            if self.st == "b":
                if d > 0.6 and abs(dy) < 0.3 and self.sp == "salmon":
                    return None
                return self.ramp("fin", 1 if d < 0.7 else 2 if self.sp == "tropical" else 1)
            half = 0.45 + 0.55 * d
            if abs(dy) > half:
                return None
            notch = {"cod": 0.08, "salmon": 0.3, "tropical": 0.2}[self.sp] * (1 if self.st == "a" else 0.6)
            if d > 1 - notch * (1 - abs(dy)) ** 2 * 2 and abs(dy) < 0.5:
                return None
            if self.st == "c":
                return self.ramp("fin", 0 if d < 0.6 else 1)
            ray = _f(y) % 2 == 0
            return self.ramp("fin", 2 if d > 0.85 else 1 if ray else 0)
        if bone.startswith("fin_pectoral") or bone.startswith("fin_pelvic"):
            if bone.startswith("fin_pectoral"):
                u, w = (abs(x) - lo[0] if x > 0 else -hi[0] - x) / max(1e-6, hi[0] - lo[0]), (z - lo[2]) / (hi[2] - lo[2])
                u = abs(abs(x) - min(abs(lo[0]), abs(hi[0]))) / abs(hi[0] - lo[0])
            else:
                u, w = (hi[1] - y) / (hi[1] - lo[1]), (z - lo[2]) / (hi[2] - lo[2])
            if self.st != "b" and u > 1 - 0.6 * w:
                return None
            return self.ramp("fin", 1 if u > 0.6 else 0)
        # dorsal / anal / adipose planes: rounded outline, highest in the front third
        L, H = hi[2] - lo[2], hi[1] - lo[1]
        u = (z - lo[2]) / L
        up = not bone.startswith("fin_anal")
        t = (y - lo[1]) / H if up else (hi[1] - y) / H
        if self.st != "b":
            lim = 1 - (u - 0.3) ** 2 * (2.2 if self.st == "a" else 1.4)
            if t > lim or t > 0.98:
                return None
        elif t > 0.98:
            return None
        if self.st == "a" and _f(z) % 2 == 0 and t > 0.25:
            return self.ramp("fin", 1)
        return self.ramp("fin", 0 if t < 0.7 else 1)

    def eye(self, p, n, lo, hi):
        if n[0] == 0:
            return self.ramp("back", 1)
        x, y, z = p
        u, v = (z - lo[2]) / (hi[2] - lo[2]), (hi[1] - y) / (hi[1] - lo[1])
        if self.st == "b":
            return hexc(GLINT) if u < 0.5 and v < 0.5 else hexc(EYE_DARK)
        if self.st == "c":
            r = math.hypot(u - 0.5, v - 0.5)
            if r > 0.5:
                return self.ramp("flank", 0)
            if r > 0.38:
                return hexc(self.s["ring"])
            return hexc(GLINT) if (u < 0.42 and v < 0.42) else hexc(EYE_DARK)
        iu, iv = min(3, int(u * 4)), min(3, int(v * 4))
        if iu in (0, 3) and iv in (0, 3):
            return self.ramp("flank", 0)
        if iu in (0, 3) or iv in (0, 3):
            return hexc(self.s["ring"])
        return hexc(GLINT) if (iu, iv) == (1, 1) else hexc(EYE_DARK)

    def headp(self, bone, p, n, lo, hi):
        x, y, z = p
        if bone == "jaw":
            if n[1] > 0:
                return self.ramp("flank", 2) if p[2] < lo[2] + 0.6 else hexc("#5a2a24")   # lip edge, mouth inside
            return self.ramp("belly", 0) if self.sp != "salmon" else hexc("#c9b8a6")
        if bone == "gill_cover":
            if n[2] > 0:
                return self.ramp("flank", 3)                    # the shadowed rim behind the cover
            if self.sp == "salmon" and self.st != "b" and n[0] != 0 and abs(y - self.cy - 0.5) < 0.6:
                return hexc(self.s["spot"])                     # salmon gill-cover spot
            return self.skin("head", p, n, lo, hi)
        return self.skin("head", p, n, lo, hi)

    def paint(self, bone, p, n):
        lo, hi = _cube((self.sp, self.st), bone, p)
        if bone.startswith("fin") or bone == "tail":
            return self.fin(bone, p, n, lo, hi)
        if bone.startswith("eye"):
            return self.eye(p, n, lo, hi)
        if bone in ("head", "jaw", "gill_cover"):
            return self.headp(bone, p, n, lo, hi)
        return self.skin(bone, p, n, lo, hi)


_CLIPS = {"cod": living_cod.clips, "salmon": living_salmon.clips,
          "tropical": lambda: _tropical.clips(1.2, 0.45, 24)}
_DE = {"cod": "Kabeljau", "salmon": "Lachs", "tropical": "Riff-Fisch"}
_PREFIX = {"cod": "living_cod", "salmon": "living_salmon", "tropical": "living_tropical_fish"}


def make_spec(species: str, style: str) -> dict:
    label = {"a": "naturgetreu", "b": "Minecraft-Stil", "c": "Charakter"}[style]
    s = SP[species]
    spec = {
        "name": f"{species.title()} ({style.upper()})", "name_de": f"{_DE[species]} {style.upper()} ({label})",
        "faction": "Living", "summary": f"Vergleichsmodell: {_DE[species]} von null, Fassung {style.upper()} ({label}).",
        "abilities": [], "sounds": [], "bones": lambda: bones(species, style), "clips": _CLIPS[species],
        "scale": s["scale"], "bounds": s["bounds"], "density": D, "animation_prefix": _PREFIX[species],
        "materials": [("*", surface_material(Painter(species, style).paint))],
        "contact_shadow": {"radius": 2.0},
    }
    if species == "tropical":
        spec["triggers"] = ["guide", "nibble"]
    return spec


SPEC = make_spec("cod", "a")
