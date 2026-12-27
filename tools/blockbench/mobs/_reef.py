"""Builder for every UMR tropical fish: the 22 named reef species (reef_<species>.py) and the two tinted
shapes (living_tropical_fish{,_large}).

Vanilla names 22 of its tropical fish looks (Clownfish, Blue Tang, Moorish Idol, ...). They make up most
natural spawns, so UMR gives each of them its own body and its true colours. Every other look keeps the
tinted pattern models.

A fish is a ``Plan`` (its shape) plus paint functions:

* ``top`` / ``bottom`` / ``width`` are smooth curves over z. The body is a flat block cut
  to that outline in stretches of about two pixels (Species._block): snout, head, body, back part, tail stalk. The rear segments
  reach into the segment in front of them, so no gap opens while the body bends.
* the fins are cut-out planes given as polygons. They always start inside the body and are kept in one
  piece (no loose texels, nothing under one pixel); a fin that runs over a joint of the body is cut there
  and each part follows its own body segment, so it never swings free of the back.
* ``paint(p, n, u, v)`` colours the body (u: 0 snout .. 1 tail root, v: 0 belly .. 1 back), ``fin_paint(part,
  p, t, u)`` the fins (t: 0 at the body .. 1 at the edge). The builder adds scales, the gill cover, fin
  rays, a pale belly and the round fish eye.
  No mouth is painted (Momik 2026-12-11): the snout's shape shows it.

All species share the bone names and clips of living_tropical_fish (animation_prefix), so the entity keeps
one animation set whatever it looks like.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from typing import Callable

import numpy as np
from scipy.ndimage import distance_transform_edt, label

from surface import hash01, hexc, surface_material
from umr_mob import Bone, box, mirror, to_geo_hd
from mobs import _form, _tropical

PX = 0.5
SLIM = 0.36                    # half thickness of the block per pixel of the plan's width: fish are flat


@dataclass
class Plan:
    """The shape of a fish. Points are (z, value); fins are lists of (z, y) polygon points."""
    top: list
    bottom: list
    width: list
    seams: tuple[float, float, float]                 # head | body | body_back | peduncle
    eye: tuple[float, float]                          # centre (y, z)
    tail: tuple[str, float, float]                    # kind, length, height
    dorsal: list = field(default_factory=list)        # polygons
    anal: list = field(default_factory=list)
    pectoral: tuple[float, float] = (3.0, 3.0)        # length, height
    pelvic: tuple[float, float] = (3.0, 2.5)
    eye_size: float = 1.5
    blunt: float = 0.6                                # height of the snout: 1 as drawn, less = more pointed

    def but(self, **k) -> "Plan":
        return replace(self, **k)


def chaikin(poly, n: int = 2):
    for _ in range(n):
        out = []
        for (a, b), (c, d) in zip(poly, poly[1:] + poly[:1]):
            out += [(0.75 * a + 0.25 * c, 0.75 * b + 0.25 * d), (0.25 * a + 0.75 * c, 0.25 * b + 0.75 * d)]
        poly = out
    return poly


def inside(poly, z: float, y: float) -> bool:
    hit = False
    for (z0, y0), (z1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > y) != (y1 > y) and z < (z1 - z0) * (y - y0) / (y1 - y0) + z0:
            hit = not hit
    return hit


def tail_polygon(kind: str, root: float, mid: float, half: float, length: float, height: float):
    h = height / 2
    e = root + length
    if kind == "round":
        pts = [(root - 1, mid - half), (root + 0.4, mid - half), (root + length * 0.5, mid - h), (e, mid - h * 0.75),
               (e + 0.3, mid), (e, mid + h * 0.75), (root + length * 0.5, mid + h), (root + 0.4, mid + half), (root - 1, mid + half)]
    elif kind == "square":
        pts = [(root - 1, mid - half), (root + 0.3, mid - half), (e, mid - h), (e + 0.3, mid - h), (e - 0.4, mid),
               (e + 0.3, mid + h), (e, mid + h), (root + 0.3, mid + half), (root - 1, mid + half)]
    elif kind == "fork":
        pts = [(root - 1, mid - half), (root + 0.3, mid - half), (e, mid - h), (e + 0.4, mid - h), (root + length * 0.55, mid),
               (e + 0.4, mid + h), (e, mid + h), (root + 0.3, mid + half), (root - 1, mid + half)]
    elif kind == "lunate":
        pts = [(root - 1, mid - half), (root, mid - half - 0.2), (root + length * 0.6, mid - h), (e + 0.6, mid - h - 0.4),
               (root + length * 0.62, mid - h * 0.35), (root + length * 0.5, mid), (root + length * 0.62, mid + h * 0.35),
               (e + 0.6, mid + h + 0.4), (root + length * 0.6, mid + h), (root, mid + half + 0.2), (root - 1, mid + half)]
    else:  # veil: the flowing fan of a betta
        pts = [(root - 1, mid - half), (root, mid - half), (root + 1, mid - h * 0.85), (root + length * 0.6, mid - h), (e, mid - h * 0.8),
               (e - 0.4, mid - h * 0.35), (e + 0.4, mid), (e - 0.4, mid + h * 0.35), (e, mid + h * 0.8),
               (root + length * 0.6, mid + h), (root + 1, mid + h * 0.85), (root, mid + half), (root - 1, mid + half)]
    return chaikin(pts, 2)


class Fin:
    """A cut-out plane on the half-pixel grid: ``mask`` cells, ``t`` 0 at the body .. 1 at the edge."""

    def __init__(self, polygons, body, z_from: float = -99, z_to: float = 99):
        zs = [p[0] for poly in polygons for p in poly]
        ys = [p[1] for poly in polygons for p in poly]
        self.z0, self.y0 = math.floor(min(zs) * 2) / 2 - 1, math.floor(min(ys) * 2) / 2 - 1
        nz, ny = math.ceil((max(zs) + 1 - self.z0) * 2), math.ceil((max(ys) + 1 - self.y0) * 2)
        m = np.zeros((ny, nz), bool)
        b = np.zeros((ny, nz), bool)
        for i in range(ny):
            for k in range(nz):
                y, z = self.y0 + (i + 0.5) * PX, self.z0 + (k + 0.5) * PX
                b[i, k] = body(y, z)
                m[i, k] = any(inside(poly, z, y) for poly in polygons)
        m = _form._opened(m)
        # the fin reaches one pixel into the body all along its base; anything not joined to it is dropped
        core = b & (distance_transform_edt(np.pad(b, 1))[1:-1, 1:-1] <= 2.5)
        lab, n = label(m | (core & np.any(m, axis=0)[None, :]), structure=np.ones((3, 3)))
        keep = np.zeros_like(m)
        for i in range(1, n + 1):
            part = lab == i
            if (part & ~b).sum() >= 6 and ((part & b).any() or not b.any()):
                keep |= part
        free = keep & ~b
        d_edge = distance_transform_edt(np.pad(keep | b, 1))[1:-1, 1:-1]
        d_body = distance_transform_edt(~b) if b.any() else np.ones_like(d_edge)
        self.t = np.where(free, d_body / np.maximum(d_body + d_edge - 1, 1), 0.0)
        if not b.any():                             # a paired fin: from its hinge to its rear edge
            z = self.z0 + (np.arange(nz) + 0.5) * PX
            self.t = np.broadcast_to(np.clip((z - min(zs)) / (max(zs) - min(zs)), 0, 1), keep.shape)
        self.rim = free & (d_edge < 1.5)
        self.mask = keep
        cols = np.where(keep.any(0))[0]
        k0, k1 = cols.min(), cols.max() + 1
        k0 = max(k0, round((z_from - self.z0) * 2)) if z_from > -99 else k0
        k1 = min(k1, round((z_to - self.z0) * 2)) if z_to < 99 else k1
        self.empty = k1 - k0 < 2 or not free[:, k0:k1].any()
        if not self.empty:
            rows = np.where(keep[:, k0:k1].any(1))[0]
            self.box = (self.y0 + rows.min() * PX, self.z0 + k0 * PX, (rows.max() + 1 - rows.min()) * PX, (k1 - k0) * PX)

    def at(self, y: float, z: float):
        i, k = math.floor((y - self.y0) * 2 + 1e-6), math.floor((z - self.z0) * 2 + 1e-6)
        if 0 <= i < self.mask.shape[0] and 0 <= k < self.mask.shape[1] and self.mask[i, k]:
            return float(self.t[i, k]), bool(self.rim[i, k])
        return None


def _shade(h, k: float):
    r, g, b, a = hexc(h) if isinstance(h, str) else h
    return (max(0, min(255, round(r * k))), max(0, min(255, round(g * k))), max(0, min(255, round(b * k))), a)


def mix(a, b, m: float):
    a, b = (hexc(c) if isinstance(c, str) else c for c in (a, b))
    return tuple(round(x + (y - x) * m) for x, y in zip(a[:3], b[:3])) + (255,)


def eye_texel(u: float, v: float, ring: str):
    """6 x 6 texels: a big black pupil with one glint towards the snout, a thin ring in the colour of the species."""
    c, r = min(5, int(u * 6)), min(5, int(v * 6))
    if c in (0, 5) and r in (0, 5):
        return None
    if c in (0, 5) or r in (0, 5):
        return _shade(ring, 0.72 if r == 5 else 0.86)
    return hexc("#e8e4d8" if (c, r) == (1, 1) else "#0c0a08")


class Species:
    def __init__(self, sid: str, plan: Plan, *, name: str, name_de: str, summary: str, paint: Callable = None,
                 fin_paint: Callable = None, ring: str = "#d8b24a", swim: tuple = (1.3, 0.48, 22), scale: float = 0.45,
                 min_contrast: int = 40, extras: Callable = None, belly: float = 0.3, scales: float = 1.0):
        self.sid, self.plan, self.name, self.name_de, self.summary = sid, plan, name, name_de, summary
        self.paint_fn, self.fin_paint_fn, self.ring = paint, fin_paint, ring
        self.swim, self.scale, self.min_contrast, self.extras = swim, scale, min_contrast, extras
        self.belly, self.scales = belly, scales
        self._extra_col: dict = {}
        self.snout, self.root = plan.top[0][0], plan.top[-1][0]
        self.head_end, self.body_end, self.back_end = plan.seams
        back, belly, self.width = (_form.curve(c) for c in (plan.top, plan.bottom, plan.width))
        axis = (plan.top[0][1] + plan.bottom[0][1]) / 2 - 0.25

        def taper(z: float) -> float:
            t = min(1.0, max(0.0, (z - self.snout) / (self.head_end + 1 - self.snout)))
            return plan.blunt + (1 - plan.blunt) * t

        # the head narrows to the snout, more or less by ``blunt``
        self.top = lambda z: axis + (back(z) - axis) * taper(z)
        self.bottom = lambda z: axis + (belly(z) - axis) * taper(z)
        self.mid = (self.top(self.root) + self.bottom(self.root)) / 2
        ez, s = plan.eye[1], plan.eye_size / 2
        ey = axis + (plan.eye[0] - axis) * taper(ez)
        self.eye = tuple(math.floor((c - s) * 2 + 0.5) / 2 + s for c in (ey, min(ez, self.head_end - s)))
        self.boxes = self._block()
        self.flank = self.boxes["head"][0][4]
        self._build_fins()

    # ---------------------------------------------------------------- form
    def _slices(self, z0: float, z1: float, width: float) -> list:
        """The outline between z0 and z1 as upright blocks [z0, z1, y0, y1, half width], each about two pixels
        long. They share one width, so the flank stays a flat side; steps under one pixel are levelled out."""
        snap = lambda v: math.floor(v * 2 + 0.5) / 2  # noqa: E731
        n = max(1, round((z1 - z0) / (1.5 if z1 <= self.head_end else 2)))
        cuts = [snap(z0 + (z1 - z0) * k / n) for k in range(n + 1)]
        out = []
        for a, b in zip(cuts, cuts[1:]):
            zs = np.arange(a + 0.25, b, 0.5)
            y0, y1 = snap(np.mean([self.bottom(z) for z in zs])), snap(np.mean([self.top(z) for z in zs]))
            y1 = max(y1, y0 + 1)
            if out:
                last = out[-1]
                y0, y1 = (last[2] if abs(y0 - last[2]) < 1 else y0), (last[3] if abs(y1 - last[3]) < 1 else y1)
                if (y0, y1) == (last[2], last[3]):
                    last[1] = b
                    continue
            out.append([a, b, y0, y1, width])
        return out

    def _block(self) -> dict:
        """The fish as a flat block cut to the outline: snout, head (the whole eye lies on it), body, back part, stalk."""
        ey, ez = self.eye
        s = self.plan.eye_size / 2
        wide = lambda a, b, k: max(1.0, math.floor(k * np.mean([self.width(z) for z in np.arange(a + 0.25, b, 0.5)]) * 2 + 0.5) / 2)  # noqa: E731
        w = wide(self.head_end, self.body_end, SLIM)
        cut = max(self.snout, ez - s - 0.5)
        if cut - self.snout < 1:
            cut = self.snout
        head = self._slices(cut, self.head_end, max(1.0, w - 0.5))
        for b in head:                              # the blocks under the eye are tall enough to carry all of it
            if b[0] < ez + s and b[1] > ez - s:
                b[2], b[3] = min(b[2], ey - s - 0.5), max(b[3], ey + s)
        parts = {"head": head, "body": self._slices(self.head_end, self.body_end, w)}
        if cut > self.snout:
            snout = self._slices(self.snout, cut, max(0.5, head[0][4] - 0.5))
            snout[-1][1] += 0.5
            parts["head"] = head + snout
        last = parts["body"][-1]
        for name, z0, z1 in (("body_back", self.body_end, self.back_end), ("peduncle", self.back_end, self.root)):
            own = self._slices(z0, z1, min(last[4], wide(z0, z1, SLIM)))
            b = own[0]
            # a slimmer plug fills the joint while the tail beats; it stays invisible at rest
            y0, y1 = max(b[2], last[2]) + 0.5, min(b[3], last[3]) - 0.5
            parts[name] = own + [[z0 - 1, z0 + 0.5, y0, max(y1, y0 + 0.5), max(0.5, b[4] - 0.5)]]
            last = own[-1]
        return parts

    def half(self, y: float, z: float) -> float:
        """Half width of the body at (y, z), 0 outside of it."""
        return max((b[4] for part in self.boxes.values() for b in part if b[0] <= z < b[1] and b[2] <= y < b[3]), default=0.0)

    def edge(self, z: float, top: bool = True) -> float:
        """Height of the back (or belly) at z."""
        parts = [b for part in self.boxes.values() for b in part if b[0] <= z <= b[1]]
        return max(b[3] for b in parts) if top else min(b[2] for b in parts)

    def _part(self, name: str) -> list:
        return [box(-w, y0, z0, 2 * w, y1 - y0, z1 - z0) for z0, z1, y0, y1, w in self.boxes[name]]

    def body_at(self, y: float, z: float) -> bool:
        return self.half(y, z) > 0

    def _build_fins(self):
        p = self.plan
        self.fins = {}
        def add(name, polys, parent, a=-99, b=99):
            f = Fin([chaikin(list(q)) for q in polys], self.body_at, a, b)
            if not f.empty:
                self.fins[name] = (f, parent)
        if p.dorsal:
            add("fin_dorsal", p.dorsal, "body", -99, self.body_end)
            add("fin_dorsal_back", p.dorsal, "body_back", self.body_end)
        if p.anal:
            add("fin_anal_front", p.anal, "body", -99, self.body_end)
            add("fin_anal", p.anal, "body_back", self.body_end)
        kind, length, height = p.tail
        half = (self.top(self.root) - self.bottom(self.root)) / 2 - 0.2
        self.fins["tail"] = (Fin([tail_polygon(kind, self.root, self.mid, half, length, height)], self.body_at), "peduncle")
        # paired fins are drawn in the plane of the flank: a fan that starts behind the gill cover
        none = lambda y, z: False  # noqa: E731
        l, h = p.pectoral
        z, y = self.head_end + 0.5, (self.top(self.head_end) * 0.42 + self.bottom(self.head_end) * 0.58)
        y = math.floor(y * 2) / 2
        self.pec = (y, z)
        self.fins["fin_pectoral"] = (Fin([chaikin([(z, y + 0.6), (z + l * 0.6, y + h * 0.5), (z + l, y + h * 0.25), (z + l, y - h * 0.35),
                                                   (z + l * 0.55, y - h * 0.55), (z, y - 0.6)], 1)], none), "body")
        l, h = p.pelvic
        if h > 0:
            z = self.head_end + 1.0
            y = self.edge(z, False) + 1
            self.pel = (math.floor(y * 2) / 2, z)
            y = self.pel[0]
            self.fins["fin_pelvic"] = (Fin([chaikin([(z, y), (z + 0.8, y - h * 0.7), (z + l, y - h - 0.6), (z + l * 0.95, y - h * 0.6),
                                                     (z + l * 0.6, y)], 1)], none), "body")

    def bones(self) -> list[Bone]:
        m = math.floor(self.mid * 2 + 0.5) / 2
        s = self.plan.eye_size
        ey, ez = self.eye
        ex = self.flank + 0.02
        y, z = self.pec
        px = max(0.5, math.floor(self.half(y, z + 0.5) * 2 + 0.5) / 2)
        f = self.fins["fin_pectoral"][0].box
        left = [
            Bone("eye_left", "head", (self.flank, ey, ez), cubes=[box(ex, ey - s / 2, ez - s / 2, 0, s, s)]),
            Bone("fin_pectoral_left", "body", (px, y, z), rotation=(0, 32, 0), cubes=[box(px, f[0], f[1], 0, f[2], f[3])]),
        ]
        if "fin_pelvic" in self.fins:
            f = self.fins["fin_pelvic"][0].box
            left.append(Bone("fin_pelvic_left", "body", (0.5, self.pel[0], self.pel[1]), rotation=(0, 0, 16),
                             cubes=[box(0.5, f[0], f[1], 0, f[2], f[3])]))
        out = [
            Bone("root", None, (0, m, 0)),
            Bone("body", "root", (0, m, self.head_end), cubes=self._part("body")),
            Bone("head", "body", (0, m, self.head_end), cubes=self._part("head")),
            Bone("body_back", "body", (0, m, self.body_end), cubes=self._part("body_back")),
            Bone("peduncle", "body_back", (0, m, self.back_end), cubes=self._part("peduncle")),
        ]
        for name, (fin, parent) in self.fins.items():
            if name.startswith(("fin_pectoral", "fin_pelvic")):
                continue
            b = fin.box
            if name == "tail":
                pivot = (0, m, self.root)
            else:
                # both parts of a divided fin sway about one line, so no slit opens between them
                parts = [f.box for n, (f, _) in self.fins.items() if self.fin_part(n) == self.fin_part(name)]
                zs = np.arange(max(min(q[1] for q in parts), self.snout + 1), min(max(q[1] + q[3] for q in parts), self.root), 0.5)
                pivot = (0, (max if "anal" in name else min)(self.edge(q, "anal" not in name) for q in zs), b[1])
            out.append(Bone(name, parent, pivot, cubes=[box(0, b[0], b[1], 0, b[2], b[3])]))
        own, paired = [], []
        for bone, colour, pair in (self.extras(self) if self.extras else []):
            (paired if pair else own).append(bone)
            self._extra_col[bone.name] = colour
            if pair:
                self._extra_col[bone.name.replace("_left", "_right")] = colour
        return out + own + left + mirror(left) + paired + mirror(paired)

    # ---------------------------------------------------------------- painting
    def uv(self, p) -> tuple[float, float]:
        z = min(max(p[2], self.snout), self.root)
        t, b = self.top(z), self.bottom(z)
        return (z - self.snout) / (self.root - self.snout), (p[1] - b) / max(1.0, t - b)

    def fin_part(self, bone: str) -> str:
        part = bone.replace("_left", "").replace("_right", "")
        return part.replace("_back", "").replace("_front", "")

    def fin_at(self, bone: str, p):
        fin = self.fins[bone.replace("_left", "").replace("_right", "")][0]
        return fin.at(p[1], p[2])

    def ray(self, part: str, p) -> bool:
        """Fin rays: they fan out from the base."""
        x, y, z = p
        if part == "tail":
            return math.floor((y - self.mid) / (0.35 + max(0.0, z - self.root) * 0.16) * 0.9 + 100) % 2 == 0
        if part == "fin_pectoral":
            return math.floor((y - self.pec[0]) / (0.3 + (z - self.pec[1]) * 0.3) + 100) % 2 == 0
        return tx(z - abs(y - self.mid) * 0.45) % 3 == 0

    def body_tone(self, p, n, u: float, v: float) -> float:
        """Calm surface detail: rows of round scales and the edge of the gill cover."""
        x, y, z = p
        k = 1.0
        if n[0] != 0:
            gill = self.head_end + 0.2 - ((y - self.eye[0] + 1.2) ** 2) * 0.16
            if 0.2 < v < 0.8 and gill - 0.5 <= z < gill:
                return 0.8
            if 0.2 < v < 0.8 and gill <= z < gill + 0.5:
                return 1.07
            if z > gill and self.scales and 0.12 < v < 0.93 and u < 0.92:
                a, b = tx(z), tx(y)
                c = (a + (b // 2 % 2) * 2) % 4
                if (b % 2 == 0 and c in (1, 2)) or (b % 2 == 1 and c == 3):
                    k = 1 - 0.09 * self.scales
        return k

    def material_fn(self):
        ey, ez = self.eye
        s = self.plan.eye_size

        def fn(bone, p, n):
            x, y, z = p
            if bone in self._extra_col:
                return _shade(self._extra_col[bone], 1.0)
            if bone.startswith("eye"):
                return eye_texel((z - (ez - s / 2)) / s, ((ey + s / 2) - y) / s, self.ring)
            if bone.startswith(("fin_", "tail")):
                hit = self.fin_at(bone, p)
                if hit is None:
                    return None
                t, rim = hit
                part = self.fin_part(bone)
                c = self.fin_paint_fn(part, p, t, (z - self.snout) / (self.root - self.snout))
                return _shade(c, (0.86 if self.ray(part, p) else 1.0) * (0.9 if rim and part not in ("fin_pectoral", "fin_pelvic") else 1.0))
            u, v = self.uv(p)
            c = _shade(self.paint_fn(p, n, u, v), self.body_tone(p, n, u, v))
            if self.belly and v < 0.3:
                c = mix(c, "#f4ead6", self.belly * (1.0 if v < 0.14 else 0.55))
            return c
        return fn

    def material(self):
        return surface_material(self.material_fn())

    def eye_density(self) -> dict:
        return {f"eye_{side}:{f}": round(6 / self.plan.eye_size) for side in ("left", "right") for f in ("west", "east")}

    def post_geo(self, geo: dict) -> None:
        desc = geo["minecraft:geometry"][0]["description"]
        geo.clear()
        geo.update(to_geo_hd(self.bones(), desc["identifier"], density=2, bounds=(1.2, 1.2),
                             sizes=(128, 256, 512), face_density=self.eye_density()))
        _form.finish(geo)

    def base_spec(self) -> dict:
        return {
            "name": self.name, "name_de": self.name_de, "faction": "Living", "summary": self.summary, "sounds": [],
            "bones": self.bones, "clips": lambda: _own_bones(_tropical.clips(*self.swim), self.bones()), "scale": self.scale,
            "bounds": (1.2, 1.2), "density": 1, "post_geo": self.post_geo, "animation_prefix": "living_tropical_fish",
            "details": _form.light(shadow=False, skip=("eye",)), "fix_zfight": False,
            "triggers": ["guide", "nibble"],
        }

    def spec(self) -> dict:
        return self.base_spec() | {
            "abilities": ["Riff-Lotse", "Putzerfisch", "Bunte Schuppen"],
            "min_contrast": (self.min_contrast, "natural one-colour reef fish (e.g. yellow or black tang); the look is its true colour"),
            "materials": [("*", self.material())],
        }


# ---------------------------------------------------------------- species features (extras)
def barbels(colour: str = "#f2e4a4"):
    """Goatfish: two sensory barbels lie along the chin and point backwards."""
    def f(sp):
        z = sp.snout + 1.5
        b = sp.edge(z, False)
        return [(Bone("barbel_left", "head", (0.5, b + 0.5, z), rotation=(0, 0, 14),
                      cubes=[box(0.5, b - 0.5, z, 0, 1, 2.5)]), colour, True)]
    return f


def cirri(colour: str):
    """Blennies: a small fringed tentacle (cirrus) stands above each eye."""
    def f(sp):
        ey, ez = sp.eye
        t = sp.edge(ez)
        return [(Bone("cirrus_left", "head", (1, t, ez), rotation=(0, 0, -18),
                      cubes=[box(1, t - 0.5, ez - 0.5, 0, 2, 1)]), colour, True)]
    return f


def _own_bones(clips: dict, bones) -> dict:
    """The shared clips also move bones a species may not have."""
    names = {b.name for b in bones}
    for c in clips.values():
        c["bones"] = {k: v for k, v in c.get("bones", {}).items() if k in names}
    return clips


# ---------------------------------------------------------------- paint helpers
def tx(v: float) -> int:
    """Index of the 0.5 px texel that contains v (use this, not round(): round() rounds halves to even)."""
    return math.floor(v * 2 + 1e-4)


def bands(z: float, spans, edge: str | None = None, edge_w: float = 0.5) -> str | None:
    """Colour of vertical bands: spans = [(z_from, z_to, colour)], optionally edged with ``edge``
    (``edge_w`` px on both sides). Bands sit on the 0.5 px texel grid, so use multiples of 0.5."""
    for lo, hi, c in spans:
        if lo <= z < hi:
            return c
    if edge:
        for lo, hi, _ in spans:
            if lo - edge_w <= z < hi + edge_w:
                return edge
    return None


def bow(p, k: float = 0.09, mid: float = 3.0) -> float:
    """z of a texel for bands that curve round the body like a real fish's (bulging to the head)."""
    return p[2] + k * (p[1] - mid) ** 2


def dots(p, cell: float, r: float, salt: int = 0, keep: float = 1.0) -> bool:
    """Round spots in staggered rows."""
    x, y, z = p
    row = math.floor(y / cell)
    zz = z + (row % 2) * cell / 2
    col = math.floor(zz / cell)
    if hash01(row + 50, col + 50, salt) > keep:
        return False
    return (y - (row + 0.5) * cell) ** 2 + (zz - (col + 0.5) * cell) ** 2 < r * r
