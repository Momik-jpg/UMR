"""Five reaper scythes with real blades (Sith, Voidbound, Balance, Celestial, Living): GeckoLib geo, texture, glowmask.

Run from the repo root: python tools/item_art/build_reaper_scythes.py [--assets DIR] [--out DIR]

Keeps the structure of Momik's original scythes (straight staff with a pommel, a socket block on top, a big crescent
that sweeps forward and down plus a short back spike, all in the same place so hold and swing carry over), but the
blade is a real blade now:
* outline from smooth curves (spine and cutting edge meet in a sharp tip), voxelised at 0.5 px with a 2x texture,
  so the crescent is clean instead of a heap of 1 px blocks;
* cross section like a blade: 1.5 px thick at the spine, 0.5 px over most of the face towards the edge, bevel band along the edge;
* per set: Sith blackened steel with serrated spine, blood stains, runs and drops hanging from the edge;
  Voidbound obsidian rim with the blade body in a "portal" bone (drawn with the end portal shader by
  ScythePortalLayer); Living a faceted crystal blade overgrown with raised roots and leaves; Celestial ivory and
  gold with a pale blue edge and star points; Balance onyx spine and ivory edge split by a wave, gold edge.
* staff 2 x 2 px with a wrapped grip right above the pommel (the hand holds it near the end).
"""
import argparse
import json
import math
import zlib
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ASSETS = Path(__file__).resolve().parents[2] / "src/main/resources/assets/usless_mobs"
KINDS = ("sith", "voidbound", "balance", "celestial", "living")
TEX_W, TEX_H = 256, 128

# blade sprite box in geo px (z forward along the blade plane, y up); R texels per px
ZMIN, ZMAX, YMIN, YMAX, R = -20.0, 48.0, 26.0, 66.0, 2
BW, BH = int((ZMAX - ZMIN) * R), int((YMAX - YMIN) * R)
SPINE = [(0.0, 51.0), (12.0, 65.5), (39.0, 63.5), (46.5, 30.0)]
EDGE = [(5.0, 44.0), (16.0, 55.0), (35.0, 52.0), (46.5, 30.0)]
HOOK_TOP = [(-1.0, 52.0), (-7.0, 56.5), (-13.0, 57.0), (-18.5, 51.5)]
HOOK_BOT = [(-2.0, 46.0), (-7.0, 50.5), (-12.0, 52.5), (-18.5, 51.5)]
# staff (x, z centred on 0 / 0.5), socket block, pommel
STAFF = dict(x=(-1.5, 1.5), z=(-1.0, 2.0), y=(-4.0, 43.0))
SOCKET = dict(x=(-2.5, 2.5), z=(-3.0, 6.0), y=(42.0, 52.0))
POMMEL = dict(x=(-2.0, 2.0), z=(-1.5, 2.5), y=(-7.0, -4.0))
RINGS = [(9.0, 10.0), (40.0, 42.0)]           # y ranges of the rings (grip top, under the socket)
GRIP = (-4.0, 9.0)                            # wrapped grip above the pommel

# texture regions (texels)
STAFF_UV = (140, 0)      # 6 x 94 strip (3 px x 47 px)
SW = int((STAFF["x"][1] - STAFF["x"][0]) * R)   # staff strip width in texels
SOCKET_UV = (148, 0)     # east/west 18 x 20, north/south 8 x 20 at +20, up/down 8 x 18 at +30
METAL_UV = (200, 0)      # 6 x 6 ring/pommel patch
GEM_UV = (208, 0)        # 4 x 4 gem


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
}

SETS = {
    "sith": dict(body="bsteel", spine="bsteel", edge="crimson", staff="bsteel", wrap="cloth", metal="bsteel",
                 pommel="bone", socket="bsteel", gem="crimson"),
    "voidbound": dict(body="voidfill", spine="obsid", edge="vmag", staff="obsid", wrap="vmag", metal="obsid",
                      pommel="vmag", socket="obsid", gem="vmag"),
    "balance": dict(body="ivory", spine="onyx", edge="gold", staff="onyx", wrap="ivory", metal="gold",
                    pommel="gold", socket="onyx", gem="gold"),
    "celestial": dict(body="holy", spine="gold", edge="sky", staff="ivory", wrap="sky", metal="gold",
                      pommel="gold", socket="holy", gem="sky"),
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

    if kind == "sith":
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
        stain = blade & (wet > 0.88) & ~rim
        rgb[stain] = shade("blood", 1.5 + 2.5 * noise)[stain]
        heavy = blade & (wet > 1.25)
        rgb[heavy] = shade("blood", 4)[heavy]
        runs = np.zeros_like(blade)
        for _ in range(40):
            cu = int(r.integers(int(BW * 0.45), BW - 4))
            col = np.nonzero(blade[:, cu])[0]
            if len(col) < 4:
                continue
            top = col[0] + int(r.integers(0, max(1, len(col) // 3)))
            ln = int(r.integers(4, 14))
            runs[top:top + ln, cu] = True
        runs &= blade
        rgb[runs] = shade("blood", 2)[runs]
        # drops hanging under the cutting edge (geometry): 1 texel wide, 2-6 long
        drops = np.zeros_like(blade)
        for cu in range(int(BW * 0.35), BW - 3, 5):
            col = np.nonzero(F["main"][:, cu])[0]
            if len(col) == 0 or r.random() < 0.45:
                continue
            bottom = col[-1]
            ln = int(r.integers(2, 6))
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
        inner = blade & (n > 0.16) & (n < 0.78) & (de > 1.0) & (ds > 0.8) & (t > 0.05) & (t < 0.95)
        portal |= inner
        rgb[inner] = shade("voidfill", 1 + 2 * r.random(inner.shape))[inner]
        # magenta seam around the portal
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
        for k, (off, amp, ph) in enumerate([(0.30, 0.10, 0.0), (0.62, 0.08, 1.7), (0.85, 0.07, 3.1)]):
            tt = np.linspace(0.0, 0.62 - 0.08 * k, 260)
            sp_i = bez(SPINE, 260)
            ed_i = bez(EDGE, 260)
            idx = (tt * 259).astype(int)
            nn = off + amp * np.sin(tt * 26 + ph)
            pz = ed_i[idx, 0] * (1 - nn) + sp_i[idx, 0] * nn
            py = ed_i[idx, 1] * (1 - nn) + sp_i[idx, 1] * nn
            for j in range(len(tt)):
                w = 1.0 - 0.75 * tt[j] / tt[-1]
                cu, cv = (pz[j] - ZMIN) * R, (YMAX - py[j]) * R
                rr = max(0.6, w * 1.6)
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
                rr = max(0.6, 1.4 * (1 - tt[j]))
                roots |= (u - cu) ** 2 + (v - cv) ** 2 <= rr * rr
        roots &= blade
        extra |= roots
        rgb[roots] = shade("bark", 2.5 + 2 * (1 - v / BH) + r.random(blade.shape))[roots]
        rtop = roots & ~np.roll(roots, 1, 0)
        rgb[rtop] = shade("bark", 5)[rtop]
        glow &= ~roots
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
        # engraved gold line along the spine band, star points with a cross of faint light
        line = blade & (np.abs(n - 0.82) < 0.05) & (t > 0.06)
        rgb[line] = shade("gold", 4)[line]
        stars = np.zeros_like(blade)
        sr = rng(kind, "stars")
        cand = np.argwhere(blade & (n > 0.25) & (n < 0.7))
        for (sv, su) in cand[sr.choice(len(cand), 14, replace=False)]:
            stars[sv, su] = True
            for dv, du in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if blade[sv + dv, su + du]:
                    rgb[sv + dv, su + du] = PAL["sky"][4]
        rgb[stars] = shade("sky", 5)[stars]
        glow |= stars
    elif kind == "balance":
        # onyx spine half and ivory edge half, split by a wave along the blade; gold line on the split
        split = 0.5 + 0.13 * np.sin(t * math.pi * 3)
        dark = blade & (n > split) & ~rim
        rgb[dark] = shade("onyx", 2.4 + 2 * light)[dark]
        line = blade & (np.abs(n - split) < 0.045)
        rgb[line] = shade("gold", 4)[line]
        rgb[rim] = shade("gold", 4)[rim]
        glow[:] = False
    # 1 texel dark outline where the blade meets nothing (reads at a distance, like vanilla items)
    out = alpha & ~(np.roll(alpha, 1, 0) & np.roll(alpha, -1, 0) & np.roll(alpha, 1, 1) & np.roll(alpha, -1, 1))
    out &= ~bev
    rgb[out] = (rgb[out].astype(int) * 0.55).astype(np.uint8)
    return dict(rgb=rgb, alpha=alpha, glow=glow & alpha, thick=thick, portal=portal & alpha, extra=extra & alpha)


def paint_staff(kind, tex, glowtex):
    S = SETS[kind]
    r = rng(kind, "staff")
    u0, v0 = STAFF_UV
    h = int((STAFF["y"][1] - STAFF["y"][0]) * R)
    for vv in range(h):
        y = STAFF["y"][1] - (vv + 0.5) / R
        for uu in range(SW):
            lit = uu in (1, 2)
            dark = uu == SW - 1
            if GRIP[0] <= y <= GRIP[1]:
                band = int((vv + uu) // 3) % 2
                c = PAL[S["wrap"]][max(0, min(3, 1 + band + (1 if lit else 0) - (1 if dark else 0)))]
            else:
                grain = r.random() < 0.18
                c = PAL[S["staff"]][2 + (1 if lit else 0) + (1 if grain else 0) - (1 if dark else 0)]
            tex[v0 + vv, u0 + uu] = c + (255,)
    # socket block: plate with a gem socket in the middle of the broad faces
    su, sv = SOCKET_UV
    sock = PAL[S["socket"]]
    for vv in range(20):
        for uu in range(18):
            edge = vv in (0, 19) or uu in (0, 17)
            c = sock[2] if not edge else sock[4]
            if vv in (5, 14) and 2 <= uu <= 15:
                c = PAL[S["metal"]][3]
            tex[sv + vv, su + uu] = c + (255,)
    for vv in range(7, 13):
        for uu in range(6, 12):
            g = PAL[S["gem"]]
            c = g[4] if (vv + uu) % 3 else g[5]
            tex[sv + vv, su + uu] = c + (255,)
            if kind != "balance":
                glowtex[sv + vv, su + uu] = c + (255,)
    for vv in range(20):
        for uu in range(8):
            tex[sv + vv, su + 20 + uu] = (sock[3] if uu in (0, 7) else sock[2]) + (255,)
    for vv in range(18):
        for uu in range(8):
            tex[sv + vv, su + 30 + uu] = (sock[3] if (vv + uu) % 4 else sock[4]) + (255,)
    mu, mv = METAL_UV
    for vv in range(6):
        for uu in range(6):
            tex[mv + vv, mu + uu] = PAL[S["metal"]][4 if vv < 2 else 3 if vv < 4 else 2] + (255,)
    gu, gv = GEM_UV
    for vv in range(4):
        for uu in range(4):
            tex[gv + vv, gu + uu] = PAL[S["pommel"]][4 if vv < 2 else 3] + (255,)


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
    hs = int((STAFF["y"][1] - STAFF["y"][0]) * R)
    strip = face(su, sv, SW, hs)
    cubes.append(box(STAFF["x"], STAFF["y"], STAFF["z"], north=strip, south=strip, east=strip, west=strip,
                     up=face(su, sv, SW, SW), down=face(su, sv + hs - SW, SW, SW)))
    mu, mv = METAL_UV
    metal = face(mu, mv, 6, 6)
    for y0, y1 in RINGS:
        cubes.append(box((-2.0, 2.0), (y0, y1), (-1.5, 2.5), metal))
    gu, gv = GEM_UV
    cubes.append(box(POMMEL["x"], POMMEL["y"], POMMEL["z"], face(gu, gv, 4, 4)))
    cubes.append(box((-1.5, 1.5), (-8.0, -7.0), (-1.0, 2.0), face(gu, gv + 2, 4, 2)))
    so_u, so_v = SOCKET_UV
    cubes.append(box(SOCKET["x"], SOCKET["y"], SOCKET["z"], east=face(so_u, so_v, 18, 20), west=face(so_u, so_v, 18, 20),
                     north=face(so_u + 20, so_v, 8, 20), south=face(so_u + 20, so_v, 8, 20),
                     up=face(so_u + 30, so_v, 8, 18), down=face(so_u + 30, so_v, 8, 18)))
    # collar lip around the top of the socket where the blade comes out
    cubes.append(box((-3.0, 3.0), (51.0, 52.5), (-3.5, 6.5), metal))

    bones = [{"name": "scythe", "pivot": [0, -6, 0], "rotation": [0, 180, 0], "cubes": cubes}]
    if portal_cubes:
        bones.append({"name": "portal", "parent": "scythe", "pivot": [0, -6, 0], "cubes": portal_cubes})
    geo = {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": f"geometry.{kind}_scythe", "texture_width": TEX_W, "texture_height": TEX_H,
                        "visible_bounds_width": 8, "visible_bounds_height": 6, "visible_bounds_offset": [0, 2, 0]},
        "bones": bones}]}
    out_geo = out_geo or assets / "geo" / f"{kind}_scythe.geo.json"
    out_tex = out_tex or assets / "textures/item" / f"{kind}_scythe.png"
    Path(out_geo).write_text(json.dumps(geo, separators=(",", ":")), encoding="utf-8")
    Image.fromarray(tex).save(out_tex)
    if kind != "balance":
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
