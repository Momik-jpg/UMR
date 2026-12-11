"""Shared painting for the UMR tropical fish (living_tropical_fish = vanilla shape A, living_tropical_fish_large = B).

Vanilla tints the tropical fish: a white base texture times the base colour, a white pattern texture
times the pattern colour (16 x 16 colours, 6 patterns per shape = 3072 looks). UMR keeps that system
so every vanilla fish keeps its colours and its pattern after the Core replacement:

* ``<id>.png``            greyscale body, tinted with the base colour (light from above, darker seams,
                          fin rays and rims). It is light on purpose so dark dyes stay readable.
* ``<id>_<pattern>.png``  the pattern as an alpha mask with the same shading, tinted with the pattern colour.
* ``<id>_face.png``       the eyes, never tinted: a real fish eye (6 x 6 texels: rounded skin corners, a thin
                          golden ring, a big black pupil, one glint).

The mouth is part of the tinted body (Momik 2026-12-11: no black mouth strokes, look like a fish): on the
sides of the snout only, a light lip row over a jaw seam in a darker shade of the fish's own colour, never
black; the snout front stays plain (a mark there read as a moustache). Same style as cod and salmon (PR 52).
A pattern over the snout covers the mouth too, with the same shading.

The patterns keep the vanilla names and their idea (kob = two-tone front, sunstreak = flank stripe, ...),
painted from where a texel sits on the model so they run over the cube edges.
"""
from __future__ import annotations

import math
from typing import Callable

from surface import cell_spots, hash01, surface_material
from mobs import _fish

BODY_BONES = ("body", "head", "body_back", "peduncle", "gill_cover")
FIN_BONES = ("fin_", "tail")

PUPIL, GLINT, RING = "#0c0a08", "#e8e4d8", "#d8b24a"


def eye_density() -> dict:
    return _fish.eye_density()


def fish_eye_pixel(u: float, v: float) -> str | None:
    """The shared UMR fish eye (_fish.eye_pixel: 6 x 6, golden ring, big black pupil, glint); the skin corners
    stay transparent so the tinted body shows through."""
    c = _fish.eye_pixel(u, v, skin="", ring=RING, pupil=PUPIL, glint=GLINT)
    return c or None


def _g(v: int, a: int = 255) -> tuple[int, int, int, int]:
    v = max(0, min(255, int(v)))
    return v, v, v, a


def _hx(h: str) -> tuple[int, int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255


class Shape:
    """Outline of one fish shape, read from its bones: for a z the lowest and highest body point."""

    def __init__(self, bones, eye: tuple[float, float, float], mouth: Callable[[float, float, float, tuple], str | None],
                 fin_shape: Callable[[str, tuple, tuple], float | None]):
        self.cubes = []
        for b in bones:
            if b.name in BODY_BONES:
                for c in b.cubes:
                    (x0, y0, z0), (sx, sy, sz) = c[0], c[1]
                    self.cubes.append((y0, y0 + sy, z0, z0 + sz))
        self.z_front = min(c[2] for c in self.cubes)
        self.z_back = max(c[3] for c in bones_by_name(bones, "tail")) if bones_by_name(bones, "tail") else max(c[3] for c in self.cubes)
        self.eye = eye  # (y, z) of the eye centre, z of the eye front edge
        self.mouth = mouth
        self.fin_shape = fin_shape

    def outline(self, z: float) -> tuple[float, float]:
        lo, hi = 99.0, -99.0
        for y0, y1, z0, z1 in self.cubes:
            if z0 - 0.01 <= z <= z1 + 0.01:
                lo, hi = min(lo, y0), max(hi, y1)
        return (lo, hi) if hi > lo else (0.0, 1.0)

    def uv(self, p) -> tuple[float, float]:
        """u: 0 at the snout .. 1 at the tail tip; v: 0 at the belly .. 1 at the back (at that z)."""
        x, y, z = p
        lo, hi = self.outline(z)
        return (z - self.z_front) / (self.z_back - self.z_front), (y - lo) / max(0.5, hi - lo)


def bones_by_name(bones, name):
    return [((c[0][2]), 0, 0, c[0][2] + c[1][2]) for b in bones if b.name == name for c in b.cubes]


def swept_fin(y: float, z: float, *, top: float, z0: float, depth: float, length: float, width: float = 1.4):
    """A pelvic fin that sweeps back like a blade (never hangs down like a leg): a slanted strip from
    (z0, top) down and back to (z0 + length, top - depth). Returns 0..1 from base to tip or None."""
    d = top - y
    if d < 0 or d > depth:
        return None
    lead = z0 + d / depth * (length - width)
    if not lead <= z <= lead + width * (1 - 0.6 * d / depth):
        return None
    return d / depth


# ------------------------------------------------------------------ greyscale body (tinted by the base colour)
def shade(shape: Shape, bone: str, p, n) -> int | None:
    """Grey value of a texel, None = cut out (outside a fin outline)."""
    x, y, z = p
    if bone.startswith(FIN_BONES):
        t = shape.fin_shape(bone, p, n)
        if t is None:
            return None
        if t > 0.78:
            return 168  # the fin rim reads darker
        ray = math.floor((z if bone != "tail" else y) * 1.0 + 1e-4) % 2 == 0
        return (226 if ray else 242) - (14 if t > 0.5 else 0)
    if bone.startswith("eye"):
        return 220 if n[1] <= 0 else 205
    if bone == "head":
        part = shape.mouth(x, y, z, n)
        if part == "lip":
            return 255  # the upper lip catches the light
        if part == "seam":
            return 150  # the jaw line: a darker shade of the body colour, never black
    u, v = shape.uv(p)
    if n[1] > 0:
        return 214 if abs(x) < 0.6 else 202
    if n[1] < 0:
        return 238
    if n[2] > 0:
        return 176  # rear faces of a segment: a darker seam
    if n[2] < 0 and bone not in ("head",):
        return 196
    if bone == "gill_cover":
        return 200 if z > -3.2 and n[2] == 0 else 224
    # flank: lit back, bright middle, pale belly, a faint staggered scale sheen
    base = 232 if v > 0.75 else 248 if v > 0.3 else 255
    sheen = (math.floor(z * 2 + 1e-4) + math.floor(y * 2 + 1e-4) * 3) % 5 == 0 and 0.2 < v < 0.85
    return base - (12 if sheen else 0)


def base_material(shape: Shape):
    def fn(bone, p, n):
        g = shade(shape, bone, p, n)
        return None if g is None else _g(g)
    return surface_material(fn)


# ------------------------------------------------------------------ patterns (masks, tinted by the pattern colour)
def _spots(p, cell: float, r: float, salt: int, keep: float = 0.8) -> bool:
    d, cid = cell_spots(p, cell, jitter=0.35, salt=salt)
    return d < r and hash01(cid & 0xFFFF, salt) < keep


def _band(u: float, bands, wobble: float = 0.0, v: float = 0.0) -> bool:
    w = wobble * math.sin(v * math.pi * 2)
    return any(a <= u + w < b for a, b in bands)


def small_patterns(shape: Shape) -> dict[str, Callable]:
    """Shape A (kob-like): kob, sunstreak, snooper, dasher, brinely, spotty."""
    def kob(bone, p, n, u, v):  # two-tone: the front half and the pectoral fins
        if bone.startswith("fin_pectoral"):
            return True
        if bone.startswith(FIN_BONES):
            return bone == "fin_dorsal" and p[2] < 0.5
        return u + 0.08 * (1 - v) < 0.42 and not (n[1] < 0)

    def sunstreak(bone, p, n, u, v):  # one bright stripe along the flank into the tail
        if bone == "tail":
            return abs(p[1] - shape.tail_mid) < 1.0
        if bone.startswith(FIN_BONES):
            return False
        return 0.38 < v < 0.66 and u > 0.12 and n[1] == 0

    def snooper(bone, p, n, u, v):  # a mask over the eyes, two saddles and the tail
        if bone == "tail":
            return True
        if bone.startswith(FIN_BONES):
            return bone == "fin_dorsal" and (0.0 < p[2] < 2.0)
        return _band(u, [(0.13, 0.25)], 0.02, v) or (v > 0.5 and _band(u, [(0.45, 0.55), (0.68, 0.78)]))

    def dasher(bone, p, n, u, v):  # a racing stripe over the back, the dorsal fin and the upper tail
        if bone == "tail":
            return p[1] > shape.tail_mid
        if bone.startswith(FIN_BONES):
            return bone == "fin_dorsal"
        return (v > 0.66 or n[1] > 0) and u > 0.05

    def brinely(bone, p, n, u, v):  # dark underside: belly, lower fins, lower tail
        if bone == "tail":
            return p[1] < shape.tail_mid
        if bone.startswith(FIN_BONES):
            return bone.startswith(("fin_anal", "fin_pelvic"))
        return (v < 0.4 or n[1] < 0) and u > 0.08

    def spotty(bone, p, n, u, v):  # round dots over the back and flanks
        if bone.startswith(FIN_BONES):
            return bone == "fin_dorsal" and _spots(p, 1.6, 0.28, 5)
        return v > 0.25 and _spots(p, 1.5, 0.34, 3)

    return {"kob": kob, "sunstreak": sunstreak, "snooper": snooper,
            "dasher": dasher, "brinely": brinely, "spotty": spotty}


def large_patterns(shape: Shape) -> dict[str, Callable]:
    """Shape B (tall, flat): flopper, stripey, glitter, blockfish, betty, clayfish."""
    def flopper(bone, p, n, u, v):  # coloured fins and a coloured face
        if bone.startswith(FIN_BONES):
            return not bone.startswith("fin_pectoral")
        return u < 0.14

    def stripey(bone, p, n, u, v):  # three broad upright bands (clownfish idea)
        bands = [(0.12, 0.21), (0.38, 0.48), (0.66, 0.74)]
        if bone == "tail":
            return False
        return _band(u, bands, 0.015, v)

    def glitter(bone, p, n, u, v):  # sparse sparkles everywhere
        if bone.startswith("fin_pectoral"):
            return False
        k = hash01(math.floor(p[0] * 2 + 64), math.floor(p[1] * 2 + 64), math.floor(p[2] * 2 + 64), 7)
        return k < 0.12

    def blockfish(bone, p, n, u, v):  # the whole rear block and the tail
        if bone.startswith("fin_pectoral") or bone.startswith("fin_pelvic"):
            return False
        return u > 0.5

    def betty(bone, p, n, u, v):  # many thin upright stripes
        if bone == "tail" or bone.startswith(("fin_pectoral", "fin_pelvic")):
            return False
        return u > 0.1 and math.floor(p[2] * 2 + 1e-4) % 3 == 0

    def clayfish(bone, p, n, u, v):  # big soft blotches and fin rims
        if bone.startswith(FIN_BONES):
            t = shape.fin_shape(bone, p, n)
            return t is not None and t > 0.6
        return _spots((p[0] * 0.6, p[1], p[2]), 2.6, 0.42, 9, keep=0.7)

    return {"flopper": flopper, "stripey": stripey, "glitter": glitter,
            "blockfish": blockfish, "betty": betty, "clayfish": clayfish}


def pattern_material(shape: Shape, mask: Callable):
    def fn(bone, p, n):
        g = shade(shape, bone, p, n)
        if g is None:
            return None
        u, v = shape.uv(p) if not bone.startswith(FIN_BONES) else (0.0, 0.0)
        if bone.startswith("eye"):  # the skin around the eye takes the pattern of the head behind it
            return _g(g) if mask("head", p, n, u, v) else None
        if not bone.startswith(FIN_BONES) and bone not in BODY_BONES:
            return None
        return _g(g) if mask(bone, p, n, u, v) else None
    return surface_material(fn)


# ------------------------------------------------------------------ face: eyes and mouth (never tinted)
def face_material(shape: Shape, eye_box: tuple[float, float, float]):
    """eye_box = (y top, z front, size) of the outer eye face."""
    ey, ez, es = eye_box

    def fn(bone, p, n):
        x, y, z = p
        if bone.startswith("eye"):
            if n[0] == 0:
                return None
            c = fish_eye_pixel((z - ez) / es, (ey - y) / es)
            return _hx(c) if c else None
        return None
    return surface_material(fn)


def variants(shape: Shape, patterns: dict[str, Callable], eye_box) -> dict:
    out = {f"_{name}": [("*", pattern_material(shape, mask))] for name, mask in patterns.items()}
    out["_face"] = [("*", face_material(shape, eye_box))]
    return out


# ------------------------------------------------------------------ motion
def clips(period_idle: float, period_swim: float, yaw: float, *, dorsal: str = "fin_dorsal") -> dict:
    from umr_mob import clip, kf
    from mobs._marine_motion import loop_track

    fins = ("fin_pectoral_left", "fin_pectoral_right")

    def flutter(period, amount):
        return {dorsal: {"rotation": loop_track(period, lambda t: [0, amount * _fish._w(t / period, -0.15), 0])},
                "fin_anal": {"rotation": loop_track(period, lambda t: [0, -amount * _fish._w(t / period, -0.15), 0])}}

    idle = _fish.swim(period_idle, yaw * 0.55, fin_beat=28, fins=fins, extra=flutter(period_idle, 6), bob=0.2)
    walk = _fish.swim(period_swim, yaw, fin_beat=10, fin_fold=40, fins=fins, extra=flutter(period_swim, 10), bob=0.1)
    # guide: the Riff-Lotse waggles head-down and turns once, "follow me"
    guide = clip(1.0, {
        "body": {"rotation": kf({0: [0, 0, 0], 0.15: [14, -20, 0], 0.35: [-6, 25, 0], 0.55: [10, -18, 0], 0.75: [0, 12, 0], 1.0: [0, 0, 0]})},
        "tail": {"rotation": kf({0: [0, 0, 0], 0.1: [0, 40, 0], 0.25: [0, -40, 0], 0.4: [0, 40, 0], 0.55: [0, -35, 0], 0.7: [0, 25, 0], 1.0: [0, 0, 0]})},
        dorsal: {"rotation": kf({0: [0, 0, 0], 0.2: [0, 15, 0], 0.5: [0, -15, 0], 1.0: [0, 0, 0]})},
    })
    # nibble: the cleaner pecks three times (the Putzerfisch at work)
    nibble = clip(0.8, {
        "body": {"rotation": kf({0: [0, 0, 0], 0.1: [12, 0, 0], 0.2: [0, 0, 0], 0.35: [12, 0, 0], 0.45: [0, 0, 0],
                                 0.6: [12, 0, 0], 0.7: [0, 0, 0], 0.8: [0, 0, 0]}),
                 "position": kf({0: [0, 0, 0], 0.1: [0, 0, -0.8], 0.2: [0, 0, 0], 0.35: [0, 0, -0.8], 0.45: [0, 0, 0],
                                 0.6: [0, 0, -0.8], 0.7: [0, 0, 0], 0.8: [0, 0, 0]})},
    })
    return {"idle": clip(period_idle, idle, loop=True), "walk": clip(period_swim, walk, loop=True),
            "flop": _fish.flop(drop=1.5, height=2.5), "attack": _fish.dart(), "hurt": _fish.hurt(),
            "death": _fish.death(lift=1.5), "guide": guide, "nibble": nibble}
