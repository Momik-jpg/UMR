"""Build the worn True Path armour, the Armor of Balance and the worn balanced crown from one spec.

One table of cuboids drives both outputs, so a cube can never point at an unpainted atlas area again:

* ``src/main/java/com/Momik/usless_mobs/client/WornTruePathArmorModel.java`` (generated, do not hand edit)
* ``textures/models/armor/true_{balance,celestial,living,void}_layer_{1,2}.png`` and
  ``true_void_chestplate_layer_1.png`` (128 x 64, vanilla texel density: 1 texel per model unit).

Rules baked in here:

* The vanilla ``HumanoidModel.createMesh`` cubes (head, hat, body, arms, legs) stay in the model because
  ``HumanoidModel`` needs those parts, but they are built with no inflation and their atlas area
  (0..64 x 0..32) stays fully transparent. Every visible surface is one of the named cuboids below.
* Every cuboid has integer sizes, so each face maps to whole texels, and gets its own atlas rectangle
  (mirrored left/right pairs share one rectangle via ``mirror()``).
* Each cuboid is a child of the bone it must follow (head, body, right/left arm, right/left leg).
* Limited palette per set (<= 24 colours), opaque or fully transparent pixels only, light from the top left.

Usage: ``python tools/armor_graphics/build_true_path_worn.py`` (``--check`` only verifies the committed files).
"""
from __future__ import annotations

import argparse
import io
import math
import re
import sys
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Callable

import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[2]
JAVA_PATH = REPO_ROOT / "src/main/java/com/Momik/usless_mobs/client/WornTruePathArmorModel.java"
ARMOR_DIR = REPO_ROOT / "src/main/resources/assets/usless_mobs/textures/models/armor"
TEX_W, TEX_H = 256, 128
# HumanoidModel.createMesh samples head (0,0), hat (32,0), body (16,16), arms (40,16), legs (0,16).
RESERVED = (0, 0, 64, 32)

FACES = ("up", "down", "west", "north", "east", "south")


# ----------------------------------------------------------------------------------------- palette
def _rgb(h: str) -> tuple[int, int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255


# ramps: outline/deep, shadow, base, light, highlight. Shadows drift cooler and more saturated, highlights warmer.
# GOLD / WHITE / ONYX / GOLD_SPARK are frozen: the worn balanced crown (true_crown, royal_balance_crown) uses them
# and its look is approved; never retune them for the armour.
GOLD = ("#b26411", "#d39632", "#e0b230", "#ffd83d", "#fff05a")  # vanilla golden armour / ingot colours
GOLD_SPARK = "#feffbd"
WHITE = ("#948b7e", "#c4bcae", "#e4dfd5", "#f5f2ec", "#ffffff")
ONYX = ("#0d0a11", "#1a1520", "#28212f", "#3a3044", "#544766")
GOLD_DEEP = "#7a3f0c"  # engraved lines and contact shadow inside gold trims

# Void: obsidian plate (blue-black shadows, violet chips), amethyst trim, magenta void glow
OBSIDIAN = ("#040309", "#0e0a1c", "#1a1230", "#2c1f4a", "#4a3878")
AMETHYST = ("#2e1656", "#53309a", "#8456cc", "#b58cf0", "#ead8ff")
# Void trims on the worn armour: one step darker than AMETHYST, so the bands read as inlaid edges, not stripes
AMETHYST_DIM = ("#1c0d36", "#2e1656", "#53309a", "#7a4ec0", "#b58cf0")


# ----------------------------------------------------------------------------------------- painting
class Face:
    """Pixel grid of one cube face, (0, 0) = top left as seen from outside the cube."""

    def __init__(self, name: str, w: int, h: int):
        self.name, self.w, self.h = name, w, h
        self.px: list[list[str | None]] = [[None] * w for _ in range(h)]

    def set(self, x: int, y: int, c: str | None) -> None:
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[y][x] = c

    def rect(self, x0: int, y0: int, x1: int, y1: int, c: str | None) -> None:
        for y in range(max(0, y0), min(self.h - 1, y1) + 1):
            for x in range(max(0, x0), min(self.w - 1, x1) + 1):
                self.px[y][x] = c

    def fill(self, c: str | None) -> None:
        self.rect(0, 0, self.w - 1, self.h - 1, c)

    def row(self, y: int, c: str | None) -> None:
        self.rect(0, y if y >= 0 else self.h + y, self.w - 1, y if y >= 0 else self.h + y, c)

    def col(self, x: int, c: str | None) -> None:
        x = x if x >= 0 else self.w + x
        self.rect(x, 0, x, self.h - 1, c)

    def ring(self, c: str | None) -> None:
        self.row(0, c)
        self.row(-1, c)
        self.col(0, c)
        self.col(-1, c)

    def art(self, rows: list[str], legend: dict[str, str | None], x: int = 0, y: int = 0) -> None:
        for dy, line in enumerate(rows):
            for dx, ch in enumerate(line):
                if ch == ".":
                    continue
                self.set(x + dx, y + dy, legend[ch] if ch != "_" else None)


def bevel(f: Face, r: tuple) -> None:
    """Vanilla-like chunky plate: light top/left edge, dark bottom/right edge (used by the crown)."""
    o, s, b, l, h = r
    if f.name == "up":
        f.fill(l)
        if f.w >= 3 and f.h >= 3:
            f.ring(b)
            f.set(0, 0, h)
        return
    if f.name == "down":
        f.fill(s)
        if f.w >= 3 and f.h >= 3:
            f.ring(o)
        return
    f.fill(b)
    if f.h >= 2:
        f.row(0, l)
    if f.h >= 3:
        f.row(-1, s)
    if f.w >= 3 and f.h >= 3:
        f.rect(0, 1, 0, f.h - 2, l)
        f.rect(f.w - 1, 1, f.w - 1, f.h - 2, s)
        f.set(f.w - 1, f.h - 1, o)
    if f.w >= 2 and f.h >= 2:
        f.set(0, 0, h)


Painter = Callable[[Face], None]


def mat(r: tuple) -> Painter:
    return lambda f: bevel(f, r)


def faces(default: Painter, **over: Painter) -> Painter:
    """Per-face painter: ``default`` everywhere, then the override for that face (after default)."""

    def paint(f: Face) -> None:
        default(f)
        if f.name in over and over[f.name] is not None:
            over[f.name](f)

    return paint


def clear(f: Face) -> None:
    f.fill(None)


def ring_only(r: tuple) -> Painter:
    """Top/bottom of a band that encircles a bone: only the rim is solid."""

    def paint(f: Face) -> None:
        f.fill(None)
        f.ring(r[2] if f.name == "up" else r[1])
        if f.name == "up":
            f.set(0, 0, r[4])

    return paint


# ------------------------------------------------------------------------- semantic pixel art (armour)
# Every armour set paints with the same letters, so one authored grid (plate seams, bands, rivets, AO) serves
# every set and each set only swaps the ramps and adds its own material pass and centrepieces:
#   0 1 2 3 4   plate: deep, shadow, base, light, specular       a b c d e   trim: deep .. highlight
#   z           engraved line / contact shadow inside a trim     k m n p q   gem or glow: dark .. brightest
#   r s t       straps, cloth or roots under the plates          u v w x y   set extra (onyx, antler, ...)
#   _ clear     . keep what is below
Tex = Callable[[Face, int, int, str], "str | None"]


def legend(plate: tuple, trim: tuple, gem: tuple = (), strap: tuple = (), extra: tuple = (),
           z: str | None = None, **more: str) -> dict[str, str]:
    lg = {str(i): c for i, c in enumerate(plate)}
    lg.update(zip("abcde", trim))
    lg.update(zip("kmnpq", gem))
    lg.update(zip("rst", strap))
    lg.update(zip("uvwxy", extra))
    lg["z"] = z or trim[0]
    lg.update(more)
    # every letter resolves in every set, so one authored grid works with any palette
    for k, v in zip("rst", plate[:3]):
        lg.setdefault(k, v)
    for k, v in zip("kmnpq", trim):
        lg.setdefault(k, v)
    for k, v in zip("uvwxy", plate):
        lg.setdefault(k, v)
    lg.setdefault("S", trim[-1])
    return lg


def grid(rows: list[str], lg: dict[str, str], tex: Tex | None = None) -> Painter:
    """Hand-authored face. ``tex`` may re-colour plate pixels (0-3) for a material read (bark grain ...)."""

    def paint(f: Face) -> None:
        assert len(rows) == f.h and all(len(r) == f.w for r in rows), (f.name, f.w, f.h, rows)
        for y, line in enumerate(rows):
            for x, ch in enumerate(line):
                if ch == ".":
                    continue
                c = None if ch == "_" else lg[ch]
                if tex is not None and ch in "0123":
                    c = tex(f, x, y, ch) or c
                f.set(x, y, c)

    return paint


def _letters(f: Face, letters: str, *, streak: bool = True, bottom: str | None = None) -> list[str]:
    """Procedural bevel in semantic letters: lit top/left rim, specular streak one texel in from the lit edge,
    shadowed right column, dark bottom row (or a ``bottom`` trim row) and a deep bottom-right corner."""
    deep, sh, base, light, high = letters
    w, h = f.w, f.h
    g = [[base] * w for _ in range(h)]
    if f.name == "up":
        for y in range(h):
            for x in range(w):
                g[y][x] = light if 0 < x < w - 1 and 0 < y < h - 1 else base
        g[0][0] = high
        if w >= 4 and h >= 4:
            g[1][1] = high
        return ["".join(r) for r in g]
    if f.name == "down":
        for y in range(h):
            for x in range(w):
                g[y][x] = sh if 0 < x < w - 1 and 0 < y < h - 1 else deep
        return ["".join(r) for r in g]
    for y in range(h):
        for x in range(w):
            if y == 0 and h >= 2:
                g[y][x] = light
            elif y == h - 1 and h >= 3:
                g[y][x] = sh
            elif x == 0 and w >= 3:
                g[y][x] = light
            elif x == w - 1 and w >= 3:
                g[y][x] = sh
    if streak and w >= 4 and h >= 4:
        g[1][1] = high
        for y in range(2, max(2, (h * 2) // 3)):
            g[y][1] = light
        if w >= 6:
            for y in range(2, h - 1):
                g[y][w - 2] = sh
    if bottom is not None and h >= 3:
        g[h - 1] = list(bottom * w)
    if w >= 2 and h >= 2:
        g[0][0] = high
        g[h - 1][w - 1] = deep
    return ["".join(r) for r in g]


def plate(lg: dict[str, str], tex: Tex | None = None, *, trim_bottom: bool = False, streak: bool = True) -> Painter:
    """Any plate cube in the set's plate ramp (optionally with a trim seam along the lower edge)."""

    def paint(f: Face) -> None:
        rows = _letters(f, "01234", streak=streak)
        if trim_bottom and f.name not in ("up", "down") and f.h >= 2:
            rows[-1] = "b" * (f.w - 1) + "a" if f.h >= 4 else "d" * f.w
            rows[-2] = "d" * f.w if f.h >= 4 else rows[-2]
        grid(rows, lg, tex)(f)

    return paint


def trim(lg: dict[str, str], rivets: bool = False) -> Painter:
    """Trim metal (gold, amethyst, moss ...) with a specular streak; optional rivet dots on long faces."""

    def paint(f: Face) -> None:
        rows = _letters(f, "abcde")
        if rivets and f.name not in ("up", "down") and f.h >= 3 and f.w >= 5:
            mid = f.h // 2
            line = list(rows[mid])
            for x in range(1, f.w - 1, 3):
                line[x] = "e"
            rows[mid] = "".join(line)
        grid(rows, lg)(f)

    return paint


def gem(lg: dict[str, str]) -> Painter:
    """Faceted crystal: lit upper-left facet, bright facet edge on the diagonal, darker lower-right facet."""

    def paint(f: Face) -> None:
        w, h = f.w, f.h
        rows = []
        for y in range(h):
            line = ""
            for x in range(w):
                if f.name == "down":
                    line += "k"
                    continue
                d = x + y - (w + h) / 2 + 1
                if w == 1 or h == 1:
                    ch = "q" if (x + y) == 0 else ("p" if y < h / 2 else "n")
                elif d < -0.5:
                    ch = "p"
                elif d < 0.5:
                    ch = "q"
                elif x == w - 1 or y == h - 1:
                    ch = "m" if not (x == w - 1 and y == h - 1) else "k"
                else:
                    ch = "n"
                line += ch
            rows.append(line)
        if f.name not in ("down",) and w >= 2 and h >= 2:
            rows[0] = "q" + rows[0][1:]
        grid(rows, lg)(f)

    return paint


def open_face(rows: list[str]) -> list[str]:
    """Open visor (13.12.2026): the player's eyes, nose and mouth show through the helmet like through vanilla
    helmets, so players stay recognisable; brow and cheek guards stay plate. 14.12.2026 (Momik: "Helm verdeckt mein
    Gesicht"): the chin row is open too (skin rows 3-7, columns 1-6), so mouth and chin of any skin stay visible."""
    out = [list(r) for r in rows]
    for y in range(3, 8):
        for x in range(1, 7):
            out[y][x] = "_"
    return ["".join(r) for r in out]


# ------------------------------------------------------------------------- shared authored grids
def helm_up(lg: dict[str, str], ridge: bool = True, tex: Tex | None = None) -> Painter:
    rows = ["3" * 8] * 8
    if ridge:
        rows = [r[:3] + "dc" + r[5:] for r in rows]
    return grid(rows, lg, tex)


def shell(lg: dict[str, str], tex: Tex | None, *, north: list[str], south: list[str], side: list[str],
          up: Painter | None = None, side_outer: list[str] | None = None, clear_up: bool = False,
          clear_down: bool = True) -> Painter:
    """Main shell painter (helm, breastplate, sleeve, greave, sabaton): one grid per face."""

    def paint(f: Face) -> None:
        if f.name == "north":
            grid(north, lg, tex)(f)
        elif f.name == "south":
            grid(south, lg, tex)(f)
        elif f.name == "west":
            grid(side_outer or side, lg, tex)(f)
        elif f.name == "east":
            grid(side, lg, tex)(f)
        elif f.name == "up":
            clear(f) if clear_up else (up or plate(lg, tex))(f)
        else:
            clear(f) if clear_down else plate(lg, tex)(f)

    return paint


# Shared shells (vanilla proportions, pushed one texel out like vanilla armour).
@dataclass
class Cube:
    bone: str
    name: str
    box: tuple[float, float, float, int, int, int]
    paint: Painter
    grow: float = 0.0
    uv: str | None = None  # optional shared atlas key
    mirror: bool = False  # paint as the horizontal mirror image of the painter (left twin of a pair)
    offset: tuple[float, float, float] | None = None
    rot: tuple[float, float, float] | None = None
    tex: tuple[int, int] | None = field(default=None, compare=False)

    @property
    def key(self) -> str:
        return self.uv or self.name

    @property
    def dims(self) -> tuple[int, int, int]:
        return self.box[3], self.box[4], self.box[5]


MIRROR_BONE = {"right_arm": "left_arm", "right_leg": "left_leg", "head": "head", "body": "body"}


def pair(bone: str, name: str, box, paint: Painter, grow: float = 0.0, offset=None, rot=None) -> list[Cube]:
    """Right-side cube plus its left twin. The twin gets its own atlas rectangle holding the mirrored
    paint (west/east swapped, every face flipped), which is what ``mirror()`` would show, but keeps the Java
    a plain texOffs/addBox pair."""
    x, y, z, w, h, d = box
    right = Cube(bone, f"{name}_right", box, paint, grow, offset=offset, rot=rot)
    lbox = (-x - w, y, z, w, h, d)
    loff = None if offset is None else (-offset[0], offset[1], offset[2])
    lrot = None if rot is None else (rot[0], -rot[1], -rot[2])
    left = Cube(MIRROR_BONE[bone], f"{name}_left", lbox, paint, grow, mirror=True, offset=loff, rot=lrot)
    return [right, left]


# Shell inflations. The set is worn close to the body (the skin's outer layer stands 0.25 out, the hat 0.5) and
# every shell is cut into parts of different width (see taper): broad chest over a narrow waist, thin upper arm over a
# forearm guard, plain legs under a boot shaft. Equal inflations would put two faces in one plane where parts overlap
# (neck, shoulder, crotch) and they would flicker, so the left leg sits a hair proud of the right one.
HELM_GROW = 0.7
CHEST_CUT = ((7, 0.42), (2, 0.68), (2, 0.54), (1, 0.4))   # rows of the shell from the top, inflation of that part
SLEEVE_CUT = ((5, 0.25), (5, 0.38), (2, 0.54))
GREAVE_CUT = ((12, 0.32),)             # one piece: a ledge this thin would only sparkle
BELT_GROW = 0.36
BOOT_GROW = 0.48
LEG_LIFT = 0.06


def taper(cubes, cut) -> list[Cube]:
    """Cuts shells into parts one above the other, each with its own inflation. The painted sides stay as authored and
    are shared out row by row; the ledges between two parts continue the row next to them. The first part keeps the
    name of the shell."""
    out = []
    for c in [cubes] if isinstance(cubes, Cube) else cubes:
        x, y, z, w, full, d = c.box
        assert sum(rows for rows, _ in cut) == full, c.name

        def part(first: int, rows: int, whole: Painter = c.paint, full: int = full) -> Painter:
            def paint(f: Face) -> None:
                if f.name == "up" and first == 0 or f.name == "down" and first + rows == full:
                    whole(f)
                    return
                ledge = f.name in ("up", "down")
                side = Face("north" if ledge else f.name, f.w, full)
                whole(side)
                for yy in range(f.h):
                    f.px[yy] = list(side.px[(first if f.name == "up" else first + rows - 1) if ledge else first + yy])
            return paint

        first = 0
        for i, (rows, grow) in enumerate(cut):
            stem, twin = re.fullmatch(r"(.*?)(_right|_left)?", c.name).groups()
            name = c.name if i == 0 else f"{stem}_low{'' if i == 1 else i}{twin or ''}"
            out.append(replace(c, name=name, box=(x, y + first, z, w, rows, d), paint=part(first, rows), grow=grow + c.grow))
            first += rows
    return out


def helm(name: str, paint: Painter) -> Cube:
    return Cube("head", name, (-4, -8, -4, 8, 8, 8), paint, HELM_GROW)


def breastplate(name: str, paint: Painter) -> list[Cube]:
    return taper(Cube("body", name, (-4, 0, -2, 8, 12, 4), paint), CHEST_CUT)


def sleeves(name: str, paint: Painter) -> list[Cube]:
    return taper(pair("right_arm", name, (-3, -2, -2, 4, 12, 4), paint), SLEEVE_CUT)


def belt(name: str, paint: Painter) -> Cube:
    return Cube("body", name, (-4, 8, -2, 8, 4, 4), paint, BELT_GROW)


def _lift_left(cubes: list[Cube], lift: float) -> list[Cube]:
    right, left = cubes
    return [right, replace(left, grow=left.grow + lift)]


def greaves(name: str, paint: Painter) -> list[Cube]:
    return taper(_lift_left(pair("right_leg", name, (-2, 0, -2, 4, 12, 4), paint), LEG_LIFT), GREAVE_CUT)


def sabatons(name: str, paint: Painter) -> list[Cube]:
    return _lift_left(pair("right_leg", name, (-2, 6, -2, 4, 6, 4), paint, BOOT_GROW), LEG_LIFT)


# ------------------------------------------------------------------------- shaped plates (27.12.2026)
# Momik: "bessere formen, mehr detail". What makes armour look forged is plates that follow the body and lie over one
# another, so every set wears the same few well placed ones over its close shell: a breast that rises to a central
# ridge, three lames over each shoulder, elbow and knee cops standing on their corner, hip plates and shoes with toes.
def edged(lg: dict[str, str], *edges: str) -> Painter:
    """Plate whose named edges ("bottom", "outer" = -x side) are rolled into a rim of trim metal."""

    def paint(f: Face) -> None:
        for y in range(f.h):
            for x in range(f.w):
                rim = "bottom" in edges and (f.name == "down" or f.name != "up" and y == f.h - 1) or "outer" in edges and (
                    f.name == "west" or f.name in ("up", "down", "north") and x == 0 or f.name == "south" and x == f.w - 1)
                f.set(x, y, lg["c" if rim else "2"])

    return paint


def breast(name: str, front: Painter, back: Painter) -> list[Cube]:
    """Two chest plates that meet in a ridge and fall back to the sides and the waist, and their twins on the back."""
    return [*pair("body", f"{name}_chest_plate", (-4, 0, 0, 4, 6, 1), front, 0.02, offset=(0, 0.25, -3.6), rot=(0.075, 0.17, 0.0)),
            *pair("body", f"{name}_back_plate", (-4, 0, -1, 4, 6, 1), back, 0.02, offset=(0, 0.25, 3.3), rot=(-0.04, -0.12, 0.0))]


def jewel(name: str, setting: Painter, stone: Painter, y: float = 3.5) -> list[Cube]:
    """The one stone of the set, standing on its corner in a metal setting on the ridge of the breast."""
    turn = (0.0, 0.0, round(-math.pi / 4, 6))
    return [Cube("body", f"{name}_setting", (-2, -2, -0.5, 4, 4, 1), setting, -0.12, offset=(0, y, -3.75), rot=turn),
            Cube("body", f"{name}_stone", (-1.5, -1.5, -0.5, 3, 3, 1), stone, -0.16, offset=(0, y, -4.15), rot=turn)]


def shoulder(name: str, first: Painter, second: Painter, third: Painter) -> list[Cube]:
    """Three lames, each steeper than the one above and reaching out from under it."""
    out = []
    for i, (paint, at, w, tilt, grow) in enumerate(((third, (-4.15, -1.25), 3, -1.3, -0.24), (second, (-3.0, -2.65), 3, -0.82, -0.12),
                                                    (first, (0.7, -3.35), 5, -0.24, 0.0))):
        out += pair("right_arm", f"{name}_pauldron{2 - i}", (-w, 0, -3, w, 1, 6), paint, grow, offset=(*at, 0.0), rot=(0.0, 0.0, tilt))
    return out


def arm_plates(name: str, cop: Painter, guard: Painter) -> list[Cube]:
    return [*pair("right_arm", f"{name}_elbow", (-1, -1.5, -1.5, 1, 3, 3), cop, -0.12, offset=(-2.95, 3.0, 0.0), rot=(round(math.pi / 4, 6), 0.0, 0.0)),
            *pair("right_arm", f"{name}_vambrace", (-1, 0, -1.5, 1, 4, 3), guard, -0.1, offset=(-3.05, 3.9, 0.0), rot=(0.0, 0.0, 0.05))]


def leg_plates(name: str, cop: Painter, hip: Painter, buckle: Painter) -> list[Cube]:
    turn = round(math.pi / 4, 6)
    return [Cube("body", f"{name}_buckle", (-1.5, -1.5, -0.5, 3, 3, 1), buckle, -0.18, offset=(0, 10.2, -2.75), rot=(0.0, 0.0, -turn)),
            *pair("right_leg", f"{name}_tasset_front", (-2, 0, -1, 4, 5, 1), hip, -0.12, offset=(0, -0.2, -2.0), rot=(-0.13, 0.0, 0.0)),
            *pair("right_leg", f"{name}_tasset_side", (-1, 0, -2, 1, 5, 4), hip, -0.08, offset=(-2.1, -0.2, 0.0), rot=(0.0, 0.0, 0.09)),
            *pair("right_leg", f"{name}_knee", (-1, -1, -1, 2, 2, 1), cop, 0.12, offset=(0, 6.0, -2.35), rot=(0.0, 0.0, -turn))]


def solid(colour: str) -> Painter:
    return lambda f: f.fill(colour)


def chest_plates(name: str, lg: dict[str, str], lower: Painter | None = None) -> list[Cube]:
    """Breast, shoulders and arms of one set; ``lower`` = the two lower shoulder lames if they differ."""
    rim, cap = edged(lg, "bottom"), edged(lg, "outer")
    return [*breast(name, solid(lg["2"]), solid(lg["2"])), *shoulder(name, cap, lower or cap, lower or cap), *arm_plates(name, solid(lg["c"]), rim)]


def two_halves(light: list[Cube], dark: list[Cube]) -> list[Cube]:
    """Right half from one list, left half from the other: ivory and onyx."""
    return [d if d.name.endswith("_left") else c for c, d in zip(light, dark)]


def boot_plates(name: str, toe: Painter, shin: Painter) -> list[Cube]:
    return [*_lift_left(pair("right_leg", f"{name}_sabaton_toe", (-2, 10, -4, 4, 2, 3), toe, 0.3), LEG_LIFT),
            *pair("right_leg", f"{name}_shin", (-1, 0, -1, 2, 4, 1), shin, 0.05, offset=(0, 6.9, -2.2), rot=(-0.05, 0.0, 0.0))]


def helm_guards(name: str, brow: Painter, cheek: Painter, neck: Painter, cheek_len: int = 5) -> list[Cube]:
    """What turns the shell from a box round the head into a helmet: a brow ridge over the eyes, cheek guards that
    frame the face and a flared neck guard. All of them stay below the foot of a worn crown (see CrownFit)."""
    return [
        Cube("head", f"{name}_brow", (-5, -6.25, -5.5, 10, 1, 2), brow, -0.05),
        *pair("head", f"{name}_cheek", (-5.5, -5.2, -5.2, 1, cheek_len, 3), cheek, 0.02),
        Cube("head", f"{name}_neck", (-5, 0, 0, 10, 3, 1), neck, -0.15, offset=(0, -1.6, 4.5), rot=(0.28, 0.0, 0.0)),
    ]


# ============================================================================== CROWN (frozen)
def _crown() -> list[Cube]:
    """The balanced crown worn without a helmet (true_crown / royal_balance_crown). Approved look: frozen."""
    G, W, K = GOLD, WHITE, ONYX
    lg = {"O": G[0], "g": G[1], "G": G[2], "L": G[3], "H": G[4], "S": GOLD_SPARK,
          "o": W[0], "w": W[1], "W": W[2], "l": W[3], "h": W[4],
          "K": K[2], "k": K[3], "x": K[0], "y": K[1]}

    def spike(r_tip: tuple, r_body: tuple) -> Painter:
        def paint(f: Face) -> None:
            bevel(f, r_body)
            if f.name not in ("up", "down"):
                f.row(0, r_tip[3])
                f.set(0, 0, r_tip[4])
        return paint

    def crown_band(f: Face) -> None:  # 8 x 3 sides, ring top/bottom
        if f.name in ("up", "down"):
            ring_only(G)(f)
            return
        f.row(0, G[3]); f.row(1, G[2]); f.row(2, G[1]); f.set(0, 0, G[4]); f.set(f.w - 1, 2, G[0])
        if f.name == "north":  # the balance gem: white (order) | onyx (chaos) in a gold setting
            f.set(3, 1, W[4]); f.set(4, 1, K[4]); f.set(3, 2, W[2]); f.set(4, 2, K[3])
        elif f.name == "south":
            f.set(3, 1, G[4]); f.set(4, 1, G[4])
        else:
            gem_ = W if f.name == "east" else K
            f.set(3, 1, gem_[4]); f.set(4, 1, gem_[3])
        f.set(1, 1, G[4]); f.set(f.w - 2, 1, G[4])

    return [
        Cube("head", "crown_band", (-4, -10, -4, 8, 3, 8), crown_band, 0.3),
        Cube("head", "crown_point_front", (-1, -13.2, -4.3, 2, 3, 1), faces(spike(G, G), north=lambda f: (
            f.art(["HL", "LG", "gO"], lg)))),
        Cube("head", "crown_point_front_tip", (-0.5, -14.2, -4.3, 1, 1, 1), faces(mat(G), north=lambda f: f.set(0, 0, GOLD_SPARK))),
        *pair("head", "crown_point_corner", (-4.3, -12.2, -4.3, 1, 2, 1), spike(G, G)),
        *pair("head", "crown_point_side", (-4.3, -12.7, -0.5, 1, 3, 1), spike(G, G)),
        Cube("head", "crown_point_back", (-1, -12.2, 3.3, 2, 2, 1), spike(G, G)),
        *pair("head", "crown_point_back_corner", (-4.3, -11.2, 3.3, 1, 1, 1), mat(G)),
    ]


# ------------------------------------------------------------------------- set geometry helpers
def pix(fn: Callable[[str, int, int, int, int], "str | None"]) -> Painter:
    """Painter from a function (face, x, y, w, h) -> colour | None."""

    def paint(f: Face) -> None:
        for y in range(f.h):
            for x in range(f.w):
                f.set(x, y, fn(f.name, x, y, f.w, f.h))

    return paint


def bar(r: tuple) -> Painter:
    """Clean bar / bone / ray: bright lit edge, mid body, dark far edge; lit top, dark underside."""

    def fn(n, x, y, w, h):
        if n == "up":
            return r[4]
        if n == "down":
            return r[1]
        if w == 1:
            return r[3] if y < h // 3 else (r[2] if y < 2 * h // 3 else r[1])
        return r[3] if x == 0 else (r[1] if x == w - 1 else r[2])

    return pix(fn)


def tipped(r: tuple, tip: tuple, rows: int = 1, at_top: bool = True) -> Painter:
    """Bar with a glowing tip (spikes, horns, claws): brightest texel at the very end."""
    base = bar(r)

    def paint(f: Face) -> None:
        base(f)
        if f.name in ("up", "down"):
            if (f.name == "up") == at_top:
                f.fill(tip[3])
            return
        for k in range(rows):
            y = k if at_top else f.h - 1 - k
            for x in range(f.w):
                f.set(x, y, tip[3] if k == 0 else tip[2])

    return paint


def quiet_feather(base: tuple, tip: tuple, tip_at_bottom: bool = True) -> Painter:
    """Broad feather for whole wings: light front edge, dark back edge, plain vane, one row of tip colour."""

    def fn(n, x, y, w, h):
        if n in ("up", "down"):
            return tip[2] if (n == "down") == tip_at_bottom else base[2]
        if (h - 1 - y if tip_at_bottom else y) == 0:
            return tip[2]
        if n in ("east", "west"):
            return base[2]
        return base[3] if x == 0 else base[1] if x == w - 1 else base[2]

    return pix(fn)


def leaf_clump(lg: dict[str, str]) -> Painter:
    """Vanilla-leaves canopy: 2x2 clumps lit top-left, dark gaps on a fixed rhythm, darker underside."""

    def paint(f: Face) -> None:
        for y in range(f.h):
            for x in range(f.w):
                cx, cy = x % 2, y % 2
                clump = ((x // 2) * 3 + (y // 2) * 5 + (1 if f.name in ("east", "south") else 0)) % 5
                if f.name == "down":
                    c = lg["v"] if (x + y) % 3 else lg["u"]
                elif cx == 0 and cy == 0:
                    c = lg["y"] if clump == 0 and f.name == "up" else lg["x"]
                elif cx == 1 and cy == 1:
                    c = lg["u"] if clump == 2 else lg["v"]
                else:
                    c = lg["w"]
                if f.name not in ("up", "down") and y == f.h - 1 and cx == 1:
                    c = lg["u"]
                f.set(x, y, c)

    return paint


def branch(bone: str, name: str, pivot, length: int, angle_deg: float, paint: Painter, w: int = 1, d: int = 1,
           mirror: bool = True, z0: float = 0.0):
    """Cube growing from ``pivot`` along the up-vector rotated by ``angle_deg`` about z. Returns (cubes, end)."""
    a = math.radians(angle_deg)
    box = (-w / 2, -length, z0, w, length, d)
    rot = (0.0, 0.0, round(a, 6))
    cubes = pair(bone, name, box, paint, offset=pivot, rot=rot) if mirror else [
        Cube(bone, name, box, paint, offset=pivot, rot=rot)]
    end = (pivot[0] + math.sin(a) * length, pivot[1] - math.cos(a) * length, pivot[2])
    return cubes, end


# Wings fold on the back and open in flight: name of a right wing part -> (folded, open), each (x, y, z angle in rad).
WING_POSES: dict[str, tuple[tuple[float, float, float], tuple[float, float, float]]] = {}


def _reach(at, length: float, angle_deg: float):
    """End of a bone of this length that starts at ``at`` and points up, turned by ``angle_deg``."""
    a = math.radians(angle_deg)
    return at[0] + math.sin(a) * length, at[1] - math.cos(a) * length


def wing_part(name: str, boxes, folded, opened, paint: Painter) -> list[Cube]:
    """Pair of wing parts that turn about their own joint. folded/opened = ((x, y), angle in degrees). The cubes of one
    part share the joint; the static pose is the folded one, WornTruePathArmorModel.poseWings blends the two."""
    (fx, fy), fa = folded
    out = []
    for i, box in enumerate(boxes):
        n = f"{name}{i}" if len(boxes) > 1 else name
        WING_POSES[n] = tuple((round(x, 4), round(y, 4), round(math.radians(ang), 6)) for (x, y), ang in (folded, opened))
        out += pair("body", n, box, paint, offset=(round(fx, 4), round(fy, 4), 0.0), rot=(0.0, 0.0, round(math.radians(fa), 6)))
    return out


def split(light: Painter, dark: Painter, seam: tuple | None = None) -> Painter:
    """One shell, two materials: the wearer's right half (-x) painted by ``light``, the left half by ``dark`` and
    an optional two-texel seam (ramp ``seam``) down the centre line. Splitting the texture instead of the cube
    keeps a single grown shell, so no half can z-fight with the other."""

    def paint(f: Face) -> None:
        a, b = Face(f.name, f.w, f.h), Face(f.name, f.w, f.h)
        light(a)
        dark(b)
        mid = f.w // 2
        for y in range(f.h):
            for x in range(f.w):
                if f.name == "west":
                    on_light = True
                elif f.name == "east":
                    on_light = False
                elif f.name == "south":  # seen from behind, the wearer's right is on the right
                    on_light = x >= mid
                else:
                    on_light = x < mid
                c = (a if on_light else b).px[y][x]
                if c is not None and seam is not None and f.name not in ("west", "east") and x in (mid - 1, mid):
                    first = x == mid - 1
                    if f.name == "up":
                        c = seam[3] if first else seam[2]
                    elif f.name == "down":
                        c = seam[1]
                    else:
                        c = seam[4] if y == 0 and first else seam[3] if first else seam[1]
                f.set(x, y, c)

    return paint


# ============================================================================== BALANCE: Richter der Waage
# Ivory (order) against onyx (chaos), split exactly on the centre line by a gold seam. The judge's scales ride
# on the helmet (they follow the head, so they never cut the helmet when sneaking or looking down).
# The palette is the crown's frozen gold / white / onyx, so the shared atlas stays far below 24 colours.
BAL_IVORY = WHITE
BAL_ONYX = ONYX


def _bal() -> dict[str, list[Cube]]:
    lg_l = legend(BAL_IVORY, GOLD, z=GOLD_DEEP, S=GOLD_SPARK)
    lg_d = legend(BAL_ONYX, GOLD, z=GOLD_DEEP, S=GOLD_SPARK)
    lg_g = legend(GOLD, GOLD, z=GOLD_DEEP, S=GOLD_SPARK)
    gold = trim(lg_g)
    # Ivory half: matt warm plate with a soft rim light. Onyx half: deep and cool with one crisp highlight only.
    helm_back = HELM_BACK
    helm_front = open_face(panel(8, 8, 7))

    def half(lg: dict[str, str], *, open_top: bool, front: list[str], back: list[str], side: list[str]) -> Painter:
        return shell(lg, None, north=front, south=back, side=side, up=helm_up(lg, ridge=False), clear_up=open_top)

    pan = ["dccb", "c43b", "c32b", "bbba"]
    chain = pix(lambda n, x, y, w, h: GOLD[3] if y % 2 == 0 else GOLD[1])
    helmet = [
        Cube("head", "balance_helm", (-4, -8, -4, 8, 8, 8),
             split(half(lg_l, open_top=False, front=helm_front, back=helm_back, side=HELM_SIDE),
                   half(lg_d, open_top=False, front=helm_front, back=helm_back, side=HELM_SIDE), GOLD), HELM_GROW),
        # Justitia's blindfold: one gold band round the head at eye height (open top and bottom)
        Cube("head", "balance_blindfold", (-5, -5.6, -5, 10, 1, 10),
             faces(gold, up=ring_only(GOLD), down=ring_only(GOLD)), HELM_GROW - 0.85),  # stands proud of the helm (no z-fight)
        *[replace(c, paint=split(plate(lg_l), plate(lg_d), GOLD)) if c.name == "balance_guard_neck" else
          replace(c, paint=plate(lg_d, trim_bottom=True)) if c.name == "balance_guard_cheek_left" else c
          for c in helm_guards("balance_guard", gold, plate(lg_l, trim_bottom=True), plate(lg_l))
          if not c.name.endswith("brow")],  # the blindfold is the brow
        Cube("head", "balance_comb", (-1, -10.4, -4, 2, 2, 8), gold),
        # the scales of judgement: a small crest on the comb, beam, chains and two level pans (light | dark)
        Cube("head", "balance_scale_post", (-0.5, -13, -0.5, 1, 3, 1), bar(GOLD)),
        Cube("head", "balance_scale_beam", (-7, -13.5, -0.5, 14, 1, 1), bar(GOLD), 0.05),
        Cube("head", "balance_scale_finial", (-1, -15.4, -1, 2, 2, 2),
             faces(gold, north=grid(["4u", "3v"], {**lg_g, "4": BAL_IVORY[4], "3": BAL_IVORY[2],
                                                   "u": BAL_ONYX[1], "v": BAL_ONYX[3]}),
                   south=grid(["u4", "v3"], {**lg_g, "4": BAL_IVORY[4], "3": BAL_IVORY[2],
                                             "u": BAL_ONYX[1], "v": BAL_ONYX[3]}))),
        *pair("head", "balance_scale_chain", (-6.8, -12.5, -0.5, 1, 2, 1), chain),
        Cube("head", "balance_scale_pan_light", (-8.3, -10.5, -2, 4, 1, 4), faces(plate(lg_l), up=grid(pan, lg_l))),
        Cube("head", "balance_scale_pan_dark", (4.3, -10.5, -2, 4, 1, 4), faces(plate(lg_d), up=grid(pan, lg_d))),
    ]
    chest_front, chest_back = CHEST_FRONT, CHEST_BACK

    # emblem: the taijitu with seed dots in a gold frame (L light, D dark, g gold, G gold shadow)
    emblem = grid(["GLLLDG",
                   "LLDLDD",
                   "LLLLDD",
                   "LLDDDD",
                   "LLDLDD",
                   "gLDDDG"], {"L": BAL_IVORY[3], "D": BAL_ONYX[2], "g": GOLD[3], "G": GOLD[3]})
    chest = [
        *breastplate("balance_breastplate",
                     split(half(lg_l, open_top=True, front=chest_front, back=chest_back, side=CHEST_SIDE),
                           half(lg_d, open_top=True, front=chest_front, back=chest_back, side=CHEST_SIDE), GOLD)),
        Cube("body", "balance_emblem", (-3, 0.6, -4.75, 6, 6, 1), faces(gold, north=emblem), -0.3),
        Cube("body", "balance_gorget", (-3, -1.2, -3, 6, 2, 6),
             faces(trim(lg_g), up=ring_only(GOLD), down=clear)),
        *taper([Cube("right_arm", "balance_sleeve_light", (-3, -2, -2, 4, 12, 4),
                     shell(lg_l, None, north=SLEEVE, south=SLEEVE, side=SLEEVE)),
                Cube("left_arm", "balance_sleeve_dark", (-1, -2, -2, 4, 12, 4),
                     shell(lg_d, None, north=SLEEVE, south=SLEEVE, side=SLEEVE), mirror=True)], SLEEVE_CUT),
        *two_halves(chest_plates("balance", lg_l), chest_plates("balance", lg_d)),
    ]
    legs = [
        Cube("body", "balance_belt", (-4, 8, -2, 8, 4, 4),
             split(faces(plate(lg_l, trim_bottom=True), up=clear, down=clear),
                   faces(plate(lg_d, trim_bottom=True), up=clear, down=clear), GOLD), BELT_GROW),
        *taper([Cube("right_leg", "balance_greave_light", (-2, 0, -2, 4, 12, 4),
             shell(lg_l, None, north=GREAVE, south=GREAVE, side=GREAVE, side_outer=GREAVE, clear_up=True)),
             Cube("left_leg", "balance_greave_dark", (-2, 0, -2, 4, 12, 4),
             shell(lg_d, None, north=GREAVE, south=GREAVE, side=GREAVE, side_outer=GREAVE, clear_up=True), LEG_LIFT,
             mirror=True)], GREAVE_CUT),
        *two_halves(*(leg_plates("balance", solid(GOLD[2]), edged(lg, "bottom"), solid(GOLD[2])) for lg in (lg_l, lg_d))),
    ]
    boots = [
        Cube("right_leg", "balance_sabaton_light", (-2, 6, -2, 4, 6, 4),
             shell(lg_l, None, north=SABATON, south=SABATON, side=SABATON, clear_up=True, clear_down=False), BOOT_GROW),
        Cube("left_leg", "balance_sabaton_dark", (-2, 6, -2, 4, 6, 4),
             shell(lg_d, None, north=SABATON, south=SABATON, side=SABATON, clear_up=True, clear_down=False),
             BOOT_GROW + LEG_LIFT, mirror=True),
        *two_halves(*(boot_plates("balance", edged(lg, "bottom"), solid(lg["2"])) for lg in (lg_l, lg_d))),
    ]
    return {"HELMET": helmet, "CHESTPLATE": chest, "LEGGINGS": legs, "BOOTS": boots, "CROWN": _crown()}


# ============================================================================ CELESTIAL: Seraph der sechs Flügel
# Isaiah 6:2: two wings veil the face, two cover the feet, two fly; seraphim are "the burning ones", so every
# feather ends in fire and the coal burns on the chest. Fire tips, flame crest, coal and halo glow.
HOLY = ("#8d88a6", "#c6c4da", "#e9e8f4", "#fafaff", "#ffffff")  # radiant white, cool lavender shadow
FIRE = ("#8a1e08", "#d4480e", "#ff8f20", "#ffd25e", "#fff6c8")  # glowing seraph fire


def _cel() -> dict[str, list[Cube]]:
    lg = legend(HOLY, GOLD, gem=FIRE, strap=(GOLD[0], GOLD[1], GOLD[2]), z=GOLD_DEEP, S=GOLD_SPARK)
    fire = legend(FIRE, GOLD, gem=FIRE, z=GOLD_DEEP)
    gold = trim(lg)
    helm_front = open_face(panel(8, 8, 7))
    chest_front = CHEST_FRONT
    fea = quiet_feather(HOLY, GOLD)
    fea_up = quiet_feather(HOLY, GOLD, tip_at_bottom=False)

    def halo_fn(n, x, y, w, h):
        rim = x in (0, w - 1) or y in (0, h - 1)
        if n == "up":
            return (FIRE[4] if (x, y) == (0, 0) else FIRE[3]) if rim else None
        if n == "down":
            return GOLD[1] if rim else None
        return FIRE[3] if x % 3 == 1 else GOLD[3]

    halo_ring = pix(halo_fn)
    helmet = [
        helm("celestial_helm", shell(lg, None, north=helm_front, south=HELM_BACK, side=HELM_SIDE, up=helm_up(lg))),
        # the halo: a burning circlet round the crown of the helm
        Cube("head", "celestial_halo", (-4, -9.6, -4, 8, 1, 8), halo_ring, 0.45),
        Cube("head", "celestial_flame", (-1, -14, -1, 2, 4, 2),
             faces(gem(fire), north=grid(["qp", "pn", "nm", "mk"], fire), south=grid(["pn", "nm", "nm", "mk"], fire),
                   up=grid(["qq", "qp"], fire))),
        *helm_guards("celestial_guard", gold, plate(lg, trim_bottom=True), plate(lg, trim_bottom=True)),
        # winged helm: three feathers on each temple, swept back like a fan
        *[c for i, (length, tilt, y) in enumerate(((8, -0.62, -4.6), (7, -1.0, -3.6), (5, -1.4, -2.7))) for c in
          pair("head", f"celestial_helm_wing{i}", (-0.5, -length, -1, 1, length, 2), fea_up,
               offset=(-5.9 - 0.22 * i, y, -1.6 + 0.5 * i), rot=(tilt, 0.0, 0.0))],
        *pair("head", "celestial_wing_boss", (-6.6, -5.2, -3.2, 2, 3, 3), faces(gold, west=grid(["dec", "cqb", "cba"], fire))),
    ]
    # one pair of angel wings: arm, hand and two layers of feathers
    edge = bar(GOLD)
    plume = fea
    covert = quiet_feather(HOLY, HOLY)
    wings: list[Cube] = []
    root, arm, hand = (-2.0, 4.0), (-38, -58), (-178, -84)   # (folded, open) angles of the two bones
    wrist = [_reach(root, 7, a) for a in arm]
    wings += wing_part("celestial_wing_arm", [(-1, -7.5, 5.2, 2, 8, 2)], (root, arm[0]), (root, arm[1]), edge)
    wings += wing_part("celestial_wing_hand", [(-1, -6.5, 5.1, 2, 7, 2)], (wrist[0], hand[0]), (wrist[1], hand[1]), edge)
    # flight feathers from the tip inwards: (bone, distance along it, length, folded angle, open angle)
    flight = [("hand", 6, 11, -4, 78), ("hand", 4.6, 13, -6, 63), ("hand", 3.2, 13, -8, 49), ("hand", 1.8, 12, -10, 36),
              ("hand", 0.4, 11, -12, 25), ("arm", 5, 10, -10, 14), ("arm", 3, 9, -8, 6), ("arm", 1, 7, -6, 0)]
    short = [("hand", 5.4, 6, -5, 70), ("hand", 3.2, 6, -8, 48), ("hand", 1.0, 6, -11, 29), ("arm", 4.4, 5, -9, 11),
             ("arm", 2, 5, -7, 3)]
    for kind, feathers, z, paint in (("feather", flight, 5.45, plume), ("covert", short, 6.6, covert)):
        for i, (bone, t, length, fold, spread) in enumerate(feathers):
            at = [_reach(root, t, arm[k]) if bone == "arm" else _reach(wrist[k], t, hand[k]) for k in (0, 1)]
            wings += wing_part(f"celestial_wing_{kind}{i}", [(-2, 0, z + 0.11 * i, 4, length, 1)],
                               (at[0], fold), (at[1], spread), paint)
    chest = [
        *breastplate("celestial_breastplate", shell(lg, None, north=chest_front, south=CHEST_BACK, side=CHEST_SIDE,
                                                   clear_up=True)),
        *jewel("celestial", solid(GOLD[2]), solid(FIRE[3])),
        Cube("body", "celestial_gorget", (-3, -1.2, -3, 6, 2, 6),
             faces(trim(lg), up=ring_only(GOLD), down=clear)),
        # wing mount: carries the wings clear of the arms' swing
        Cube("body", "celestial_wing_mount", (-3, 3, 2.6, 6, 6, 4),
             gold),
        *wings,
        *sleeves("celestial_sleeve", shell(lg, None, north=SLEEVE, south=SLEEVE, side=SLEEVE)),
        *chest_plates("celestial", lg),
    ]
    legs = [
        belt("celestial_belt", shell(lg, None, north=BELT, south=BELT, side=BELT_SIDE, clear_up=True)),
        *greaves("celestial_greave", shell(lg, None, north=GREAVE, south=GREAVE, side=GREAVE,
                                           side_outer=GREAVE, clear_up=True)),
        *leg_plates("celestial", solid(GOLD[2]), edged(lg, "bottom"), solid(GOLD[2])),
    ]
    boots = [
        *sabatons("celestial_sabaton", shell(lg, None, north=SABATON, south=SABATON, side=SABATON, clear_up=True,
                                             clear_down=False)),
        *boot_plates("celestial", edged(lg, "bottom"), solid(lg["2"])),
    ]
    return {"HELMET": helmet, "CHESTPLATE": chest, "LEGGINGS": legs, "BOOTS": boots}


# ============================================================================== LIVING: Uralter Baumgeist
# An ancient tree spirit: grey old-wood bark with deep grooves and moss, a leaf canopy on the head, branches
# with leaf clumps growing out of the shoulders, fly agarics, bracket fungi and roots gripping the ground.
# The living crystal heart and the eyes in the bark mask glow.
OLDBARK = ("#1d1612", "#3a2d22", "#5a4733", "#7c6446", "#a08660")
GREEN = ("#1a3416", "#2c5a1c", "#3f8a2c", "#62b03a", "#a6d85a")  # moss trim and canopy leaves share one ramp
LIFE = ("#0c4f3c", "#169a63", "#4fdc95", "#c8ffe6")


def _old_bark(f: Face, x: int, y: int, ch: str) -> str | None:
    """Old-wood grain: vertical grooves stepping every four rows, never noise."""
    groove = (x + (y // 4) + (1 if f.name in ("west", "south") else 0)) % 3 == 0
    if ch == "2" and groove:
        return OLDBARK[1]
    if ch == "3" and groove:
        return OLDBARK[2]
    return None


GREEN_DIM = ("#142a12", "#1a3416", "#2c5a1c", "#3f8a2c", "#62b03a")  # moss trim, darker than the leaves


def _living() -> dict[str, list[Cube]]:
    lg = legend(OLDBARK, GREEN_DIM, gem=LIFE + (LIFE[3],), strap=(OLDBARK[1], GREEN[1], GREEN[2]),
                extra=(GREEN[1], GREEN[2], GREEN[3], GREEN[4], "#d2f7a0"))
    leaf_lg = {**lg, "u": GREEN[0], "v": GREEN[1], "w": GREEN[2], "x": GREEN[3], "y": GREEN[4]}
    leaves = leaf_clump(leaf_lg)
    wood = plate(lg, _old_bark)
    stick = bar(OLDBARK)
    helm_front = open_face(panel(8, 8, 7))
    # stag antlers: thick at the temple, one fork forward, young leaves at the tips
    antlers, a1 = branch("head", "living_antler_root", (-4.6, -5.0, 0), 5, -72, stick, w=2, d=2, z0=-1)
    more, a2 = branch("head", "living_antler_beam", (a1[0] + 0.6, a1[1] + 0.4, 0), 7, -22, stick, w=2, d=2, z0=-1.05)
    antlers += more
    more, _ = branch("head", "living_antler_tine", (a1[0] - 0.9, a1[1] - 2.2, 0), 4, -66, stick, z0=-0.5)
    antlers += more
    more, _ = branch("head", "living_antler_tip", (a2[0] + 0.1, a2[1] + 0.6, 0), 4, 14, stick, z0=-0.5)
    antlers += more
    antlers += pair("head", "living_antler_leaf", (-1.5, -1, -1.5, 3, 2, 3), leaves, offset=(a2[0] - 1.4, a2[1] + 0.2, 0),
                    rot=(0.0, 0.0, -0.3))
    helmet = [
        helm("living_helm", shell(lg, _old_bark, north=helm_front, south=HELM_BACK, side=HELM_SIDE,
                                  up=helm_up(lg, tex=_old_bark))),
        *helm_guards("living_guard", trim(lg), wood, wood),
        # leaf cap that grows out of the helm, lower on one side
        Cube("head", "living_canopy", (-5, -11, -5, 10, 2, 10), leaves, 0.05),
        Cube("head", "living_canopy_top", (-4, -13, -3, 7, 2, 7), leaves),
        *antlers,
    ]
    court = legend(OLDBARK, GOLD)                        # the plates are heartwood with golden rims
    leaf = solid(GREEN[2])
    chest = [
        *breastplate("living_breastplate", shell(lg, _old_bark, north=CHEST_FRONT,
                                                south=CHEST_BACK, side=CHEST_SIDE, clear_up=True)),
        Cube("body", "living_moss_collar", (-3.5, -1.2, -3, 7, 2, 6), faces(trim(lg), up=ring_only(GREEN), down=clear)),
        *sleeves("living_sleeve", shell(lg, _old_bark, north=SLEEVE, south=SLEEVE, side=SLEEVE)),
        *jewel("living", solid(GOLD[2]), solid(LIFE[2])),
        *chest_plates("living", court, leaf),
        # a low bush on each shoulder; nothing reaches up beside the head
        *pair("right_arm", "living_shoulder_leaves", (-4.6, -1.7, -2, 3, 2, 4), leaves, 0.1, offset=(0.7, -3.35, 0.0),
              rot=(0.0, 0.0, -0.24)),
    ]
    legs = [
        belt("living_belt", shell(lg, _old_bark, north=BELT, south=BELT, side=BELT_SIDE, clear_up=True)),
        *greaves("living_greave", shell(lg, _old_bark, north=GREAVE, south=GREAVE, side=GREAVE,
                                        side_outer=GREAVE, clear_up=True)),
        *leg_plates("living", solid(GOLD[2]), edged(court, "bottom"), solid(GOLD[2])),
    ]
    boots = [
        *sabatons("living_sabaton", shell(lg, _old_bark, north=SABATON, south=SABATON, side=SABATON, clear_up=True,
                                          clear_down=False)),
        *boot_plates("living", edged(court, "bottom"), solid(court["2"])),
    ]
    return {"HELMET": helmet, "CHESTPLATE": chest, "LEGGINGS": legs, "BOOTS": boots}


# ================================================================================ VOID: Gehörnter Abgrundfürst
# The horned prince of the abyss: obsidian that swallows light, curled horns, bat wings with three finger bones,
# a maw on the belt and claws on the feet. Only the void itself shines: eyes, cracks, horn and spike tips glow.
MAGENTA = ("#4a0850", "#9a1aa8", "#e040e6", "#ff9cf6", "#fff0ff")
WING_SKIN = ("#2a1238", "#4b2266")
HORN = ("#0e0a1c", "#241a36", "#3a2c52", "#5a4678", "#7e68a0")
TEETH = ("#7c7290", "#cfc8dc", "#f4f0fa")


def _void_chips(f: Face, x: int, y: int, ch: str) -> str | None:
    """Obsidian plate: no chips (calm plates; the amethyst trim is the contrast edge)."""
    # plates stay calm (13.12.2026): the chips and the obsidian shard pattern read as noise at a distance
    return None


# Plain shells (27.12.2026, Momik: "simpel und gut aussehend"): one quiet plate per part, one trim line where a part ends.
def panel(w: int, h: int, *lines: int) -> list[str]:
    """Plate with a lit top row and a shaded foot; ``lines`` = rows that are trim (two rows running = a band)."""
    rows = ["3" * w] + ["2" * w] * (h - 2) + ["1" * w]
    for y in lines:
        rows[y] = ("c" if y - 1 in lines else "d") * w
    return rows


HELM_SIDE = HELM_BACK = panel(8, 8, 7)
CHEST_FRONT = CHEST_BACK = panel(8, 12, 7)
CHEST_SIDE = panel(4, 12, 7)
SLEEVE = panel(4, 12, 10, 11)
GREAVE = panel(4, 12)
SABATON = panel(4, 6, 0, 5)
BELT, BELT_SIDE = panel(8, 4, 0), panel(4, 4, 0)


def _void() -> dict[str, list[Cube]]:
    lg = legend(OBSIDIAN, AMETHYST_DIM, gem=MAGENTA, extra=(TEETH[0], TEETH[1], TEETH[2], MAGENTA[1], MAGENTA[2]))
    obs = _void_chips
    helm_front = open_face(panel(8, 8, 7))
    horn = tipped(HORN, MAGENTA, 2)
    hornb = bar((HORN[0], HORN[1], HORN[2], HORN[3], HORN[2]))  # no light end faces at the joints
    spike = tipped(OBSIDIAN, MAGENTA, 1)
    # wing skin: one flat violet tone, only the trailing edge is darker
    skin = pix(lambda n, x, y, w, h: WING_SKIN[1] if n in ("north", "south") else WING_SKIN[0])
    helmet = [helm("void_helm", shell(lg, obs, north=helm_front, south=HELM_BACK, side=HELM_SIDE,
                                      up=helm_up(lg, tex=obs)))]
    # ram-like horns: four overlapping pieces that turn upwards and get thinner, no visible joints
    at = (-4.4, -4.4)
    for i, (length, angle, thick) in enumerate(((5, -82, 2), (4, -50, 2), (5, -18, 2), (4, 12, 1))):
        c, end = branch("head", f"void_horn{i}", (at[0], at[1], 0), length, angle, hornb, w=thick, d=thick,
                        z0=-thick / 2 - 0.1 * i)
        helmet += c
        back = 0.9
        a = math.radians(angle)
        at = (end[0] - math.sin(a) * back, end[1] + math.cos(a) * back)
    c, _ = branch("head", "void_horn_tip", (at[0], at[1], 0), 4, 34, horn, z0=-0.5)
    helmet += c
    helmet += helm_guards("void_guard", faces(trim(lg), north=grid(["dbnnbbnnbb"], lg)),  # two burning eyes in the brow
                          plate(lg, obs, trim_bottom=True), plate(lg, obs, trim_bottom=True), 6)
    helmet += [Cube("head", "void_crest", (-1, -10.6, -4, 2, 2, 8), plate(lg, obs)),
               *[Cube("head", f"void_crest_spike{i}", (-0.5, -ln, -0.5, 1, ln, 1), spike, offset=(0, -10, z), rot=(-0.5, 0.0, 0.0))
                 for i, (z, ln) in enumerate(((-3, 4), (0, 3), (3, 2)))]]
    chest = [
        *breastplate("void_breastplate", shell(lg, obs, north=CHEST_FRONT, south=CHEST_BACK, side=CHEST_SIDE,
                                              clear_up=True)),
        Cube("body", "void_gorget", (-3, -1.2, -3, 6, 2, 6),
             faces(trim(lg), up=ring_only(AMETHYST), down=clear)),
        # carries the wings clear of the arms
        Cube("body", "void_wing_mount", (-2, 3, 2.7, 4, 6, 4), plate(lg, obs)),
        *sleeves("void_sleeve", shell(lg, obs, north=SLEEVE, south=SLEEVE, side=SLEEVE)),
        *jewel("void", solid(AMETHYST[2]), solid(MAGENTA[2])),
        *chest_plates("void", lg),
        *branch("right_arm", "void_pauldron_spike", (-3.2, -2.2, 0), 4, -35, spike)[0],
    ]
    # one pair of bat wings: arm, claw at the wrist, three finger bones and the skin between them in steps
    root, arm = (-2.0, 4.0), (-40, -56)
    wrist = [_reach(root, 8, a) for a in arm]
    chest += wing_part("void_wing_arm", [(-1, -8.5, 5.2, 2, 9, 2)], (root, arm[0]), (root, arm[1]), hornb)
    chest += wing_part("void_wing_claw", [(-0.5, -4, 5.7, 1, 4, 1)], (wrist[0], -8), (wrist[1], -28), spike)
    fingers = ((16, -194, -84), (15, -189, -114), (12, -184, -144))
    for i, (ln, fold, spread) in enumerate(fingers):
        chest += wing_part(f"void_wing_finger{i}", [(-0.5, -ln, 6.2 + 0.13 * i, 1, ln, 1)],
                           (wrist[0], fold), (wrist[1], spread), horn)
    # the skin hangs from the finger above it and widens in steps towards the tips
    for i, (steps, fold, spread) in enumerate((((3, 6, 10, 13), *fingers[0][1:]), ((3, 6, 10, 12), *fingers[1][1:]),
                                               ((3, 5, 8, 10), *fingers[2][1:]), ((3, 5, 8), -181, -168))):
        ends = (1, *steps[1:])
        chest += wing_part(f"void_wing_skin{i}_", [(-w, -r1, 5.45 + 0.13 * i, w, r1 - r0, 1)
                                                   for r0, r1, w in zip(ends, ends[1:], (3, 5, 7))],
                           (wrist[0], fold), (wrist[1], spread), skin)
    legs = [
        belt("void_belt", shell(lg, obs, north=BELT, south=BELT, side=BELT_SIDE, clear_up=True)),
        *greaves("void_greave", shell(lg, obs, north=GREAVE, south=GREAVE, side=GREAVE, clear_up=True)),
        *leg_plates("void", solid(AMETHYST_DIM[2]), edged(lg, "bottom"), solid(AMETHYST_DIM[2])),
    ]
    boots = [
        *sabatons("void_sabaton", shell(lg, obs, north=SABATON, south=SABATON, side=SABATON, clear_up=True,
                                        clear_down=False)),
        *boot_plates("void", edged(lg, "bottom"), solid(lg["2"])),
    ]
    return {"HELMET": helmet, "CHESTPLATE": chest, "LEGGINGS": legs, "BOOTS": boots}


# Glowing colours per set: a texel in one of these colours is copied to ``true_<set>_layer_<n>_glow.png`` and
# rendered full bright by WornArmorGlowLayer (RenderType.eyes). The Armor of Balance stays unlit: the neutral
# does not shine.
EMISSIVE = {
    "celestial": {FIRE[2], FIRE[3], FIRE[4]},
    "living": {LIFE[2], LIFE[3]},
    "void": {MAGENTA[2], MAGENTA[3], MAGENTA[4]},
    "balance": set(),
}


SETS = {"balance": _bal, "celestial": _cel, "living": _living, "void": _void}
SLOT_METHOD = {  # method names kept stable for the Java callers and contracts
    ("void", "HELMET"): "addVoidHelmetDetails", ("void", "CHESTPLATE"): "addVoidCrystalKnightDetails",
    ("void", "LEGGINGS"): "addVoidLegDetails", ("void", "BOOTS"): "addVoidBootDetails",
    ("celestial", "HELMET"): "addCelestialHelmetDetails", ("celestial", "CHESTPLATE"): "addCelestialChestDetails",
    ("celestial", "LEGGINGS"): "addCelestialLegDetails", ("celestial", "BOOTS"): "addCelestialBootDetails",
    ("living", "HELMET"): "addLivingHelmetDetails", ("living", "CHESTPLATE"): "addLivingChestDetails",
    ("living", "LEGGINGS"): "addLivingLegDetails", ("living", "BOOTS"): "addLivingBootDetails",
    ("balance", "HELMET"): "addBalanceHelmetDetails", ("balance", "CHESTPLATE"): "addBalanceChestDetails",
    ("balance", "LEGGINGS"): "addBalanceLegDetails", ("balance", "BOOTS"): "addBalanceBootDetails",
    ("balance", "CROWN"): "addBalancedCrown",
}
LAYER_OF_SLOT = {"HELMET": 1, "CHESTPLATE": 1, "BOOTS": 1, "CROWN": 1, "LEGGINGS": 2}


# ----------------------------------------------------------------------------------------- atlas
def region_size(w: int, h: int, d: int) -> tuple[int, int]:
    return 2 * (w + d), d + h


def face_rects(u: int, v: int, w: int, h: int, d: int) -> dict[str, tuple[int, int, int, int]]:
    """Vanilla ModelPart.Cube UV rectangles (x, y, width, height)."""
    return {
        "up": (u + d, v, w, d),
        "down": (u + d + w, v, w, d),
        "west": (u, v + d, d, h),
        "north": (u + d, v + d, w, h),
        "east": (u + d + w, v + d, d, h),
        "south": (u + 2 * d + w, v + d, w, h),
    }


def pack(cubes: list[Cube]) -> dict[str, tuple[int, int]]:
    """Deterministic first-fit packing of every distinct atlas key outside the reserved vanilla area."""
    sizes: dict[str, tuple[int, int]] = {}
    for c in cubes:
        size = region_size(*c.dims)
        if c.key in sizes and sizes[c.key] != size:
            raise ValueError(f"atlas key {c.key} reused with different sizes")
        sizes[c.key] = size
    used = [[False] * TEX_W for _ in range(TEX_H)]
    rx, ry, rw, rh = RESERVED
    for y in range(ry, ry + rh):
        for x in range(rx, rx + rw):
            used[y][x] = True
    out: dict[str, tuple[int, int]] = {}
    for key in sorted(sizes, key=lambda k: (-sizes[k][1], -sizes[k][0], k)):
        w, h = sizes[key]
        placed = False
        for y in range(0, TEX_H - h + 1):
            for x in range(0, TEX_W - w + 1):
                if all(not used[yy][xx] for yy in range(y, y + h) for xx in range(x, x + w)):
                    for yy in range(y, y + h):
                        for xx in range(x, x + w):
                            used[yy][xx] = True
                    out[key] = (x, y)
                    placed = True
                    break
            if placed:
                break
        if not placed:
            raise ValueError(f"atlas full: cannot place {key} ({w}x{h})")
    return out


def paint_atlas(cubes: list[Cube]) -> Image.Image:
    """Paint the material map: one texel per model unit."""
    img = Image.new("RGBA", (TEX_W, TEX_H), (0, 0, 0, 0))
    done: set[str] = set()
    for c in cubes:
        if c.key in done:
            continue
        done.add(c.key)
        u, v = c.tex
        w, h, d = c.dims
        swap = {"west": "east", "east": "west"}
        for name, (x, y, fw, fh) in face_rects(u, v, w, h, d).items():
            f = Face(swap.get(name, name) if c.mirror else name, fw, fh)
            c.paint(f)
            for yy in range(fh):
                for xx in range(fw):
                    col = f.px[yy][fw - 1 - xx] if c.mirror else f.px[yy][xx]
                    if col is not None:
                        img.putpixel((x + xx, y + yy), _rgb(col))
    return img


def palette_size(img: Image.Image) -> int:
    return sum(1 for _, c in img.getcolors(img.width * img.height) if c[3])


MAX_COLOURS = 256  # material surfaces add in-between tones of every ramp


def material_ramps() -> list:
    """Painted ramp -> material of tools/item_art/relief.py."""
    return [(GOLD, "gold"), (WHITE, "ivory"), (ONYX, "onyx"), (OBSIDIAN, "obsidian"), (AMETHYST_DIM, "amethyst"),
            (AMETHYST, "amethyst"), (HOLY, "holy"), (OLDBARK, "wood"), (GREEN_DIM, "moss"), (GREEN, "moss"),
            (HORN, "horn"), (WING_SKIN, "skin"), (FIRE, "fire"), (LIFE, "life"), (MAGENTA, "magenta"),
            ((GOLD_DEEP, GOLD_SPARK), "gold")]


DENSITY = 8   # texels per model unit, like the crowns; the Java model keeps its 256 x 128 UV size


def material_surface(img: Image.Image, cubes: list, emissive: set[str]) -> tuple[Image.Image, Image.Image]:
    """The painted material map worked into real surfaces (relief.py), cube face by cube face, and its glow layer."""
    sys.path.insert(0, str(REPO_ROOT / "tools/item_art"))
    import relief
    areas = [(c.name, name, *rect) for c in cubes for name, rect in face_rects(*c.tex, *c.dims).items()]
    return relief.work(img, material_ramps(), areas, DENSITY, emissive)


# ----------------------------------------------------------------------------------------- build
@dataclass
class Build:
    slots: dict[str, dict[str, list[Cube]]]  # set -> slot -> cubes (with tex assigned)
    textures: dict[str, Image.Image]  # file name -> image


def build() -> Build:
    slots: dict[str, dict[str, list[Cube]]] = {}
    textures: dict[str, Image.Image] = {}
    for set_name, factory in SETS.items():
        per_slot = factory()
        for layer in (1, 2):
            cubes = [c for slot, cs in per_slot.items() if LAYER_OF_SLOT[slot] == layer for c in cs]
            origin = pack(cubes)
            for c in cubes:
                c.tex = origin[c.key]
            img, glow = material_surface(paint_atlas(cubes), cubes, EMISSIVE[set_name])
            if palette_size(img) > MAX_COLOURS:
                raise ValueError(f"true_{set_name}_layer_{layer}: {palette_size(img)} colours > {MAX_COLOURS}")
            textures[f"true_{set_name}_layer_{layer}.png"] = img
            if glow.getbbox() is not None:
                textures[f"true_{set_name}_layer_{layer}_glow.png"] = glow
        names: dict[tuple[str, str], str] = {}
        for slot, cs in per_slot.items():
            for c in cs:
                if (c.bone, c.name) in names:
                    raise ValueError(f"duplicate part {c.bone}/{c.name} in {set_name}")
                names[(c.bone, c.name)] = slot
        slots[set_name] = per_slot
    # The True Void chestplate keeps its own file name in TruePathArmorItem; it is the same atlas.
    textures["true_void_chestplate_layer_1.png"] = textures["true_void_layer_1.png"].copy()
    textures["true_void_chestplate_layer_1_glow.png"] = textures["true_void_layer_1_glow.png"].copy()
    return Build(slots, textures)


# ----------------------------------------------------------------------------------------- java
def jf(v: float) -> str:
    s = f"{v:.7f}".rstrip("0").rstrip(".")
    if s in ("-0", ""):
        s = "0"
    return s + "F"


def java_cube(c: Cube) -> str:
    x, y, z, w, h, d = c.box
    args = ", ".join(jf(a) for a in (x, y, z, w, h, d))
    grow = f", new CubeDeformation({jf(c.grow)})"
    if c.rot is not None:
        ox, oy, oz = c.offset or (0.0, 0.0, 0.0)
        pose = "PartPose.offsetAndRotation(" + ", ".join(jf(a) for a in (ox, oy, oz, *c.rot)) + ")"
    elif c.offset is not None:
        pose = "PartPose.offset(" + ", ".join(jf(a) for a in c.offset) + ")"
    else:
        pose = "PartPose.ZERO"
    return (f'        root.getChild("{c.bone}").addOrReplaceChild("{c.name}",\n'
            f"                CubeListBuilder.create().texOffs({c.tex[0]}, {c.tex[1]})"
            f".addBox({args}{grow}),\n"
            f"                {pose});\n")


def java_source(b: Build) -> str:
    out = [JAVA_HEAD]
    out.append("    /** Wing parts without _right/_left, and for the right one: x, y, z turn folded, then the same three open. */\n")
    out.append("    private static final String[] WING_PARTS = {\n"
               + "".join(f'            "{n}",\n' for n in WING_POSES) + "    };\n")
    out.append("    private static final float[][] WING_POSES = {\n"
               + "".join("            {" + ", ".join(jf(v) for v in (*f, *o)) + "},\n" for f, o in WING_POSES.values()) + "    };\n\n")
    for (set_name, slot), method in SLOT_METHOD.items():
        out.append(f"    private static void {method}(PartDefinition root) {{\n")
        for c in b.slots[set_name][slot]:
            out.append(java_cube(c))
        out.append("    }\n\n")
    out[-1] = "    }\n"
    out.append("}\n")
    return "".join(out)


JAVA_HEAD = '''package com.Momik.usless_mobs.client;

import com.Momik.usless_mobs.item.TruePathArmorItem;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.model.geom.PartPose;
import net.minecraft.client.model.geom.builders.CubeDeformation;
import net.minecraft.client.model.geom.builders.CubeListBuilder;
import net.minecraft.client.model.geom.builders.LayerDefinition;
import net.minecraft.client.model.geom.builders.MeshDefinition;
import net.minecraft.client.model.geom.builders.PartDefinition;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ArmorItem;

/**
 * Worn model of the True Path armour, the Armor of Balance and the worn balanced crown.
 *
 * <p>GENERATED by {@code tools/armor_graphics/build_true_path_worn.py} together with the matching
 * {@code textures/models/armor/true_*_layer_*.png} atlases. Do not edit by hand: change the spec there and
 * rerun the script, otherwise cubes and painted atlas areas drift apart.
 *
 * <p>The vanilla humanoid cubes stay (HumanoidModel needs the parts) but are not inflated and sample the
 * transparent 64 x 32 corner of each atlas, so only the named cuboids below are visible. Every cuboid is a
 * child of the bone it follows, so arm and leg pieces swing with the limbs.
 */
public class WornTruePathArmorModel extends HumanoidModel<LivingEntity> {
    private WornTruePathArmorModel(ModelPart root) {
        super(root);
    }

    public static WornTruePathArmorModel create(TruePathArmorItem.Path path, ArmorItem.Type type) {
        MeshDefinition mesh = HumanoidModel.createMesh(new CubeDeformation(0.0F), 0.0F);
        PartDefinition root = mesh.getRoot();
        if (path == TruePathArmorItem.Path.VOID) {
            if (type == ArmorItem.Type.HELMET) {
                addVoidHelmetDetails(root);
            } else if (type == ArmorItem.Type.CHESTPLATE) {
                addVoidCrystalKnightDetails(root);
            } else if (type == ArmorItem.Type.LEGGINGS) {
                addVoidLegDetails(root);
            } else {
                addVoidBootDetails(root);
            }
        } else if (path == TruePathArmorItem.Path.CELESTIAL) {
            if (type == ArmorItem.Type.HELMET) {
                addCelestialHelmetDetails(root);
            } else if (type == ArmorItem.Type.CHESTPLATE) {
                addCelestialChestDetails(root);
            } else if (type == ArmorItem.Type.LEGGINGS) {
                addCelestialLegDetails(root);
            } else {
                addCelestialBootDetails(root);
            }
        } else {
            if (type == ArmorItem.Type.HELMET) {
                addLivingHelmetDetails(root);
            } else if (type == ArmorItem.Type.CHESTPLATE) {
                addLivingChestDetails(root);
            } else if (type == ArmorItem.Type.LEGGINGS) {
                addLivingLegDetails(root);
            } else {
                addLivingBootDetails(root);
            }
        }
        return new WornTruePathArmorModel(LayerDefinition.create(mesh, 256, 128).bakeRoot());
    }

    public static WornTruePathArmorModel createBalancedCrown() {
        MeshDefinition mesh = HumanoidModel.createMesh(new CubeDeformation(0.0F), 0.0F);
        PartDefinition root = mesh.getRoot();
        addBalancedCrown(root);
        return new WornTruePathArmorModel(LayerDefinition.create(mesh, 256, 128).bakeRoot());
    }

    public static WornTruePathArmorModel createBalanced(ArmorItem.Type type) {
        MeshDefinition mesh = HumanoidModel.createMesh(new CubeDeformation(0.0F), 0.0F);
        PartDefinition root = mesh.getRoot();
        if (type == ArmorItem.Type.HELMET) {
            addBalanceHelmetDetails(root);
        } else if (type == ArmorItem.Type.CHESTPLATE) {
            addBalanceChestDetails(root);
        } else if (type == ArmorItem.Type.LEGGINGS) {
            addBalanceLegDetails(root);
        } else {
            addBalanceBootDetails(root);
        }
        return new WornTruePathArmorModel(LayerDefinition.create(mesh, 256, 128).bakeRoot());
    }

    public static void showForType(HumanoidModel<?> model, ArmorItem.Type type) {
        model.setAllVisible(false);
        switch (type) {
            case HELMET -> {
                model.head.visible = true;
                model.hat.visible = true;
            }
            case CHESTPLATE -> {
                model.body.visible = true;
                model.rightArm.visible = true;
                model.leftArm.visible = true;
            }
            case LEGGINGS -> {
                model.body.visible = true;
                model.rightLeg.visible = true;
                model.leftLeg.visible = true;
            }
            case BOOTS -> {
                model.rightLeg.visible = true;
                model.leftLeg.visible = true;
            }
        }
    }

    /** Parts that stand on top of a helmet; they make room while a crown is worn over it. */
    private static final String[] CREST_PARTS = {"void_crest", "void_crest_spike0", "void_crest_spike1", "void_crest_spike2",
            "celestial_halo", "celestial_flame", "living_canopy", "living_canopy_top",
            "balance_comb", "balance_scale_post", "balance_scale_beam", "balance_scale_finial",
            "balance_scale_chain_right", "balance_scale_chain_left", "balance_scale_pan_light", "balance_scale_pan_dark"};

    /** What depends on the wearer: the helmet's own crest (hidden under a crown) and the wings. Call after showForType. */
    public static void showCrest(HumanoidModel<?> model, ArmorItem.Type type, LivingEntity wearer) {
        if (type == ArmorItem.Type.CHESTPLATE) {
            poseWings(model, WornWings.openness(wearer));
        }
        if (type != ArmorItem.Type.HELMET) {
            return;
        }
        boolean crest = !WornCrowns.isCrowned(wearer);
        for (String part : CREST_PARTS) {
            if (model.head.hasChild(part)) {
                model.head.getChild(part).visible = crest;
            }
        }
    }

    /** Turns the wings between folded on the back (0) and spread for gliding (1). Does nothing on sets without wings. */
    private static void poseWings(HumanoidModel<?> model, float open) {
        for (int i = 0; i < WING_PARTS.length; i++) {
            if (!model.body.hasChild(WING_PARTS[i] + "_right")) {
                continue;
            }
            float[] pose = WING_POSES[i];
            float x = Mth.lerp(open, pose[0], pose[3]);
            float y = Mth.lerp(open, pose[1], pose[4]);
            float angle = Mth.lerp(open, pose[2], pose[5]);
            ModelPart right = model.body.getChild(WING_PARTS[i] + "_right");
            ModelPart left = model.body.getChild(WING_PARTS[i] + "_left");
            right.x = x;
            left.x = -x;
            right.y = left.y = y;
            right.zRot = angle;
            left.zRot = -angle;
        }
    }

    public static void showCrown(HumanoidModel<?> model) {
        model.setAllVisible(false);
        model.head.visible = true;
        model.hat.visible = true;
    }

'''


def png_bytes(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="only verify that the committed outputs are current")
    ap.add_argument("--uv-debug", type=Path, help="also write an enlarged atlas sheet with part outlines here")
    ap.add_argument("--out-dir", type=Path, help="write a proposal here (textures/models/armor/*, Java alongside) "
                                                 "instead of into the mod")
    args = ap.parse_args(argv)
    if args.out_dir:
        b = build()
        tex_dir = args.out_dir / "textures/models/armor"
        tex_dir.mkdir(parents=True, exist_ok=True)
        for name, img in b.textures.items():
            (tex_dir / name).write_bytes(png_bytes(img))
        (args.out_dir / "WornTruePathArmorModel.java").write_text(java_source(b), encoding="utf-8", newline="\n")
        print(f"proposal: {len(b.textures)} atlases -> {args.out_dir}")
        return 0
    b = build()
    java = java_source(b)
    stale = []
    if JAVA_PATH.read_text(encoding="utf-8") != java:
        stale.append(JAVA_PATH)
    for name, img in b.textures.items():
        path = ARMOR_DIR / name
        if not path.exists():
            stale.append(path)
            continue
        with Image.open(path) as cur:
            if cur.convert("RGBA").tobytes() != img.tobytes() or cur.size != img.size:
                stale.append(path)
    if args.check:
        for p in stale:
            print(f"stale: {p.relative_to(REPO_ROOT)}")
        return 1 if stale else 0
    JAVA_PATH.write_text(java, encoding="utf-8", newline="\n")
    for name, img in b.textures.items():
        (ARMOR_DIR / name).write_bytes(png_bytes(img))
    if args.uv_debug:
        args.uv_debug.mkdir(parents=True, exist_ok=True)
        for name, img in b.textures.items():
            big = Image.new("RGBA", img.size, (40, 40, 48, 255))
            big.alpha_composite(img)
            big.resize((img.width * 6, img.height * 6), Image.NEAREST).save(args.uv_debug / name)
    parts = sum(len(cs) for s in b.slots.values() for cs in s.values())
    print(f"true path worn armour: {parts} cuboids, {len(b.textures)} atlases -> {JAVA_PATH.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
