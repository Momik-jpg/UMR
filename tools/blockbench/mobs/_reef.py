"""Builder for the UMR reef fish species (reef_<species>.py): one model per named vanilla tropical fish.

Vanilla names 22 of its tropical fish looks (Clownfish, Blue Tang, Moorish Idol, ...). They make up most
natural spawns, so UMR gives each of them its own body and its true colours instead of the two generic
shapes. Every other look keeps the tinted pattern models (living_tropical_fish{,_large}).

A species is described by profile functions instead of hand-placed cubes:

* ``top(z)`` / ``bottom(z)``: the outline seen from the side, ``width(z)``: the thickness (reef fish are
  flat). The body is built from one-pixel columns, merged where they match, each a core plus a narrower
  cap so the cross-section is rounded and the back has a ridge.
* the dorsal and anal fin are cut-out planes whose height follows ``dorsal(z)`` / ``anal(z)`` above /
  below the outline; the tail fin has a kind (round, square, fork, lunate, fan, lyre).
* ``paint(part, p, n, u, v)`` returns the colour of a texel (u: 0 snout .. 1 tail root, v: 0 belly ..
  1 back); the builder adds light from above, darker seams, fin rays and rims, and the shared UMR fish
  eye (_fish.eye_pixel). No mouth is painted (Momik 2026-12-11): the snout's shape shows it.

All species share the bone names and clips of living_tropical_fish (animation_prefix), so the entity keeps
one animation set whatever it looks like.
"""
from __future__ import annotations

import math
from typing import Callable

from surface import hexc, surface_material
from umr_mob import Bone, box, mirror, to_geo_hd
from mobs import _fish, _soft, _tropical


def half_px(v: float) -> float:
    return math.floor(v * 2 + 0.5) / 2


def lerp_profile(points: list[tuple[float, float]]) -> Callable[[float], float]:
    """Piecewise linear function through (z, value) points (clamped at the ends)."""
    pts = sorted(points)

    def f(z: float) -> float:
        if z <= pts[0][0]:
            return pts[0][1]
        for (z0, a), (z1, b) in zip(pts, pts[1:]):
            if z <= z1:
                return a + (b - a) * (z - z0) / (z1 - z0)
        return pts[-1][1]
    return f


def _shade(h: str, k: float) -> tuple[int, int, int, int]:
    r, g, b, a = hexc(h)
    return (max(0, min(255, round(r * k))), max(0, min(255, round(g * k))), max(0, min(255, round(b * k))), a)


def _countershade(rgba, v: float):
    """Real reef fish are countershaded: a darker, cooler back, a lit upper flank and a pale belly. The
    steps sit on the texel grid, so they read as painted bands and not as a blur."""
    if v >= 0.84:
        return _fish.colour(rgba, light=0.9, cool=0.12)
    if v >= 0.7:
        return _fish.colour(rgba, light=0.95, cool=0.06)
    if v >= 0.5:
        return _fish.colour(rgba, light=1.09)
    if v < 0.22:
        m = 0.42 if v < 0.11 else 0.2
        r, g, b, a = rgba
        return (round(r + (246 - r) * m), round(g + (236 - g) * m), round(b + (216 - b) * m), a)
    return rgba


class Species:
    def __init__(self, sid: str, *, name: str, name_de: str, summary: str,
                 snout: float, tail_root: float, head_end: float, body_end: float, back_end: float,
                 top, bottom, width, dorsal=None, dorsal_span=(0, 0), anal=None, anal_span=(0, 0),
                 tail_kind: str = "round", tail_len: float = 4, tail_height: float = 7, tail_root_half: float = 1.0,
                 eye: tuple[float, float] = (5, -5), ring: str = "#d8b24a",
                 pectoral: tuple[float, float] = (3, 2), pelvic: tuple[float, float] = (2, 3),
                 paint: Callable = None, fin_paint: Callable = None, swim: tuple[float, float, float] = (1.3, 0.48, 22),
                 scale: float = 0.45, min_contrast: int = 40, eye_size: float = 1.5, extras: Callable = None):
        self.sid, self.name, self.name_de, self.summary = sid, name, name_de, summary
        self.snout, self.tail_root = snout, tail_root
        self.head_end, self.body_end, self.back_end = head_end, body_end, back_end
        self._top, self._bottom, self._width = top, bottom, width
        self.dorsal, self.dorsal_span, self.anal, self.anal_span = dorsal, dorsal_span, anal, anal_span
        self.tail_kind, self.tail_len, self.tail_height, self.tail_root_half = tail_kind, tail_len, tail_height, tail_root_half
        self.eye, self.ring = eye, ring
        self.pectoral, self.pelvic = pectoral, pelvic
        self.paint_fn, self.fin_paint_fn = paint, fin_paint
        self.swim, self.scale, self.min_contrast = swim, scale, min_contrast
        self.eye_size = eye_size  # 1.5 px: a real reef fish eye, about a quarter of the head height
        # extras(species) -> [(Bone, colour, paired)]: the species' own features (goatfish barbels,
        # blenny cirri); a paired bone is named *_left and gets its mirror
        self.extras = extras
        self._extra_col = {}

    # ---------------------------------------------------------------- outline (rounded to whole pixels)
    def _raw_col(self, z: float) -> tuple[float, float, float]:
        """Outline rounded to half pixels: smoother silhouettes than whole-pixel steps."""
        zc = math.floor(z) + 0.5
        b, t = half_px(self._bottom(zc)), half_px(self._top(zc))
        if t - b < 1:
            t = b + 1
        return b, t, max(1.0, half_px(self._width(zc)))

    def _eye_columns(self) -> list[float]:
        ez, h = self.eye[1], self.eye_size / 2
        return [z + 0.5 for z in range(math.floor(ez - h), math.ceil(ez + h))]

    def col(self, z: float) -> tuple[int, int, int]:
        """(bottom, top, width) of the one-pixel column that contains z. The columns under the eye share
        one width, so the eye lies flat on the head (Momik 2026-12-11: nothing may float)."""
        b, t, w = self._raw_col(z)
        if any(math.floor(z) + 0.5 == c for c in self._eye_columns()):
            w = max(self._raw_col(c)[2] for c in self._eye_columns())
        return b, t, w

    def eye_box(self) -> tuple[float, float, float]:
        """(centre y, centre z, head half width) of the eye, inside the full-width core of the head."""
        ey, ez = self.eye
        cols = [self._raw_col(c) for c in self._eye_columns()]
        # the columns under the eye have no narrower cap (see _columns), so the full flank carries it
        top = min(c[1] for c in cols) - 0.5
        bottom = max(c[0] for c in cols) + 0.5
        h = self.eye_size / 2
        ey = max(bottom + h, min(ey, top - h))
        return ey, ez, self.col(ez)[2] / 2

    @property
    def mid(self) -> float:
        b, t, _ = self.col(self.body_end - 0.5)
        return (b + t) / 2

    def uv(self, p) -> tuple[float, float]:
        x, y, z = p
        b, t, _ = self.col(min(max(z, self.snout), self.tail_root - 0.01))
        return (z - self.snout) / (self.tail_root - self.snout), (y - b) / max(1, t - b)

    # ---------------------------------------------------------------- bones
    def _columns(self, z0: float, z1: float) -> list:
        cubes, run = [], None
        z = z0
        eye_cols = self._eye_columns()
        while z < z1 - 1e-6:
            # columns under the eye are full-width boxes (no rounded cap): the flat eye needs flank behind it
            key = self.col(z) + ((math.floor(z) + 0.5) in eye_cols,)
            if run and run[2] == key:
                run[1] = z + 1
            else:
                if run:
                    cubes += self._column_cubes(*run)
                run = [z, z + 1, key]
            z += 1
        if run:
            cubes += self._column_cubes(*run)
        return cubes

    @staticmethod
    def _column_cubes(z0, z1, key):
        b, t, w, flat = key
        length = round(z1 - z0)
        if t - b >= 3 and w >= 2 and not flat:
            return [box(-w / 2, b + 1, z0, w, t - b - 2, length), box(-(w - 1) / 2, b, z0, w - 1, t - b, length)]
        return [box(-w / 2, b, z0, w, t - b, length)]

    def _plug(self, z: float, into: int) -> list:
        """A core that reaches one pixel into the neighbouring segment, so a joint never opens a slit
        when the fish bends."""
        a, b = self.col(z - 0.5), self.col(z + 0.5)
        lo, hi, w = max(a[0], b[0]) + 0.5, min(a[1], b[1]) - 0.5, min(a[2], b[2])
        if hi - lo < 1:
            return []
        w = w - 0.5 if w >= 1.5 else w
        return [box(-w / 2, lo, z if into > 0 else z - 1, w, hi - lo, 1)]

    def bones(self) -> list[Bone]:
        mid = self.mid
        ez_y, ez_z, ex = self.eye_box()
        pw = self.col(self.head_end + 0.5)[2] / 2  # the pectoral fin sits on the flank where it starts
        tb = self.tail_height
        plug = self._plug
        left = [
            # the eye is a flat plane on the flank, never a block that stands off the head
            Bone("eye_left", "head", (ex, ez_y, ez_z), cubes=[box(ex + 0.02, ez_y - self.eye_size / 2, ez_z - self.eye_size / 2, 0, self.eye_size, self.eye_size)]),
            Bone("fin_pectoral_left", "body", (pw, mid - 0.5, self.head_end + 0.5), rotation=(0, -30, 30),
                 cubes=[box(pw, mid - 0.5, self.head_end + 0.5, round(self.pectoral[0]), 0, round(self.pectoral[1]))]),
        ]
        bb, _, _ = self.col(self.head_end + 1)
        pel_len, pel_depth = self.pelvic
        pel_depth = min(pel_depth, 1.2)  # short and swept back: deeper ones dangle like legs
        pel_len = max(pel_len, 2.5)
        if pel_depth > 0:
            left.append(Bone("fin_pelvic_left", "body", (0.6, bb + 0.5, self.head_end + 0.5), rotation=(0, 0, 10),
                             cubes=[box(0.6, bb + 0.5 - round(pel_depth), self.head_end, 0, round(pel_depth), round(pel_len))]))
        bones = [
            Bone("root", None, (0, mid, 0)),
            Bone("body", "root", (0, mid, self.head_end), cubes=self._columns(self.head_end, self.body_end)),
            Bone("head", "body", (0, mid, self.head_end), cubes=self._columns(self.snout, self.head_end) + plug(self.head_end, 1)),
            Bone("body_back", "body", (0, mid, self.body_end), cubes=self._columns(self.body_end, self.back_end) + plug(self.body_end, -1)),
            Bone("peduncle", "body_back", (0, mid, self.back_end), cubes=self._columns(self.back_end, self.tail_root) + plug(self.back_end, -1)),
            Bone("tail", "peduncle", (0, mid, self.tail_root),
                 cubes=[box(0, mid - tb / 2, self.tail_root, 0, round(tb), round(self.tail_len))]),
        ]
        if self.dorsal:
            z0, z1 = self.dorsal_span
            lo = min(self.col(z)[1] for z in range(math.floor(z0), math.ceil(z1)))
            hi = max(self.col(z)[1] + self._dh(z + 0.5) for z in range(math.floor(z0), math.ceil(z1)))
            bones.append(Bone("fin_dorsal", "body", (0, lo, z0),
                              cubes=[box(0, lo - 0.5, z0, 0, math.ceil(hi - lo + 0.5), round(z1 - z0))]))
        if self.anal:
            z0, z1 = self.anal_span
            hi = max(self.col(z)[0] for z in range(math.floor(z0), math.ceil(z1)))
            lo = min(self.col(z)[0] - self.anal(z + 0.5) for z in range(math.floor(z0), math.ceil(z1)))
            bones.append(Bone("fin_anal", "body_back", (0, hi, z0),
                              cubes=[box(0, math.floor(lo), z0, 0, math.ceil(hi + 0.5 - math.floor(lo)), round(z1 - z0))]))
        own, own_paired = [], []
        for bone, colour, paired in (self.extras(self) if self.extras else []):
            (own_paired if paired else own).append(bone)
            self._extra_col[bone.name] = colour
            if paired:
                self._extra_col[bone.name.replace("_left", "_right")] = colour
        return bones + own + left + mirror(left) + own_paired + mirror(own_paired)

    def _dh(self, z: float) -> float:
        h = self.dorsal(z)
        return h[1] if isinstance(h, tuple) else h

    # ---------------------------------------------------------------- fin outlines: 0 base .. 1 edge, None = cut out
    def fin_t(self, bone: str, p) -> float | None:
        x, y, z = p
        mid = self.mid
        if bone == "tail":
            d = (z - self.tail_root) / self.tail_len
            dy = abs(y - mid) / (self.tail_height / 2)
            half = self.tail_root_half / (self.tail_height / 2)
            k = self.tail_kind
            spread = half + (1 - half) * min(1.0, d * (1.6 if k in ("fork", "lunate", "lyre") else 1.25))
            if dy > spread:
                return None
            if k == "round":
                rear = 1 - 0.35 * dy * dy
            elif k == "square":
                rear = 1.0
            elif k == "fork":
                rear = 0.55 + 0.45 * dy
            elif k == "lunate":
                rear = 0.35 + 0.65 * dy ** 0.7
            elif k == "lyre":
                rear = 0.3 + 0.7 * dy ** 1.6
            else:  # fan: a big flowing veil
                rear = 1 - 0.15 * dy
            if d > rear:
                return None
            return max(d / max(0.2, rear), dy / max(0.2, spread))
        if bone == "fin_dorsal" and self.dorsal:
            base = self.col(z)[1]
            h = self.dorsal(z)
            lo, h = (h if isinstance(h, tuple) else (0.0, h))
            if h <= 0.2 or y > base + h or y < base + lo:
                return None
            return max(0.0, (y - base) / h)
        if bone == "fin_anal" and self.anal:
            base = self.col(z)[0]
            h = self.anal(z)
            if h <= 0.2 or y < base - h:
                return None
            return max(0.0, (base - y) / h)
        if bone.startswith("fin_pectoral"):
            far = abs(x) - self.col(self.head_end + 0.5)[2] / 2
            zz = z - (self.head_end + 0.5)
            limit = self.pectoral[0] * (1 - 0.45 * zz / max(1, self.pectoral[1]))
            return None if far > limit else far / max(0.3, limit)
        if bone.startswith("fin_pelvic"):
            bb, _, _ = self.col(self.head_end + 1)
            return _tropical.swept_fin(y, z, top=bb + 0.5, z0=self.head_end, depth=min(self.pelvic[1], 1.2),
                                       length=max(self.pelvic[0], 2.5), width=1.2)
        return None

    # ---------------------------------------------------------------- painting
    def material(self):
        ey, ez, _ = self.eye_box()

        def fn(bone, p, n):
            x, y, z = p
            if bone in self._extra_col:
                c = self._extra_col[bone]
                return _shade(c, 1.06 if n[1] > 0 else 0.8 if n[1] < 0 or n[2] != 0 else 1.0)
            if bone.startswith("eye"):
                if n[0] != 0:
                    es = self.eye_size
                    c = _fish.eye_pixel((z - (ez - es / 2)) / es, ((ey + es / 2) - y) / es, skin="", ring=self.ring)
                    if c:
                        return hexc(c)
                u, v = self.uv(p)
                return _shade(self.paint_fn("body", p, n, u, v), 0.95)
            if bone.startswith(("fin_", "tail")):
                flat = 1 if bone.startswith("fin_pectoral") else 0
                t = self.fin_t(bone, p) if n[flat] != 0 else None  # a fin is one plane: its rim has no faces
                if t is None:
                    return None
                part = "fin_pectoral" if bone.startswith("fin_pectoral") else "fin_pelvic" if bone.startswith("fin_pelvic") else bone
                paired = part in ("fin_pectoral", "fin_pelvic")
                if paired:
                    t = min(t, 0.5)  # small paired fins: no dark rim, which would read as loose specks
                c = (self.fin_paint_fn or self.paint_fn)(part, p, n, t, (z - self.snout) / (self.tail_root - self.snout))
                ray = math.floor((y if bone == "tail" else z) * 2 + 1e-4) % 2 == 0
                k = 0.9 if ray else 1.04
                if t > 0.85:
                    k *= 0.82
                elif t < 0.2 and not paired:
                    k *= 0.86  # the fin grows out of the body: a shaded root
                return _fish.colour(_shade(c, k), saturation=1.12)
            u, v = self.uv(p)
            c = self.paint_fn("body", p, n, u, v)
            if n[1] > 0:
                k = 1.06
            elif n[1] < 0:
                k = 0.78
            elif n[2] > 0:
                k = 0.8
            elif n[2] < 0:
                k = 0.95
            else:
                k = 0.9 if v < 0.18 else 1.04 if v > 0.82 else 1.0
            if n[0] != 0 and z > self.head_end and 0.2 < v < 0.86:
                k *= _fish.scale_row(z, y)
            elif n[0] != 0 and 0.18 < v < 0.76:
                # the gill cover: a curved shaded edge with a lit rim in front of it
                edge = self.head_end - 0.5 - (0.5 if v > 0.6 or v < 0.32 else 0.0)
                gap = tx(z) - tx(edge)
                k *= 0.74 if gap == 0 else 1.1 if gap == -1 else 1.0
            lit = _fish.colour(_shade(c, k), saturation=1.12)
            return _countershade(lit, v if n[1] == 0 else (1.0 if n[1] > 0 else 0.0))
        return surface_material(fn)

    def eye_density(self) -> dict:
        """The eye keeps its 6 x 6 texels whatever its size."""
        d = round(6 / self.eye_size)
        return {f"eye_{side}:{f}": d for side in ("left", "right") for f in ("west", "east", "north", "south", "up", "down")}

    def spec(self) -> dict:
        bones = self.bones

        def post_geo(geo: dict) -> None:
            desc = geo["minecraft:geometry"][0]["description"]
            geo.clear()
            geo.update(to_geo_hd(bones(), desc["identifier"], density=2, bounds=(1.2, 1.2),
                                 sizes=(64, 128, 256), face_density=self.eye_density()))
            _soft.pad_rects(geo, planes=False)

        return {
            "name": self.name, "name_de": self.name_de, "faction": "Living", "summary": self.summary,
            "abilities": ["Riff-Lotse", "Putzerfisch", "Bunte Schuppen"], "sounds": [],
            "bones": bones, "clips": lambda: _own_bones(_tropical.clips(*self.swim), bones()), "scale": self.scale,
            "bounds": (1.2, 1.2), "contact_shadow": {"radius": 2.0},
            "fix_zfight": False,  # overlapping faces carry the same colour; shrinking them would open slits
            "density": 1, "post_geo": post_geo, "details": _soft.fill_borders, "animation_prefix": "living_tropical_fish",
            "min_contrast": (self.min_contrast, "natural one-colour reef fish (e.g. yellow or black tang); the look is its true colour"),
            "materials": [("*", self.material())],
            "triggers": ["guide", "nibble"],
        }


# ---------------------------------------------------------------- species features (extras)
def barbels(colour: str = "#f2e4a4", length: float = 2.5):
    """Goatfish: two sensory barbels hang from the chin and point forward."""
    def f(sp):
        b, _, _ = sp.col(sp.snout + 1.5)
        z = sp.snout + 1
        return [(Bone("barbel_left", "head", (0.5, b, z), rotation=(-25, 0, 0),
                      cubes=[box(0.5, b - length, z - 0.5, 0, length, 1)]), colour, True)]
    return f


def cirri(colour: str):
    """Blennies: a small fringed tentacle (cirrus) stands above each eye."""
    def f(sp):
        ez = sp.eye[1]
        _, t, w = sp.col(ez)
        x = min(w / 2 - 0.5, 1.0)
        return [(Bone("cirrus_left", "head", (x, t, ez), rotation=(15, 0, 0),
                      cubes=[box(x, t - 0.5, ez - 0.5, 0, 2, 1)]), colour, True)]
    return f


# ---------------------------------------------------------------- shared body plans (outline helpers)
def _own_bones(clips: dict, bones) -> dict:
    """The shared tropical-fish clips also move bones the reef species do not have (gill_cover)."""
    names = {b.name for b in bones}
    for c in clips.values():
        c["bones"] = {k: v for k, v in c.get("bones", {}).items() if k in names}
    return clips


def oval(z0: float, z1: float, y_mid: float, half: float, *, snout_drop: float = 0.0, peduncle: float = 1.0):
    """Top and bottom of a classic oval fish from snout z0 to tail root z1."""
    def floor_(u):  # the peduncle keeps its height, the snout tip narrows to about 1 px
        return peduncle if u > 0.5 else 0.45

    def top(z):
        u = (z - z0) / (z1 - z0)
        s = math.sin(math.pi * min(1.0, max(0.0, u)) ** 0.85)
        return y_mid + max(floor_(u), half * s) - snout_drop * max(0.0, 0.25 - u) * 4

    def bottom(z):
        u = (z - z0) / (z1 - z0)
        s = math.sin(math.pi * min(1.0, max(0.0, u)) ** 0.8)
        return y_mid - max(floor_(u), half * 0.9 * s)
    return top, bottom


def disc(z0: float, z1: float, y_mid: float, half: float, *, snout: float = 2.0, peduncle: float = 1.0):
    """Tall round body (tangs, angelfish, butterflyfish) whose forehead slopes smoothly into a narrow,
    slightly low snout of about ``snout`` px (no tube stuck on a round body)."""
    zs = z0 + snout

    def body(z):
        u = (z - zs) / (z1 - zs)
        return max(peduncle, half * math.sqrt(max(0.0, 1 - (2 * u - 0.85) ** 2 / 1.25)))

    blend = snout + 2.5  # the forehead and the throat slope over this many px

    def ease(z):
        k = min(1.0, max(0.0, (z - z0) / blend))
        return k * k * (3 - 2 * k)

    def top(z):
        tip = y_mid + 0.3
        return tip + (y_mid + body(max(z, zs)) - tip) * ease(z)

    def bottom(z):
        tip = y_mid - 0.7
        return tip + (y_mid - body(max(z, zs)) * 0.95 - tip) * ease(z)

    return top, bottom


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
