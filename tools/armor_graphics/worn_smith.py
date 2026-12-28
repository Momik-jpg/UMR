"""Building kit for the worn path armour: boxes on the bones of the player, dressed in the materials of
worn_materials.py. Model space as in the game: x to the wearer's left, y down, z backwards, 1 unit = 1 player pixel.

The kit also does what makes many boxes look like one piece of armour: it moves faces that would lie in one plane apart
(they would flicker), leaves out faces that sit inside another box and shades every texel by the boxes around it.
"""
from __future__ import annotations

import math
import re
import zlib
from dataclasses import dataclass, field
from typing import Callable

import numpy as np
from scipy.ndimage import map_coordinates

from worn_materials import DENSITY, FINE, Halves, Surface, chance, pixels, polish

FACES = ("up", "down", "west", "north", "east", "south")
NORMAL = {"west": (-1, 0, 0), "east": (1, 0, 0), "up": (0, -1, 0), "down": (0, 1, 0), "north": (0, 0, -1), "south": (0, 0, 1)}
BONE_AT = {"head": (0, 0, 0), "body": (0, 0, 0), "right_arm": (-5, 2, 0), "left_arm": (5, 2, 0),
           "right_leg": (-1.9, 12, 0), "left_leg": (1.9, 12, 0)}
SOLE, CROWN = 24.0, -8.0
STEP = 1 / DENSITY                       # every size is a whole number of texels
THIN = STEP                              # thickness of leaves, feathers and splinters
GLOW = 0.45                              # the glow is drawn additively on top: half strength keeps the cut visible
SKY = {"n": "north", "s": "south", "w": "west", "e": "east", "u": "up", "d": "down"}


def turn(rot) -> np.ndarray:
    """Rotation of a ModelPart: about x, then y, then z (radians)."""
    (a, b, c) = rot
    ca, sa, cb, sb, cc, sc = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c)
    return np.array([[cc, -sc, 0], [sc, cc, 0], [0, 0, 1]]) @ np.array([[cb, 0, sb], [0, 1, 0], [-sb, 0, cb]]) @ np.array([[1, 0, 0], [0, ca, -sa], [0, sa, ca]])


@dataclass
class Cube:
    bone: str
    name: str
    box: tuple[float, float, float, float, float, float]      # corner and size, measured from ``offset``
    skin: dict[str, Callable]                                 # face -> material; a face without one stays empty
    offset: tuple[float, float, float] = (0.0, 0.0, 0.0)
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0)
    crest: bool = False                                       # makes room for a crown worn over the helmet
    hang: tuple[str, int] | None = None                       # moving cloth: (kind, segment)
    span: tuple[float, float] | None = None                   # own colour flow along local y instead of the body's height
    shaded: bool = True                                       # takes and gives contact shadow
    hollow: bool = False                                      # cut-out piece: never hides another face
    slot: str = ""
    tex: tuple[int, int] | None = field(default=None, compare=False)

    @property
    def dims(self):
        return self.box[3:]

    @property
    def key(self):
        return self.name

    def frame(self):
        return turn(self.rot), np.array(self.offset, float)


def grid_of(c: Cube, face: str, h: int, w: int, at=None) -> np.ndarray:
    """Position (in the frame of the box) of every texel centre of a face, laid out as Minecraft unwraps it."""
    if at is None:
        v, u = (np.mgrid[0:h, 0:w] + 0.5) / np.array([h, w]).reshape(2, 1, 1)
    else:
        u, v = at
    x0, y0, z0, bw, bh, bd = c.box
    x = {"north": u, "south": 1 - u, "up": u, "down": u, "west": 0 * u, "east": 0 * u + 1}[face] * bw + x0
    y = {"up": 0 * v, "down": 0 * v + 1}.get(face, v) * bh + y0
    z = {"north": 0 * u, "south": 0 * u + 1, "west": 1 - u, "east": u, "up": 1 - v, "down": 1 - v}[face] * bd + z0
    return np.stack([x, y, z], -1)


def face_size(c: Cube, face: str) -> tuple[int, int]:
    w, h, d = (round(v * DENSITY) for v in c.dims)
    return {"up": (d, w), "down": (d, w), "west": (h, d), "east": (h, d)}.get(face, (h, w))


class Smith:
    """Collects the boxes of one suit of armour; ``slot`` is the piece being built. Rotations are given in degrees."""

    def __init__(self, prefix: str):
        self.prefix, self.cubes, self.names, self.planes, self.slot = prefix, [], {}, {}, ""

    # -------------------------------------------------------------------------------- one box
    def _name(self, label: str, side: str = "") -> str:
        n = self.names.get((label, side), 0)
        self.names[(label, side)] = n + 1
        return f"{self.prefix}_{label}{n if n else ''}{side}"

    def box(self, label, bone, a, b, skin, rot=(0, 0, 0), about=None, both=False, only=None, without="", **more):
        """Box from corner a to corner b, turned by rot about ``about``. skin: one material, or {"n": .., "": rest}.
        both: also the mirror image (other side of head and body, other arm or leg); what is given is the right limb, but the
        left side of head and body unless both="right". only/without: faces by n s w e u d."""
        a, b = np.minimum(a, b).astype(float), np.maximum(a, b).astype(float)
        about = (a + b) / 2 if about is None else np.array(about, float)
        faces = [SKY[k] for k in (only or "nsweud") if k not in without]
        dress = {f: (skin.get(f[0] if f not in ("up", "down") else f[0], skin.get("")) if isinstance(skin, dict) else skin) for f in faces}
        dress = {f: m for f, m in dress.items() if m is not None}
        sides = [("_right", False), ("_left", True)] if both else [("", False)]
        if both and bone in ("head", "body"):
            sides = [("_right", False), ("_left", True)] if both == "right" else [("_left", False), ("_right", True)]
        for side, mirror in sides:
            lo, hi, at, r, where, faces_ = a, b, about, np.radians(np.array(rot, float)), bone, dress
            if mirror:
                flip = np.array([-1.0, 1, 1])
                lo, hi, at, r = b * flip * (1, 0, 0) + a * (0, 1, 1), a * flip * (1, 0, 0) + b * (0, 1, 1), about * flip, r * (1, -1, -1)
                where = bone.replace("right", "left")
                other = {"west": "east", "east": "west"}
                faces_ = {other.get(f, f): m for f, m in dress.items()}
            faces_ = {f: m.for_box(where, lo[0], hi[0]) if isinstance(m, Halves) else m for f, m in faces_.items()}
            size = np.maximum(np.round((hi - lo) / STEP), 1) * STEP
            mid = (lo + hi) / 2
            c = Cube(where, self._name(label, side), (*(mid - size / 2 - at), *size), dict(faces_), tuple(at), tuple(float(v) for v in r), slot=self.slot, **more)
            self._part_planes(c)
            self.cubes.append(c)
        return self.cubes[-1]

    def _part_planes(self, c: Cube) -> None:
        """Grow the box by a hair until none of its faces lies in the plane of an earlier one."""
        known = self.planes.setdefault("" if c.hang is None else c.hang[0], [])
        for k in range(16):
            e = k * STEP / 2
            box = (*(v - e for v in c.box[:3]), *(v + 2 * e for v in c.box[3:]))
            t = Cube(c.bone, c.name, box, c.skin, c.offset, c.rot)
            new = [plane_of(t, f) for f in c.skin]
            if not any(clash(p, q) for p in new for q in known):
                break
            if c.hollow:                                    # a leaf keeps its size and moves outwards instead
                n = np.array(NORMAL[next(iter(c.skin))], float) * (k + 1) * STEP / 2
                t = Cube(c.bone, c.name, (*(np.array(c.box[:3]) + n), *c.box[3:]), c.skin, c.offset, c.rot)
                new = [plane_of(t, f) for f in c.skin]
                if not any(clash(p, q) for p in new for q in known):
                    box = t.box
                    break
        c.box = box
        known += new

    # -------------------------------------------------------------------------------- forms made of several boxes
    def round(self, label, bone, x, z, y0, y1, skin, corner=0.6, **more):
        """Body with stepped corners: two crossed boxes."""
        self.box(label, bone, (-x, y0, -z + corner), (x, y1, z - corner), skin, **more)
        self.box(label, bone, (-x + corner, y0, -z), (x - corner, y1, z), skin, **more)

    def stone(self, label, bone, p, r, setting, gem, lift=0.5, turned=True, **more):
        """Stone standing on its corner in a setting, facing forwards."""
        x, y, z = p
        rot = (0, 0, 45 if turned else 0)
        self.box(label + "_setting", bone, (x - r - 0.4, y - r - 0.4, z - lift), (x + r + 0.4, y + r + 0.4, z + 0.3), setting, rot, p, without="s", **more)
        self.box(label + "_stone", bone, (x - r, y - r, z - lift - 0.4), (x + r, y + r, z), gem, rot, p, without="s", **more)

    def rivet(self, label, bone, p, skin, r=0.35, **more):
        self.box(label, bone, tuple(v - r for v in p), tuple(v + r for v in p), skin, **more)

    def branch(self, label, bone, p, parts, skin, **more):
        """Chain of beams from p on: (length, thickness, tilt x, tilt z). skin may be a function of the part's number and
        count. Returns the ends."""
        p, ends = np.array(p, float), []
        for k, (length, thick, rx, rz) in enumerate(parts):
            r = thick / 2
            s = skin(k, len(parts)) if getattr(skin, "by_part", False) else skin
            self.box(label, bone, tuple(p - (r, length, r)), tuple(p + (r, 0.25, r)), s, (rx, 0, rz), tuple(p), **more)
            p = p + turn(np.radians((rx, 0, rz))) @ np.array([0, -length + 0.15, 0])
            ends.append(tuple(p))
        return ends

    def flat(self, label, bone, p, side, width, length, skin, lean=10, tilt=0, **more):
        """Leaf, feather or splinter: one cut-out face that hangs from its root p. side = n s w e, the way it faces;
        lean = how far its tip stands off."""
        p, out, wide = np.array(p, float), -1 if side in "nw" else 1, side in "ns"
        rot = (lean * out, 0, tilt) if wide else (tilt, 0, -lean * out)
        a, b = np.array([-width / 2, 0, 0]), np.array([width / 2, length, out * THIN])
        if not wide:
            a, b = a[[2, 1, 0]], b[[2, 1, 0]]
        return self.box(label, bone, tuple(p + a), tuple(p + b), skin, rot, tuple(p), only=side, hollow=True, **more)

    def rows(self, x, z, y, count, length, put, sides="nswe", width=1.7, lean=10, middle=(0, 0), seed=0, step=0.55):
        """Pieces in rows like roof tiles round a box with the half sizes x and z.
        put(point, side, width, length, lean, tilt, row) builds one."""
        for r in range(count):
            for f in sides:
                half = x if f in "ns" else z
                n = max(2, round(2 * half / width))
                q, out = 2 * half / n, -1 if f in "nw" else 1
                for i in range(n + r % 2):
                    w = [float(chance(i + 9 * r, ord(f), seed + 101 * k)) for k in range(4)]
                    u = np.clip(-half + (i + 0.5 - 0.5 * (r % 2)) * q + (w[3] - 0.5) * 0.3, -half + 0.3, half - 0.3)
                    t = 0.22 * (count - 1 - r) + 0.08 * (i % 2)      # neighbours overlap, so every other one stands off
                    p = (middle[0] + u, y + r * length * step, middle[1] + out * (z + t)) if f in "ns" else (middle[0] + out * (x + t), y + r * length * step, middle[1] + u)
                    put(p, f, q * (1 + 0.22 * w[0]), length * (0.8 + 0.45 * w[1]), lean + 9 * w[2], (w[3] - 0.5) * 16, r)

    def ring(self, label, bone, m, r, angles, width, thick, skin, axis=2, length=None, outer=None, **more):
        """Arc of boxes round m. width may be a function of the share 0..1 along the arc; outer = fixed outer radius, which
        makes a crescent. axis 2 faces forwards, 0 sideways."""
        n, dw = len(angles), abs(angles[1] - angles[0]) if len(angles) > 1 else 45
        x, y, z = m
        for i, w in enumerate(angles):
            b = width(i / max(1, n - 1)) if callable(width) else width
            rr = outer - b / 2 if outer else r
            long = (length or 2 * (rr + b / 2) * math.tan(math.radians(dw / 2)) * 1.02) / 2
            e = thick / 2 + 0.042 * (i % 2)
            if axis == 2:
                self.box(label, bone, (x - long, y - rr - b / 2, z - e), (x + long, y - rr + b / 2, z + e), skin, (0, 0, w), m, **more)
            else:
                self.box(label, bone, (x - e, y - rr - b / 2, z - long), (x + e, y - rr + b / 2, z + long), skin, (w, 0, 0), m, **more)

    def steps(self, label, bone, layers, skins, rim, tilt=8, thick=0.45):
        """Shoulder in lames, the lowest first: (reach, top, depth, height)."""
        g = -1 if bone == "right_arm" else 1
        o = dict(rot=(0, 0, tilt * g), about=(g, -1, 0))
        for k, (x, y, z, h) in enumerate(layers):
            self.box(label, bone, (g * x, y, -z), (-0.4 * g, y + h, z), skins[k] if isinstance(skins, (list, tuple)) else skins, **o)
            if rim:
                self.box(label + "_rim", bone, (g * (x + 0.2), y + h - thick, -z - 0.2), (-0.5 * g, y + h, z + 0.2), rim, **o)
        return o


def plane_of(c: Cube, face: str):
    """(centre, normal, two axes, two half sizes) of a face on the standing figure."""
    R, off = c.frame()
    lo, size = np.array(c.box[:3]), np.array(c.box[3:])
    n = np.array(NORMAL[face], float)
    k = int(np.argmax(np.abs(n)))
    u, v = [q for q in range(3) if q != k]
    m = lo + size / 2
    m[k] = lo[k] + (size[k] if n[k] > 0 else 0)
    return R @ m + off + np.array(BONE_AT[c.bone], float), R @ n, R[:, u], R[:, v], size[u] / 2, size[v] / 2


SAMPLES = np.stack(np.meshgrid(np.linspace(-0.92, 0.92, 7), np.linspace(-0.92, 0.92, 7)), -1).reshape(-1, 2)


def clash(p, q) -> bool:
    """Do two faces lie in one plane over a good part of the area they share?"""
    if p[1] @ q[1] < 0.999 or abs((q[0] - p[0]) @ p[1]) > 0.2:
        return False
    for one, other in ((p, q), (q, p)):
        w = other[0] + SAMPLES[:, :1] * other[4] * other[2] + SAMPLES[:, 1:] * other[5] * other[3] - one[0]
        over = (abs(w @ one[2]) < one[4]) & (abs(w @ one[3]) < one[5])
        if over.any() and (over & (abs(w @ one[1]) < 0.04)).sum() * 10 > over.sum():
            return True
    return False


def drop_hidden(cubes: list[Cube]) -> None:
    """Leave out faces that sit completely inside other boxes of the same bone."""
    solid = [(c, *c.frame()) for c in cubes if not c.hollow and c.shaded]
    for c in cubes:
        if c.hollow or not c.shaded:
            continue
        R, off = c.frame()
        for face in list(c.skin):
            h, w = face_size(c, face)
            u, v = np.meshgrid(np.linspace(0.01, 0.99, max(3, w // 4 + 1)), np.linspace(0.01, 0.99, max(3, h // 4 + 1)))
            p = (grid_of(c, face, 0, 0, (u, v)) + np.array(NORMAL[face]) * 0.03) @ R.T + off
            free = np.ones(u.shape, bool)
            for o, Ro, oo in solid:
                if o is c or o.bone != c.bone or o.slot != c.slot or o.hang != c.hang or o.crest and not c.crest:
                    continue
                q = (p - oo) @ Ro
                lo, size = np.array(o.box[:3]), np.array(o.box[3:])
                free &= ~np.all((q > lo) & (q < lo + size), -1)
                if not free.any():
                    del c.skin[face]
                    break


def shade(c: Cube, face: str, near: list, h: int, w: int) -> np.ndarray:
    """How much the boxes round a face take its light, 0..1, worked out on a coarse grid and drawn out softly."""
    rows, cols = max(2, round(h * 3 / FINE)), max(2, round(w * 3 / FINE))
    u, v = np.meshgrid((np.arange(cols) + 0.5) / cols, (np.arange(rows) + 0.5) / rows)
    R, off = c.frame()
    p = grid_of(c, face, 0, 0, (u, v)) @ R.T + off
    n = R @ np.array(NORMAL[face], float)
    a = np.cross(n, (1.0, 0, 0) if abs(n[0]) < 0.8 else (0, 1.0, 0))
    a /= np.linalg.norm(a)
    b = np.cross(n, a)
    lo, hi = p.min((0, 1)) - 2.6, p.max((0, 1)) + 2.6
    boxes = [(m, r, Ro, oo, l_, s) for m, r, Ro, oo, l_, s in near if np.all(m + r >= lo) and np.all(m - r <= hi)]
    z, whole = np.zeros(p.shape[:2]), 0.0
    for d in (0.25, 0.7, 1.5):
        for k in range(8):
            q = p + n * d + (a * math.cos(k * 0.785) + b * math.sin(k * 0.785)) * d * 0.9
            hit = np.zeros(z.shape, bool)
            for _, _, Ro, oo, l_, s in boxes:
                t = (q - oo) @ Ro
                hit |= np.all((t >= l_) & (t <= l_ + s), -1)
            z += hit / d
            whole += 1 / d
    z = np.clip(z / whole * 1.5, 0, 1)
    vv, uu = np.mgrid[0:h, 0:w] + 0.5
    return map_coordinates(z, [vv / h * rows - 0.5, uu / w * cols - 0.5], order=1, mode="nearest")


def shrink(a: np.ndarray) -> np.ndarray:
    """From the samples a face is painted with to the texels of the atlas."""
    n = FINE // DENSITY
    return a.reshape(a.shape[0] // n, n, a.shape[1] // n, n, *a.shape[2:]).mean((1, 3))


def paint(cubes: list[Cube]):
    """Yields (cube, face, rgba uint8, light given off as rgb floats or None) for every visible face."""
    around: dict = {}
    for c in cubes:
        if c.shaded:
            R, off = c.frame()
            lo, size = np.array(c.box[:3]), np.array(c.box[3:])
            around.setdefault((c.bone, c.slot, c.hang), []).append((R @ (lo + size / 2) + off, np.abs(R) @ (size / 2), R, off, lo, size))
    for c in cubes:
        R, off = c.frame()
        for face, material in c.skin.items():
            h, w = (n * FINE // DENSITY for n in face_size(c, face))
            local = grid_of(c, face, h, w)
            p = local @ R.T + off
            n = R @ np.array(NORMAL[face], float)
            if c.span:
                height = (local[..., 1] - c.span[0]) / (c.span[1] - c.span[0])
            else:
                height = (SOLE - p[..., 1] - BONE_AT[c.bone][1]) / (SOLE - CROWN)
            seed = zlib.crc32(repr((re.sub("_(left|right)$", "", c.name), face)).encode()) % 99991
            f = Surface(p, np.clip(height, 0, 1), abs(n[1]) < 0.8, seed)
            f.local = local
            colour, glow = material(f)
            alpha = colour[..., 3] if colour.shape[2] == 4 else np.full((h, w), 255.0)
            colour = colour[..., :3]
            if glow is None:
                if c.shaded:
                    near = around[(c.bone, c.slot, c.hang)]
                    d = shade(c, face, [b for b in near if b[4] is not None], h, w)[..., None]
                    colour = colour * (1 - d * np.array([0.62, 0.56, 0.42]))
                colour = polish(colour * (1.12 if abs(n[1]) < 0.6 else 1.0))
            share = shrink(alpha / 255)
            out = np.zeros((*share.shape, 4), np.uint8)
            mean = shrink(colour * (alpha / 255)[..., None]) / np.maximum(share, 1e-6)[..., None]
            out[..., :3] = np.clip(np.round((mean if glow is not None else pixels(mean)) / 2) * 2, 0, 255)
            out[..., 3] = np.where(share >= 0.5, 255, 0)
            out[out[..., 3] == 0] = 0
            if glow is not None:
                glow = shrink(np.clip(glow[..., :3], 0, 255) * (glow[..., 3:] / 255)) * GLOW
                glow[out[..., 3] == 0] = 0
            yield c, face, out, glow
