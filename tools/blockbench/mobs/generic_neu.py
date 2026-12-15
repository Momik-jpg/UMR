"""Generic clean-sheet rebuild (2026-12-15) for the remaining GeckoLib mobs and the bosses: spider,
allay, octopus, giant squids, soul endermite, Living Boss, witch boss, void reaper and the reef
species. The current mob's rig (bone names, pivots, rest rotations, built geo) stays so its clips
play unchanged; cubes and texture are redone per style.

Each cube keeps its slot; its colour family is the average colour of the old cube's faces (so a
red cape stays a red cape), but every texel is repainted with new rules:
A naturgetreu: each larger cube gets a tapered second cube on its far end (shaped silhouette);
  three-step material ramp, lit top edge, darker bottom row, clustered 2 x 2 wear, eyes with lid
  shadow and a glint.
B Minecraft-Stil: every cube snapped to whole pixels; flat top / side / bottom tones and the
  vanilla 2 x 2 eye.
C Charakter: cubes a fifth bigger around their bone pivot, warmer and more saturated colours, a
  soft top-to-bottom gradient and big shiny eyes.
Fin, wing and hair planes keep their old cut-out outline (alpha only) in every style.
"""
from __future__ import annotations

import colorsys
import importlib
import json
import math
from pathlib import Path

from mobs._neu import fix_zfight
from surface import hash01, hexc, surface_material
from umr_mob import Bone, box

D = 2
ROOT = Path(__file__).resolve().parents[3]


def _sn(v: float) -> float:
    return round(v * 2) / 2


_EM = ROOT / "src" / "main" / "mobs" / "endermite" / "resources" / "assets" / "usless_mobs"
_VAN = ROOT / "tools" / "blockbench" / "mobs" / "vanilla_geo"
_TEX = ROOT / "src" / "main" / "resources" / "assets" / "usless_mobs" / "textures" / "entity"
# Mobs without a Blockbench generator: (geo, texture, animation file or None, animation prefix).
EXTERNAL = {
    "corrupted_silverfish": (_EM / "geo" / "silverfish_v07.geo.json", _EM / "textures" / "entity" / "silverfish_v06.png",
                             _EM / "animations" / "silverfish_v08.animation.json", "corrupted_silverfish"),
    "silverfish_queen": (_EM / "geo" / "silverfish_v07.geo.json", _EM / "textures" / "entity" / "silverfish_queen.png",
                         _EM / "animations" / "silverfish_v08.animation.json", "corrupted_silverfish"),
    "witch_hound": (_VAN / "wolf.geo.json", _TEX / "witch_hound.png", None, "witch_hound"),
    "witch_decoy": (_VAN / "rabbit.geo.json", _TEX / "witch_decoy.png", None, "witch_decoy"),
    "root_spirit": (_VAN / "vex.geo.json", _TEX / "root_spirit.png", None, "root_spirit"),
}


def _load(mob):
    from PIL import Image
    if mob in EXTERNAL:
        g, t = EXTERNAL[mob][:2]
        return json.loads(Path(g).read_text())["minecraft:geometry"][0], Image.open(t).convert("RGBA")
    d = ROOT / "Modelle" / "Blockbench" / mob
    geo = json.loads((d / f"{mob}.geo.json").read_text())["minecraft:geometry"][0]
    im = Image.open(d / f"{mob}.png").convert("RGBA")
    return geo, im


def _bn(name):
    """Bone names must be snake_case; the silverfish rig uses _-1 for its left side."""
    return name.replace("_-1", "_n1") if name else name


def _external_clips(mob):
    anim, prefix = EXTERNAL[mob][2], EXTERNAL[mob][3]
    if anim:
        a = json.loads(Path(anim).read_text())["animations"]
        return lambda: {k.rsplit(".", 1)[1]: json.loads(json.dumps(v).replace("_-1\"", "_n1\""))
                        for k, v in a.items()}
    from umr_mob import clip, kf
    root = Src(mob).geo["bones"][0]["name"]
    return lambda: {"idle": clip(2.0, {root: {"position": kf({0: [0, 0, 0], 1.0: [0, 0.3, 0], 2.0: [0, 0, 0]})}}, True)}


def _rects(c, W, H):
    """Face -> (u, v, w, h) in texture pixels for per-face or box UVs."""
    sx, sy, sz = c["size"]
    if isinstance(c.get("uv"), dict):
        return {f: (*v["uv"], *v["uv_size"]) for f, v in c["uv"].items()}
    u, v = c.get("uv", [0, 0])
    w, h, d = math.floor(sx), math.floor(sy), math.floor(sz)
    return {"east": (u, v + d, d, h), "north": (u + d, v + d, w, h), "west": (u + d + w, v + d, d, h),
            "south": (u + 2 * d + w, v + d, w, h), "up": (u + d, v, w, d), "down": (u + d + w, v, w, d)}


class Src:
    """The old mob: geo bones, per-cube average colour and per-cube face rects for plane alpha."""
    _cache: dict = {}

    def __new__(cls, mob):
        if mob not in cls._cache:
            o = super().__new__(cls)
            o.init(mob)
            cls._cache[mob] = o
        return cls._cache[mob]

    def init(self, mob):
        self.geo, self.im = _load(mob)
        self.px = self.im.load()
        self.W, self.H = self.im.size
        tw = self.geo["description"]["texture_width"]
        self.k = self.W / tw
        self.col, self.rects = {}, {}
        for b in self.geo["bones"]:
            for i, c in enumerate(b.get("cubes", [])):
                rs = _rects(c, tw, tw)
                self.rects[(b["name"], i)] = rs
                acc, n = [0, 0, 0], 0
                for f in ("north", "up", "east", "west", "south"):
                    if f not in rs:
                        continue
                    u, v, w, h = rs[f]
                    for yy in range(int(min(v, v + h) * self.k), int(max(v, v + h) * self.k)):
                        for xx in range(int(min(u, u + w) * self.k), int(max(u, u + w) * self.k)):
                            if 0 <= xx < self.W and 0 <= yy < self.H:
                                p = self.px[xx, yy]
                                if p[3] > 128:
                                    acc = [acc[j] + p[j] for j in range(3)]
                                    n += 1
                self.col[(b["name"], i)] = tuple(a / n for a in acc) if n else (128, 128, 128)

    def sample(self, key, face, s, t):
        r = self.rects.get(key, {}).get(face)
        if not r:
            return None
        u, v, w, h = r
        xx, yy = int((u + s * w) * self.k), int((v + t * h) * self.k)
        if not (0 <= xx < self.W and 0 <= yy < self.H):
            return None
        p = self.px[xx, yy]
        return p if p[3] > 128 else None

    def alpha(self, key, face, s, t):
        r = self.rects.get(key, {}).get(face)
        if not r:
            return True
        u, v, w, h = r
        xx, yy = int((u + s * w) * self.k), int((v + t * h) * self.k)
        xx, yy = min(self.W - 1, max(0, xx)), min(self.H - 1, max(0, yy))
        return self.px[xx, yy][3] > 128


LIMB = ("leg", "paw", "foot", "haunch", "thigh", "arm", "tibia", "shin", "hand")
# style -> (head scale, limb scale (width, length, width))
PROPORTIONS = {"a": (1.0, (1.0, 1.12, 1.0)), "b": (1.2, (1.25, 0.9, 1.25)), "c": (1.35, (1.2, 0.8, 1.2))}


def _families(geo):
    """Head family and limb chains: bone -> (family root pivot, kind)."""
    bones_ = geo["bones"]
    kids = {}
    for bb in bones_:
        kids.setdefault(bb.get("parent"), []).append(bb["name"])
    byname = {bb["name"]: bb for bb in bones_}
    fam = {}

    def take(root, kind):
        piv = tuple(byname[root].get("pivot", [0, 0, 0]))
        todo = [root]
        while todo:
            n = todo.pop()
            if n in fam:
                continue
            fam[n] = (piv, kind)
            todo += kids.get(n, [])
    hb = next((bb for bb in bones_ if bb["name"] in ("head", "real_head", "skull") and bb.get("cubes")), None)
    if hb:
        take(hb["name"], "head")
    for bb in bones_:
        nm = bb["name"]
        par = bb.get("parent")
        if nm not in fam and any(k in nm for k in LIMB) and not (par and any(k in par for k in LIMB)):
            take(nm, "limb")
    return fam


def bones(mob: str, style: str = "a"):
    """The current model, re-proportioned per style: every cube and texel of now stays (details are
    kept), but A has a smaller head and longer legs (natural), B snaps to whole pixels with a slightly
    bigger head (Minecraft), C has a big head and short, sturdy legs (character)."""
    src = Src(mob)
    out, origin = [], {}
    fam = _families(src.geo)
    hs, ls = PROPORTIONS[style]

    def tf(name, q):
        if name not in fam:
            return tuple(q)
        r, kind = fam[name]
        k = (hs, hs, hs) if kind == "head" else ls
        return tuple(r[j] + (q[j] - r[j]) * k[j] for j in range(3))

    def kof(name):
        if name not in fam:
            return (1, 1, 1)
        return (hs, hs, hs) if fam[name][1] == "head" else ls
    # ground: the lowest point of the limbs before and after
    lo_old = lo_new = None
    for b in src.geo["bones"]:
        if b["name"] in fam and fam[b["name"]][1] == "limb":
            for c in b.get("cubes", []):
                y0 = c["origin"][1]
                y1 = tf(b["name"], c["origin"])[1]
                lo_old = y0 if lo_old is None else min(lo_old, y0)
                lo_new = y1 if lo_new is None else min(lo_new, y1)
    dy = (lo_old - lo_new) if lo_old is not None else 0.0
    sn = (lambda v: round(v)) if style == "b" else _sn
    for b in src.geo["bones"]:
        nm = b["name"]
        piv = list(tf(nm, b.get("pivot", [0, 0, 0])))
        piv[1] += dy
        rot = tuple(b.get("rotation", [0, 0, 0]))
        k = kof(nm)
        cubes = []
        for i, c in enumerate(b.get("cubes", [])):
            (ox, oy, oz), (sx, sy, sz) = c["origin"], c["size"]
            size = (sx, sy, sz)
            cen = tf(nm, [ox + sx / 2, oy + sy / 2, oz + sz / 2])
            s = [0 if v < 0.01 else max(1, sn(v * k[j])) for j, v in enumerate(size)]
            o = [sn(cen[j] - s[j] / 2 + (dy if j == 1 else 0)) for j in range(3)]
            if min(size) < 0.01 and k != (1, 1, 1):          # eye/fin planes stay in front of the grown cube
                ax = [j for j in range(3) if s[j] == 0][0]
                o[ax] = round(cen[ax] + (dy if ax == 1 else 0), 3)
            inf = c.get("inflate", 0)
            cubes.append(box(*o, *s, inflate=inf) if inf else box(*o, *s))
            origin[(_bn(nm), len(cubes) - 1)] = i
        out.append(Bone(_bn(nm), _bn(b.get("parent")), tuple(piv), rotation=rot, cubes=cubes))
    _ORIGIN[(mob, style)] = {(k2[0].replace("_n1", "_-1") if mob in EXTERNAL else k2[0], k2[1]): v
                             for k2, v in origin.items()}
    return fix_zfight(out)


_ORIGIN: dict = {}
_TAPER: set = set()
_BOX: dict = {}


def _cube(key, bone, p):
    if key not in _BOX:
        _BOX[key] = {b.name: [(c[0], tuple(c[0][i] + c[1][i] for i in range(3)), j) for j, c in enumerate(b.cubes)]
                     for b in bones(*key)}
    best = None
    for lo, hi, j in _BOX[key][bone]:
        if all(lo[i] - 1e-4 <= p[i] <= hi[i] + 1e-4 for i in range(3)):
            vol = (hi[0] - lo[0] + 0.01) * (hi[1] - lo[1] + 0.01) * (hi[2] - lo[2] + 0.01)
            if best is None or vol < best[3]:
                best = (lo, hi, j, vol)
    if best is None:
        lo, hi, j = _BOX[key][bone][0]
        return lo, hi, j
    return best[:3]


def _f(v):
    return math.floor(v * D + 1e-6)


def _hex(rgb):
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(round(c)))) for c in rgb)


class Painter:
    def __init__(self, mob, style, eyes=True):
        self.m, self.s, self.src, self.eyes = mob, style, Src(mob), eyes
        heads = [b for b in self.src.geo["bones"] if b["name"] in ("head", "skull") and b.get("cubes")]
        self.head = heads[0]["name"] if heads else None
        self.faces = {b["name"] for b in self.src.geo["bones"]
                      if b["name"] in ("head", "skull", "jaw", "face", "snout", "real_head")}
        self.face_has_marks = False
        self._fm = {}
        if self.head:
            hb = heads[0]
            for i, c in enumerate(hb["cubes"]):
                r = self.src.rects.get((hb["name"], i), {}).get("north")
                if not r:
                    continue
                avg = self.src.col[(hb["name"], i)]
                u, v, w, h = r
                for yy in range(int(min(v, v + h) * self.src.k), int(max(v, v + h) * self.src.k)):
                    for xx in range(int(min(u, u + w) * self.src.k), int(max(u, u + w) * self.src.k)):
                        if 0 <= xx < self.src.W and 0 <= yy < self.src.H:
                            q = self.src.px[xx, yy]
                            if q[3] > 128 and abs(self._lum(q) - self._lum(avg)) >= 70:
                                self.face_has_marks = True

    def face_st(self, n, p, lo, hi, size):
        x, y, z = p
        e = 1e-6
        if n[2] < 0:
            return "north", (hi[0] - x) / (size[0] + e), (hi[1] - y) / (size[1] + e)
        if n[2] > 0:
            return "south", (x - lo[0]) / (size[0] + e), (hi[1] - y) / (size[1] + e)
        if n[0] > 0:
            return "east", (z - lo[2]) / (size[2] + e), (hi[1] - y) / (size[1] + e)
        if n[0] < 0:
            return "west", (hi[2] - z) / (size[2] + e), (hi[1] - y) / (size[1] + e)
        if n[1] > 0:
            return "up", (hi[0] - x) / (size[0] + e), (z - lo[2]) / (size[2] + e)
        return "down", (hi[0] - x) / (size[0] + e), (z - lo[2]) / (size[2] + e)

    def face_median(self, key, f):
        ck = (key, f)
        if ck not in self._fm:
            r = self.src.rects.get(key, {}).get(f)
            ls = []
            if r:
                u, v, w, h = r
                k = self.src.k
                for yy in range(int(min(v, v + h) * k), int(max(v, v + h) * k)):
                    for xx in range(int(min(u, u + w) * k), int(max(u, u + w) * k)):
                        if 0 <= xx < self.src.W and 0 <= yy < self.src.H and self.src.px[xx, yy][3] > 128:
                            ls.append(self._lum(self.src.px[xx, yy]))
            ls.sort()
            self._fm[ck] = ls[len(ls) // 2] if ls else 128
        return self._fm[ck]

    @staticmethod
    def _lum(c):
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]

    def feature(self, key, n, p, lo, hi, size):
        """Markings of the old mob (eyes, stripes, glow spots, mouth) that differ strongly from the
        cube's own colour family are kept in place, re-toned per style; the rest is repainted."""
        f, s, t = self.face_st(n, p, lo, hi, size)
        old = self.src.sample(key, f, min(0.999, max(0, s)), min(0.999, max(0, t)))
        if old is None:
            return None
        avg = self.src.col.get(key, (128, 128, 128))
        dl = abs(self._lum(old) - self._lum(avg))
        if key[0] in self.faces:                           # faces: compare with the face's own median
            dl = max(dl, 70 / 30 * abs(self._lum(old) - self.face_median(key, f)))
        h1 = colorsys.rgb_to_hls(*(c / 255 for c in old[:3]))
        h2 = colorsys.rgb_to_hls(*(c / 255 for c in avg))
        dh = min(abs(h1[0] - h2[0]), 1 - abs(h1[0] - h2[0]))
        if dl < 70 and not (dh > 0.12 and h1[2] > 0.35 and h1[1] > 0.15):
            return None
        rgb = old[:3]
        if self.s == "b":
            rgb = tuple(round(c / 32) * 32 for c in rgb)
        elif self.s == "c":
            hh, ll, ss = h1
            rgb = tuple(c * 255 for c in colorsys.hls_to_rgb(hh, min(0.92, ll * 1.06), min(1, ss * 1.2)))
        return _hex(rgb)

    def ramp(self, rgb, step):
        h, l, s = colorsys.rgb_to_hls(*(c / 255 for c in rgb))
        if self.s == "c":
            s, l = min(1, s * 1.25 + 0.05), min(0.85, l * 1.08 + 0.03)
        if self.s == "b":                                  # flatter: pull towards the middle tone
            l = 0.5 * l + 0.25
        l2 = max(0.03, min(0.95, l * (1.22, 1.0, 0.74, 0.5)[step] + (0.04 if step == 0 else 0)))
        h2 = (h + (-0.01, 0, 0.012, 0.02)[step]) % 1          # warm lights, cool shadows
        return _hex(tuple(c * 255 for c in colorsys.hls_to_rgb(h2, l2, s)))

    def face_key(self, n):
        if n[1] > 0:
            return "up"
        if n[1] < 0:
            return "down"
        if n[0] > 0:
            return "east"
        if n[0] < 0:
            return "west"
        return "north" if n[2] < 0 else "south"

    def eye(self, p, lo, hi):
        x, y, z = p
        w, h = hi[0] - lo[0], hi[1] - lo[1]
        if w < 4 or h < 3:
            return None
        cx, ey = (lo[0] + hi[0]) / 2, lo[1] + h * 0.62
        ex = w * 0.24
        r = {"a": 0.5, "b": 0.5, "c": 1.0}[self.s]
        for sx in (-1, 1):
            dx, dy = x - (cx + sx * ex), y - ey
            if abs(dx) < r * (2 if self.s == "a" else 2) and abs(dy) < r:
                if self.s == "c" and dy > 0 and dx * sx < 0:
                    return "#ffffff"
                if self.s == "a" and dy > 0 and abs(dx) < 0.5 and dx * sx < 0:
                    return "#f4efe4"
                return "#120c0a"
            if self.s == "a" and abs(dx) < 1.0 and r <= dy < r + 0.5:
                return "lid"
        return None

    def paint(self, bone, p, n):
        c = self._paint(bone, p, n)
        return hexc(c) if isinstance(c, str) else c

    def _paint(self, bone, p, n):
        lo, hi, j = _cube((self.m, self.s), bone, p)
        ob = bone.replace("_n1", "_-1") if self.m in EXTERNAL else bone
        oi = _ORIGIN[(self.m, self.s)].get((ob, j), 0)
        key = (ob, oi)
        rgb = self.src.col.get(key, (128, 128, 128))
        x, y, z = p
        size = [hi[i] - lo[i] for i in range(3)]
        if min(size) < 0.01:                               # plane: keep the old cut-out outline
            f = self.face_key(n)
            ax = [i for i in range(3) if size[i] < 0.01][0]
            if ax == 0:
                s, t = (z - lo[2]) / max(1e-6, size[2]), (hi[1] - y) / max(1e-6, size[1])
                f = "east" if "east" in self.src.rects.get(key, {}) else f
            elif ax == 1:
                s, t = (x - lo[0]) / max(1e-6, size[0]), (z - lo[2]) / max(1e-6, size[2])
                f = "up"
            else:
                s, t = (hi[0] - x) / max(1e-6, size[0]), (hi[1] - y) / max(1e-6, size[1])
                f = "north"
            if not self.src.alpha(key, f, min(0.999, s), min(0.999, t)):
                return None
            edge = not all(self.src.alpha(key, f, min(0.999, max(0, s + ds)), min(0.999, max(0, t + dt)))
                           for ds, dt in ((0.06, 0), (-0.06, 0), (0, 0.06), (0, -0.06)))
            own = self.src.sample(key, f, min(0.999, s), min(0.999, t))
            return self.refine(own[:3] if own else rgb, 0, edge=edge)
        taper = (self.m, self.s, ob, j) in _TAPER
        if not taper:                                      # cut-outs in solid cubes (open hood fronts) stay open
            f, fs, ft = self.face_st(n, p, lo, hi, size)
            if not self.src.alpha(key, f, min(0.999, max(0, fs)), min(0.999, max(0, ft))):
                return None
        f, fs, ft = self.face_st(n, p, lo, hi, size)
        if taper:                                          # the tapered end reuses the outer rim of its cube
            fs, ft = min(0.999, max(0, fs)), min(0.999, max(0, ft))
        own = self.src.sample(key, f, min(0.999, max(0, fs)), min(0.999, max(0, ft)))
        base = own[:3] if own else rgb
        rim = 0
        if n[1] == 0 and size[1] > 1.5:
            rim = 1 if y > hi[1] - 0.5 else -1 if y < lo[1] + 0.5 else 0
        return self.refine(base, rim)

    def refine(self, rgb, rim, edge=False):
        """Old texel kept; A adds a lit top rim and a darker bottom rim, B snaps to a small step
        palette, C is a touch more saturated and brighter."""
        h, l, sat = colorsys.rgb_to_hls(*(c / 255 for c in rgb))
        if self.s == "a":
            l = l * (1.10 if rim > 0 else 0.86 if rim < 0 else 1.0) + (0.02 if rim > 0 else 0)
            if edge:
                l *= 0.85
            sat *= 0.9                                     # natural: a touch calmer,
            h = (h + (-0.008 if l > 0.5 else 0.012)) % 1   # warm lights, cool shadows
        elif self.s == "b":
            l = round(l * 12) / 12
            sat = round(sat * 8) / 8
        else:
            sat = min(1, sat * 1.18 + 0.02)
            l = l * 1.04 + 0.01
            if rim > 0:
                l *= 1.06
        out = colorsys.hls_to_rgb(h, max(0, min(0.97, l)), max(0, min(1, sat)))
        return _hex(tuple(c * 255 for c in out))


def _cap_colours(mob, p):
    """Colours and contrast like now. At most as many colours as now (min 16, max 40 when now has
    <= 40): soft tints from shading and contact shadow otherwise add dozens of near-equal colours
    that read as mud. Texels the palette would change a lot (eyes, small marks) keep their colour.
    Then the luminance spread p5-p95 is stretched back to at least min(130, now)."""
    import numpy as np
    from PIL import Image
    lumw = np.array([0.2126, 0.7152, 0.0722])
    old = np.asarray(Src(mob).im.convert("RGBA")).astype(float)
    oop = old[..., 3] > 128
    n_old = len(np.unique(old[..., :3][oop], axis=0))
    ol = (old[..., :3][oop] * lumw).sum(-1)
    target = min(130.0, float(np.percentile(ol, 95) - np.percentile(ol, 5)))
    cap = max(16, min(n_old, 40)) if n_old <= 40 else n_old
    im = np.asarray(p.img.convert("RGBA")).astype(float)
    op = im[..., 3] > 128
    rgb = im[..., :3]
    if len(np.unique(rgb[op], axis=0)) > cap:
        q = np.asarray(p.img.convert("RGB").quantize(colors=cap, method=Image.Quantize.MEDIANCUT,
                                                     dither=Image.Dither.NONE).convert("RGB")).astype(float)
        far = np.abs(((q - rgb) * lumw).sum(-1)) > 28
        rgb = np.where(far[..., None], rgb, q)
    lum = (rgb * lumw).sum(-1)
    p5, p95 = np.percentile(lum[op], [5, 95])
    if p95 - p5 < target - 2:
        k = min(1.8, target / max(1.0, p95 - p5))
        med = np.median(lum[op])
        nl = np.clip(med + (lum - med) * k, 4, 250)
        f = (nl / np.maximum(lum, 1))[..., None]
        new = rgb * f
        over = np.clip(new.max(-1, keepdims=True) - 255, 0, None)
        rgb = np.where(op[..., None], np.clip(new + over * 0.5, 0, 255), rgb)
    out = np.concatenate([rgb, im[..., 3:]], -1).round().astype(np.uint8)
    p.img.paste(Image.fromarray(out, "RGBA"))


def make_spec(mob: str, style: str, name_de: str, eyes: bool = True, contrast: float = 35) -> dict:
    label = {"a": "naturgetreu", "b": "Minecraft-Stil", "c": "Charakter"}[style]
    if mob in EXTERNAL:
        old = {"clips": _external_clips(mob), "scale": 1.0, "bounds": (2, 2), "faction": "Living"}
    else:
        old = importlib.import_module(f"mobs.{mob}").SPEC
    spec = {
        "name": f"{mob} ({style.upper()})", "name_de": f"{name_de} {style.upper()} ({label})",
        "faction": old.get("faction", "Living"),
        "summary": f"Vergleichsmodell: {name_de} von null, Fassung {style.upper()} ({label}).", "abilities": [],
        "sounds": [], "bones": lambda: bones(mob, style), "clips": old["clips"], "scale": old.get("scale", 1.0),
        "bounds": old.get("bounds", (2, 2)), "density": D, "animation_prefix": EXTERNAL[mob][3] if mob in EXTERNAL else mob,
        "materials": [("*", surface_material(Painter(mob, style, eyes).paint))],
        "contact_shadow": {"radius": 2},
        "details": lambda p, geo: _cap_colours(mob, p),
        "min_contrast": (contrast, "colour families come from the old cubes; some mobs are dark or pale on purpose"),
    }
    for k in ("triggers", "clips_absolute"):
        if old.get(k):
            spec[k] = old[k]
    return spec
