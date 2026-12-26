"""Contact shadows baked into a per-face-UV texture from the model's own cubes.

Minecraft lights an entity per face only (top 1.0, north/south 0.8, east/west 0.6, bottom 0.5), so a
neck, a leg root or the gap under a head get no shadow and a blocky body reads as stacked crates.
For every texel this casts a fan of rays (cosine-weighted hemisphere around the face normal) against
all cubes of the rest pose and darkens the texel by how much nearby geometry covers it. The result is
grouped into a few steps (a colour ramp, not a soft gradient) and tinted a little cool, like a shadow
under daylight. Hidden texels inside other cubes get darkened too, which does not matter.

Use in a mob spec: ``"details": lambda painter, geo: contact_shadow(painter, geo)``.
"""
from __future__ import annotations

import json
import math

import numpy as np

_NORMALS = {"north": (0, 0, -1), "south": (0, 0, 1), "west": (1, 0, 0), "east": (-1, 0, 0),
            "up": (0, 1, 0), "down": (0, -1, 0)}


def _rotation(r) -> np.ndarray:
    """Bone rotation in geo space (Bedrock: X and Y negated against a right-handed Z-Y-X order,
    the same maths as GeckoLib and tools/blockbench's previews)."""
    rx, ry, rz = (math.radians(v) for v in r)
    rx, ry = -rx, -ry
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    rot_x = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    rot_y = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    rot_z = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return rot_z @ rot_y @ rot_x


def _bone_matrices(bones: list[dict]) -> dict[str, np.ndarray]:
    """4x4 rest-pose matrices in mirrored geo space (x negated, as GeckoLib draws it)."""
    by_name = {b["name"]: b for b in bones}
    out: dict[str, np.ndarray] = {}

    def world(name: str) -> np.ndarray:
        if name not in out:
            b = by_name[name]
            pivot = np.array(b.get("pivot", [0, 0, 0]), float) * [-1, 1, 1]
            m = np.eye(4)
            m[:3, :3] = _rotation(b.get("rotation", [0, 0, 0]))
            to, back = np.eye(4), np.eye(4)
            to[:3, 3], back[:3, 3] = pivot, -pivot
            m = to @ m @ back
            if b.get("parent"):
                m = world(b["parent"]) @ m
            out[name] = m
        return out[name]

    for b in bones:
        world(b["name"])
    return out


def _texels(bones, mats):
    pts, nrm, pix = [], [], []
    for b in bones:
        m = mats[b["name"]]
        for c in b.get("cubes", []):
            if not isinstance(c.get("uv"), dict):
                continue
            inf = c.get("inflate", 0)
            (x0, y0, z0), (sx, sy, sz) = c["origin"], c["size"]
            x0, y0, z0 = x0 - inf, y0 - inf, z0 - inf
            sx, sy, sz = sx + 2 * inf, sy + 2 * inf, sz + 2 * inf
            x1, y1, z1 = x0 + sx, y0 + sy, z0 + sz
            for face, f in c["uv"].items():
                (u0, v0), (w, h) = f["uv"], f["uv_size"]
                pw, ph = int(round(abs(w))), int(round(abs(h)))
                n = m[:3, :3] @ (np.array(_NORMALS[face], float) * [-1, 1, 1])
                for j in range(ph):
                    v = (j + 0.5) / ph
                    for i in range(pw):
                        u = (i + 0.5) / pw
                        p = {"north": (x0 + u * sx, y1 - v * sy, z0), "south": (x1 - u * sx, y1 - v * sy, z1),
                             "west": (x1, y1 - v * sy, z0 + u * sz), "east": (x0, y1 - v * sy, z1 - u * sz),
                             "up": (x1 - u * sx, y1, z0 + v * sz), "down": (x1 - u * sx, y0, z0 + v * sz)}[face]
                        tx = math.floor(u0 + (i if w >= 0 else -1 - i))
                        ty = math.floor(v0 + (j if h >= 0 else -1 - j))
                        q = m @ np.array([-p[0], p[1], p[2], 1.0])
                        pts.append(q[:3])
                        nrm.append(n)
                        pix.append((tx, ty))
    return np.array(pts), np.array(nrm), pix


def occlusion(geo: dict, radius: float = 4.0, rays: int = 48, skip=(), min_caster: float = 1.0,
              lift: float = 0.02) -> dict[tuple[int, int], float]:
    """Texel (x, y) -> covered fraction 0..1 within ``radius`` model pixels. Cubes of bones whose
    name starts with one of ``skip`` cast no shadow (e.g. thin decorations), nor do cubes no thicker
    than ``min_caster`` pixels: bevel caps and one-pixel muscle plates would otherwise draw a dark
    outline round themselves that reads as a seam. ``lift`` starts the rays that many pixels above the
    surface: the half-pixel steps of a rounded block (mobs/_soft.py) then cast no shadow on each other."""
    bones = geo["minecraft:geometry"][0]["bones"]
    mats = _bone_matrices(bones)
    boxes = []
    for b in bones:
        if b["name"].startswith(tuple(skip)) if skip else False:
            continue
        inv = np.linalg.inv(mats[b["name"]])
        for c in b.get("cubes", []):
            o, s, inf = np.array(c["origin"], float), np.array(c["size"], float), c.get("inflate", 0)
            lo = np.array([-(o[0] + s[0]), o[1], o[2]]) - inf
            hi = np.array([-o[0], o[1] + s[1], o[2] + s[2]]) + inf
            if (hi - lo).min() - 2 * inf > min_caster:  # planes, caps and thin plates cast no shadow
                boxes.append((inv, lo, hi))
    pts, nrm, pix = _texels(bones, mats)
    if not len(pts):
        return {}
    rng = np.random.default_rng(7)  # fixed ray set: the bake is deterministic
    u1, u2 = rng.random(rays), rng.random(rays)
    local = np.stack([np.sqrt(u1) * np.cos(2 * np.pi * u2), np.sqrt(u1) * np.sin(2 * np.pi * u2), np.sqrt(1 - u1)], 1)
    helper = np.where(np.abs(nrm[:, :1]) < 0.9, [[1.0, 0, 0]], [[0, 1.0, 0]])
    t1 = np.cross(nrm, helper)
    t1 /= np.linalg.norm(t1, axis=1, keepdims=True)
    t2 = np.cross(nrm, t1)
    dirs = local[None, :, 0:1] * t1[:, None] + local[None, :, 1:2] * t2[:, None] + local[None, :, 2:3] * nrm[:, None]
    orig = pts + nrm * lift
    near = np.full(dirs.shape[:2], np.inf)
    for inv, lo, hi in boxes:
        local_o = orig @ inv[:3, :3].T + inv[:3, 3]
        # texels further from the cube than the radius get no shadow from it
        gap = np.maximum(np.maximum(lo - local_o, local_o - hi), 0)
        idx = np.nonzero((gap ** 2).sum(-1) <= radius ** 2)[0]
        if not len(idx):
            continue
        o, d = local_o[idx, None], dirs[idx] @ inv[:3, :3].T
        with np.errstate(divide="ignore", invalid="ignore"):
            ta, tb = (lo - o) / d, (hi - o) / d
        t_in = np.nanmax(np.minimum(ta, tb), -1)
        t_out = np.nanmin(np.maximum(ta, tb), -1)
        hit = (t_out >= t_in) & (t_in > 1e-4) & (t_in < near[idx])
        near[idx] = np.where(hit, t_in, near[idx])
    cover = np.clip(1 - near / radius, 0, 1)
    cover[~np.isfinite(near)] = 0
    amount = cover.mean(1)
    out: dict[tuple[int, int], float] = {}
    for key, a in zip(pix, amount):
        out[key] = max(out.get(key, 0.0), float(a))
    return out


_LAST: dict = {}


def _occlusion_once(geo: dict, *args) -> dict[tuple[int, int], float]:
    """``occlusion`` of the latest model, kept: the colour variants of a mob share one geometry."""
    key = (json.dumps(geo, sort_keys=True), args)
    if _LAST.get("key") != key:
        _LAST.update(key=key, value=occlusion(geo, args[0], skip=args[1], min_caster=args[2], lift=args[3]))
    return _LAST["value"]


# Two shadow steps; a slight blue in the shadow, never strong (a strong blue read as seams).
TINTS = ((0.20, (0.90, 0.90, 0.93)), (0.40, (0.80, 0.80, 0.86)))


def contact_shadow(painter, geo: dict, radius: float = 4.0, tints=TINTS, skip=(), keep=None, min_caster: float = 1.0,
                   lift: float = 0.02) -> int:
    """Darken ``painter.img`` in place. ``keep(x, y)`` may protect texels (eyes, nose). Returns the
    number of shaded texels."""
    img = painter.img
    px = img.load()
    shaded = 0
    for (x, y), a in _occlusion_once(geo, radius, skip, min_caster, lift).items():
        tint = None
        for limit, t in tints:
            if a >= limit:
                tint = t
        if tint is None or not (0 <= x < img.width and 0 <= y < img.height):
            continue
        if keep and keep(x, y):
            continue
        r, g, b, al = px[x, y]
        if al == 0:
            continue
        px[x, y] = (round(r * tint[0]), round(g * tint[1]), round(b * tint[2]), al)
        shaded += 1
    return shaded
