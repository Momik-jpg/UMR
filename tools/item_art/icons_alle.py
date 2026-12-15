"""Two from-scratch designs (B, C) for every UMR item except weapons, tools, armour and crowns (2026-12-15).

Builds on icons_neu.Icon (flat facets, one ramp tone per facet, light from the top left, outline in the
darkest ramp tone). Shapes come from small families (orb in a cage, template slab, scroll, book, pendant,
flare, potion, crystal, slime, trophy, shell) plus single designs for the creature drops.

Comparison only: writes <item>_b.png / <item>_c.png (16x16) into --out, never over the game icons.
Usage: python tools/item_art/icons_alle.py --out <dir>
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from icons_neu import Icon, slime_drip, slime_gel  # noqa: E402

OUT = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else Path("icons_alle")

# ramps: dark .. light (+ highlight)
GREEN = ["1f5a24", "2e7a2c", "4aa23a", "6ec44c", "98e070", "e8ffd0"]
LIME = ["2a5a14", "3e7e1c", "5aa82a", "7ccc3c", "a8ec66", "f0ffd0"]
ORANGE = ["6a2408", "a03a0c", "d65a14", "f08a2a", "fcc066", "fff0c8"]
PURPLE = ["231033", "4a1f72", "6e34a6", "9452cc", "c08ef0", "f2e0ff"]
MAGENTA = ["3a0a34", "6a1660", "a02a8e", "cc4ab8", "ec8ade", "ffe0f8"]
BLUE = ["1e3a78", "2e5aa8", "4a82d0", "78aeec", "b8dcfa", "ffffff"]
SKY = ["2a4c86", "4a7cc2", "78aee6", "a6d2f6", "cfe8fc", "ffffff"]
RED = ["4a0e14", "7a1620", "b02a30", "dc4a44", "f68a76", "ffd8c8"]
GOLD = ["7a4a06", "b07a0e", "e0a818", "f6cc3a", "fde68a", "fffbe0"]
SILVER = ["3a4048", "5a626c", "8890a0", "b4bcc8", "dce2ea", "ffffff"]
IRON = ["2a2a30", "3e3e46", "5a5a64", "7c7c88", "a8a8b4", "e0e0e8"]
NETH = ["1a1416", "2a2224", "3e3436", "564a4c", "6e6264", "a09496"]
BONE = ["6a5a40", "a08c68", "cbb894", "e6d8b8", "f6eeda", "ffffff"]
BROWN = ["2e1a0c", "4a2c14", "6a421e", "8a5a2c", "aa7a44", "d8b080"]
TEAL = ["0c3a3a", "145a5a", "1e8282", "36aaa6", "70d6cc", "d0fff6"]
PINK = ["6a2a40", "a04a64", "d07090", "ec98b0", "fac6d6", "fff0f4"]
INK = ["08080e", "12121c", "1e1e2c", "2e2e40", "464660", "8a8aa8"]
SLATE = ["1c2228", "2a323a", "3a444e", "4c5864", "62707e", "98a6b4"]
STONE = ["3a3c3a", "565856", "727472", "8e908e", "aaacaa", "dadcda"]
FLESH = ["4a1018", "7a2230", "a83a48", "cc5a64", "ec8a90", "ffd0d4"]


def P(i, ramp, accents=None, outline=None):
    """Paint with ramp tones 0-5; accents: {tone>=6: hex}."""
    return i.paint(ramp, outline or ramp[0], accents)


def line(i, x0, y0, x1, y1, t, w=1):
    """Stroke of width w (16-grid px) between pixel centres; smooth diagonals in HD."""
    ax, ay, bx, by = x0 + 0.5, y0 + 0.5, x1 + 0.5, y1 + 0.5
    dx, dy = bx - ax, by - ay
    ll = dx * dx + dy * dy or 1e-9
    r = 0.5 * w + 0.05

    def on(u, v, _):
        k = max(0.0, min(1.0, ((u - ax) * dx + (v - ay) * dy) / ll))
        return (u - ax - k * dx) ** 2 + (v - ay - k * dy) ** 2 <= r * r
    i.where(on, t)


def ring(i, cx, cy, ro, ri, t):
    i.where(lambda u, v, _: ri < ((u - cx) ** 2 + (v - cy) ** 2) ** 0.5 <= ro, t)


def rect(i, x0, y0, x1, y1, t):
    i.px([(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)], t)


def mix_ramps(a, b):
    """Ramp a for tones 0-5, ramp b as accents 6-11."""
    return {6 + k: c for k, c in enumerate(b)}


# ------------------------------------------------------------------ families
def orb_cage(core, cage):
    i = Icon()
    i.disc(8, 8, 4.6, 2)
    i.disc(7.2, 7.2, 3.2, 3)
    i.px([(6, 6)], 5)
    i.px([(5, 6), (6, 5)], 4)
    for (x0, y0, x1, y1) in ((2, 2, 5, 5), (13, 2, 10, 5), (2, 13, 5, 10), (13, 13, 10, 10)):
        line(i, x0, y0, x1, y1, 8)
    ring(i, 8, 8, 6.2, 5.2, 7)
    i.px([(2, 2), (13, 2), (2, 13), (13, 13)], 9)
    return P(i, core, {7: cage[2], 8: cage[3], 9: cage[4]}, cage[0])


def orb_sparks(core, spark):
    i = Icon()
    i.disc(8, 8.5, 5, 2)
    i.disc(7, 7.5, 3.6, 3)
    i.disc(6.5, 7, 1.8, 4)
    i.px([(6, 6)], 5)
    i.px([(1, 4), (2, 3), (14, 11), (13, 12), (12, 2), (3, 13)], 6)
    i.px([(2, 4), (13, 11)], 7)
    return P(i, core, {6: spark, 7: "ffffff"})


def cube_core(core):
    i = Icon()
    i.facet([(2, 5), (8, 2), (14, 5), (8, 8)], 4)
    i.facet([(2, 5), (8, 8), (8, 15), (2, 12)], 3)
    i.facet([(8, 8), (14, 5), (14, 12), (8, 15)], 1)
    i.disc(8, 9, 2, 5)
    return P(i, core)


def template_slab(motif_ramp, motif):
    """Vanilla-like smithing template: slate tablet, motif in the middle."""
    i = Icon()
    i.facet([(3, 2), (13, 2), (14, 14), (2, 14)], 2)
    i.facet([(3, 2), (13, 2), (13, 4), (3, 4)], 4)
    i.facet([(12, 4), (13, 2), (14, 14), (12, 14)], 1)
    motif(i)
    return P(i, SLATE, {6 + k: c for k, c in enumerate(motif_ramp)})


def scroll(motif_ramp, motif):
    i = Icon()
    i.facet([(3, 3), (13, 3), (13, 13), (3, 13)], 4)
    i.facet([(2, 2), (14, 2), (14, 4), (2, 4)], 2)
    i.facet([(2, 12), (14, 12), (14, 14), (2, 14)], 2)
    i.px([(2, 3), (14, 13)], 1)
    motif(i)
    return P(i, BONE, {6 + k: c for k, c in enumerate(motif_ramp)})


def heart_motif(i, cx=8, cy=8, s=1.0):
    i.disc(cx - 1.6 * s, cy - 1 * s, 1.8 * s, 8)
    i.disc(cx + 1.6 * s, cy - 1 * s, 1.8 * s, 8)
    i.facet([(cx - 3.4 * s, cy - 0.6 * s), (cx + 3.4 * s, cy - 0.6 * s), (cx, cy + 3.2 * s)], 8)
    i.px([(int(cx - 2), int(cy - 2))], 10)


def diamond_motif(i, cx=8, cy=8):
    i.facet([(cx, cy - 4), (cx + 3, cy), (cx, cy + 4), (cx - 3, cy)], 8)
    i.facet([(cx, cy - 4), (cx, cy), (cx - 3, cy)], 10)


def eye_motif(i, cx=8, cy=8):
    i.facet([(cx - 4, cy), (cx, cy - 2.6), (cx + 4, cy), (cx, cy + 2.6)], 8)
    i.disc(cx, cy, 1.6, 6)
    i.px([(int(cx) - 1, int(cy) - 1)], 10)


def star_motif(i, cx=8, cy=8):
    i.facet([(cx, cy - 4.5), (cx + 1.2, cy - 1.2), (cx + 4.5, cy), (cx + 1.2, cy + 1.2), (cx, cy + 4.5),
             (cx - 1.2, cy + 1.2), (cx - 4.5, cy), (cx - 1.2, cy - 1.2)], 8)
    i.px([(int(cx), int(cy)), (int(cx) - 1, int(cy) - 1)], 10)


def leaf_motif(i, cx=8, cy=8):
    i.facet([(cx, cy - 4.5), (cx + 3, cy), (cx, cy + 4.5), (cx - 3, cy)], 8)
    line(i, cx, cy - 3, cx, cy + 4, 7)
    i.px([(int(cx) - 1, int(cy) - 2)], 10)


def slime_motif(i, cx=8, cy=8):
    i.facet([(cx - 3, cy - 3), (cx + 3, cy - 3), (cx + 3, cy + 3), (cx - 3, cy + 3)], 8)
    i.facet([(cx - 3, cy - 3), (cx + 3, cy - 3), (cx + 2, cy - 2), (cx - 2, cy - 2)], 10)
    i.px([(int(cx) - 2, int(cy)), (int(cx) + 1, int(cy))], 6)


def book(cover, emblem_ramp, emblem):
    i = Icon()
    i.facet([(3, 2), (13, 2), (13, 14), (3, 14)], 2)
    i.facet([(3, 2), (5, 2), (5, 14), (3, 14)], 1)          # spine
    rect(i, 13, 3, 13, 13, 11)                               # page edge
    i.px([(6, 3), (12, 3), (6, 13), (12, 13)], 9)            # corner fittings
    emblem(i, 9, 8)
    return P(i, cover, {6 + k: c for k, c in enumerate(emblem_ramp)} | {11: "e6d8b8"})


def open_book(page_motif_ramp, motif, cover):
    i = Icon()
    i.facet([(1, 5), (8, 4), (8, 14), (1, 13)], 9)
    i.facet([(8, 4), (15, 5), (15, 13), (8, 14)], 9)
    i.facet([(1, 13), (8, 14), (15, 13), (15, 14), (8, 15), (1, 14)], 1)
    line(i, 8, 4, 8, 14, 0)
    for y in (6, 8, 10):
        line(i, 2, y, 6, y, 7)
    motif(i, 11.5, 9)
    return P(i, cover, {6 + k: c for k, c in enumerate(page_motif_ramp)} | {9: "e6d8b8", 7: "a08c68"})


def pendant_round(metal, gem):
    i = Icon()
    line(i, 3, 1, 8, 5, 7)
    line(i, 13, 1, 8, 5, 7)
    ring(i, 8, 9.5, 5, 3.6, 8)
    i.disc(8, 9.5, 3.6, 2)
    i.disc(7.2, 8.7, 2.2, 3)
    i.px([(7, 8)], 5)
    i.px([(8, 4)], 9)
    return P(i, gem, {7: metal[2], 8: metal[3], 9: metal[4]}, metal[0])


def pendant_shield(metal, gem):
    i = Icon()
    line(i, 4, 1, 8, 4, 7)
    line(i, 12, 1, 8, 4, 7)
    i.facet([(3, 5), (13, 5), (13, 10), (8, 15), (3, 10)], 8)
    i.facet([(5, 6.5), (11, 6.5), (11, 10), (8, 13), (5, 10)], 2)
    i.facet([(5, 6.5), (8, 6.5), (8, 13), (5, 10)], 3)
    i.px([(6, 7)], 5)
    return P(i, gem, {7: metal[2], 8: metal[3]}, metal[0])


def flare_stick(head, handle):
    i = Icon()
    line(i, 3, 13, 9, 7, 7, 2)
    i.px([(2, 14), (3, 14)], 8)
    i.disc(11, 5, 3.2, 2)
    i.disc(10.4, 4.4, 2, 4)
    i.px([(10, 4)], 5)
    i.px([(14, 1), (15, 3), (12, 1)], 6)
    return P(i, head, {6: head[4], 7: handle[2], 8: handle[1]}, head[0])


def flare_orb(head, handle):
    i = Icon()
    rect(i, 7, 10, 8, 15, 7)
    rect(i, 6, 9, 9, 9, 8)
    i.disc(8, 5.5, 4, 2)
    i.disc(7.2, 4.8, 2.6, 3)
    i.disc(6.8, 4.2, 1.2, 4)
    i.px([(6, 4)], 5)
    return P(i, head, {7: handle[2], 8: handle[3]}, head[0])


def potion_round(liquid, glass="b8dcfa"):
    i = Icon()
    i.disc(8, 10, 5, 6)
    i.disc(8, 10.6, 4.2, 2)
    i.disc(7, 11, 2.4, 3)
    rect(i, 7, 2, 8, 5, 6)
    rect(i, 6, 1, 9, 1, 7)
    i.px([(5, 8), (5, 9)], 5)
    return P(i, liquid, {6: glass, 7: "8a5a2c"}, "2a3a4a")


def vial(liquid, glass="b8dcfa"):
    i = Icon()
    i.facet([(5, 4), (11, 4), (11, 13), (10, 14), (6, 14), (5, 13)], 6)
    i.facet([(6, 7), (10, 7), (10, 13), (6, 13)], 2)
    i.facet([(6, 7), (8, 7), (8, 13), (6, 13)], 3)
    rect(i, 6, 1, 10, 3, 7)
    i.px([(6, 5)], 5)
    return P(i, liquid, {6: glass, 7: "8a5a2c"}, "2a3a4a")


def crystal_tall(ramp, glow=None):
    i = Icon()
    i.facet([(5, 5), (8, 1), (8, 14), (5, 12)], 4)
    i.facet([(8, 1), (11, 5), (11, 12), (8, 14)], 2)
    i.facet([(5, 5), (8, 1), (8, 5)], 5)
    i.facet([(2, 11), (4, 8), (6, 14), (3, 14)], 3)
    i.facet([(10, 14), (12, 9), (14, 12), (13, 14)], 1)
    if glow:
        i.px([(1, 3), (14, 4), (13, 2)], 6)
    return P(i, ramp, {6: glow or ramp[5]})


def crystal_octa(ramp, band=None):
    i = Icon()
    i.facet([(8, 1), (3, 8), (8, 8)], 5)
    i.facet([(8, 1), (13, 8), (8, 8)], 3)
    i.facet([(3, 8), (8, 15), (8, 8)], 2)
    i.facet([(13, 8), (8, 15), (8, 8)], 1)
    if band:
        i.px([(2, 8), (3, 9), (13, 9), (14, 8), (1, 7), (15, 9)], 6)
    return P(i, ramp, {6: band or ramp[4]})


def crystal_crowned(ramp, metal=GOLD):
    i = Icon()
    i.facet([(6, 10), (8, 2), (10, 10)], 3)
    i.facet([(6, 10), (8, 2), (8, 10)], 4)
    i.facet([(3, 10), (4, 5), (6, 10)], 2)
    i.facet([(10, 10), (12, 5), (13, 10)], 1)
    rect(i, 2, 11, 13, 12, 7)
    i.px([(2, 13), (5, 13), (8, 13), (11, 13), (13, 13)], 8)
    i.px([(7, 4)], 5)
    return P(i, ramp, {7: metal[3], 8: metal[2]})


def shard(ramp):
    i = Icon()
    i.facet([(3, 14), (11, 2), (13, 3), (6, 15)], 3)
    i.facet([(11, 2), (13, 3), (13, 1)], 5)
    i.facet([(6, 15), (13, 3), (13, 6), (8, 15)], 1)
    i.px([(7, 9), (8, 8)], 4)
    return P(i, ramp)


def teardrop(ramp):
    i = Icon()
    i.disc(8, 10.5, 4.2, 2)
    i.facet([(4, 10), (8, 2), (12, 10)], 2)
    i.facet([(4, 10), (8, 2), (8, 10)], 3)
    i.disc(6.6, 10, 2.2, 4)
    i.px([(6, 9)], 5)
    return P(i, ramp)


def trophy_plaque(body, eye="ffffff"):
    i = Icon()
    i.facet([(2, 2), (14, 2), (14, 11), (8, 15), (2, 11)], 7)
    i.facet([(3.5, 3.5), (12.5, 3.5), (12.5, 10.5), (8, 13.5), (3.5, 10.5)], 8)
    i.disc(8, 6.5, 3, 2)                                   # squid head
    i.disc(7.3, 5.8, 1.8, 3)
    for x in (5, 7, 9, 11):
        line(i, x, 8, x + (0 if x in (7, 9) else (-1 if x == 5 else 1)), 12, 1)
    i.px([(6, 7), (10, 7)], 9)
    return P(i, body, {7: "b07a0e", 8: "4a2c14", 9: eye})


def trophy_stand(body, eye="ffffff"):
    i = Icon()
    rect(i, 3, 13, 12, 14, 7)
    rect(i, 7, 10, 8, 12, 8)
    i.disc(8, 5, 4, 2)
    i.disc(7, 4, 2.4, 3)
    i.facet([(4, 6), (12, 6), (11, 10), (5, 10)], 2)
    for x in (4, 6, 9, 11):
        line(i, x + 0.5, 9, x + (-1 if x < 8 else 1), 12, 1)
    i.px([(6, 6), (9, 6)], 9)
    i.px([(6, 3)], 5)
    return P(i, body, {7: "e0a818", 8: "b07a0e", 9: eye})


def conch(ramp):
    i = Icon()
    i.disc(8, 8, 6, 2)
    ring(i, 8, 8, 6, 4.4, 3)
    ring(i, 9, 7, 3.4, 2, 1)
    i.disc(9, 7, 2, 4)
    i.facet([(2, 9), (1, 14), (6, 12)], 3)
    i.px([(5, 4), (4, 5)], 5)
    return P(i, ramp)


def horn(ramp, wrap):
    i = Icon()
    for k, (x, y, r) in enumerate(((3, 12, 1.4), (5, 10.5, 1.8), (7.5, 8.5, 2.2), (10, 6.5, 2.6), (12, 4.8, 3))):
        i.disc(x, y, r, 2 if k % 2 else 3)
    i.disc(12.4, 4.2, 1.6, 0)
    line(i, 4, 9, 9, 11, 6)
    line(i, 7, 5, 11, 9, 6)
    return P(i, ramp, {6: wrap})


# ------------------------------------------------------------------ single designs
def bear_claw_b():
    i = Icon()
    i.facet([(4, 14), (6, 7), (10, 3), (14, 2), (11, 5), (9, 10), (8, 14)], 3)
    i.facet([(4, 14), (6, 7), (8, 10), (8, 14)], 2)
    i.facet([(10, 3), (14, 2), (11, 5)], 5)
    i.facet([(2, 12), (9, 12), (9, 15), (2, 15)], 6)
    return P(i, BONE, {6: "5a3c1e"})


def bear_claw_c():
    i = Icon()
    i.disc(8, 12, 4.4, 6, squash=0.6)
    for x0, x1 in ((4, 2), (8, 8), (12, 14)):
        i.facet([(x0 - 1.2, 11), (x1, 2), (x0 + 1.2, 11)], 3)
        i.facet([(x0 - 1.2, 11), (x1, 2), (x0, 11)], 4)
    return P(i, BONE, {6: "5a3c1e"})


def necklace_b(bead=None):
    i = Icon()
    for k in range(13):
        x = 1.5 + k
        y = 2 + 0.11 * (x - 8) ** 2 * -1 + 7
        i.px([(int(x), int(15 - y))], 6)
    for x, y in ((4, 9), (8, 11), (12, 9)):
        i.facet([(x - 1, y), (x + 1, y), (x, y + 4)], 3)
        i.px([(x, y)], 7 if bead else 4)
    return P(i, BONE, {6: "4a2c14", 7: bead or "e6d8b8"})


def necklace_c(bead=None):
    i = Icon()
    ring(i, 8, 6, 5.5, 4.6, 6)
    i.facet([(6, 9), (10, 9), (8, 15)], 3)
    i.facet([(6, 9), (8, 9), (8, 15)], 4)
    if bead:
        i.px([(4, 9), (12, 9), (3, 6), (13, 6)], 7)
    return P(i, BONE, {6: "4a2c14", 7: bead or "e6d8b8"})


def fishing_rod_b():
    i = Icon()
    line(i, 2, 14, 12, 2, 7)
    i.px([(2, 14), (3, 13)], 8)
    line(i, 12, 2, 14, 8, 9)
    i.disc(13.5, 11, 2, 2)
    i.px([(13, 10)], 5)
    return P(i, TEAL, {7: "6a421e", 8: "2e1a0c", 9: "d8d8d8"})


def fishing_rod_b_cast():
    """Rod B while the line is out (vanilla fishing_rod_cast): same stick, no line or lure."""
    i = Icon()
    line(i, 2, 14, 12, 2, 7)
    i.px([(2, 14), (3, 13)], 8)
    i.px([(12, 2)], 9)
    return P(i, TEAL, {7: "6a421e", 8: "2e1a0c", 9: "d8d8d8"})


def fishing_rod_c():
    i = Icon()
    line(i, 1, 15, 11, 1, 7)
    line(i, 11, 1, 13, 7, 9)
    i.disc(13, 10, 2.4, 2)
    for x in (11, 13, 15):
        line(i, x, 11, x, 14, 3)
    i.px([(12, 9)], 5)
    return P(i, TEAL, {7: "8a5a2c", 9: "d8d8d8"})


def ice_arrow_b():
    i = Icon()
    line(i, 3, 12, 11, 4, 7)
    i.facet([(10, 2), (14, 2), (14, 6)], 3)
    i.facet([(10, 2), (14, 2), (12, 4)], 4)
    i.facet([(1, 11), (4, 14), (3, 10)], 8)
    i.facet([(2, 15), (5, 12), (4, 15)], 8)
    return P(i, SKY, {7: "8a5a2c", 8: "e6e6e6"})


def ice_arrow_c():
    i = Icon()
    line(i, 2, 13, 12, 3, 3)
    line(i, 3, 13, 13, 3, 2)
    i.facet([(11, 1), (15, 1), (15, 5), (13, 5), (11, 3)], 4)
    i.px([(5, 9), (8, 6), (6, 11)], 5)
    i.facet([(1, 12), (3, 14), (1, 15)], 8)
    return P(i, SKY, {8: "e6e6e6"})


def gills_b():
    i = Icon()
    for side in (-1, 1):
        for k in range(3):
            x0 = 8 + side * 2
            y0 = 10 - k * 2
            x1 = 8 + side * 7
            y1 = 5 - k * 2 + 2
            line(i, x0, y0, x1, y1, 3)
            for t in range(1, 4):
                x = x0 + (x1 - x0) * t / 4
                y = y0 + (y1 - y0) * t / 4
                i.px([(int(x), int(y) + 1)], 2)
    i.disc(8, 11, 2.4, 4)
    return P(i, PINK)


def gills_c():
    i = Icon()
    ring(i, 8, 12, 7, 5, 2)
    i.where(lambda u, v, _: v > 12, None)
    for x in (2, 5, 8, 11, 14):
        line(i, x, 6, 8 + (x - 8) * 0.6, 10, 3)
        i.px([(x, 5)], 4)
    return P(i, PINK)


def bat_wing_b():
    i = Icon()
    i.facet([(2, 3), (14, 6), (11, 9), (8, 8), (6, 12), (3, 10)], 2)
    i.facet([(2, 3), (14, 6), (8, 5)], 3)
    line(i, 2, 3, 14, 6, 1)
    line(i, 5, 4, 8, 8, 1)
    line(i, 5, 4, 6, 12, 1)
    i.px([(1, 2)], 4)
    return P(i, ["1a1214", "2e2224", "4a3438", "64484c", "8a6a6e", "c8a8aa"])


def bat_wing_c():
    i = Icon()
    i.facet([(7, 1), (10, 3), (11, 14), (9, 15), (5, 12)], 2)
    i.facet([(7, 1), (10, 3), (8, 9), (6, 6)], 3)
    line(i, 7, 1, 9, 14, 1)
    i.px([(6, 1)], 4)
    return P(i, ["1a1214", "2e2224", "4a3438", "64484c", "8a6a6e", "c8a8aa"])


def fang_b():
    i = Icon()
    i.facet([(4, 2), (12, 2), (11, 6), (9, 14), (7, 14), (5, 6)], 3)
    i.facet([(4, 2), (8, 2), (8, 14), (7, 14), (5, 6)], 4)
    rect(i, 3, 1, 12, 2, 7)
    i.px([(8, 13)], 6)
    return P(i, ["1a1420", "3a2e48", "5a4a70", "8a7aa6", "c4b8de", "ffffff"], {6: "b46ae8", 7: "2a1430"})


def fang_c():
    i = Icon()
    i.facet([(3, 2), (9, 1), (12, 6), (11, 11), (7, 15), (8, 9), (6, 5)], 3)
    i.facet([(3, 2), (9, 1), (8, 9), (6, 5)], 4)
    i.px([(13, 3), (14, 9), (2, 9), (4, 13)], 6)
    return P(i, ["1a1420", "3a2e48", "5a4a70", "8a7aa6", "c4b8de", "ffffff"], {6: "b46ae8"})


def tentacle_b():
    i = Icon()
    pts = [(3, 14), (4, 11), (6, 9), (9, 8), (11, 6), (11, 4), (9, 3), (8, 4)]
    for k, (x, y) in enumerate(pts):
        i.disc(x + 0.5, y + 0.5, 2.0 - k * 0.15, 2)
    for x, y in pts[1:-2]:
        i.px([(x, y + 1)], 4)
    return P(i, TEAL)


def tentacle_c():
    i = Icon()
    ring(i, 8, 8, 6, 3.6, 2)
    ring(i, 8, 8, 3.6, 2.2, None)
    i.where(lambda u, v, _: u >= 13 and v >= 8, None)
    i.disc(8, 8, 1.6, 3)
    i.px([(3, 8), (5, 4), (9, 2), (13, 6)], 4)
    return P(i, TEAL)


def tissue_b():
    i = Icon()
    i.disc(8, 9, 5.6, 2, squash=0.8)
    i.disc(7, 8, 3.8, 3, squash=0.8)
    line(i, 4, 10, 8, 8, 6)
    line(i, 8, 8, 12, 9, 6)
    line(i, 8, 8, 9, 5, 6)
    i.px([(5, 6)], 5)
    return P(i, FLESH, {6: "3a8a2a"})


def tissue_c():
    i = Icon()
    ring(i, 8, 8, 6, 2.5, 2)
    ring(i, 8, 8, 5, 3.5, 3)
    i.disc(8, 8, 2.5, 4)
    line(i, 3, 6, 6, 4, 6)
    return P(i, FLESH, {6: "3a8a2a"})


def living_core_b():
    i = Icon()
    heart_motif(i, 8, 7, 1.6)
    for x0, x1 in ((7, 4), (8, 8), (9, 12)):
        line(i, x0, 11, x1, 15, 7)
    i.disc(7, 5.6, 1.4, 9)
    return P(i, GREEN, {8: "4aa23a", 7: "6a421e", 9: "c4f096", 10: "e8ffd0"})


def web_gland_b():
    i = Icon()
    for a in range(0, 16, 2):
        line(i, 8, 8, a, 0, 7)
        line(i, 8, 8, a, 15, 7)
    i.disc(8, 9, 4.2, 2)
    i.disc(7, 8, 2.6, 3)
    i.px([(6, 7)], 5)
    return P(i, ["8a8a90", "b4b4bc", "d4d4dc", "e8e8ee", "f6f6fa", "ffffff"], {7: "cfcfd8"})


def web_gland_c():
    i = Icon()
    i.disc(8, 6, 4.4, 2)
    i.disc(7, 5, 2.6, 3)
    i.facet([(6, 9), (10, 9), (8, 12)], 2)
    line(i, 8, 12, 8, 15, 7)
    i.px([(6, 4)], 5)
    return P(i, ["6a6a74", "9a9aa4", "c4c4cc", "e0e0e8", "f4f4f8", "ffffff"], {7: "e0e0e8"})


def ink_sac_b():
    i = Icon()
    i.disc(8, 9.5, 5.2, 2)
    i.disc(7, 8.5, 3.4, 3)
    rect(i, 7, 2, 9, 4, 7)
    rect(i, 6, 1, 10, 1, 8)
    i.px([(5, 7)], 5)
    return P(i, INK, {7: "b07a0e", 8: "e0a818"})


def ink_sac_c():
    i = Icon()
    i.facet([(4, 3), (12, 3), (13, 12), (8, 15), (3, 12)], 2)
    i.facet([(4, 3), (8, 3), (8, 15), (3, 12)], 3)
    i.disc(8, 9, 2, 6)
    rect(i, 6, 1, 10, 2, 7)
    return P(i, INK, {6: "4ac8e8", 7: "8890a0"})


def ink_heart_b():
    i = Icon()
    heart_motif(i, 8, 7, 1.7)
    line(i, 5, 5, 8, 10, 6)
    line(i, 11, 5, 8, 10, 6)
    i.px([(5, 4)], 10)
    return P(i, INK, {8: "1e1e2c", 6: "4ac8e8", 10: "8ae4f8"})


def ink_heart_c():
    i = Icon()
    i.disc(8, 8.5, 6, 2)
    i.disc(7, 7.5, 4, 3)
    i.disc(8, 8.5, 2.4, 6)
    i.disc(8, 8.5, 1, 7)
    return P(i, INK, {6: "2ab0d8", 7: "c8f4ff"})


def catalyst_b():
    i = Icon()
    i.disc(8, 8, 4.5, 6)
    i.where(lambda u, v, t: t == 6 and u >= 8, 7)
    i.disc(8, 6, 1.2, 7)
    i.disc(8, 10, 1.2, 6)
    for (x0, y0, x1, y1) in ((2, 2, 5, 5), (14, 2, 11, 5), (2, 14, 5, 11), (14, 14, 11, 11)):
        line(i, x0, y0, x1, y1, 3)
    return P(i, GOLD, {6: "f6f2ea", 7: "1a1a22"})


def catalyst_c():
    i = Icon()
    rect(i, 3, 1, 12, 2, 3)
    rect(i, 3, 13, 12, 14, 3)
    i.facet([(4, 3), (11, 3), (8, 8)], 6)
    i.facet([(8, 8), (11, 12), (4, 12)], 7)
    i.px([(8, 8), (8, 9)], 6)
    return P(i, GOLD, {6: "f6f2ea", 7: "1a1a22"})


def spawner_b():
    i = Icon()
    i.disc(8, 9.5, 5, 2, squash=1.2)
    i.disc(7, 8.5, 3, 3, squash=1.2)
    rect(i, 4, 2, 11, 3, 7)
    i.px([(4, 1), (7, 1), (11, 1), (8, 0)], 7)
    i.px([(6, 7)], 5)
    return P(i, BLUE, {7: "f6cc3a"})


def spawner_c():
    i = Icon()
    i.facet([(1, 11), (15, 11), (14, 15), (2, 15)], 8)
    rect(i, 3, 6, 12, 9, 7)
    i.px([(3, 4), (3, 5), (6, 5), (9, 5), (12, 4), (12, 5), (7, 4), (8, 4)], 7)
    i.px([(7, 7), (8, 7)], 9)
    return P(i, BLUE, {7: "f6cc3a", 8: "a02a2a", 9: "e03040"})


def chitin_b():
    i = Icon()
    i.facet([(2, 10), (5, 3), (12, 2), (14, 6), (11, 13), (5, 14)], 2)
    i.facet([(5, 3), (12, 2), (10, 6), (6, 8)], 4)
    line(i, 4, 11, 12, 5, 1)
    line(i, 5, 13, 12, 8, 1)
    return P(i, PURPLE)


def chitin_c():
    i = Icon()
    i.facet([(8, 1), (14, 4.5), (14, 11.5), (8, 15), (2, 11.5), (2, 4.5)], 2)
    i.facet([(8, 1), (14, 4.5), (8, 8), (2, 4.5)], 4)
    i.facet([(14, 11.5), (8, 15), (8, 8), (14, 4.5)], 1)
    i.px([(8, 8)], 6)
    return P(i, PURPLE, {6: "cc4ab8"})


def dust_b():
    i = Icon()
    i.disc(8, 10, 5, 2, squash=0.9)
    i.disc(7, 9, 3.2, 3)
    rect(i, 6, 3, 10, 4, 7)
    i.px([(5, 2), (11, 2), (8, 5)], 7)
    i.px([(6, 8), (9, 11)], 5)
    return P(i, SILVER, {7: "8a5a2c"})


def dust_c():
    i = Icon()
    i.facet([(1, 14), (8, 6), (15, 14)], 2)
    i.facet([(1, 14), (8, 6), (8, 14)], 3)
    i.px([(4, 3), (11, 2), (13, 7), (2, 8), (8, 1)], 5)
    i.px([(7, 10), (9, 12), (5, 12)], 4)
    return P(i, SILVER)


def infested_b():
    i = Icon()
    i.facet([(2, 6), (7, 2), (13, 4), (14, 11), (9, 14), (3, 12)], 2)
    i.facet([(2, 6), (7, 2), (9, 6), (4, 9)], 4)
    line(i, 6, 7, 10, 11, 1)
    i.px([(10, 8), (11, 8), (11, 9)], 6)
    return P(i, STONE, {6: "8a7aa6"})


def infested_c():
    i = Icon()
    i.facet([(3, 3), (12, 2), (14, 9), (10, 14), (2, 12)], 2)
    i.facet([(3, 3), (12, 2), (8, 7)], 4)
    for (x, y) in ((6, 9), (7, 9), (8, 10), (9, 10)):
        i.px([(x, y)], 6)
    i.px([(5, 9)], 7)
    return P(i, STONE, {6: "a8a0b4", 7: "222222"})


def resonator_b():
    i = Icon()
    rect(i, 4, 2, 5, 9, 7)
    rect(i, 10, 2, 11, 9, 7)
    rect(i, 4, 9, 11, 10, 7)
    rect(i, 7, 11, 8, 15, 8)
    i.disc(8, 5, 1.8, 3)
    i.px([(2, 3), (13, 3), (2, 6), (13, 6)], 6)
    return P(i, MAGENTA, {6: "ec8ade", 7: "b4bcc8", 8: "5a626c"})


def resonator_c():
    i = Icon()
    ring(i, 8, 8, 7, 5.8, 7)
    i.disc(8, 8, 3.4, 2)
    i.disc(7, 7, 2, 4)
    i.px([(8, 1), (15, 8), (8, 14), (1, 8)], 6)
    return P(i, MAGENTA, {6: "ffe0f8", 7: "8890a0"})


def bomb_b(body, fuse="8a5a2c"):
    i = Icon()
    i.disc(7.5, 9.5, 5.4, 2)
    i.disc(6.4, 8.4, 3.2, 3)
    i.px([(5, 7)], 5)
    rect(i, 7, 3, 9, 4, 1)
    line(i, 9, 3, 12, 1, 6)
    i.px([(13, 0), (14, 1)], 7)
    return P(i, body, {6: fuse, 7: "fcc066"})


def bomb_c(body):
    i = Icon()
    i.facet([(4, 6), (12, 6), (14, 13), (8, 15), (2, 13)], 8)
    i.facet([(5, 9), (11, 9), (13, 13), (8, 14), (3, 13)], 2)
    rect(i, 6, 2, 10, 5, 8)
    rect(i, 7, 0, 9, 1, 6)
    i.px([(5, 11), (6, 10)], 5)
    return P(i, body, {6: "8a5a2c", 8: "b8dcfa"})


def bait_b():
    i = Icon()
    line(i, 8, 1, 8, 9, 7)
    ring(i, 6, 11, 3, 1.6, 7)
    for x, y in ((9, 4), (10, 5), (11, 6), (10, 7), (9, 8), (10, 9), (11, 10)):
        i.px([(x, y)], 3)
    return P(i, PINK, {7: "a8a8b4"})


def bait_c():
    i = Icon()
    i.disc(8, 9, 5, 2)
    i.disc(7, 8, 3, 3)
    for x, y in ((3, 4), (4, 3), (5, 3), (6, 4), (12, 12), (13, 13), (14, 12)):
        i.px([(x, y)], 6)
    i.px([(6, 7), (10, 10), (8, 12)], 1)
    return P(i, ["2a1a2a", "3e2a3e", "5a3e5a", "765276", "946a94", "c8a0c8"], {6: "ec98b0"})


def lure_b():
    i = Icon()
    i.facet([(2, 9), (6, 5), (12, 6), (14, 9), (12, 12), (6, 13)], 2)
    i.facet([(2, 9), (6, 5), (12, 6), (8, 9)], 4)
    i.facet([(14, 9), (15, 6), (15, 12)], 3)
    i.px([(5, 8)], 6)
    line(i, 3, 13, 3, 15, 7)
    return P(i, MAGENTA, {6: "ffffff", 7: "a8a8b4"})


def lure_c():
    i = Icon()
    line(i, 3, 2, 10, 13, 7)
    i.facet([(9, 2), (14, 8), (10, 10)], 3)
    i.facet([(9, 2), (11, 6), (10, 10)], 4)
    i.px([(10, 14), (11, 15), (9, 15)], 8)
    return P(i, PURPLE, {7: "e6d8b8", 8: "a8a8b4"})


def eye_orb_b():
    i = Icon()
    i.disc(8, 8, 6, 2)
    i.disc(8, 8, 4, 8)
    i.disc(8, 8, 2.2, 3)
    i.disc(8, 8, 1, 0)
    i.px([(6, 6)], 5)
    return P(i, PURPLE, {8: "e8d8f8"})


def eye_orb_c():
    i = Icon()
    i.disc(8, 7, 4.4, 2)
    i.disc(7, 6, 2.6, 3)
    for x0, x1 in ((5, 3), (7, 6), (9, 10), (11, 13)):
        line(i, x0, 10, x1, 15, 1)
    i.px([(8, 7), (7, 7)], 6)
    return P(i, PURPLE, {6: "f2e0ff"})


def soul_jar_b():
    i = Icon()
    i.facet([(3, 4), (13, 4), (13, 14), (3, 14)], 6)
    i.disc(8, 10, 3, 2)
    i.facet([(5, 10), (8, 5), (11, 10)], 2)
    i.disc(7.4, 10, 1.6, 4)
    rect(i, 3, 2, 13, 3, 7)
    i.px([(4, 5), (4, 6)], 5)
    return P(i, RED, {6: "c4dce8", 7: "6a421e"}, "2a3a4a")


def soul_book_b():
    return book(["1a1a22", "2a2a34", "3a3a48", "4c4c5c", "62627a", "9a9ab4"], RED,
                lambda i, cx, cy: eye_motif(i, cx, cy))


def soul_book_c():
    i = Icon()
    i.facet([(3, 2), (13, 2), (13, 14), (3, 14)], 2)
    i.facet([(3, 2), (5, 2), (5, 14), (3, 14)], 1)
    line(i, 3, 6, 13, 10, 7)
    line(i, 3, 10, 13, 6, 7)
    i.disc(9, 8, 1.8, 8)
    return P(i, ["1a1a22", "2a2a34", "3a3a48", "4c4c5c", "62627a", "9a9ab4"], {7: "8890a0", 8: "dc4a44"})


def helping_soul_b():
    i = Icon()
    rect(i, 4, 3, 11, 3, 7)
    rect(i, 4, 14, 11, 14, 7)
    i.facet([(4, 4), (11, 4), (11, 13), (4, 13)], 8)
    i.disc(7.5, 10, 2.4, 2)
    i.facet([(5, 10), (7.5, 5), (10, 10)], 2)
    i.disc(7, 10, 1.2, 4)
    rect(i, 6, 1, 9, 2, 7)
    return P(i, TEAL, {7: "3e3e46", 8: "c4dce8"}, "1a1a22")


def helping_soul_c():
    i = Icon()
    i.disc(8, 8, 5, 2)
    i.facet([(3, 9), (5, 14), (7, 11), (9, 15), (11, 11), (13, 13), (13, 9)], 2)
    i.disc(7, 7, 3, 3)
    i.px([(6, 7), (9, 7)], 0)
    i.px([(5, 5)], 5)
    return P(i, TEAL)


def amethyst_b():
    i = Icon()
    i.facet([(3, 13), (6, 4), (8, 13)], 3)
    i.facet([(3, 13), (6, 4), (5, 13)], 4)
    i.facet([(7, 13), (11, 2), (13, 13)], 2)
    i.facet([(7, 13), (11, 2), (10, 13)], 4)
    i.facet([(2, 13), (14, 13), (13, 15), (3, 15)], 1)
    i.px([(10, 4)], 5)
    return P(i, PURPLE)


def amethyst_c():
    i = Icon()
    heart_motif(i, 8, 7, 1.7)
    i.facet([(4, 7), (8, 4), (8, 12)], 9)
    i.px([(5, 5)], 10)
    return P(i, PURPLE, {8: "9452cc", 9: "c08ef0", 10: "f2e0ff"})


# ------------------------------------------------------------------ catalogue
def tmpl(motif_ramp, motif):
    return lambda: template_slab(motif_ramp, motif)


def scr(motif_ramp, motif):
    return lambda: scroll(motif_ramp, motif)


VPURP = PURPLE
VBLUE = SKY
VGOLD = GOLD
DESIGNS = {
    "schleimkern": (lambda: orb_cage(LIME, IRON), lambda: cube_core(LIME)),
    "netherite_schleimkern": (lambda: orb_cage(ORANGE, NETH), lambda: cube_core(ORANGE)),
    "schleimreaktor_schmiedevorlage": (tmpl(LIME, slime_motif), scr(LIME, slime_motif)),
    "bear_claw": (bear_claw_b, bear_claw_c),
    "bearclaw_necklace": (necklace_b, necklace_c),
    "awakened_bearclaw_necklace": (lambda: necklace_b("6ec44c"), lambda: necklace_c("6ec44c")),
    "glowbait_fishing_rod": (fishing_rod_b, fishing_rod_c),
    "ice_arrow": (ice_arrow_b, ice_arrow_c),
    "axolotl_gills": (gills_b, gills_c),
    "bat_wing": (bat_wing_b, bat_wing_c),
    "shadowtooth": (fang_b, fang_c),
    "tentacle": (tentacle_b, tentacle_c),
    "glow_flare": (lambda: flare_stick(TEAL, BROWN), lambda: flare_orb(TEAL, IRON)),
    "potion_of_life": (lambda: potion_round(RED), lambda: vial(RED)),
    "coral_scale": (lambda: conch(PINK), lambda: chitin_c_r(TEAL)),
    "living_tissue": (tissue_b, tissue_c),
    "living_core": (living_core_b, lambda: orb_sparks(GREEN, "c4f096")),
    "web_gland": (web_gland_b, web_gland_c),
    "pressurized_ink_sac": (ink_sac_b, ink_sac_c),
    "giant_ink_heart": (ink_heart_b, ink_heart_c),
    "kraken_call": (lambda: conch(PURPLE), lambda: horn(PURPLE, "2e2e40")),
    "glow_kraken_call": (lambda: conch(TEAL), lambda: horn(TEAL, "0c3a3a")),
    "giant_squid_trophy": (lambda: trophy_plaque(["1a2a4a", "2a3e6a", "3a5490", "4e6eb0", "6a8ccc", "a8c4ec"]),
                           lambda: trophy_stand(["1a2a4a", "2a3e6a", "3a5490", "4e6eb0", "6a8ccc", "a8c4ec"])),
    "giant_glow_squid_trophy": (lambda: trophy_plaque(TEAL, "d0fff6"), lambda: trophy_stand(TEAL, "d0fff6")),
    "awakened_living_crystal": (lambda: crystal_crowned(GREEN), lambda: crystal_tall(GREEN, "e8ffd0")),
    "helping_amethyst": (amethyst_b, amethyst_c),
    "helping_soul": (helping_soul_b, helping_soul_c),
    "void_vitality_template": (tmpl(VPURP, heart_motif), scr(VPURP, heart_motif)),
    "celestial_vitality_template": (tmpl(VBLUE, heart_motif), scr(VBLUE, heart_motif)),
    "balance_upgrade_template": (tmpl(VGOLD, diamond_motif), scr(VGOLD, diamond_motif)),
    "true_void_template": (tmpl(VPURP, eye_motif), scr(VPURP, eye_motif)),
    "true_celestial_template": (tmpl(VBLUE, star_motif), scr(VBLUE, star_motif)),
    "true_living_template": (tmpl(GREEN, leaf_motif), scr(GREEN, leaf_motif)),
    "balance_catalyst": (catalyst_b, catalyst_c),
    "king_slime_spawner": (spawner_b, spawner_c),
    "void_schleimball": (lambda: slime_drip(PURPLE[1:] + ["ffffff"], PURPLE[0]),
                         lambda: slime_gel(PURPLE[1:] + ["ffffff"], PURPLE[0])),
    "lore_tome": (lambda: book(BROWN, GOLD, lambda i, cx, cy: diamond_motif(i, cx, cy)),
                  lambda: open_book(BROWN, lambda i, cx, cy: diamond_motif(i, cx, cy), BROWN)),
    "corrupted_chitin": (chitin_b, chitin_c),
    "silver_dust": (dust_b, dust_c),
    "infested_stone_fragment": (infested_b, infested_c),
    "corrupted_shard": (lambda: shard(MAGENTA), lambda: teardrop(MAGENTA)),
    "corrupted_crystal": (lambda: crystal_tall(MAGENTA), lambda: crystal_octa(MAGENTA, "1a1420")),
    "corruption_resonator": (resonator_b, resonator_c),
    "silver_flare": (lambda: flare_stick(SILVER, IRON), lambda: flare_orb(BLUE, SILVER)),
    "silver_dust_bomb": (lambda: bomb_b(SILVER), lambda: bomb_c(SILVER)),
    "infested_bait": (bait_b, bait_c),
    "void_talisman": (lambda: pendant_round(SILVER, PURPLE), lambda: pendant_shield(SILVER, PURPLE)),
    "celestial_talisman": (lambda: pendant_round(GOLD, SKY), lambda: pendant_shield(GOLD, SKY)),
    "living_talisman": (lambda: pendant_round(BROWN, GREEN), lambda: pendant_shield(BROWN, GREEN)),
    "corrupted_lure": (lure_b, lure_c),
    "soul_fragment": (lambda: shard(RED), lambda: teardrop(RED)),
    "dark_crystal": (lambda: crystal_tall(INK, "b46ae8"), lambda: crystal_octa(INK, "7a3ab8")),
    "awakened_celestial_crystal": (lambda: crystal_crowned(SKY), lambda: crystal_octa(SKY, "f0c430")),
    "void_summoner": (eye_orb_b, eye_orb_c),
    "awakened_void_crystal": (lambda: crystal_crowned(PURPLE, SILVER), lambda: crystal_tall(PURPLE, "e8b8ff")),
    "void_core": (lambda: orb_cage(PURPLE, NETH), lambda: cube_core(PURPLE)),
    "soul_container": (soul_jar_b, lambda: vial(RED)),
    "soul_codex": (soul_book_b, soul_book_c),
}


def chitin_c_r(ramp):
    i = Icon()
    i.facet([(8, 1), (14, 4.5), (14, 11.5), (8, 15), (2, 11.5), (2, 4.5)], 2)
    i.facet([(8, 1), (14, 4.5), (8, 8), (2, 4.5)], 4)
    i.facet([(14, 11.5), (8, 15), (8, 8), (14, 4.5)], 1)
    for y in (5, 8, 11):
        line(i, 4, y, 12, y, 3)
    return P(i, ramp)


# Momik's picks (2026-12-15 10:35), in gallery order
CHOICE = dict(zip(DESIGNS, "c,b,c,b,c,c,b,b,b,b,c,b,b,b,c,b,c,b,c,b,b,b,c,c,b,c,c,c,c,c,c,c,c,c,b,b,b,b,c,b,b,c,c,"
                           "b,b,c,b,b,b,b,b,c,c,b,b,c,b,b".split(",")))
CAST = {"glowbait_fishing_rod": fishing_rod_b_cast}  # extra textures that must match the chosen design


def install():
    """Write the chosen design of every item over its game texture (32x32 with --hd, 64x64 with --hd64)."""
    import icons_neu
    root = Path(__file__).resolve().parents[2]
    homes = sorted(root.glob("src/main/**/textures/item")) + sorted(root.glob("src/main/**/textures/item/living"))
    for name, (b, c) in DESIGNS.items():
        target = next(h / f"{name}.png" for h in homes if (h / f"{name}.png").exists())
        img = (b if CHOICE[name] == "b" else c)().image()
        img.save(target)
        if name in CAST:
            CAST[name]().image().save(target.with_name(f"{name}_cast.png"))
        meta = Path(str(target) + ".mcmeta")
        if meta.exists():
            meta.unlink()       # animate_icons.py re-animates sparkle/pulse icons from this still
    print("installed:", len(DESIGNS))


def main():
    if "--install" in sys.argv:
        install()
        return
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (b, c) in DESIGNS.items():
        b().image().save(OUT / f"{name}_b.png")
        c().image().save(OUT / f"{name}_c.png")
    print("item variants written:", 2 * len(DESIGNS), OUT)


if __name__ == "__main__":
    main()
