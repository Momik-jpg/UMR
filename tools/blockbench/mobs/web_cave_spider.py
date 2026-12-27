"""Webbed Cave Spider (box forms and new skin 27.12.2026).

Skeleton, leg lengths and foot positions come from web_cave_spider.py (variant F), the clips from
web_cave_spider_anim.py. Here the body gets its shape (mobs/_form.py): a low cephalothorax, a square
head with the eight eyes flat in it, a plump abdomen spun into a silk web, legs that taper from the hip
to the claw. Texture at 2 texels per model pixel: calm dark teal, paler joints, the web as fine pale
threads over the abdomen.
"""
from __future__ import annotations

import math

import web_cave_spider
import web_cave_spider_anim
from mobs._form import egg, finish, light, loft
from surface import hexc, surface_material
from umr_mob import box

DEEP, SHELL, MID, HI = "#0e2a2f", "#1b4a50", "#2a6a6e", "#4d9a98"
JOINT, BELLY, SILK, SILK_LOW = "#6fb7ae", "#3f7f80", "#eaf6f1", "#a9cfc8"
FANG, FANG_TIP = "#143a40", "#f3e6cf"
EYE = {"a": "#6fdcff", "d": "#0f4a5f", "W": "#effcff", "e": "#3fd0f2", "s": "#14608a"}
# the eye plate, two texels per pixel, from the outer edge to the middle (mirrored): two big eyes, six small ones
EYES = ("......", "ad.ad.", "dd.dd.", "..Wee.", "..eee.", "..sss.", "ad....", "dd....")

BODY = egg(5.9, 0, 4.2, 2.0, 4.4, 2.6)
HEAD = egg(6.9, -3.2, 3.2, 2.3, 2.2, 2.7)
ABDOMEN = egg(7.4, 10.6, 5.3, 3.6, 5.4, 2.3, up=4.6)
KNEE = {}                                         # leg bone -> (x of its root, x of its end)


def _rod(x0: float, x1: float, y: float, z: float, t: float) -> list:
    """Piece of a leg along +X with cut corners."""
    if t < 1.5:
        return [box(x0, y - t / 2, z - t / 2, x1 - x0, t, t)]
    return [box(x0, y - t / 2 + 0.25, z - t / 2, x1 - x0, t - 0.5, t), box(x0, y - t / 2, z - t / 2 + 0.25, x1 - x0, t, t - 0.5)]


def bones():
    out = web_cave_spider.build_bones(web_cave_spider.VARIANTS["F"])
    cubes = {
        "body": [*loft(BODY, 4, 8, -4.5, 4.5), box(-1, 5, 4, 2, 2, 2)],
        "head": loft(HEAD, 4.5, 9.5, -5.5, -1),
        "abdomen": loft(ABDOMEN, 3.5, 12, 5, 16),
        "spinnerets": [box(-1, 4.5, 14.5, 2, 2.5, 2.75)],
        "fang_left": [box(0.5, 2.25, -6, 1.5, 3, 1.5), box(0.75, 1, -5.75, 1, 1.5, 1)],
    }
    for b in out:
        if b.name in cubes:
            b.cubes = cubes[b.name]
        if b.name.startswith("leg_") and "_left" in b.name:
            (x0, y, z), length = b.pivot, max(o[0] + s[0] for o, s, *_ in b.cubes)
            KNEE[b.name] = KNEE[b.name.replace("_left", "_right")] = (x0, length)
            mid = round(x0 + (length - x0) * 0.5)
            if b.name.endswith("_tip"):
                b.cubes = _rod(x0 - 0.5, length, y, z, 1)
            elif b.name.endswith("_lower"):
                b.cubes = _rod(x0 - 0.75, mid, y, z, 2) + _rod(mid, length + 0.25, y, z, 1.5)
            else:
                b.cubes = _rod(x0 - 1, mid, y, z, 2.5) + _rod(mid, length + 0.5, y, z, 2)
    names = {b.name: b for b in out}
    for b in out:
        if "_right" in b.name:
            twin = names[b.name.replace("_right", "_left")]
            b.cubes = [((-(c[0][0] + c[1][0]), c[0][1], c[0][2]), *c[1:]) for c in twin.cubes]
    return out


def clips() -> dict:
    anims = web_cave_spider_anim.build()["animations"]
    return {k.rsplit(".", 1)[1]: v for k, v in anims.items()}


def _web(x: float, y: float, z: float) -> bool:
    """Fine threads of an orb web laid over the abdomen, its hub on top."""
    a, r = math.atan2(x, z - 9.5), math.hypot(x, z - 9.5) + 1.15 * max(0.0, 10.5 - y)
    if r < 0.8:
        return True
    spoke = abs((a / (math.pi / 4)) % 1 - 0.5) * math.pi / 4 * math.hypot(x, z - 9.5)
    sag = 0.45 * abs(math.cos(a * 4))             # the threads hang through between the spokes
    return spoke < 0.3 and r < 8.5 or abs((r + sag) % 2.8 - 1.4) < 0.25 and r < 8


def _head(ax: float, y: float, n):
    if n[2] < 0:
        ch = EYES[min(7, int((9 - y) * 2))][min(5, int((3 - ax) * 2))]
        if ch != ".":
            return hexc(EYE[ch]), True
        return hexc(DEEP if y < 8.5 else SHELL)
    return hexc(MID if y > 8.3 else SHELL)


def _paint(bone: str, p, n):
    x, y, z = p
    ax = abs(x)
    if bone == "head":
        return _head(ax, y, n)
    if bone == "abdomen":
        if y > 5.5 and _web(x, y, z):
            return hexc(SILK if y > 9.5 else SILK_LOW)
        return hexc(BELLY if y < 4.8 else MID if y > 10.5 else SHELL)
    if bone == "body":
        groove = y > 6.5 and abs(math.atan2(ax, z - 0.5) - 1.6) % 0.8 < 0.12 and ax > 1
        return hexc(BELLY if y < 4.6 else DEEP if groove else MID if y > 7.4 and ax < 2 else SHELL)
    if bone.startswith("web_strand") or bone == "spinnerets":
        return hexc(SILK if bone != "spinnerets" else SILK_LOW)
    if bone.startswith("fang_"):
        return hexc(FANG_TIP if y < 2.25 else FANG)
    if bone.startswith("palp_"):
        return hexc(HI if y < 3 else MID)
    if bone.startswith("leg_"):
        x0, x1 = KNEE[bone]
        t = (ax - x0) / (x1 - x0)
        if bone.endswith("_tip"):
            return hexc(DEEP if t > 0.85 else HI if 0.35 < t < 0.5 else SHELL)
        return hexc(JOINT if t > 0.88 else HI if 0.42 < t < 0.55 else MID if n[1] > 0 else SHELL)
    return hexc(SHELL)


SPEC = {
    "name": "Webbed Cave Spider", "name_de": "Netz-Höhlenspinne", "faction": "Living", "density": 2,
    "summary": "Höhlenspinne mit eingesponnenem Hinterleib: verschiesst lähmende Netze und legt Netzfallen unter ihre Beute.",
    "abilities": ["Netzschuss: Langsamkeit IV, Schwäche, Abbaulähmung", "Netzfalle als Wolke am Boden",
                  "Giftbiss der Höhlenspinne", "Wird schneller, wenn sie an Wänden hängt"],
    "sounds": [], "triggers": ["web_cast"],
    "bones": bones, "clips": clips, "post_geo": finish, "scale": 0.7, "bounds": (3, 2),
    "materials": [("*", surface_material(_paint))],
    "details": light(shadow=False, folds=True, skip=("web_strand",)),
}
