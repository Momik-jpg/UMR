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


def bones(mob: str, style: str = "a"):
    src = Src(mob)
    out, origin = [], {}
    names = {b["name"]: b for b in src.geo["bones"]}
    hb = next((b for b in src.geo["bones"] if b["name"] in ("head", "real_head", "skull") and b.get("cubes")), None)
    fam = set()
    if hb:
        fam.add(hb["name"])
        changed = True
        while changed:
            changed = False
            for b in src.geo["bones"]:
                if b.get("parent") in fam and b["name"] not in fam:
                    fam.add(b["name"])
                    changed = True
        while names.get(hb.get("parent"), {}).get("name") in ("head",) and False:
            pass
    hpiv = tuple(hb.get("pivot", [0, 0, 0])) if hb else (0, 0, 0)
    for b in src.geo["bones"]:
        piv = tuple(b.get("pivot", [0, 0, 0]))
        rot = tuple(b.get("rotation", [0, 0, 0]))
        cubes = []
        for i, c in enumerate(b.get("cubes", [])):
            (ox, oy, oz), (sx, sy, sz) = c["origin"], c["size"]
            inf = c.get("inflate", 0)
            plane = min(sx, sy, sz) < 0.01
            if style == "b":
                o = [round(ox), round(oy), round(oz)]
                s = [0 if v < 0.01 else max(1, round(v)) for v in (sx, sy, sz)]
                cubes.append(box(*o, *s))
                origin[(b["name"], len(cubes) - 1)] = i
                continue
            k = 1.2 if style == "c" and b["name"] in fam else 1.0   # C: bigger head, same body
            cp = hpiv if k != 1.0 else piv
            s = [0 if v < 0.01 else max(1, _sn(v * k)) for v in (sx, sy, sz)]
            o = [_sn(cp[j] + ((ox, oy, oz)[j] + (sx, sy, sz)[j] / 2 - cp[j]) * k - s[j] / 2) for j in range(3)]
            if plane and k != 1.0:                         # keep eye/fin planes in front of the grown cube
                ax = [j for j in range(3) if s[j] == 0][0]
                c0 = (ox, oy, oz)[ax] - cp[ax]
                o[ax] = round(o[ax] + (0.06 if c0 >= 0 else -0.06), 3)
            cubes.append(box(*o, *s))
            origin[(b["name"], len(cubes) - 1)] = i
            if style == "a" and not plane and min(s) >= 2 and max(s) >= 3:
                ax = max(range(3), key=lambda j: s[j])
                o2, s2 = list(o), list(s)
                for j in range(3):
                    if j != ax:
                        o2[j] += 0.5
                        s2[j] -= 1
                s2[ax] = 1
                far = (o[ax] + s[ax] / 2) - piv[ax]
                o2[ax] = o[ax] + s[ax] if far >= 0 else o[ax] - 1
                cubes.append(box(*o2, *s2))
                origin[(b["name"], len(cubes) - 1)] = i
                _TAPER.add((mob, style, b["name"], len(cubes) - 1))
        out.append(Bone(_bn(b["name"]), _bn(b.get("parent")), piv, rotation=rot, cubes=cubes))
    _ORIGIN[(mob, style)] = origin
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
        "contact_shadow": {"radius": 2} if style != "b" else None,
        "min_contrast": (contrast, "colour families come from the old cubes; some mobs are dark or pale on purpose"),
    }
    for k in ("triggers", "clips_absolute"):
        if old.get(k):
            spec[k] = old[k]
    return spec
