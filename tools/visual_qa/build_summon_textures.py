"""Textures for the UMR summons and variants, painted on the vanilla layouts (Minecraft-native).

The summons render with vanilla models (rabbit, slime), so every texture keeps the vanilla
UV layout and the vanilla opacity mask. The witch decoy is hand-painted per
box face (no noise): each face knows which way is up, front, spine or belly, and is painted with a
small material ramp (3-6 tones), light from above, darker undersides and deliberate feature pixels.
Glowing parts go into a separate "_eyes" texture that the renderer draws full-bright (vanilla
EyesLayer, additive), like a spider's eyes.

- witch_decoy: the witch's rabbit illusion: lilac fur with a soft gradient and tufts, lighter and more
  opaque rims (translucent body), violet eyes and a few sparkles.
- star_schleim: the Celestial Slime's star minion on the slime layout: night-blue gel with stars
  (luminance-rank recolour of the vanilla slime, unchanged).

Usage: python tools/visual_qa/build_summon_textures.py
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
REF = ROOT / "Modelle/References/vanilla_1.20.1"
OUT = ROOT / "src/main/resources/assets/usless_mobs/textures/entity"


def hexc(h: str, a: int = 255):
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a


def lum(c) -> float:
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


# ---------------------------------------------------------------- vanilla box-UV layout helpers
class Face:
    """One face of a vanilla box on the texture: i/j are local pixel coords (i to the right, j down).
    ``front`` (sides only) is 0 at the back edge and w-1 at the edge that touches the front face."""

    def __init__(self, box: str, name: str, i: int, j: int, w: int, h: int):
        self.box, self.name, self.i, self.j, self.w, self.h = box, name, i, j, w, h

    @property
    def front(self) -> int:  # distance from the back edge on a side face, toward the front face
        return self.i if self.name == "side_a" else self.w - 1 - self.i

    @property
    def edge(self) -> bool:
        return self.i in (0, self.w - 1) or self.j in (0, self.h - 1)


def layout(boxes: dict[str, tuple[int, int, int, int, int]]) -> dict[tuple[int, int], Face]:
    """Map every texel of the vanilla box nets (u, v, dx, dy, dz) to its Face. The side strip is
    side_a | front | side_b | back; side_a's right edge and side_b's left edge touch the front face,
    the top face's last row touches the front face."""
    lut: dict[tuple[int, int], Face] = {}
    for box, (u, v, dx, dy, dz) in boxes.items():
        rects = {"top": (u + dz, v, dx, dz), "bottom": (u + dz + dx, v, dx, dz),
                 "side_a": (u, v + dz, dz, dy), "front": (u + dz, v + dz, dx, dy),
                 "side_b": (u + dz + dx, v + dz, dz, dy), "back": (u + 2 * dz + dx, v + dz, dx, dy)}
        for name, (x0, y0, w, h) in rects.items():
            for j in range(h):
                for i in range(w):
                    lut.setdefault((x0 + i, y0 + j), Face(box, name, i, j, w, h))
    return lut


def paint(src: Image.Image, lut, painter, alpha=None, extra=()):
    """Paint every pixel that is opaque in the vanilla texture (plus ``extra`` coords) with
    painter(face, x, y) -> colour or (colour, glows). ``alpha(face, x, y, a)`` may change opacity."""
    out = Image.new("RGBA", src.size, (0, 0, 0, 0))
    glow = Image.new("RGBA", src.size, (0, 0, 0, 0))
    coords = {(x, y) for y in range(src.size[1]) for x in range(src.size[0]) if src.getpixel((x, y))[3]}
    coords |= set(extra)
    for (x, y) in sorted(coords):
        face = lut.get((x, y))
        res = painter(face, x, y)
        if res is None:
            continue
        col, glows = res if isinstance(res, tuple) and isinstance(res[1], bool) else (res, False)
        c = hexc(col) if isinstance(col, str) else col
        a = src.getpixel((x, y))[3] or 255
        if alpha:
            a = alpha(face, x, y, a)
        if glows:  # the eyes layer adds the full colour on top, so the base keeps a dim version
            glow.putpixel((x, y), (c[0], c[1], c[2], 255))
            c = tuple(int(v * GLOW_BASE) for v in c[:3])
        out.putpixel((x, y), (c[0], c[1], c[2], a))
    return out, glow


GLOW_BASE = 0.45  # base-texture brightness of glowing pixels (the additive eyes layer brings the rest)


def clamp(i: int, n: int) -> int:
    return max(0, min(n - 1, i))


# ---------------------------------------------------------------- root spirit (vex layout 32x32)
BARK = ["#21140b", "#3a2415", "#56371f", "#76502f", "#9a6d42"]  # deep, groove, mid, lit, ridge highlight
MOSS = ["#2b4514", "#3f651b", "#5a8a26", "#7fb23c"]
EYE = {"E": "#eefa78", "e": "#a6d63a"}  # amber-green glow: bright core, rim
SAP = ["#86d832", "#d2fa6e"]

VEX = layout({"head": (0, 0, 5, 5, 5), "body": (0, 10, 3, 4, 2), "skirt": (0, 16, 3, 5, 2),
              "rarm": (23, 0, 2, 4, 2), "larm": (23, 6, 2, 4, 2)})

# Leaf wing on the vex wing face (u 16..23, v 22..26). The wing hinges at u=23 (the box's front edge),
# so the stem sits on the right and the tip points to u=16. Light from above: upper half lighter.
LEAF_ROWS = ["..LLLL..",
             ".LGvGvGL",
             "Emmmmmms",
             ".edvdvde",
             "..eeee.."]
LEAF = {"L": "#a9dc62", "G": "#78b43c", "v": "#3c6c1e", "m": "#2a4c14", "s": "#6b4526",
        "d": "#4f8626", "e": "#3b6a1c", "E": "#a9dc62"}

# Head front 5x5 (x 5..9, y 5..9): moss fringe, deep eye sockets, a lit nose ridge, a knot mouth.
HEAD_FRONT = ["mMnMm",
              "KDLDK",
              "DKRKD",
              "eELEe",
              "BDKDB"]
FACE = {"M": MOSS[3], "m": MOSS[2], "n": MOSS[1], "K": BARK[0], "D": BARK[1], "B": BARK[2], "L": BARK[3],
        "R": BARK[4]}
HEAD_TOP = ["12321",  # row 0 = back edge, row 4 = front edge; moss mat, tufts lit in the middle
            "23332",
            "32323",
            "23332",
            "12221"]
# moss fringe hanging over the top rows of the head sides/back: per face, row 0 and row 1 masks
FRINGE = {"side_a": ("mMmnM", "n..n."), "side_b": ("MnmMm", ".n..n"), "back": ("mMnMm", ".n.n.")}

# Sap cracks for the charging variant, along the bark grain (x, y), the first pixel of each is the hot core.
CRACKS = [[(2, 6), (2, 7), (1, 8), (1, 9)], [(12, 7), (12, 6), (13, 8)], [(17, 7), (17, 6), (18, 8), (18, 9)],
          [(3, 13), (3, 12), (4, 14), (3, 15)], [(8, 13), (8, 12), (7, 14)], [(1, 13), (1, 14)],
          [(5, 13), (5, 14)], [(3, 20), (3, 19), (4, 21)], [(8, 20), (8, 19), (7, 21)],
          [(24, 4), (24, 3)], [(28, 4), (28, 3)], [(24, 10), (24, 9)], [(28, 10), (28, 9)]]


LILAC = ["#4e357a", "#6a4c9c", "#8a6cbe", "#a98cda", "#c8b0ee", "#e8dcff"]
SPARK = "#fff6ff"
RABBIT = layout({"body": (0, 0, 6, 5, 10), "head": (32, 0, 5, 4, 5), "nose": (32, 9, 1, 1, 1),
                 "rear": (52, 0, 2, 5, 1), "lear": (58, 0, 2, 5, 1), "tail": (52, 6, 3, 3, 2),
                 "rfoot": (8, 24, 2, 1, 7), "lfoot": (26, 24, 2, 1, 7), "rhaunch": (16, 15, 2, 4, 5),
                 "lhaunch": (30, 15, 2, 4, 5), "rleg": (0, 15, 2, 7, 2), "lleg": (8, 15, 2, 7, 2)})
SPARKLES = {(12, 3), (19, 12), (55, 3), (35, 22), (4, 12)}
# fur tufts: small lighter 2-px clusters (x, y) placed along the back, cheeks and haunches
TUFTS = {(11, 2), (12, 2), (13, 6), (14, 6), (11, 8), (5, 11), (6, 12), (22, 11), (21, 12), (38, 1), (39, 1),
         (33, 6), (45, 6), (18, 21), (19, 22), (32, 21), (33, 22)}


def decoy_tone(face: Face) -> int:
    """Soft lilac gradient: light from above, darker undersides, lighter toward the front of the body."""
    n, j, h = face.name, face.j, face.h
    if n == "top":
        return 4
    if n == "bottom":
        return 1
    tone = 3 if j < h / 2 else 2
    if j == 0:
        tone = 4
    if j == h - 1:
        tone -= 1
    return tone


def witch_decoy():
    src = Image.open(REF / "white.png").convert("RGBA")

    def painter(face, x, y):
        if face is None:
            return None
        if (x, y) in ((38, 5), (40, 5)):
            return "#d49cff", True  # upper eye, lighter
        if (x, y) in ((38, 6), (40, 6)):
            return "#9a3cff", True
        if (x, y) in SPARKLES:
            return SPARK, True
        b, n = face.box, face.name
        if b == "nose":
            return "#e6a6e6"
        if b in ("rear", "lear") and n == "front":
            return "#e4b8f0" if face.j < 4 else "#c896e4"  # pale inner ear
        if b == "tail":
            return LILAC[5] if n != "bottom" else LILAC[4]  # fluffy pale tail
        n = face.name
        tone = decoy_tone(face)
        if b == "head" and n == "front" and face.j >= 2:
            tone = 4  # pale muzzle
        if b in ("rfoot", "lfoot") and n == "top" and face.j == face.h - 1:
            tone = 5  # toes
        if (x, y) in TUFTS:
            tone += 1
        if n in ("side_a", "side_b") and face.j == face.h - 1 and face.w > 2 and face.i % 2 == 0:
            tone += 1  # soft fringe tufts along the lower edge
        return LILAC[clamp(tone, len(LILAC))]

    def alpha(face, x, y, a):
        if (x, y) in ((38, 5), (40, 5), (38, 6), (40, 6)) or (x, y) in SPARKLES:
            return 255
        return 215 if face is not None and face.edge else 150  # lighter, denser rims; see-through centre

    def rim(face, x, y):
        res = painter(face, x, y)
        if isinstance(res, str) and face is not None and face.edge and face.w > 2 and face.h > 2:
            k = LILAC.index(res) if res in LILAC else None
            if k is not None:
                return LILAC[clamp(k + 1, len(LILAC))]
        return res

    return paint(src, RABBIT, rim, alpha=alpha)


# ---------------------------------------------------------------- star slime (slime layout 64x32)
def recolor(src: Image.Image, region, ramps: dict, alpha=None, special=None):
    """Map every opaque pixel onto ramps[region(x, y, colour)] by its luminance rank in that region.
    ``special(x, y, colour)`` may return (colour, glows) to override a pixel (eyes, cracks)."""
    w, h = src.size
    groups: dict[str, list[float]] = {}
    for y in range(h):
        for x in range(w):
            c = src.getpixel((x, y))
            if c[3]:
                groups.setdefault(region(x, y, c), []).append(lum(c))
    for g in groups.values():
        g.sort()
    out = Image.new("RGBA", src.size, (0, 0, 0, 0))
    glow = Image.new("RGBA", src.size, (0, 0, 0, 0))
    for y in range(h):
        for x in range(w):
            c = src.getpixel((x, y))
            if not c[3]:
                continue
            if special:
                hit = special(x, y, c)
                if hit:
                    col, glows = hit
                    out.putpixel((x, y), col)
                    if glows:
                        glow.putpixel((x, y), col)
                    continue
            reg = region(x, y, c)
            vals = groups[reg]
            rank = sum(1 for v in vals if v < lum(c)) / max(1, len(vals))
            ramp = ramps[reg]
            col = hexc(ramp[min(len(ramp) - 1, int(rank * len(ramp)))], alpha if alpha else c[3])
            out.putpixel((x, y), col)
    return out, glow


def star_schleim():
    src = Image.open(REF / "slime.png").convert("RGBA")

    def region(x, y, c):
        if x >= 32 and y < 10:
            return "face"
        return "core" if y >= 16 else "outer"

    def special(x, y, c):
        if region(x, y, c) == "face":
            return hexc("#fff3a8"), True  # bright starlit eyes and mouth
        if region(x, y, c) == "outer" and (x * 73856093 ^ y * 19349663) % 1000 < 60:
            return hexc("#fffbe0", c[3]), False  # stars in the gel
        return None

    return recolor(src, region, {"outer": ["#0b1640", "#13245e", "#1f3a8a", "#3156b8", "#5a80e0"],
                                 "core": ["#0a0f2a", "#141f52", "#24357c", "#3d5ab0", "#8fb0ff"],
                                 "face": ["#fff3a8"]}, special=special)


def main() -> int:
    for name, (tex, glow) in {"witch_decoy": witch_decoy(),
                              "star_schleim": star_schleim()}.items():
        tex.save(OUT / f"{name}.png")
        if glow.getbbox():
            glow.save(OUT / f"{name}_eyes.png")
        print(f"UMR_SUMMON_TEXTURE {name} glow={'yes' if glow.getbbox() else 'no'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
