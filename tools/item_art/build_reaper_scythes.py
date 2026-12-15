"""Five reaper scythes with real blades (Sith, Voidbound, Balance, Celestial, Living): GeckoLib geo, texture, glowmask.

Run from the repo root: python tools/item_art/build_reaper_scythes.py [--assets DIR] [--out DIR]

Keeps the structure of Momik's original scythes (straight staff with a pommel, a socket block on top, a big crescent
that sweeps forward and down plus a short back spike, all in the same place so hold and swing carry over), but the
blade is a real blade now:
* outline from smooth curves (spine and cutting edge meet in a sharp tip), voxelised at 0.5 px with a 2x texture,
  so the crescent is clean instead of a heap of 1 px blocks;
* cross section like a blade: 1.5 px thick at the spine, 0.5 px over most of the face towards the edge, bevel band along the edge;
* per set: Sith blackened steel with serrated spine, blood stains, runs and drops hanging from the edge;
  Voidbound: the blade body is a "portal" bone (end portal shader, drawn by
  ScythePortalLayer), magenta edge; Living a faceted crystal blade overgrown with raised roots and leaves; Celestial ivory and
  gold with a pale blue edge and star points; Balance onyx spine and ivory edge split by a wave, gold edge.
* round socket with a glowing crystal; long 3 x 3 px staff with a wrapped grip above the pommel (held there).
"""
import argparse
import json
import math
import zlib
from pathlib import Path

import numpy as np
from scipy import ndimage
from PIL import Image, ImageDraw

ASSETS = Path(__file__).resolve().parents[2] / "src/main/resources/assets/usless_mobs"
KINDS = ("sith", "voidbound", "balance", "celestial", "living")
TEX_W, TEX_H = 256, 128

# blade sprite box in geo px (z forward along the blade plane, y up); R texels per px
ZMIN, ZMAX, YMIN, YMAX, R = -20.0, 72.0, 12.0, 75.0, 2
BW, BH = int((ZMAX - ZMIN) * R), int((YMAX - YMIN) * R)
# blade widest at the heel (10.5 px) and tapering steadily to a long, slightly drooping point; the edge is the
# spine offset by w = 10.5 * (1 - t) ** 0.95, fitted back to a cubic
# BLADE_LEN stretches the whole outline about the heel (0, 51.5): 1.55 = the long reaper blade Momik asked for
# (2026-12-14), the old 1.0 blade looked short in the normal first-person hold
BLADE_LEN = 1.55


def _grow(pts, k):
    return [(z * k, 51.5 + (y - 51.5) * k) for z, y in pts]


SPINE = _grow([(0.0, 51.5), (13.0, 66.0), (41.0, 64.5), (46.0, 27.0)], BLADE_LEN)
EDGE = _grow([(5.0, 43.5), (17.9, 63.5), (45.4, 48.9), (46.0, 27.0)], BLADE_LEN)
HOOK_TOP = _grow([(-1.0, 52.0), (-6.0, 56.0), (-11.5, 56.5), (-16.5, 50.5)], 1.15)
HOOK_BOT = _grow([(-2.0, 47.0), (-6.5, 51.0), (-11.0, 52.5), (-16.5, 50.5)], 1.15)
# staff (x, z centred on 0 / 0.5), socket block, pommel
STAFF = dict(x=(-1.5, 1.5), z=(-1.0, 2.0), y=(-36.0, 43.0))
STAFF_SEGS = [(-36.0, 7.0), (7.0, 43.0)]      # two cubes: one texture strip holds at most 47 px of staff
DISC = dict(zc=1.5, yc=47.0, r=5.0)           # round socket between staff and blade, crystal in the middle
POMMEL = dict(x=(-2.0, 2.0), z=(-1.5, 2.5), y=(-39.0, -36.0))
RINGS = [(-22.5, -21.5), (6.5, 7.5), (40.0, 42.0)]   # grip top, staff joint, under the socket
GRIP = (-36.0, -22.0)                         # wrapped grip above the pommel: the hand holds here
HAND_Y = -16.0                                # held just above the wrapped grip: grip and pommel stick out below the fist (animation pivot)

BLINK = ("sith",)        # sets whose socket crystal is an eye that blinks (own "eye" bone)

# texture regions (texels)
STAFF_UV = (186, 0)      # 6 x 94 strip (3 px x 47 px), right of the 184 x 126 blade sprite
SW = int((STAFF["x"][1] - STAFF["x"][0]) * R)   # staff strip width in texels
SOCKET_UV = (194, 0)     # round socket sprite 20 x 20 (10 px disc)
METAL_UV = (216, 0)      # 6 x 6 ring/pommel patch
GEM_UV = (224, 0)        # 4 x 4 gem


def hexes(*cs):
    return [tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) for c in cs]


PAL = {
    "bsteel": hexes("0c0b0e", "1a181d", "29262d", "3a363f", "524c57", "7a7380", "aaa3b0"),
    "crimson": hexes("2a0306", "520910", "7c1018", "a8161e", "d0302c", "f06a56", "ffb4a0"),
    "blood": hexes("2a0204", "430508", "60080c", "800d12", "a21a1a", "c73a30"),
    "bone": hexes("3a3328", "6a5f4c", "988a70", "c2b394", "e2d6bb", "f6efdd"),
    "cloth": hexes("1a0306", "380810", "5a0f18", "7a1c22"),
    "obsid": hexes("05030a", "100a1c", "1c1230", "2a1c46", "3e2c62", "5c4888", "8a76b8"),
    "vmag": hexes("2e0438", "5c0c6c", "9418a6", "c832d6", "ea72f0", "fcb8fd"),
    "voidfill": hexes("030208", "08061a", "120d30", "1c1648"),
    "onyx": hexes("08070b", "16131c", "241f2e", "342d42", "4a4160", "6c628a"),
    "ivory": hexes("4a4030", "887a60", "b2a68a", "d2c9b0", "ebe5d2", "fbf8ee"),
    "gold": hexes("4a2a04", "84540a", "b47c12", "dca626", "f6d25a", "fff1b4"),
    "sky": hexes("1c3a64", "3a68a4", "6a9ad4", "9cc6f0", "cde6ff", "f4fbff"),
    "holy": hexes("6a7488", "9aa4b8", "c4cbd8", "e0e5ee", "f2f5fa", "ffffff"),
    "crys": hexes("042a1a", "085034", "0f7a4c", "1ea66a", "3fd08c", "8cf0c0", "dcfff0"),
    "bark": hexes("1c1008", "33200f", "4c3218", "674526", "86603a", "a88058"),
    "leaf": hexes("10300c", "1c4c14", "2c6c1c", "44902a", "6cb840"),
    "balgem": hexes("2a2040", "5a4a8a", "9a8ad0", "d0c8f4", "f4f0ff", "ffffff"),
    "moss": hexes("16280c", "24400f", "355a16", "4a761e", "66952a", "8cb840"),
    "night": hexes("05061a", "0b0e30", "131a4c", "1e2a6e", "2e4294", "4a64bc", "7c96e4"),
    "sungem": hexes("4a2a04", "a8640a", "e8a018", "ffd04a", "fff0a0", "ffffff"),
}

SETS = {
    "sith": dict(body="bsteel", spine="bsteel", edge="crimson", staff="bsteel", wrap="cloth", metal="bsteel",
                 pommel="bone", socket="bsteel", gem="crimson"),
    "voidbound": dict(body="voidfill", spine="obsid", edge="vmag", staff="obsid", wrap="vmag", metal="obsid",
                      pommel="vmag", socket="obsid", gem="vmag"),
    "balance": dict(body="ivory", spine="onyx", edge="gold", staff="onyx", wrap="ivory", metal="gold",
                    pommel="gold", socket="onyx", gem="balgem"),
    "celestial": dict(body="night", spine="gold", edge="sky", staff="holy", wrap="night", metal="gold",
                      pommel="gold", socket="holy", gem="sungem"),
    "living": dict(body="crys", spine="crys", edge="crys", staff="bark", wrap="leaf", metal="bark",
                   pommel="crys", socket="bark", gem="crys"),
}


def rng(kind, salt):
    return np.random.default_rng(zlib.crc32(f"{kind}:{salt}".encode()))


# ------------------------------------------------------------------------------------------------ geometry helpers
def bez(p, n=400):
    t = np.linspace(0, 1, n)[:, None]
    a, b, c, d = [np.array(q, float) for q in p]
    return (1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c + t ** 3 * d


def poly_mask(pts, ss=4):
    big = Image.new("L", (BW * ss, BH * ss), 0)
    ImageDraw.Draw(big).polygon([((z - ZMIN) * R * ss, (YMAX - y) * R * ss) for z, y in pts], fill=255)
    return np.asarray(big.resize((BW, BH), Image.BOX)) >= 128


def cell_centres():
    v, u = np.mgrid[0:BH, 0:BW]
    return ZMIN + (u + 0.5) / R, YMAX - (v + 0.5) / R


def nearest(curve, z, y):
    """Distance (px) of every cell to a polyline and the curve parameter 0..1 of the nearest point."""
    p = np.stack([z.ravel(), y.ravel()], 1)
    best = np.full(len(p), 1e9)
    bt = np.zeros(len(p))
    for i in range(len(curve) - 1):
        a, b = curve[i], curve[i + 1]
        ab = b - a
        L = ab @ ab or 1e-9
        s = np.clip(((p - a) @ ab) / L, 0, 1)
        d = np.hypot(*(p - (a + s[:, None] * ab)).T)
        m = d < best
        best[m] = d[m]
        bt[m] = (i + s[m]) / (len(curve) - 1)
    return best.reshape(z.shape), bt.reshape(z.shape)


def blade_fields():
    z, y = cell_centres()
    sp, ed, ht, hb = bez(SPINE), bez(EDGE), bez(HOOK_TOP), bez(HOOK_BOT)
    main = poly_mask(list(map(tuple, sp)) + list(map(tuple, ed[::-1])))
    hook = poly_mask(list(map(tuple, ht)) + list(map(tuple, hb[::-1]))) & ~main
    # the long tip gets thinner than a texel: drop cells that hang on by a corner (they read as loose dots)
    for _ in range(3):
        nb = sum(np.roll(main, d, a) for d in (1, -1) for a in (0, 1))
        main &= nb >= 2
    lab, cnt = ndimage.label(main)
    if cnt > 1:
        main = lab == (np.argmax(np.bincount(lab.ravel())[1:]) + 1)
    ds_m, ts_m = nearest(sp, z, y)
    de_m, _ = nearest(ed, z, y)
    ds_h, ts_h = nearest(ht, z, y)
    de_h, _ = nearest(hb, z, y)
    ds = np.where(hook, ds_h, ds_m)
    de = np.where(hook, de_h, de_m)
    tpos = np.where(hook, ts_h, ts_m)                # 0 at the socket, 1 at the tip
    n = de / np.maximum(de + ds, 1e-6)               # 0 cutting edge .. 1 spine
    return dict(z=z, y=y, main=main, hook=hook, ds=ds, de=de, t=tpos, n=n, sp=sp, ed=ed, ht=ht, hb=hb)


def outward_teeth(curve, every, height, base, fields, inside):
    """Saw teeth on the outside of a curve (away from the blade), as a cell mask."""
    z, y = fields["z"], fields["y"]
    m = np.zeros_like(inside)
    L = np.cumsum(np.r_[0, np.hypot(*np.diff(curve, axis=0).T)])
    s = every * 0.7
    while s < L[-1] - every * 0.6:
        i = int(np.searchsorted(L, s))
        p = curve[i]
        tgt = curve[min(i + 1, len(curve) - 1)] - curve[max(i - 1, 0)]
        tgt /= np.hypot(*tgt) or 1
        nrm = np.array([-tgt[1], tgt[0]])
        probe = p + nrm * 0.8
        pu, pv = int((probe[0] - ZMIN) * R), int((YMAX - probe[1]) * R)
        if 0 <= pu < inside.shape[1] and 0 <= pv < inside.shape[0] and inside[pv, pu]:
            nrm = -nrm                                # point away from the blade
        tip = p + nrm * height - tgt * base * 0.6    # raked back like a saw tooth
        a, b = p - tgt * base / 2, p + tgt * base / 2
        poly = [tuple(a), tuple(tip), tuple(b), tuple(p - nrm * 0.6)]
        m |= poly_mask(poly)
        s += every
    return m & ~inside


# ------------------------------------------------------------------------------------------------ painting
def shade(pal, idx):
    idx = np.asarray(idx, float)
    if idx.ndim == 0:
        idx = np.full((BH, BW), float(idx))
    idx = np.clip(np.rint(idx).astype(int), 0, len(PAL[pal]) - 1)
    return np.array(PAL[pal], np.uint8)[idx]


def paint(kind, F):
    """Blade sprite: rgb (BH, BW, 3), alpha mask, glow mask, thickness (px), portal mask, extra masks."""
    S = SETS[kind]
    r = rng(kind, "blade")
    blade = F["main"] | F["hook"]
    n, de, ds, t = F["n"], F["de"], F["ds"], F["t"]
    v, u = np.mgrid[0:BH, 0:BW]
    # light from the upper front: subtle gradient along the blade and across it
    light = 0.35 * (1 - v / BH) - 0.15 * t
    bev = de < 0.9                                   # cutting-edge bevel
    rim = (ds < 0.6) & ~bev                          # light line on the spine
    spine_band = (n > 0.72) & ~rim & ~bev
    rgb = np.zeros((BH, BW, 3), np.uint8)
    glow = np.zeros((BH, BW), bool)
    alpha = blade.copy()
    thick = np.where(blade, np.clip(np.round((0.5 + 1.0 * n ** 1.3) * 2) / 2, 0.5, 1.5), 0.0)
    thick[F["main"] & (t < 0.06)] = 2.0              # where the blade enters the socket
    thick[F["hook"] & (t < 0.08)] = 2.0
    portal = np.zeros_like(blade)
    extra = np.zeros_like(blade)                     # raised parts (roots, teeth)

    nb = len(PAL[S["body"]])
    body_idx = 1.6 + 2.2 * (1 - n) + 3 * light       # brighter towards the bevel, like polished steel
    rgb[blade] = shade(S["body"], body_idx)[blade]
    rgb[spine_band] = shade(S["spine"], 2.0 + 2.5 * light)[spine_band]
    rgb[rim] = shade(S["spine"], len(PAL[S["spine"]]) - 2 + 0 * light)[rim]
    edge_hi = bev & (de < 0.45)
    rgb[bev] = shade(S["edge"], 3.4 + 2 * light)[bev]
    rgb[edge_hi] = shade(S["edge"], len(PAL[S["edge"]]) - 1.5)[edge_hi]
    glow |= edge_hi

    if kind in ("sith", "balance"):
        # fuller: a shallow groove along the blade (dark line, light line under it) makes it read as forged steel
        fl = blade & (t > 0.07) & (t < 0.72) & ~rim & ~bev
        groove = fl & (np.abs(n - 0.6) < 0.035)
        under = fl & (np.abs(n - 0.53) < 0.03)
        base = rgb.astype(int)
        rgb[groove] = (base[groove] * 0.62).astype(np.uint8)
        rgb[under] = np.minimum(255, base[under] * 1.18 + 10).astype(np.uint8)
    if kind == "sith":
        # forged wave pattern (damascus) in the dark steel, faint
        wave = blade & ~bev & ~rim & (np.sin(n * 34 + np.sin(t * 9) * 2.2) > 0.82)
        rgb[wave] = (rgb[wave].astype(int) * 0.82).astype(np.uint8)
        # serrated spine and back spike, teeth in blackened steel with red-stained tips
        teeth = outward_teeth(F["sp"][70:300], 5.0, 1.6, 1.5, F, blade) | outward_teeth(F["ht"][120:340], 4.5, 1.3, 1.4, F, blade)
        alpha |= teeth
        thick[teeth] = 0.5
        rgb[teeth] = shade("bsteel", 3)[teeth]
        tipish = teeth & (ds > 1.0)
        rgb[tipish] = shade("blood", 3)[tipish]
        # blood: stains thickest at the edge and towards the tip, runs flow down the face, drops hang below
        noise = r.random((BH // 2 + 1, BW // 2 + 1))
        noise = np.kron(noise, np.ones((2, 2)))[:BH, :BW]
        wet = (1.1 - n) * (0.4 + 0.9 * t) + 0.35 * noise
        stain = blade & (wet > 0.8) & ~rim
        rgb[stain] = shade("blood", 1.5 + 2.5 * noise)[stain]
        heavy = blade & (wet > 1.25)
        rgb[heavy] = shade("blood", 4)[heavy]
        runs = np.zeros_like(blade)
        for _ in range(5):
            cu = int(r.integers(int(BW * 0.45), BW - 4))
            col = np.nonzero(blade[:, cu])[0]
            if len(col) < 4:
                continue
            top = col[0] + int(r.integers(0, max(1, len(col) // 3)))
            ln = int(r.integers(4, 12))
            runs[top:top + ln, cu] = True
        runs &= blade
        rgb[runs] = shade("blood", 2)[runs]
        # smears along the blade, as if wiped after a cut
        sm = rng(kind, "smears")
        for _ in range(9):
            n0, t0, ln = 0.2 + 0.4 * sm.random(), 0.25 + 0.5 * sm.random(), 0.12 + 0.18 * sm.random()
            smear = blade & (np.abs(n - n0 - 0.04 * np.sin(t * 20)) < 0.035) & (t > t0) & (t < t0 + ln) & ~bev
            rgb[smear] = shade("blood", 1 + 2 * sm.random())[smear]
        # drops hanging under the cutting edge (geometry): 1 texel wide, 2-6 long
        drops = np.zeros_like(blade)
        for cu in range(int(BW * 0.3), BW - 3, 11):
            col = np.nonzero(F["main"][:, cu])[0]
            if len(col) == 0 or r.random() < 0.4:
                continue
            bottom = col[-1]
            ln = int(r.integers(2, 7))
            drops[bottom + 1:bottom + 1 + ln, cu] = True
            if ln > 3:
                drops[bottom + ln - 1:bottom + ln + 1, cu] = True
        drops &= ~blade
        alpha |= drops
        thick[drops] = 0.5
        rgb[drops] = shade("blood", 3)[drops]
        tipd = drops & ~np.roll(drops, -1, 0)
        rgb[tipd] = shade("blood", 5)[tipd]
        glow &= ~stain
    elif kind == "voidbound":
        inner = blade & (de > 0.9) & (ds > 0.55)        # the blade body is end portal
        portal |= inner
        rgb[inner] = shade("voidfill", 1 + 2 * r.random(inner.shape))[inner]   # unused: the portal layer draws it
        # magenta seam around it
        seam = blade & ~inner & (np.roll(inner, 1, 0) | np.roll(inner, -1, 0) | np.roll(inner, 1, 1) | np.roll(inner, -1, 1))
        rgb[seam] = shade("vmag", 3)[seam]
        glow |= seam
        thick[inner] = np.minimum(thick[inner], 1.0)
    elif kind == "living":
        # crystal facets: jittered cells, each with its own plane tone, light upper-left borders
        pts = []
        for gv in range(0, BH, 7):
            for gu in range(0, BW, 7):
                pts.append((gu + r.random() * 7, gv + r.random() * 7))
        pts = np.array(pts)
        d2 = (u[..., None] - pts[:, 0]) ** 2 + (v[..., None] - pts[:, 1]) ** 2
        order = np.argsort(d2, axis=-1)
        cell = order[..., 0]
        gap = np.take_along_axis(d2, order[..., 1:2], -1)[..., 0] - np.take_along_axis(d2, order[..., 0:1], -1)[..., 0]
        tone = r.random(len(pts))[cell]
        border = gap < 7
        lit = border & (np.roll(cell, 1, 0) != cell) | border & (np.roll(cell, 1, 1) != cell)
        body = blade & ~bev & ~rim
        rgb[body] = shade("crys", 1.4 + 2.6 * tone + 1.2 * (1 - n) + 2 * light)[body]
        rgb[body & lit] = shade("crys", 5)[body & lit]
        rgb[body & border & ~lit] = shade("crys", 1)[body & border & ~lit]
        spark = body & (r.random(blade.shape) < 0.012)
        rgb[spark] = shade("crys", 6)[spark]
        glow |= body & lit & (r.random(blade.shape) < 0.5)
        # roots: three strands from the socket along the blade, wiggling, tapering; leaves on them
        roots = np.zeros_like(blade)
        strands = [(0.22, 0.10, 0.0), (0.45, 0.09, 1.1), (0.64, 0.08, 1.7), (0.82, 0.07, 3.1), (0.35, 0.06, 4.4)]
        for k, (off, amp, ph) in enumerate(strands):
            tt = np.linspace(0.0, 0.78 - 0.09 * k, 260)
            sp_i = bez(SPINE, 260)
            ed_i = bez(EDGE, 260)
            idx = (tt * 259).astype(int)
            nn = off + amp * np.sin(tt * 26 + ph)
            pz = ed_i[idx, 0] * (1 - nn) + sp_i[idx, 0] * nn
            py = ed_i[idx, 1] * (1 - nn) + sp_i[idx, 1] * nn
            for j in range(len(tt)):
                w = 1.0 - 0.75 * tt[j] / tt[-1]
                cu, cv = (pz[j] - ZMIN) * R, (YMAX - py[j]) * R
                rr = max(0.9, w * (2.6 if k < 4 else 1.6))
                m = (u - cu) ** 2 + (v - cv) ** 2 <= rr * rr
                roots |= m
        for k in range(2):                            # roots also climb the back spike
            tt = np.linspace(0, 0.8, 120)
            ht_i, hb_i = bez(HOOK_TOP, 120), bez(HOOK_BOT, 120)
            idx = (tt * 119).astype(int)
            nn = 0.35 + 0.3 * k + 0.12 * np.sin(tt * 18 + k)
            pz = hb_i[idx, 0] * (1 - nn) + ht_i[idx, 0] * nn
            py = hb_i[idx, 1] * (1 - nn) + ht_i[idx, 1] * nn
            for j in range(len(tt)):
                cu, cv = (pz[j] - ZMIN) * R, (YMAX - py[j]) * R
                rr = max(0.8, 2.2 * (1 - tt[j]))
                roots |= (u - cu) ** 2 + (v - cv) ** 2 <= rr * rr
        roots &= blade
        extra |= roots
        rgb[roots] = shade("bark", 2.2 + 1.6 * (1 - v / BH) + 0.8 * r.random(blade.shape))[roots]
        rtop = roots & ~np.roll(roots, 1, 0)
        rgb[rtop] = shade("bark", 5)[rtop]
        rbot = roots & ~np.roll(roots, -1, 0)
        rgb[rbot] = shade("bark", 0.6)[rbot]
        glow &= ~roots
        # moss: soft clumps hugging the roots and covering the blade root near the socket
        mn = rng(kind, "moss").random((BH // 4 + 2, BW // 4 + 2))
        mn = ndimage.zoom(mn, 4, order=1)[:BH, :BW]          # soft clumps, not square blocks
        near = roots.copy()
        for _ in range(1):
            near = near | np.roll(near, 1, 0) | np.roll(near, -1, 0) | np.roll(near, 1, 1) | np.roll(near, -1, 1)
        moss = blade & ~bev & ((near & (mn > 0.5)) | ((t < 0.16) & (mn > 0.3 + 1.8 * t)))
        moss &= ~rtop
        extra |= moss
        rgb[moss] = shade("moss", 2.0 + 2.4 * mn + 1.5 * light)[moss]
        mtop = moss & ~np.roll(moss, 1, 0) & ~roots
        rgb[mtop] = shade("moss", 5)[mtop]
        # hanging root tips and moss strands under the edge (geometry)
        hang = np.zeros_like(blade)
        hr = rng(kind, "hang")
        for cu in range(int(BW * 0.12), int(BW * 0.8), 6):
            col = np.nonzero(F["main"][:, cu])[0]
            if len(col) == 0 or hr.random() < 0.35:
                continue
            ln = int(hr.integers(2, 7))
            hang[col[-1] + 1:col[-1] + 1 + ln, cu] = True
        hang &= ~blade
        alpha |= hang
        thick[hang] = 0.5
        rgb[hang] = shade("moss", 2 + 2 * hr.random(blade.shape))[hang]
        htip = hang & ~np.roll(hang, -1, 0)
        rgb[htip] = shade("bark", 2)[htip]
        leaves = np.zeros_like(blade)
        lr = rng(kind, "leaves")
        rv, ru = np.nonzero(roots)
        for i in lr.choice(len(rv), size=min(16, len(rv)), replace=False):
            cv, cu = rv[i] + lr.integers(-2, 3), ru[i] + lr.integers(-2, 3)
            leaves[max(cv - 1, 0):cv + 1, max(cu - 1, 0):cu + 2] = True
        leaves &= blade & ~roots
        extra |= leaves
        rgb[leaves] = shade("leaf", 2 + 2 * lr.random(blade.shape))[leaves]
    elif kind == "celestial":
        # dawn blade: white at the spine fading to sky blue at the edge, gold sun rays rising from the spine,
        # a constellation of glowing stars joined by faint lines
        # night sky: deep blue at the spine, brightening to a dawn glow at the edge, full of stars
        body = blade & ~bev & ~rim
        rgb[body] = shade("night", 1.2 + 3.6 * (1 - n) ** 1.5 + 1.5 * light)[body]
        dawn = body & (n < 0.2)
        rgb[dawn] = shade("sky", 2.0 + 2 * (0.2 - n) / 0.2 + light)[dawn]
        glow |= dawn & (n < 0.1)
        st = rng(kind, "starfield")
        field = body & (n > 0.22) & (st.random(blade.shape) < 0.035)
        rgb[field] = np.array(PAL["holy"], np.uint8)[st.integers(3, 6, blade.shape)][field]
        glow |= field & (st.random(blade.shape) < 0.6)
        line = blade & (np.abs(n - 0.8) < 0.05) & (t > 0.06)
        rgb[line] = shade("gold", 4)[line]
        rgb[rim] = shade("gold", 4)[rim]
        rays = outward_teeth(F["sp"][60:330], 6.5, 2.6, 1.2, F, blade)
        alpha |= rays
        thick[rays] = 0.5
        rgb[rays] = shade("gold", 3)[rays]
        raytip = rays & (ds > 1.4)
        rgb[raytip] = shade("gold", 5)[raytip]
        glow |= raytip
        sr = rng(kind, "stars")
        cand = np.argwhere(body & (n > 0.3) & (n < 0.68) & (t > 0.12) & (t < 0.9))
        pick = cand[sr.choice(len(cand), 7, replace=False)]
        pick = pick[np.argsort(pick[:, 1])]
        lines = np.zeros_like(blade)
        for (v0, u0), (v1, u1) in zip(pick[:-1], pick[1:]):
            k = max(abs(v1 - v0), abs(u1 - u0))
            for j in range(k + 1):
                lines[int(round(v0 + (v1 - v0) * j / k)), int(round(u0 + (u1 - u0) * j / k))] = True
        lines &= body
        rgb[lines] = shade("sky", 4)[lines]
        glow |= lines
        for (sv, su) in pick:
            for dv, du in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if blade[sv + dv, su + du]:
                    rgb[sv + dv, su + du] = PAL["sky"][4]
                    glow[sv + dv, su + du] = True
            rgb[sv, su] = PAL["holy"][5]
            glow[sv, su] = True
        feather(F, blade, rgb, alpha, glow, thick)
    elif kind == "balance":
        # onyx spine half and ivory edge half, split by a wave along the blade; gold line on the split
        split = 0.5 + 0.13 * np.sin(t * math.pi * 3)
        dark = blade & (n > split) & ~rim
        rgb[dark] = shade("onyx", 2.4 + 2 * light)[dark]
        line = blade & (np.abs(n - split) < 0.045)
        rgb[line] = shade("gold", 4)[line]
        rgb[rim] = shade("gold", 4)[rim]
        # polished onyx: one soft highlight streak running along the dark half
        streak = dark & (np.abs(n - (split + (1 - split) * 0.45)) < 0.03) & (t > 0.08) & (t < 0.85)
        rgb[streak] = shade("onyx", 4.6)[streak]
        # ivory half: light-to-shadow gradient across the face, and small gold inlaid diamonds along its middle
        ivory = blade & (n < split - 0.045) & ~bev & ~rim
        rgb[ivory] = shade("ivory", 2.6 + 2.2 * n / np.maximum(split, 1e-3) + 2 * light)[ivory]
        mid = split * 0.55
        L = np.round(t * 60).astype(int)
        dia = ivory & (np.abs(n - mid) * 9 + np.abs(t * 60 - (L // 6) * 6 - 3) * 0.5 < 0.6) & (L % 6 > 1) & (t > 0.1) & (t < 0.85)
        rgb[dia] = shade("gold", 4)[dia]
        glow[:] = False
    # 1 texel dark outline where the blade meets nothing (reads at a distance, like vanilla items)
    out = alpha & ~(np.roll(alpha, 1, 0) & np.roll(alpha, -1, 0) & np.roll(alpha, 1, 1) & np.roll(alpha, -1, 1))
    out &= ~bev
    rgb[out] = (rgb[out].astype(int) * 0.55).astype(np.uint8)
    return dict(rgb=rgb, alpha=alpha, glow=glow & alpha, thick=thick, portal=portal & alpha, extra=extra & alpha)


def feather(F, blade, rgb, alpha, glow, thick):
    """Celestial: the back hook becomes a white angel feather on a gold quill (Momik 2026-12-15: the thing at the
    back may be a feather). Same place and length as the hook, the blade itself is untouched."""
    hook = F["hook"]
    cm = (bez(HOOK_TOP, 200) + bez(HOOK_BOT, 200)) / 2
    d, sp = nearest(cm, F["z"], F["y"])
    idx = np.clip(np.rint(sp * (len(cm) - 1)).astype(int), 0, len(cm) - 2)
    tang = cm[idx + 1] - cm[idx]
    rel = np.stack([F["z"] - cm[idx][..., 0], F["y"] - cm[idx][..., 1]], -1)
    side = np.sign(tang[..., 0] * rel[..., 1] - tang[..., 1] * rel[..., 0])
    w = 4.4 * np.clip(np.sin(np.pi * np.clip(sp * 0.9 + 0.08, 0, 1)), 0, 1) ** 0.55 + 0.5 * (1 - sp)
    w = np.where(side > 0, w, w * 0.8)                        # the outer vane a bit wider than the inner one
    zlo = min(cm[:, 0].min(), cm[:, 0].max()) - 4
    box = (F["z"] < 0.0) & (F["z"] > zlo - 1)
    fm = box & (d <= w) & ~F["main"]
    alpha[hook & ~fm] = False
    blade[hook & ~fm] = False
    alpha |= fm
    L = 22.0
    along = sp * L
    barb = ((along * 0.9 - d * 0.8) % 2.2) < 0.55          # barbs sweep back from the quill
    tone = np.where(barb, 3.0, 4.4) + (d < w * 0.3) * 0.6 - (d > w * 0.8) * 0.8
    tip = fm & (sp > 0.72)
    rgb[fm] = shade("holy", tone)[fm]
    rgb[tip & ~barb] = shade("sky", 4)[tip & ~barb]
    rgb[tip & barb] = shade("sky", 3)[tip & barb]
    notch = fm & (d > w * 0.75) & (np.sin(along * 1.3) > 0.85)        # little splits at the vane edge
    rgb[notch] = shade("holy", 1)[notch]
    quill = fm & (d < 0.5)
    rgb[quill] = shade("gold", 4)[quill]
    rgb[quill & (sp < 0.15)] = shade("gold", 3)[quill & (sp < 0.15)]
    glow[fm] = False
    glow |= quill & (sp > 0.2)
    thick[fm] = 0.5
    thick[quill] = 1.0


def staff_pattern(kind, vv, uu, y, c):
    """Per-set pattern on the staff above the grip: (colour, glows). The four faces share one strip, so a
    diagonal on the strip winds around the staff like a spiral."""
    diag = (vv + uu * 2) % 22
    if kind == "sith":                                   # iron bands with rivets every 9 px
        b = (vv // 2) % 18
        if b == 0:
            return PAL["bsteel"][4 if uu in (1, 2) else 3], False
        if b == 1 and uu in (2, 3):
            return PAL["bsteel"][6], False
        if b in (5, 6, 7) and uu == 1 and (vv // 2) % 36 < 18:
            return PAL["blood"][2], False                  # dried blood run on the shaft
    elif kind == "voidbound":                            # winding magenta vein, glows
        if diag in (0, 1):
            return PAL["vmag"][3 if diag == 0 else 2], True
    elif kind == "living":                               # vine spiral with leaves, moss specks
        if diag in (0, 1):
            return PAL["leaf"][3 if diag == 0 else 2], False
        if diag == 2 and (vv // 3) % 3 == 0:
            return PAL["leaf"][4], False
        if (vv * 7 + uu * 13) % 29 == 0:
            return PAL["leaf"][1], False
    elif kind == "celestial":                            # gold spiral inlay, a star now and then
        if diag == 0:
            return PAL["gold"][4], True
        if diag == 11 and (vv // 11) % 2 == 0 and uu in (2, 3):
            return PAL["holy"][5], True
    elif kind == "balance":                              # gold rings with ivory diamonds between
        b = vv % 24
        if b in (0, 1):
            return PAL["gold"][4 if b == 0 else 3], False
        if 10 <= b <= 13 and abs(uu - 2.5) <= (1.5 - abs(b - 11.5)):
            return PAL["ivory"][4], False
    return c, False


def paint_staff(kind, tex, glowtex):
    S = SETS[kind]
    r = rng(kind, "staff")
    u0, v0 = STAFF_UV
    seg0, seg1 = STAFF_SEGS[0]
    h = int((seg1 - seg0) * R)
    for vv in range(h):
        y = seg1 - (vv + 0.5) / R
        for uu in range(SW):
            lit = uu in (1, 2)
            dark = uu == SW - 1
            if GRIP[0] <= y <= GRIP[1]:
                band = int((vv + uu) // 3) % 2
                c = PAL[S["wrap"]][max(0, min(3, 1 + band + (1 if lit else 0) - (1 if dark else 0)))]
            else:
                grain = r.random() < 0.18
                c = PAL[S["staff"]][2 + (1 if lit else 0) + (1 if grain else 0) - (1 if dark else 0)]
            if not (GRIP[0] <= y <= GRIP[1]):
                c, g = staff_pattern(kind, vv, uu, y, c)
                if g:
                    glowtex[v0 + vv, u0 + uu] = c + (255,)
            tex[v0 + vv, u0 + uu] = c + (255,)
    D = disc_sprite(kind)
    su, sv = SOCKET_UV
    tex[sv:sv + 20, su:su + 20, :3] = D["rgb"]
    tex[sv:sv + 20, su:su + 20, 3] = np.where(D["alpha"], 255, 0)
    glowtex[sv:sv + 20, su:su + 20, :3] = np.where(D["glow"][..., None], D["rgb"], 0)
    glowtex[sv:sv + 20, su:su + 20, 3] = np.where(D["glow"], 255, 0)
    mu, mv = METAL_UV
    for vv in range(6):
        for uu in range(6):
            tex[mv + vv, mu + uu] = PAL[S["metal"]][4 if vv < 2 else 3 if vv < 4 else 2] + (255,)
    gu, gv = GEM_UV
    for vv in range(4):
        for uu in range(4):
            tex[gv + vv, gu + uu] = PAL[S["pommel"]][4 if vv < 2 else 3] + (255,)


def gem_shape(kind, dz, dy):
    """Crystal outline and facet tones for the socket, different per set: (mask, tone index, inner mask)."""
    top = len(PAL[SETS[kind]["gem"]]) - 1
    ul = (dy - dz) * 0.35                                   # light from the upper left
    if kind == "sith":                                      # a red eye: almond lids, ringed iris, slit pupil, veins
        lid = 2.05 * np.clip(1 - (dz / 3.3) ** 2, 0, 1) ** 0.75
        m = np.abs(dy) <= lid
        rr = np.hypot(dz, dy * 1.05)
        tone = 1.6 + 0.6 * (np.abs(dy) / np.maximum(lid, 1e-3))  # dark red white of the eye, darker at the lids
        vein = (np.abs(np.sin(np.arctan2(dy, dz) * 5.0 + rr * 1.3)) < 0.22) & (rr > 1.7)
        tone = np.where(vein, 3.0, tone)
        tone = np.where(rr <= 1.75, 4.0 + 0.6 * (1.75 - rr), tone)   # iris, brightest towards the pupil
        tone = np.where((rr > 1.45) & (rr <= 1.75), 2.2, tone)        # dark iris ring
        tone = np.where((np.abs(dz) <= 0.42 * np.clip(1 - (dy / 1.7) ** 2, 0, 1) + 0.05) & (np.abs(dy) < 1.6), 0.0, tone)
        tone = np.where(np.hypot(dz + 0.75, dy - 0.7) < 0.42, top, tone)   # wet highlight, upper left
    elif kind == "voidbound":                               # slit like an eye, glowing magenta
        m = (np.abs(dz) / 1.9 + (dy / 3.2) ** 2) <= 1.0
        tone = 3.0 + ul
    elif kind == "balance":                                 # round stone split into a light and a dark half
        m = np.hypot(dz, dy) <= 2.8
        light = (dz + 0.9 * np.sin(dy * 1.1)) < 0
        tone = np.where(light, 4.0, 1.0) + ul * 0.5
        tone = np.where(np.hypot(dz + 0.2, dy - 1.2) < 0.55, 1.0, tone)
        tone = np.where(np.hypot(dz - 0.2, dy + 1.2) < 0.55, 4.0, tone)
    elif kind == "celestial":                               # four-point star
        a = np.abs(dz) ** (2 / 3) + np.abs(dy) ** (2 / 3)
        m = a <= 3.4 ** (2 / 3)
        q = (dz > 0).astype(int) + 2 * (dy < 0).astype(int)
        tone = np.array([5, 4, 4, 3], float)[q]
        tone = np.where(a < 1.0, top, tone)
    else:                                                   # living: three hexagonal shards growing out of the setting
        def shard(cz, cy, w, h, lean):
            x = (dz - cz) - lean * (dy - cy)
            y = dy - cy
            return (np.abs(x) <= w) & (np.abs(y) <= h - np.abs(x) * 0.9)
        big, lft, rgt = shard(0.0, 0.4, 1.05, 2.8, 0.0), shard(-1.7, -1.0, 0.75, 1.7, 0.45), shard(1.7, -1.1, 0.75, 1.6, -0.45)
        m = big | lft | rgt
        tone = np.where(dz < np.where(big, 0.0, np.where(lft, -1.7, 1.7)), 4.5, 2.5) + ul * 0.5
        tone = np.where(big & (np.abs(dz + 0.4) < 0.3) & (dy > 0.5), top, tone)
    inner = m.copy()
    for sh, ax in ((1, 0), (-1, 0), (1, 1), (-1, 1)):
        inner &= np.roll(m, sh, ax)
    return m, np.clip(tone, 0, top), inner


def disc_sprite(kind):
    """Round socket, 20 x 20 texels: metal ring, dark setting, faceted crystal (glows on every set)."""
    S = SETS[kind]
    v, u = np.mgrid[0:20, 0:20]
    dz, dy = (u + 0.5) / R - DISC["r"], DISC["r"] - (v + 0.5) / R
    d = np.hypot(dz, dy)
    alpha = d <= DISC["r"]
    crystal, gtone, gin = gem_shape(kind, dz, dy)
    setting = alpha & ~crystal & (d <= 3.3)
    ring = alpha & ~crystal & ~setting
    met, gem = PAL[S["metal"]], PAL[S["gem"]]
    rgb = np.zeros((20, 20, 3), np.uint8)
    lit = 0.5 + 0.5 * (dy - dz) / DISC["r"]           # light from the upper left
    mi = np.clip(np.rint(1 + lit * (len(met) - 2)), 0, len(met) - 1).astype(int)
    rgb[ring] = np.array(met, np.uint8)[mi][ring]
    rim = ring & (d > DISC["r"] - 0.55)
    rgb[rim] = (rgb[rim].astype(int) * 0.6).astype(np.uint8)
    notch = ring & ((np.abs(dz) < 0.5) | (np.abs(dy) < 0.5)) & (d > 3.6) & (d < 4.4)
    rgb[notch] = PAL[S["gem"]][3]
    rgb[setting] = PAL[S["metal"]][0]
    # crystal: its own cut per set (see gem_shape), facets light from the upper left, dark edge line
    gem = PAL[S["gem"]]
    gi = np.clip(np.rint(gtone), 0, len(gem) - 1).astype(int)
    rgb[crystal] = np.array(gem, np.uint8)[gi][crystal]
    edge = crystal & ~gin
    rgb[edge] = gem[1]
    thick = np.where(ring, 4.0, 0.0)
    thick[rim] = 3.0
    thick[setting] = 3.0
    thick[crystal] = 4.5
    thick[gin] = 5.0
    glow = crystal | notch
    return dict(rgb=rgb, alpha=alpha, thick=thick, glow=glow, crystal=crystal)


def disc_cubes(kind, skip_crystal=False, only_crystal=False):
    D = disc_sprite(kind)
    su, sv = SOCKET_UV
    rgb, thick, alpha = D["rgb"], D["thick"], D["alpha"].copy()
    if skip_crystal:
        alpha &= ~D["crystal"]
    if only_crystal:
        alpha &= D["crystal"]
    lum = rgb.astype(float) @ [0.3, 0.6, 0.1]
    top, front = DISC["yc"] + DISC["r"], DISC["zc"] - DISC["r"]
    cubes = []
    for u in range(20):
        v = 0
        while v < 20:
            if not alpha[v, u]:
                v += 1
                continue
            t = thick[v, u]
            v1 = v
            while v1 + 1 < 20 and alpha[v1 + 1, u] and thick[v1 + 1, u] == t:
                v1 += 1
            rows = list(range(v, v1 + 1))
            body = rows[sorted(range(len(rows)), key=lambda i: lum[rows[i], u])[(len(rows) * 2) // 3]]
            strip = face(su + u, sv + v, 1, v1 - v + 1)
            cubes.append({"origin": [-t / 2, top - (v1 + 1) / R, front + u / R], "size": [t, (v1 - v + 1) / R, 1 / R],
                          "uv": {"east": strip, "west": strip, "north": face(su + u, sv + body, 1, 1),
                                 "south": face(su + u, sv + body, 1, 1), "up": face(su + u, sv + v, 1, 1),
                                 "down": face(su + u, sv + v1, 1, 1)}})
            v = v1 + 1
    return cubes


# ------------------------------------------------------------------------------------------------ accessories
# Each scythe gets its own character from small 3D additions around the socket and the staff (Momik 2026-12-15:
# roots, moss, crystals, a feather ... but the blade and the staff keep their shape). All straight boxes, coloured
# from swatches (2 x 2 texels each) packed into the free texture corner right of the socket sprite.
SWATCH0 = (196, 22)


class Swatches:
    def __init__(self, tex, glow):
        self.tex, self.glow, self.pos = tex, glow, {}

    def face(self, rgb, lit=False):
        key = (tuple(int(c) for c in rgb), lit)
        if key not in self.pos:
            n = len(self.pos)
            u, v = SWATCH0[0] + (n % 30) * 2, SWATCH0[1] + (n // 30) * 2
            assert v + 2 <= TEX_H, "swatch area full"
            self.tex[v:v + 2, u:u + 2, :3] = key[0]
            self.tex[v:v + 2, u:u + 2, 3] = 255
            if lit:
                self.glow[v:v + 2, u:u + 2, :3] = key[0]
                self.glow[v:v + 2, u:u + 2, 3] = 255
            self.pos[key] = (u, v)
        u, v = self.pos[key]
        return face(u, v, 1, 1)


def cube(sw, x, y, z, rgb, lit=False, top=None):
    """Box with every face one swatch colour (optionally a lighter top)."""
    f = sw.face(rgb, lit)
    c = box(x, y, z, f)
    if top is not None:
        c["uv"]["up"] = sw.face(top, lit)
    return c


def col(pal, i):
    return PAL[pal][int(np.clip(i, 0, len(PAL[pal]) - 1))]


def horn(sw, zc, yc, dz, dy, pal, steps=((1.5, 1.6), (1.0, 1.4), (0.5, 1.2)), x=0.0, tip_lit=False, tones=None,
         tip_pal=None):
    """Stepped horn/shard growing from (zc, yc) along the direction (dz, dy): each step a smaller box further out."""
    out = []
    z, y = zc, yc
    tones = tones or [2, 3, 5]
    for k, (w, ln) in enumerate(steps):
        z1, y1 = z + dz * ln, y + dy * ln
        zz = (min(z, z1) - w / 2 * abs(dy), max(z, z1) + w / 2 * abs(dy))
        yy = (min(y, y1) - w / 2 * abs(dz), max(y, y1) + w / 2 * abs(dz))
        if zz[1] - zz[0] < w:
            zz = ((zz[0] + zz[1]) / 2 - w / 2, (zz[0] + zz[1]) / 2 + w / 2)
        if yy[1] - yy[0] < w:
            yy = ((yy[0] + yy[1]) / 2 - w / 2, (yy[0] + yy[1]) / 2 + w / 2)
        last = k == len(steps) - 1
        p = tip_pal if last and tip_pal else pal
        out.append(cube(sw, (x - w / 2, x + w / 2), yy, zz, col(p, tones[k]), lit=last and tip_lit,
                        top=col(p, tones[k] + 1)))
        z, y = z + dz * ln * 0.8, y + dy * ln * 0.8
    return out


def socket_point(deg, r=None):
    """Point on the socket rim (blade plane, z forward, y up) at an angle (0 = forward, 90 = up)."""
    r = DISC["r"] - 0.3 if r is None else r
    a = math.radians(deg)
    return DISC["zc"] + r * math.cos(a), DISC["yc"] + r * math.sin(a), math.cos(a), math.sin(a)


def chain(sw, z, y_top, links, pal, tone=3, x=0.0):
    """Hanging chain: alternating flat links, 1 px each."""
    out = []
    y = y_top
    for k in range(links):
        if k % 2 == 0:
            out.append(cube(sw, (x - 0.25, x + 0.25), (y - 1.0, y), (z - 0.5, z + 0.5), col(pal, tone)))
        else:
            out.append(cube(sw, (x - 0.5, x + 0.5), (y - 1.0, y), (z - 0.25, z + 0.25), col(pal, tone + 1)))
        y -= 0.9
    return out, y


def accessories(kind, sw):
    """(cubes on the scythe bone, extra bones) with the per-set additions."""
    main, bones = [], []
    zc, yc = DISC["zc"], DISC["yc"]
    piv = lambda y, z=0.5: [0, y, z]
    if kind == "sith":
        # eyelids: the eye sleeps until the scythe has reaped enough souls (ScytheRenderer opens them)
        up, lo = [], []
        for i in range(-7, 7):
            dz0, dz1 = i * 0.5, (i + 1) * 0.5
            m = (dz0 + dz1) / 2
            h = 2.05 * max(0.0, 1 - (m / 3.3) ** 2) ** 0.75 + 0.3
            if h <= 0.35:
                continue
            for lst, y0, y1 in ((up, yc, yc + h), (lo, yc - h, yc)):
                seam = (y0, y0 + 0.5) if lst is up else (y1 - 0.5, y1)
                body = (y0 + 0.5, y1) if lst is up else (y0, y1 - 0.5)
                if body[1] > body[0]:
                    lst.append(cube(sw, (-2.8, 2.8), body, (zc + dz0, zc + dz1), col("bsteel", 2 if lst is up else 1),
                                    top=col("bsteel", 3)))
                lst.append(cube(sw, (-2.75, 2.75), seam, (zc + dz0, zc + dz1), col("crimson", 2), lit=True))
        bones.append({"name": "lid_top", "parent": "scythe", "pivot": piv(yc + 2.4, zc), "cubes": up})
        bones.append({"name": "lid_bot", "parent": "scythe", "pivot": piv(yc - 2.4, zc), "cubes": lo})
        # two bone tusks under the socket, curving down like fangs
        for deg in (215, 330):
            z, y, dz, dy = socket_point(deg)
            main += horn(sw, z, y, dz * 0.8, dy, "bone", steps=((2.0, 2.2), (1.5, 2.0), (1.0, 1.8), (0.5, 1.4)),
                         tones=[2, 3, 4, 5])
        # blood-red tassel hanging from the ring under the socket
        ch, y = chain(sw, 2.75, 41.0, 2, "bsteel", 3)
        tas = ch + [cube(sw, (-0.75, 0.75), (y - 1.0, y), (2.0, 3.5), col("crimson", 3), top=col("crimson", 4))]
        for k, (dz, ln) in enumerate(((-0.5, 4.5), (0.0, 6.0), (0.5, 5.0))):
            tas.append(cube(sw, (-0.25, 0.25), (y - 1.0 - ln, y - 1.0), (2.5 + dz, 3.0 + dz), col("cloth", 2 + k % 2)))
            tas.append(cube(sw, (-0.25, 0.25), (y - 1.6 - ln, y - 1.0 - ln), (2.5 + dz, 3.0 + dz), col("blood", 4)))
        bones.append({"name": "charm", "parent": "scythe", "pivot": piv(41.0, 2.75), "cubes": tas})
    elif kind == "voidbound":
        # obsidian crystals growing out of the socket rim, magenta glowing tips
        for deg, ln in ((200, 1.0), (245, 0.8), (325, 0.9), (150, 0.7)):
            z, y, dz, dy = socket_point(deg)
            main += horn(sw, z, y, dz, dy, "obsid", steps=((2.0, 2.4 * ln), (1.5, 2.2 * ln), (1.0, 2.0 * ln), (0.5, 1.6 * ln)),
                         tones=[2, 3, 4, 4], tip_lit=True, tip_pal="vmag")
        # floating void shards circling the staff under the socket (ScytheRenderer turns this bone)
        orb = []
        for k in range(3):
            a = math.radians(k * 120 + 30)
            x, z = 5.0 * math.cos(a), 0.5 + 5.0 * math.sin(a)
            orb.append(cube(sw, (x - 0.75, x + 0.75), (33.5, 36.5), (z - 0.75, z + 0.75), col("obsid", 3), top=col("obsid", 5)))
            orb.append(cube(sw, (x - 0.5, x + 0.5), (36.5, 38.0), (z - 0.5, z + 0.5), col("vmag", 4), lit=True))
            orb.append(cube(sw, (x - 0.5, x + 0.5), (32.0, 33.5), (z - 0.5, z + 0.5), col("vmag", 3), lit=True))
        bones.append({"name": "orbit", "parent": "scythe", "pivot": piv(35.0), "cubes": orb})
    elif kind == "balance":
        # a tiny pair of scales hanging behind the ring under the socket: ivory pan and onyx pan
        ch, y = chain(sw, -2.5, 41.0, 5, "gold", 3)
        sc = ch + [cube(sw, (-0.75, 0.75), (y - 1.0, y), (-3.25, -1.75), col("gold", 4), top=col("gold", 5)),
                   cube(sw, (-4.75, 4.75), (y - 1.5, y - 0.75), (-2.875, -2.125), col("gold", 4), top=col("gold", 5))]
        y -= 1.5
        for x, pal in ((-4.25, "ivory"), (4.25, "onyx")):
            sc.append(cube(sw, (x - 0.25, x + 0.25), (y - 3.0, y), (-2.75, -2.25), col("gold", 3)))
            sc.append(cube(sw, (x - 1.75, x + 1.75), (y - 3.75, y - 3.0), (-4.25, -0.75), col(pal, 3), top=col(pal, 4)))
            sc.append(cube(sw, (x - 1.25, x + 1.25), (y - 4.25, y - 3.75), (-3.75, -1.25), col(pal, 2)))
        bones.append({"name": "charm", "parent": "scythe", "pivot": piv(41.0, -2.5), "cubes": sc})
        # yin and yang studs on the socket faces: one light, one dark
        for x0, x1, pal in ((2.0, 2.5, "ivory"), (-2.5, -2.0, "onyx")):
            z, y, _, _ = socket_point(250, DISC["r"] - 1.2)
            main.append(cube(sw, (x0, x1), (y - 0.5, y + 0.5), (z - 0.5, z + 0.5), col(pal, 4)))
    elif kind == "celestial":
        # a hanging four-point star on a short gold chain (the feather replaces the back hook, see feather())
        ch, y = chain(sw, 2.75, 41.0, 4, "gold", 3)
        st = ch + [cube(sw, (-0.75, 0.75), (y - 5.0, y), (2.25, 3.25), col("sungem", 4), lit=True),
                   cube(sw, (-0.75, 0.75), (y - 3.0, y - 2.0), (0.25, 5.25), col("sungem", 4), lit=True),
                   cube(sw, (-1.0, 1.0), (y - 3.5, y - 1.5), (1.75, 3.75), col("sungem", 5), lit=True)]
        bones.append({"name": "charm", "parent": "scythe", "pivot": piv(41.0, 2.75), "cubes": st})
        # three star motes slowly circling the staff
        orb = []
        for k in range(3):
            a = math.radians(k * 120)
            x, z = 4.6 * math.cos(a), 0.5 + 4.6 * math.sin(a)
            orb.append(cube(sw, (x - 0.6, x + 0.6), (35.4 + k, 36.6 + k), (z - 0.6, z + 0.6), col("sungem", 5), lit=True))
        bones.append({"name": "orbit", "parent": "scythe", "pivot": piv(36.0), "cubes": orb})
    elif kind == "living":
        # two roots winding up the staff from above the grip to the socket
        for strand in range(2):
            a0 = strand * math.pi
            y = -20.0
            while y < 40.0:
                a = a0 + (y + 20) * 0.42
                x, z = 1.85 * math.cos(a), 0.5 + 1.85 * math.sin(a)
                mossy = math.sin(y * 0.9 + strand) > 0.6
                c = col("moss", 3) if mossy else col("bark", 1 if math.sin(a) < 0 else 2)
                main.append(cube(sw, (x - 0.65, x + 0.65), (y, y + 1.0), (z - 0.65, z + 0.65), c,
                                 top=col("moss", 4) if mossy else col("bark", 4)))
                y += 0.75
        # rootlets gripping the socket
        for deg in (200, 235, 300, 335):
            z, y, dz, dy = socket_point(deg)
            main += horn(sw, z, y, dz, dy, "bark", steps=((1.0, 1.2), (0.5, 1.2)), tones=[2, 3])
        # moss cushions on the socket rim, the rings and hanging moss strands
        mr = rng(kind, "moss3d")
        for deg in range(110, 260, 22):
            z, y, dz, dy = socket_point(deg, DISC["r"] - 0.2)
            t = int(mr.integers(2, 5))
            main.append(cube(sw, (-2.4, 2.4), (y - 0.5, y + 0.6), (z - 0.75, z + 0.75), col("moss", t), top=col("moss", t + 1)))
        for y0, y1 in RINGS[1:]:
            main.append(cube(sw, (-2.25, 2.25), (y1, y1 + 0.6), (-1.75, 1.5), col("moss", 3), top=col("moss", 5)))
        for k, (z, ln) in enumerate(((-2.5, 3.5), (-0.5, 5.0), (4.5, 3.0), (6.0, 4.0))):
            x = -0.75 + 1.5 * (k % 2)
            main.append(cube(sw, (x - 0.25, x + 0.25), (42.5 - ln, 43.0), (z - 0.25, z + 0.25), col("moss", 2 + k % 2)))
        # a small pink flower and two glowing crystal shards on the socket
        z, y, _, _ = socket_point(150, DISC["r"])
        main += [cube(sw, (-0.25, 0.25), (y, y + 2.0), (z - 0.25, z + 0.25), col("leaf", 3)),
                 cube(sw, (-1.25, 1.25), (y + 2.0, y + 2.75), (z - 1.25, z + 1.25), (232, 120, 170), top=(246, 168, 200)),
                 cube(sw, (-0.5, 0.5), (y + 2.75, y + 3.25), (z - 0.5, z + 0.5), (250, 220, 90))]
        for deg in (300, 20):
            z, y, dz, dy = socket_point(deg)
            main += horn(sw, z, y, dz, dy, "crys", steps=((1.0, 1.5), (0.5, 1.4)), tones=[3, 5], tip_lit=True)
    return main, bones


# ------------------------------------------------------------------------------------------------ cubes
def face(u, v, w, h):
    return {"uv": [u, v], "uv_size": [w, h]}


def box(x, y, z, uv_all=None, **faces):
    c = {"origin": [x[0], y[0], z[0]], "size": [x[1] - x[0], y[1] - y[0], z[1] - z[0]], "uv": {}}
    for f in ("north", "south", "east", "west", "up", "down"):
        c["uv"][f] = faces.get(f, uv_all)
    return c


def blade_cubes(P, cell_mask, extra_th=0.0):
    rgb, thick = P["rgb"], P["thick"]
    lum = rgb.astype(float) @ [0.3, 0.6, 0.1]
    cubes = []
    for u in range(BW):
        v = 0
        while v < BH:
            if not cell_mask[v, u]:
                v += 1
                continue
            t = thick[v, u] + extra_th
            v1 = v
            while v1 + 1 < BH and cell_mask[v1 + 1, u] and thick[v1 + 1, u] + extra_th == t:
                v1 += 1
            rows = list(range(v, v1 + 1))
            body = rows[sorted(range(len(rows)), key=lambda i: lum[rows[i], u])[(len(rows) * 2) // 3]]
            strip = face(u, v, 1, v1 - v + 1)
            cubes.append({
                "origin": [-t / 2, YMAX - (v1 + 1) / R, ZMIN + u / R],
                "size": [t, (v1 - v + 1) / R, 1 / R],
                "uv": {"east": strip, "west": strip, "north": face(u, body, 1, 1), "south": face(u, body, 1, 1),
                       "up": face(u, v, 1, 1), "down": face(u, v1, 1, 1)}})
            v = v1 + 1
    return cubes


def build(kind, assets, out_geo=None, out_tex=None, out_glow=None):
    F = blade_fields()
    P = paint(kind, F)
    tex = np.zeros((TEX_H, TEX_W, 4), np.uint8)
    glow = np.zeros((TEX_H, TEX_W, 4), np.uint8)
    tex[:BH, :BW, :3] = P["rgb"]
    tex[:BH, :BW, 3] = np.where(P["alpha"], 255, 0)
    glow[:BH, :BW, :3] = np.where(P["glow"][..., None], P["rgb"], 0)
    glow[:BH, :BW, 3] = np.where(P["glow"], 255, 0)
    paint_staff(kind, tex, glow)

    normal = P["alpha"] & ~P["portal"]
    cubes = blade_cubes(P, normal & ~P["extra"])
    if P["extra"].any():
        cubes += blade_cubes(P, P["extra"], extra_th=0.5)
    portal_cubes = blade_cubes(P, P["portal"]) if P["portal"].any() else []

    su, sv = STAFF_UV
    for y0, y1 in STAFF_SEGS:
        hs = int((y1 - y0) * R)
        strip = face(su, sv, SW, hs)
        cubes.append(box(STAFF["x"], (y0, y1), STAFF["z"], north=strip, south=strip, east=strip, west=strip,
                         up=face(su, sv, SW, SW), down=face(su, sv + hs - SW, SW, SW)))
    mu, mv = METAL_UV
    metal = face(mu, mv, 6, 6)
    for y0, y1 in RINGS:
        cubes.append(box((-2.0, 2.0), (y0, y1), (-1.5, 2.5), metal))
    gu, gv = GEM_UV
    cubes.append(box(POMMEL["x"], POMMEL["y"], POMMEL["z"], face(gu, gv, 4, 4)))
    cubes.append(box((-1.5, 1.5), (POMMEL["y"][0] - 1, POMMEL["y"][0]), (-1.0, 2.0), face(gu, gv + 2, 4, 2)))
    # tapered pommel spike under the cap: the staff ends in a point instead of a flat box
    y0 = POMMEL["y"][0] - 1
    for w, hgt in ((1.0, 1.0), (0.5, 1.5)):
        cubes.append(box((-w, w), (y0 - hgt, y0), (0.5 - w, 0.5 + w), face(gu, gv + 2, 4, 2)))
        y0 -= hgt
    cubes += disc_cubes(kind, skip_crystal=kind in BLINK)   # every set has a real, glowing crystal in the socket

    acc_cubes, acc_bones = accessories(kind, Swatches(tex, glow))
    cubes += acc_cubes
    bones = [{"name": "scythe", "pivot": [0, HAND_Y, 0], "rotation": [0, 180, 0], "cubes": cubes}]
    if kind in BLINK:       # the eye is its own bone: ScytheGlowLayer lets its glow blink
        bones.append({"name": "eye", "parent": "scythe", "pivot": [0, HAND_Y, 0], "cubes": disc_cubes(kind, only_crystal=True)})
    bones += acc_bones
    if portal_cubes:
        bones.append({"name": "portal", "parent": "scythe", "pivot": [0, HAND_Y, 0], "cubes": portal_cubes})
    geo = {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": f"geometry.{kind}_scythe", "texture_width": TEX_W, "texture_height": TEX_H,
                        "visible_bounds_width": 8, "visible_bounds_height": 6, "visible_bounds_offset": [0, 2, 0]},
        "bones": bones}]}
    out_geo = out_geo or assets / "geo" / f"{kind}_scythe.geo.json"
    out_tex = out_tex or assets / "textures/item" / f"{kind}_scythe.png"
    Path(out_geo).write_text(json.dumps(geo, separators=(",", ":")), encoding="utf-8")
    Image.fromarray(tex).save(out_tex)
    if True:
        out_glow = out_glow or assets / "textures/item" / f"{kind}_scythe_glowmask.png"
        Image.fromarray(glow).save(out_glow)
    colours = len(np.unique(tex[tex[..., 3] > 0][:, :3], axis=0))
    return len(cubes) + len(portal_cubes), colours


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--assets", type=Path, default=ASSETS)
    ap.add_argument("--out", type=Path, default=None, help="write <kind>.geo.json/.png into this folder instead")
    ap.add_argument("kinds", nargs="*", default=list(KINDS))
    a = ap.parse_args()
    for kind in a.kinds:
        if a.out:
            n, cols = build(kind, a.assets, a.out / f"{kind}.geo.json", a.out / f"{kind}.png", a.out / f"{kind}_glow.png")
        else:
            n, cols = build(kind, a.assets)
        print(f"{kind}_scythe: {n} cubes, {cols} colours")


if __name__ == "__main__":
    main()
