"""Form checker for quadruped Blockbench mobs: rules that catch the "stacked crates" look.

Lessons from the NEXUS dragon (primary form -> muscles -> detail, every rule must turn the old,
rejected model red) carried over to cuboid mobs. The rules read the built geo.json and texture, so
the same check runs on an old build for the counter-test:

  python tools/blockbench/form_check.py living_polar_bear                       # current build
  python tools/blockbench/form_check.py living_polar_bear --geo old.geo.json --texture old.png

A mob opts in with ``SPEC["form_check"]``:
  trunk:   bones whose long top edges must be bevelled (a cap cube inset >= 1 px on both sides)
  neck:    bone that must taper (its widest cube behind or below its narrowest one)
  masses:  upper-leg bone -> trunk bone it must grow out of (a muscle cube standing 0.5-1 px out)
  paws:    bone prefix of the feet; their lowest point must touch the ground (y = 0)
  joints:  upper-leg bone -> (lower bone, paw bone): the lower leg must reach >= 1 px into the upper
           leg and into the paw, so a bent knee or ankle shows fur, not a cut between two boxes
Always checked: mirror symmetry of *_left/*_right bones, no coplanar overlapping faces between opaque
cubes (z-fighting), and contact shadow (texels under other geometry darker than open ones).
"""
from __future__ import annotations

import argparse
import importlib
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from contact_shadow import _bone_matrices, occlusion  # noqa: E402

ROOT = HERE.parents[1]


def _cubes(bones):
    return {b["name"]: b.get("cubes", []) for b in bones}


def _world_box(m, c):
    o, s = np.array(c["origin"], float), np.array(c["size"], float)
    corners = np.array([[x, y, z, 1.0] for x in (-(o[0] + s[0]), -o[0]) for y in (o[1], o[1] + s[1])
                        for z in (o[2], o[2] + s[2])])
    w = (m @ corners.T).T[:, :3]
    return w.min(0), w.max(0)


def check_trunk(cubes, names):
    out = []
    for name in names:
        cs = cubes.get(name, [])
        core = max(cs, key=lambda c: c["size"][0] * c["size"][1] * c["size"][2])
        top = core["origin"][1] + core["size"][1]
        # a cap on the core, or a narrower band that rises at least 1 px above it
        caps = [c for c in cs if c is not core and c["origin"][1] <= top + 1e-3
                and c["origin"][1] + c["size"][1] >= top + 1 - 1e-3
                and c["origin"][0] >= core["origin"][0] + 1 - 1e-3
                and c["origin"][0] + c["size"][0] <= core["origin"][0] + core["size"][0] - 1 + 1e-3]
        out.append((f"trunk '{name}' has a bevelled back (cap inset >= 1 px)", bool(caps)))
    return out


def check_neck(cubes, name):
    cs = cubes.get(name, [])
    if len(cs) < 2:
        return [(f"neck '{name}' tapers towards the head", False)]
    # the widest cube must sit at the body end: behind (horizontal neck) or below (upright neck)
    wide = max(cs, key=lambda c: c["size"][0])
    slim = min(cs, key=lambda c: c["size"][0])
    mid = lambda c, i: c["origin"][i] + c["size"][i] / 2
    ok = wide["size"][0] > slim["size"][0] and (mid(wide, 2) > mid(slim, 2) or mid(wide, 1) < mid(slim, 1))
    return [(f"neck '{name}' tapers towards the head", ok)]


def check_masses(bones, mats, masses):
    by_parent = {}
    for b in bones:
        by_parent.setdefault(b.get("parent"), []).append(b)
    out = []
    for leg, trunk in masses.items():
        trunk_box = [_world_box(mats[trunk], c) for c in next(b for b in bones if b["name"] == trunk)["cubes"]]
        side = max(abs(lo[0]) for lo, _ in trunk_box) if leg.endswith("right") else max(abs(hi[0]) for _, hi in trunk_box)
        ok = False
        for child in by_parent.get(leg, []):
            for c in child.get("cubes", []):
                lo, hi = _world_box(mats[child["name"]], c)
                reach = max(abs(lo[0]), abs(hi[0])) - side
                ok |= 0.25 <= reach <= 1.0
        out.append((f"'{leg}' grows out of '{trunk}' with a muscle mass", ok))
    return out


def check_paws(bones, mats, prefix):
    lows = [min(_world_box(mats[b["name"]], c)[0][1] for c in b["cubes"]) for b in bones
            if b["name"].startswith(prefix) and b.get("cubes")]
    return [("paws stand on the ground", bool(lows) and all(abs(v) < 0.06 for v in lows))]


def check_joints(cubes, joints):
    out = []
    for up, (low, paw) in joints.items():
        def span(name):
            cs = cubes.get(name, [])
            return min(c["origin"][1] for c in cs), max(c["origin"][1] + c["size"][1] for c in cs)
        (u0, _), (l0, l1), (_, p1) = span(up), span(low), span(paw)
        ok = l1 - u0 >= 1 and p1 - l0 >= 1
        out.append((f"knee and ankle of '{up}' stay closed (overlap knee {l1 - u0:g}, ankle {p1 - l0:g} px, need >= 1)", ok))
    return out


def check_symmetry(bones):
    names = {b["name"]: b for b in bones}
    bad = []
    for n, b in names.items():
        if "_left" not in n:
            continue
        r = names.get(n.replace("_left", "_right"))
        if r is None:
            bad.append(n)
            continue
        mine = sorted((-(c["origin"][0] + c["size"][0]), *c["origin"][1:], *c["size"]) for c in b.get("cubes", []))
        theirs = sorted((c["origin"][0], *c["origin"][1:], *c["size"]) for c in r.get("cubes", []))
        if any(any(abs(a - b_) > 1e-3 for a, b_ in zip(x, y)) for x, y in zip(mine, theirs)) or len(mine) != len(theirs):
            bad.append(n)
    return [(f"left/right mirror symmetry{' (' + ', '.join(bad[:3]) + ')' if bad else ''}", not bad)]


def check_coplanar(bones, mats):
    faces = []
    for b in bones:
        for i, c in enumerate(b.get("cubes", [])):
            if c.get("inflate", 0) > 0:
                continue  # overlay layers are mostly transparent (shrunk cubes still count)
            r = mats[b["name"]][:3, :3]
            if c.get("rotation") and any(c["rotation"]) or not np.allclose(np.abs(r), np.round(np.abs(r)), atol=1e-3):
                continue  # a tilted cube has no axis-aligned faces to fight with
            lo, hi = _world_box(mats[b["name"]], c)
            lo, hi = lo - c.get("inflate", 0), hi + c.get("inflate", 0)
            for ax in range(3):
                for sgn, v in ((-1, lo[ax]), (1, hi[ax])):
                    others = [a for a in range(3) if a != ax]
                    faces.append((b["name"], i, ax, sgn, v, lo[others], hi[others]))
    bad = []
    for i, (bn, ci, ax, sg, v, lo, hi) in enumerate(faces):
        for bn2, ci2, ax2, sg2, v2, lo2, hi2 in faces[i + 1:]:
            if (bn, ci) == (bn2, ci2) or ax != ax2 or sg != sg2 or abs(v - v2) > 0.01:
                continue
            ov = np.minimum(hi, hi2) - np.maximum(lo, lo2)
            if (ov > 0.05).all():
                bad.append(f"{bn}/{bn2}")
    return [(f"no coplanar overlapping faces (z-fighting){' ' + ', '.join(sorted(set(bad))[:4]) if bad else ''}", not bad)]


def check_shadow(geo, texture):
    img = np.asarray(Image.open(texture).convert("RGBA")).astype(float)
    occ = occlusion(geo, 4.0)
    desc = geo["minecraft:geometry"][0]["description"]
    k = img.shape[1] / desc.get("texture_width", img.shape[1])  # a texture drawn at a higher resolution
    occ = {(int(x * k), int(y * k)): a for (x, y), a in occ.items()
           if 0 <= x * k < img.shape[1] and 0 <= y * k < img.shape[0]}
    lum = lambda xy: img[xy[1], xy[0], :3] @ [0.2126, 0.7152, 0.0722]
    # fully buried texels (a >= 0.9, e.g. hidden plug cubes) never show and would only skew the median
    covered = [lum(k) for k, a in occ.items() if 0.3 <= a < 0.9 and img[k[1], k[0], 3] > 0]
    open_ = [lum(k) for k, a in occ.items() if a < 0.05 and img[k[1], k[0], 3] > 0]
    if not covered or not open_:
        return [("contact shadow in the texture", False)]
    ratio = np.median(covered) / np.median(open_)
    return [(f"contact shadow in the texture (covered/open brightness {ratio:.2f}, need <= 0.92)", ratio <= 0.92)]


def run(mob: str, geo_path: Path | None = None, texture: Path | None = None) -> bool:
    spec = importlib.import_module(f"mobs.{mob}").SPEC
    rules = spec.get("form_check", {})
    folder = ROOT / "Modelle" / "Blockbench" / mob
    geo = json.loads((geo_path or folder / f"{mob}.geo.json").read_text(encoding="utf-8"))
    bones = geo["minecraft:geometry"][0]["bones"]
    mats = _bone_matrices(bones)
    cubes = _cubes(bones)
    results = check_symmetry(bones) + check_coplanar(bones, mats)
    if "trunk" in rules:
        results += check_trunk(cubes, rules["trunk"])
    if "neck" in rules:
        results += check_neck(cubes, rules["neck"])
    if "masses" in rules:
        results += check_masses(bones, mats, rules["masses"])
    if "joints" in rules:
        results += check_joints(cubes, rules["joints"])
    if "paws" in rules:
        results += check_paws(bones, mats, rules["paws"])
    results += check_shadow(geo, texture or folder / f"{spec.get('texture_name', mob)}.png")
    for text, ok in results:
        print(("  ok   " if ok else "  ROT  ") + text)
    failed = sum(not ok for _, ok in results)
    print(f"{mob}: {len(results) - failed} green, {failed} red")
    return failed == 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("mob")
    p.add_argument("--geo", type=Path)
    p.add_argument("--texture", type=Path)
    a = p.parse_args(argv)
    return 0 if run(a.mob, a.geo, a.texture) else 1


if __name__ == "__main__":
    sys.exit(main())
