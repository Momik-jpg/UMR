"""Rounded bodies and calm coats for the big animals (density 2: one texel = half a pixel).

``soft`` builds a rounded block out of a few interlocking cubes whose steps are half a pixel wide, so
an edge reads as a curve instead of a slab lying on a crate. The painters colour by position, never
per cube: overlapping cubes and neighbouring bones share one coat without a seam.
"""
from __future__ import annotations

import math
from itertools import permutations

from contact_shadow import contact_shadow
from surface import hash01
from umr_mob import box

STEP = 0.5
# insets (px) of the interlocking cubes on the three axes; every permutation is one cube
EDGE = {1: [(0, STEP, STEP)],                                 # one texel off every edge
        2: [(0, STEP, 3 * STEP), (STEP, STEP, STEP)],         # a rounder edge in two steps
        3: [(0, 2 * STEP, 4 * STEP), (STEP, STEP, 4 * STEP), (STEP, 2 * STEP, 2 * STEP)]}


def soft(x, y, z, w, h, d, r: int = 1, keep: str = "", inflate: float = 0.0) -> list:
    """Rounded block of the full size (w, h, d). ``keep`` names axes whose ends stay flat ("y" for a
    leg that runs on into the next segment)."""
    out = []
    for insets in EDGE[r]:
        for ix, iy, iz in sorted(set(permutations(insets))):
            ix, iy, iz = (0 if a in keep else i for a, i in zip("xyz", (ix, iy, iz)))
            size = (w - 2 * ix, h - 2 * iy, d - 2 * iz)
            if min(size) >= 1:
                out.append((x + ix, y + iy, z + iz, *size))
    # a cube inside another one of the same block adds nothing
    def inside(a, b):
        return a != b and all(a[i] >= b[i] and a[i] + a[i + 3] <= b[i] + b[i + 3] for i in range(3))
    out = [c for c in dict.fromkeys(out)]
    return [box(*c, inflate=inflate) for c in out if not any(inside(c, o) for o in out)]


def tx(v: float) -> int:
    """Texel index of a model coordinate."""
    return math.floor(v * 2 + 1e-6)


def tuft(a: float, salt: int = 0) -> int:
    """How far (0-2 texels) the fur hangs over a tone border in this 2-texel wide column."""
    return int(hash01(tx(a) // 2, salt, 5) * 3)


def lock(a: float, b: float, salt: int = 0, cw: int = 9, ch: int = 7, fill: float = 0.55) -> bool:
    """A sparse fur lock: three texels in a soft hook, one per lattice cell, many cells left calm.
    ``a`` runs along the coat (towards the tail), ``b`` upwards."""
    ta, tb = tx(a), tx(b)
    row = tb // ch
    shift = (row % 2) * (cw // 2)
    col = (ta - shift) // cw
    if hash01(col, row, salt, 7) > fill:
        return False
    da = ta - shift - col * cw - 2 - int(hash01(col, row, salt, 1) * 3)
    return (da, tb - row * ch) in ((0, 4), (1, 3), (2, 3))


def part_planes(geo: dict) -> None:
    """Interlocking blocks share many face planes, also across bones (chest and rump). Every cube,
    the largest first, shrinks by as many steps of 0.02 px as it needs to lie in no plane already
    taken there, so nothing can flicker."""
    bones = {b["name"]: b for b in geo["minecraft:geometry"][0]["bones"]}

    def frame(b):                                   # bones without an own rotation share their parent's axes
        while not any(b.get("rotation", ())) and b.get("parent"):
            b = bones[b["parent"]]
        return b["name"]

    taken: dict[str, list] = {}
    cubes = [(frame(b), c) for b in bones.values() for c in b.get("cubes", []) if min(c["size"]) > 0]
    for key, c in sorted(cubes, key=lambda e: -e[1]["size"][0] * e[1]["size"][1] * e[1]["size"][2]):
        start = c.get("inflate", 0)
        for step in range(12):
            inf = round(start - 0.02 * step, 4)
            lo = [o - inf for o in c["origin"]]
            hi = [o + s + inf for o, s in zip(c["origin"], c["size"])]
            if not any(min(hi[(a + 1) % 3], h[(a + 1) % 3]) - max(lo[(a + 1) % 3], l[(a + 1) % 3]) > 0.05
                       and min(hi[(a + 2) % 3], h[(a + 2) % 3]) - max(lo[(a + 2) % 3], l[(a + 2) % 3]) > 0.05
                       and (abs(lo[a] - l[a]) < 0.015 or abs(hi[a] - h[a]) < 0.015)
                       for l, h in taken.get(key, ()) for a in range(3)):
                break
        if inf:
            c["inflate"] = inf
        taken.setdefault(key, []).append((lo, hi))


def one_sided(geo: dict) -> None:
    """A plane without thickness (fin, flight membrane) has its two faces at the same depth; shaded
    differently they flicker as a fine grid. One face is enough, the renderers draw both its sides."""
    for b in geo["minecraft:geometry"][0]["bones"]:
        for c in b.get("cubes", []):
            for size, face in zip(c["size"], ("west", "down", "north")):
                if size == 0:
                    c["uv"].pop(face, None)


def pad_rects(geo: dict, planes: bool = True) -> None:
    """``post_geo``: separates shared face planes (``one_sided``, ``part_planes``) and packs the
    per-face UV rects again with a border of one texel round each, so no neighbouring texel can bleed in as a thin
    line at an edge (``fill_borders`` paints the borders). ``planes`` False keeps coplanar faces: fine where both
    carry the same colour."""
    one_sided(geo)
    if planes:
        part_planes(geo)
    desc = geo["minecraft:geometry"][0]["description"]
    faces = [f for b in geo["minecraft:geometry"][0]["bones"] for c in b.get("cubes", []) for f in c["uv"].values()]
    faces.sort(key=lambda f: (-f["uv_size"][1], -f["uv_size"][0]))
    for size in (128, 256, 512, 1024):
        x = y = row = 0
        pos = []
        for f in faces:
            w, h = f["uv_size"]
            if x + w + 2 > size:
                x, y, row = 0, y + row, 0
            pos.append([x + 1, y + 1])
            x, row = x + w + 2, max(row, h + 2)
        if y + row <= size:
            break
    else:
        raise ValueError("faces do not fit 1024 px")
    for f, uv in zip(faces, pos):
        f["uv"] = uv
    desc["texture_width"] = desc["texture_height"] = size
    geo["padded"] = True                 # dropped before writing (build_mob.py)


WARM_SHADE = ((0.22, (0.93, 0.91, 0.88)), (0.42, (0.85, 0.82, 0.78)))


def soft_shadow(painter, geo: dict) -> None:
    """``details``: contact shadows that skip the small steps of the rounded edges, in a warm tint;
    then ``fill_borders``."""
    contact_shadow(painter, geo, tints=WARM_SHADE, lift=1.1)
    fill_borders(painter, geo)


def fill_borders(painter, geo: dict) -> None:
    """Every face rect grows by one texel of its own edge colour into the border of ``pad_rects``."""
    px = painter.img.load()
    for b in geo["minecraft:geometry"][0]["bones"]:
        for c in b.get("cubes", []):
            for f in c["uv"].values():
                (u, v), (w, h) = f["uv"], f["uv_size"]
                for i in range(-1, w + 1):
                    for j in (-1, h):
                        px[u + i, v + j] = px[u + min(max(i, 0), w - 1), v + min(max(j, 0), h - 1)]
                for j in range(h):
                    px[u - 1, v + j], px[u + w, v + j] = px[u, v + j], px[u + w - 1, v + j]
