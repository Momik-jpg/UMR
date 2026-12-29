"""Shared parts of the UMR Core looks: mobs that replace a vanilla mob and must look as if they always belonged to it.

Rules of this folder (UMR Complete keeps its own, richer models in ``mobs/``):

* the body of the vanilla mob: same boxes, same proportions, stiff limbs, one texel per model pixel,
* a texture drawn here from scratch with the few, quiet tones of the vanilla mob,
* one small feature that hints at what the mob can do, made of a handful of blocks,
* clips that move the way vanilla models move: swinging limbs, no knees, no dancing.

``Kinds`` gives every box a material name, ``tone`` picks a tone of a ramp the way vanilla textures do it (small
patches, a lit upper edge), ``biped`` builds the body of zombies and skeletons, the ``*_clip`` functions their clips.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from surface import hash01, hexc, texels
from umr_mob import Bone, box, clip, cycle, kf, wave

Z = [0, 0, 0]
MAIN_ANIMATIONS = Path(__file__).resolve().parents[3] / "src/main/resources/assets/usless_mobs/animations"


class Kinds:
    """Material names of the boxes; two boxes of the same place and size may differ in their inflation."""

    def __init__(self):
        self.of: dict = {}

    @staticmethod
    def _key(bone, origin, size, inflate):
        return bone, *(round(float(v), 3) for v in (*origin, *size, inflate or 0))

    def strip(self, bones: list[Bone]) -> list[Bone]:
        for b in bones:
            for kind, c in b.cubes:
                self.of[self._key(b.name, c[0], c[1], c[2] if len(c) > 2 else 0)] = kind
            b.cubes = [c for _, c in b.cubes]
        return bones

    def material(self, fn):
        """``fn(kind, bone, point, normal)`` returns a colour, ``(colour, True)`` for a glowing one or None for a hole."""
        def material(p, cube, name):
            kind = self.of[self._key(name, cube["origin"], cube["size"], cube.get("inflate"))]
            for tx, ty, point, normal in texels(cube):
                out = fn(kind, name, point, normal)
                colour, glow = out if isinstance(out, tuple) else (out, False)
                if colour is None:
                    continue
                p.img.putpixel((tx, ty), hexc(colour))
                if glow:
                    p.glow.putpixel((tx, ty), hexc(colour))
        return material


def face_uv(p, n) -> tuple[int, int, int]:
    """Texel column, row (upwards) and number of the face a point lies on."""
    x, y, z = p
    if abs(n[0]) > 0.5:
        return math.floor(z), math.floor(y), 1 if n[0] > 0 else 2
    if abs(n[1]) > 0.5:
        return math.floor(x), math.floor(z), 3 if n[1] > 0 else 4
    return math.floor(x), math.floor(y), 5 if n[2] > 0 else 6


def tone(ramp, p, n, base: float = 1.5, salt: int = 0, patch: tuple[int, int] = (2, 2), rough: float = 1.0) -> str:
    """One tone of ``ramp`` (dark to light): patches of ``patch`` texels plus single texels, lit from above."""
    u, v, f = face_uv(p, n)
    big = hash01(u // patch[0], v // patch[1], f, salt)
    small = hash01(u, v, f, salt + 101)
    value = base + rough * (1.5 * (big - 0.5) + 1.1 * (small - 0.5)) + (0.5 if n[1] > 0.5 else -0.8 if n[1] < -0.5 else 0)
    return ramp[min(len(ramp) - 1, max(0, round(value)))]


def rows(art, p, y_top: float, half: float = 4) -> str:
    """The letter of a face drawn as text; the first row is the top, the picture may be asymmetric."""
    j, i = math.floor(y_top - p[1]), math.floor(p[0] + half)
    return art[j][i] if 0 <= j < len(art) and 0 <= i < len(art[j]) else "."


def torn(p, n, bottom: float, depth: int = 3, salt: int = 0) -> bool:
    """True where a rag that ends ragged around ``bottom`` still hangs."""
    u, _, f = face_uv(p, n)
    return p[1] > bottom + math.floor(hash01(u, f, salt) * (depth + 0.99))


# ---------------------------------------------------------------- bodies
def biped(arm: int = 4, leg: int = 4, arms: float = 0.0, cloth: float = 0.25, hat: float = 0.5, legs_cloth: bool = True) -> dict[str, Bone]:
    """Head 8, trunk 8 x 12 x 4, limbs 12 long, each with an outer layer like the drowned's and the stray's.
    ``arms`` is the angle the arms are held at. Boxes are tagged ``skin`` and ``cloth`` (head: ``head`` and ``hat``)."""
    out = {
        "root": Bone("root", None, (0, 0, 0)),
        "body": Bone("body", "root", (0, 24, 0), cubes=[("skin", box(-4, 12, -2, 8, 12, 4)), ("cloth", box(-4, 12, -2, 8, 12, 4, cloth))]),
        "head": Bone("head", "body", (0, 24, 0), cubes=[("head", box(-4, 24, -4, 8, 8, 8)), ("hat", box(-4, 24, -4, 8, 8, 8, hat))]),
    }
    for side, s in (("left", 1), ("right", -1)):
        ax, lx = (4 if arm == 4 else 4), (0 if leg == 4 else 1)
        a = box(ax if s > 0 else -ax - arm, 12, -arm / 2, arm, 12, arm)
        b = box(lx if s > 0 else -lx - leg, 0, -leg / 2, leg, 12, leg)
        out[f"arm_{side}"] = Bone(f"arm_{side}", "body", (s * 5, 22, 0), (arms, 0, 0), [("skin", a), ("cloth", (*a, cloth))])
        out[f"leg_{side}"] = Bone(f"leg_{side}", "root", (s * 2, 12, 0), cubes=[("skin", b)] + ([("cloth", (*b, cloth))] if legs_cloth else []))
    out["hand_right"] = Bone("hand_right", "arm_right", (-5, 10, 0))
    return out


# ---------------------------------------------------------------- clips
def rot(points: dict) -> dict:
    return {"rotation": kf(points)}


def sway(period: float, x: float = 2.5, z: float = 2.5) -> dict:
    """The slow breathing of the arms every vanilla humanoid has."""
    return {f"arm_{side}": {"rotation": cycle(period, 16, lambda ph, s=s: [x * s * wave(ph), 0, s * (-z - z * math.cos(2 * math.pi * ph))])}
            for side, s in (("left", 1), ("right", -1))}


def idle_clip(period: float = 4.0) -> dict:
    return clip(period, {**sway(period), "head": rot({0: Z, period: Z})}, loop=True)


def walk_clip(period: float = 0.9, swing: float = 34, arms: float = 0.0) -> dict:
    """Straight legs swinging against each other; ``arms`` swings the arms too (skeletons), 0 leaves them held out."""
    bones = {"head": rot({0: Z, period: Z})}
    for side, s in (("left", 1), ("right", -1)):
        bones[f"leg_{side}"] = {"rotation": cycle(period, 16, lambda ph, s=s: [s * swing * wave(ph, 0.25), 0, 0])}
        bones[f"arm_{side}"] = {"rotation": cycle(period, 16, lambda ph, s=s: [-s * arms * wave(ph, 0.25) + s * 2 * wave(ph), 0, -2.5 * s])}
    return clip(period, bones, loop=True)


def slap_clip(length: float = 0.45, hit: float = 0.15) -> dict:
    """Both held out arms go up and come down on the victim at ``hit``."""
    arms = {f"arm_{side}": rot({0: Z, hit * 0.5: [-38, 0, 0], hit: [22, -s * 8, 0], length * 0.65: [10, -s * 4, 0], length: Z}) for side, s in (("left", 1), ("right", -1))}
    return clip(length, {**arms, "body": rot({0: Z, hit * 0.5: [-3, 0, 0], hit: [7, 0, 0], length: Z}), "head": rot({0: Z, hit: [-5, 0, 0], length: Z})})


def hurt_clip(length: float = 0.3) -> dict:
    return clip(length, {"body": rot({0: Z, 0.08: [-5, 0, 0], length: Z}), "head": rot({0: Z, 0.08: [-6, 0, 0], length: Z})})


def fall_clip(length: float = 1.0, lift: float = 3.0, roll: float = 90) -> dict:
    """The vanilla death: over to the side within half a second."""
    steps = 6
    turn = {i * 0.65 * length / steps: [0, 0, roll * math.sqrt(i / steps)] for i in range(steps + 1)}
    return clip(length, {"root": {"rotation": kf({**turn, length: [0, 0, roll]}),
                                  "position": kf({t: [0, lift * abs(v[2] / roll), 0] for t, v in turn.items()} | {length: [0, lift, 0]})},
                         "head": rot({0: Z, length: Z})}, loop="hold_on_last_frame")


def borrowed(mob: str, name: str, bones: tuple[str, ...], still: tuple[str, ...] = ()) -> dict:
    """A clip of the Complete model, cut down to the joints this body has; ``still`` drops the position of a bone."""
    source = json.loads((MAIN_ANIMATIONS / f"{mob}.animation.json").read_text(encoding="utf-8"))["animations"][f"animation.{mob}.{name}"]
    kept = {b: {c: k for c, k in ch.items() if not (c == "position" and b in still)} for b, ch in source["bones"].items() if b in bones}
    kept.setdefault("head", rot({0: Z}))
    return {**source, "bones": kept}
