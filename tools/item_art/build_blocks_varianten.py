"""Two more from-scratch designs (B and C) for the altars and the King Slime trophy (2026-12-15).

Design A lives in build_blocks_neu.py and is what the game uses. This script writes the alternatives as
separate models/textures (<block>_b / <block>_c) so they can be rendered and compared; the blockstates are
not touched. To try one in the client, copy its model JSON over models/block/<block>.json temporarily.

B / C designs:
* void      B: portal shrine (low frame slab, four obsidian posts with crystals, dark pool, floating eye)
            C: obelisk (tapering obsidian needle split by a glowing purple crack, floating shards)
* celestial B: armillary (marble disc, two crossed gold rings, sun crystal in the middle)
            C: winged pedestal (marble pedestal, two white-gold wings, star crystal)
* living    B: crystal bonsai (short trunk, two branches, leaf canopy with crystal fruit) on a moss stone
            C: flower bud (mossy stone, five leaf petals opening around a glowing seed crystal)
* trophy    B: shield plaque on a stand (gold-rimmed shield, slime head in relief, crown above)
            C: gold cup (cup with handles on a foot, little crowned slime sitting in it)

Usage: python tools/item_art/build_blocks_varianten.py
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import blocktex2 as b2  # noqa: E402
from build_blocks_neu import TEX, H, crystal_tex, el, faces, rim, save, write_model  # noqa: E402
from PIL import Image  # noqa: E402

OBS = ["150b22", "1b0f2c", "221436", "2b1a44", "3a2458"]
PURP = ["3a1a5c", "4a2272", "5a2c88", "6a389c", "8a56bc"]
VOIDC = ["4a1a7a", "6a2aa6", "8a46c8", "a868e0", "cc9cf4"]
MARBLE = ["ccd4de", "d8dfe8", "e3e9f0", "edf1f6", "f7f9fb"]
GOLD = ["d29a18", "e2ae22", "f0c430", "f8d646", "fff09a"]
SKYC = ["7ab4e8", "92c6f0", "acd8f6", "c8e8fc", "e8f6ff"]
BARK = ["4a3018", "5a3c1e", "684626", "785430", "8c663c"]
MOSS = ["3a6420", "467426", "52862c", "629a34", "7cb244"]
LIFEC = ["4c9a2e", "62b23a", "7cc84a", "9cdc66", "c4f096"]
STONE = ["5c5f5a", "686b66", "747772", "80837e", "8e918c"]
JELLY = ["3a76c4", "4486d2", "5a9ce0", "66a8e8", "7ebcf2"]


R = 2 if "--hd32" in sys.argv else (4 if "--install" in sys.argv else 1)   # texture resolution (4 = 64 px)
INSTALL = "--install" in sys.argv
CHOSEN = {"void_altar": "b", "celestial_altar": "b", "living_altar": "b", "king_slime_trophy": "c"}  # Momik 10:35


def pref(block, v):
    """Texture name prefix: installed designs use the block's own name, previews a _b/_c suffix."""
    return f"{block}_" if INSTALL else f"{block}_{v}_"


def mname(block, v):
    return block if INSTALL else f"{block}_{v}"


def NN():
    return 16 * R


def calm(ramp, seed, cell=2.6, **kw):
    b2.N = NN()
    return b2.calm(ramp, seed, cell * R, **kw)


def streaks(g, ramp, seed, count=3, length=6, **kw):
    b2.N = len(g)
    return b2.calm_streaks(g, ramp, seed, count=count * R, length=length * R, **kw)


def rimn(g, light, dark, top=True, bottom=True):
    """Lit top edge / dark bottom edge; in HD a second, softer row."""
    n = len(g)
    for x in range(n):
        if top:
            g[0][x] = H(light)
            if R > 1:
                g[1][x] = b2.blend(g[1][x], H(light), 0.5)
        if bottom:
            g[n - 1][x] = H(dark)
            if R > 1:
                g[n - 2][x] = b2.blend(g[n - 2][x], H(dark), 0.5)
    return g


def crystal(ramp, glint, seed):
    """Floating crystal: four vertical facets (light left, dark right), calm, glints."""
    n = NN()
    b2.N = n
    Rr = [H(c) for c in ramp]
    f = b2.vnoise(seed, 4.0 * R, 1, sy=3.0)
    g = [[None] * n for _ in range(n)]
    for y in range(n):
        for x in range(n):
            facet = (x // (n // 4)) % 4
            t = (3, 4, 2, 1)[facet] + (1 if f[y][x] > 0.7 else 0) - (1 if f[y][x] < 0.2 else 0)
            if R > 1 and x % (n // 4) == 0:
                t = min(t + 1, 4)               # bright facet edge line (HD only)
            g[y][x] = Rr[max(0, min(len(Rr) - 1, t))]
    rng = random.Random(seed)
    for _ in range(3 * R):
        x, y = rng.randrange(1, n - 1), rng.randrange(1, n - 1)
        g[y][x] = H(glint)
        if R > 1:
            g[y][x + 1] = b2.blend(g[y][x + 1], H(glint), 0.5)
            g[y + 1][x] = b2.blend(g[y + 1][x], H(glint), 0.5)
    return g


def block(g, x, y, col):
    """Paint one 16-grid texel (R x R pixels)."""
    for dy in range(R):
        for dx in range(R):
            g[y * R + dy][x * R + dx] = col


def gold_tex(seed):
    g = streaks(calm(GOLD, seed=seed, cell=4.0), GOLD, seed=seed + 1, count=3, length=6)
    return rimn(g, "fff4b0", "a87410")


def void_pool(seed):
    g = calm(["07040e", "0a0614", "0e0a1c", "130e24", "1a1430"], seed=seed, cell=3.0)
    rng = random.Random(seed + 1)
    n = len(g)
    for _ in range(9 * R * R):
        x, y = rng.randrange(n), rng.randrange(n)
        g[y][x] = H(rng.choice(("d8b8ff", "a070e0", "ffffff", "6a4aa0")))
    return g


def leaf_plane(name, light, mid, dark, seed=0):
    leaf = Image.new("RGBA", (16, 16))
    lp = leaf.load()
    for y in range(16):
        for x in range(16):
            w = 6.5 * (1 - abs(y - 8) / 8.5)
            if abs(x - 8) <= w:
                lp[x, y] = H(light if x == 8 else (mid if x < 8 else dark))
    leaf.save(TEX / f"{name}.png")


# ------------------------------------------------------------------ VOID
def void_b():
    p = pref("void_altar", "b")
    save(p + "stone", calm(OBS, seed=611, cell=2.6))
    fr = calm(["2c3a2a", "344632", "3e5238", "4a6044", "5a7252"], seed=612, cell=3.0)   # end-stone-green frame
    save(p + "frame", rimn(fr, "6e8c62", "1e281c"))
    save(p + "pool", void_pool(613))
    save(p + "crystal", crystal(VOIDC, "f6e8ff", 614))
    n = NN()
    eye = [[None] * n for _ in range(n)]
    for y in range(n):                               # ender-eye like: teal iris, lighter ring, round dark pupil
        for x in range(n):
            d = (((x + 0.5) / R - 8) ** 2 + ((y + 0.5) / R - 8) ** 2) ** 0.5
            eye[y][x] = H("2a7a68" if d > 6.5 else ("3fa08a" if d > 4.5 else ("62c8b0" if d > 2.6 else "0a1a16")))
    block(eye, 5, 5, H("e0fff6"))
    save(p + "eye", eye)
    S, F, V, C, E = "#stone", "#frame", "#pool", "#crystal", "#eye"
    e = [el("slab", (0.5, 0, 0.5), (15.5, 3, 15.5), faces(F)),
         el("pool", (3, 3.05, 3), (13, 3.05, 13), faces(V, ("up",)), glow=True)]
    for i, (x, z) in enumerate(((1, 1), (12, 1), (1, 12), (12, 12))):
        e.append(el(f"post_{i}", (x, 3, z), (x + 3, 10, z + 3), faces(S)))
        e.append(el(f"post_crystal_{i}", (x + 0.8, 10, z + 0.8), (x + 2.2, 13, z + 2.2), faces(C),
                    ("y", 45, (x + 1.5, 11.5, z + 1.5)), glow=True))
    e.append(el("eye", (6, 7, 6), (10, 11, 10), faces(E, uv=[0, 0, 16, 16]), ("y", 45, (8, 9, 8)), glow=True))
    write_model(mname("void_altar", "b"), "Void altar B: portal shrine", {"particle": p + "stone", "stone": p + "stone",
                "frame": p + "frame", "pool": p + "pool", "crystal": p + "crystal", "eye": p + "eye"}, e)


def void_c():
    p = "void_altar_c_"
    save(p + "stone", b2.calm(OBS, seed=621, cell=2.6, sy=3.0))
    crack = b2.calm(OBS, seed=622, cell=2.6, sy=3.0)
    rng = random.Random(623)
    x = 7
    for y in range(16):                               # zig-zag glowing crack
        x = max(5, min(10, x + rng.choice((-1, 0, 0, 1))))
        crack[y][x] = H("c27af0")
        crack[y][x + 1] = H("8a46c8")
    save(p + "crack", crack)
    save(p + "base", rim(b2.calm(PURP, seed=624, cell=3.0), "b07ad8", "2a1244"))
    save(p + "crystal", crystal_tex(VOIDC, "f6e8ff", 625))
    S, K, B, C = "#stone", "#crack", "#base", "#crystal"
    e = [el("base", (1, 0, 1), (15, 2, 15), faces(B)),
         el("step", (3, 2, 3), (13, 4, 13), faces(S)),
         el("obelisk_1", (4.5, 4, 4.5), (11.5, 9, 11.5), faces(K)),
         el("obelisk_2", (5.5, 9, 5.5), (10.5, 13, 10.5), faces(K)),
         el("obelisk_3", (6.5, 13, 6.5), (9.5, 15, 9.5), faces(S)),
         el("tip", (7.3, 15, 7.3), (8.7, 16, 8.7), faces(C), glow=True)]
    for i, (x, z, ax, a) in enumerate(((1.5, 7.3, "z", 22.5), (13, 7.3, "z", -22.5),
                                      (7.3, 1.5, "x", -22.5), (7.3, 13, "x", 22.5))):
        e.append(el(f"shard_{i}", (x, 9, z), (x + 1.5, 12, z + 1.5), faces(C), (ax, a, (x + 0.75, 10.5, z + 0.75)),
                    glow=True))
    write_model("void_altar_c", "Void altar C: obsidian obelisk with a glowing crack",
                {"particle": p + "stone", "stone": p + "stone", "crack": p + "crack", "base": p + "base",
                 "crystal": p + "crystal"}, e)


# ------------------------------------------------------------------ CELESTIAL
def celestial_b():
    p = pref("celestial_altar", "b")
    save(p + "marble", calm(MARBLE, seed=711, cell=3.0))
    save(p + "gold", gold_tex(712))
    save(p + "crystal", crystal(["e8b030", "f0c444", "f8d860", "fce890", "fff8d0"], "ffffff", 713))
    M, G, C = "#marble", "#gold", "#crystal"
    e = [el("disc", (1, 0, 1), (15, 2, 15), faces(M)),
         el("disc_band", (0.5, 1.2, 0.5), (15.5, 1.9, 15.5), faces(G, ("north", "south", "west", "east"))),
         el("stand", (6.5, 2.2, 6.5), (9.5, 5, 9.5), faces(M)),
         el("stand_cap", (5.5, 5, 5.5), (10.5, 6, 10.5), faces(G))]
    # two vertical rings (square frames of four bars), one turned 45 degrees about Y
    for k, ang in enumerate((0, 45)):
        for j, (frm, to) in enumerate((((3, 6, 7.5), (13, 7, 8.5)), ((3, 15, 7.5), (13, 16, 8.5)),
                                       ((3, 7, 7.5), (4, 15, 8.5)), ((12, 7, 7.5), (13, 15, 8.5)))):
            e.append(el(f"ring_{k}{j}", frm, to, faces(G), ("y", ang, (8, 11, 8)) if ang else None))
    e.append(el("sun", (6.5, 9.5, 6.5), (9.5, 12.5, 9.5), faces(C), ("y", 45, (8, 11, 8)), glow=True))
    write_model(mname("celestial_altar", "b"), "Celestial altar B: armillary sphere with a sun crystal",
                {"particle": p + "marble", "marble": p + "marble", "gold": p + "gold", "crystal": p + "crystal"}, e)


def celestial_c():
    p = "celestial_altar_c_"
    save(p + "marble", b2.calm(MARBLE, seed=721, cell=3.0))
    save(p + "gold", gold_tex(722))
    save(p + "crystal", crystal_tex(SKYC, "ffffff", 723))
    wing = Image.new("RGBA", (16, 16))
    wp = wing.load()
    for y in range(16):                              # feathered wing: rows of feathers, gold leading edge
        for x in range(16):
            reach = 15 - y * 0.55 - (2 if (x % 4 == 3 and y > 6) else 0)
            if x <= reach and y >= 2:
                wp[x, y] = H("f7f9fb" if (x + y) % 5 else "dfe6ee")
                if y < 4:
                    wp[x, y] = H("f0c430")
                elif x > reach - 1.5:
                    wp[x, y] = H("c8d2dc")
    wing.save(TEX / f"{p}wing.png")
    M, G, C, W = "#marble", "#gold", "#crystal", "#wing"
    e = [el("plinth", (2, 0, 2), (14, 2, 14), faces(M)),
         el("band", (1.6, 1.4, 1.6), (14.4, 2.4, 14.4), faces(G, ("north", "south", "west", "east", "up"))),
         el("pedestal", (4.5, 2.4, 4.5), (11.5, 9, 11.5), faces(M)),
         el("top", (3.5, 9, 3.5), (12.5, 10.5, 12.5), faces(G)),
         el("wing_l", (-2, 6, 8), (6, 14, 8), {"north": {"texture": W, "uv": [16, 0, 0, 16]},
                                               "south": {"texture": W, "uv": [0, 0, 16, 16]}},
            ("y", 22.5, (5, 10, 8))),
         el("wing_r", (10, 6, 8), (18, 14, 8), {"north": {"texture": W, "uv": [0, 0, 16, 16]},
                                                "south": {"texture": W, "uv": [16, 0, 0, 16]}},
            ("y", -22.5, (11, 10, 8))),
         el("star", (6.8, 11, 6.8), (9.2, 15.5, 9.2), faces(C), ("y", 45, (8, 13, 8)), glow=True)]
    write_model("celestial_altar_c", "Celestial altar C: winged pedestal with a star crystal",
                {"particle": p + "marble", "marble": p + "marble", "gold": p + "gold", "crystal": p + "crystal",
                 "wing": p + "wing"}, e)


# ------------------------------------------------------------------ LIVING
def living_b():
    p = pref("living_altar", "b")
    save(p + "stone", rimn(calm(STONE, seed=811, cell=3.0), "9a9d98", "4a4c48", top=False))
    save(p + "moss", calm(MOSS, seed=812))
    save(p + "bark", streaks(calm(BARK, seed=813, cell=3.0, sy=4.0), BARK, seed=814, count=3, length=9, tone=0,
                             direction=(0, 1)))
    leaves = calm(["2e5a1c", "386c22", "447e2a", "529032", "66a63e"], seed=815, cell=2.2)
    rng = random.Random(816)
    for _ in range(4):                               # crystal fruit in the canopy
        x, y = rng.randrange(1, 14), rng.randrange(1, 15)
        block(leaves, x, y, H("c4f096"))
        block(leaves, x + 1, y, H("9cdc66"))
        if R > 1:
            leaves[y * R][x * R] = H("f0ffd8")
    save(p + "leaves", leaves)
    save(p + "crystal", crystal(LIFEC, "f0ffd8", 817))
    S, MO, B, L, C = "#stone", "#moss", "#bark", "#leaves", "#crystal"
    e = [el("stone", (1.5, 0, 1.5), (14.5, 3, 14.5), faces(S)),
         el("moss", (2, 3, 2), (14, 4, 14), faces(MO, ("north", "south", "west", "east", "up"))),
         el("trunk", (6.5, 4, 6.5), (9.5, 9, 9.5), faces(B)),
         el("branch_l", (3.5, 8, 7), (7, 9.5, 9), faces(B), ("z", 22.5, (7, 8, 8))),
         el("branch_r", (9, 8.5, 7), (12.5, 10, 9), faces(B), ("z", -22.5, (9, 8.5, 8))),
         el("canopy", (2.5, 10, 3), (13.5, 14, 13), faces(L)),
         el("canopy_top", (4.5, 14, 5), (11.5, 15.5, 11), faces(L)),
         el("fruit", (7.2, 15.5, 7.2), (8.8, 16, 8.8), faces(C), glow=True)]
    for i, (x, y, z) in enumerate(((2.2, 11, 7), (12.6, 12, 6), (7, 9.4, 2.6), (8, 10.2, 12.6))):
        e.append(el(f"fruit_{i}", (x, y, z), (x + 1.2, y + 1.6, z + 1.2), faces(C), glow=True))
    write_model(mname("living_altar", "b"), "Living altar B: crystal bonsai on a mossy stone",
                {"particle": p + "bark", "stone": p + "stone", "moss": p + "moss", "bark": p + "bark",
                 "leaves": p + "leaves", "crystal": p + "crystal"}, e)


def living_c():
    p = "living_altar_c_"
    save(p + "stone", rim(b2.calm(STONE, seed=821, cell=3.0), "9a9d98", "4a4c48", top=False))
    save(p + "moss", b2.calm(MOSS, seed=822))
    leaf_plane(p + "petal", "d8f0a8", "7cc84a", "5ea832")
    save(p + "crystal", crystal_tex(LIFEC, "f0ffd8", 823))
    S, MO, PE, C = "#stone", "#moss", "#petal", "#crystal"
    e = [el("stone", (1, 0, 1), (15, 3, 15), faces(S)),
         el("moss", (1.5, 3, 1.5), (14.5, 4.5, 14.5), faces(MO, ("north", "south", "west", "east", "up"))),
         el("stem", (7, 4.5, 7), (9, 7, 9), faces(MO))]
    # five petals: planes tilted outward around the centre (alternating x/z tilt)
    for i, (frm, to, ax, a, org) in enumerate((
            ((4, 6, 5), (12, 14, 5), "x", -22.5, (8, 6, 5)),
            ((4, 6, 11), (12, 14, 11), "x", 22.5, (8, 6, 11)),
            ((5, 6, 4), (5, 14, 12), "z", 22.5, (5, 6, 8)),
            ((11, 6, 4), (11, 14, 12), "z", -22.5, (11, 6, 8)))):
        fc = faces(PE, ("north", "south"), uv=[0, 0, 16, 16]) if ax == "x" else faces(PE, ("west", "east"),
                                                                                       uv=[0, 0, 16, 16])
        e.append(el(f"petal_{i}", frm, to, fc, (ax, a, org)))
    e.append(el("seed", (6.5, 7, 6.5), (9.5, 11.5, 9.5), faces(C), ("y", 45, (8, 9, 8)), glow=True))
    e.append(el("seed_tip", (7.3, 11.5, 7.3), (8.7, 13, 8.7), faces(C), ("y", 45, (8, 9, 8)), glow=True))
    write_model("living_altar_c", "Living altar C: opening flower bud with a seed crystal",
                {"particle": p + "moss", "stone": p + "stone", "moss": p + "moss", "petal": p + "petal",
                 "crystal": p + "crystal"}, e)


# ------------------------------------------------------------------ TROPHY
def slime_face(seed):
    j = calm(JELLY, seed=seed, cell=2.6)
    f = [row[:] for row in j]
    for (x, y) in ((3, 5), (4, 5), (3, 6), (4, 6), (3, 7), (4, 7), (11, 5), (12, 5), (11, 6), (12, 6), (11, 7), (12, 7)):
        block(f, x, y, H("13254a"))
    for (x, y) in ((3, 5), (11, 5)):
        block(f, x, y, H("dceeff"))
    for x in range(6, 10):
        block(f, x, 11, H("244a86"))
    return j, f


def trophy_b():
    p = "king_slime_trophy_b_"
    save(p + "wood", b2.calm_streaks(b2.calm(["4a2e18", "58381e", "664226", "744c2c", "865a34"], seed=911,
                                             cell=3.0, sx=4.0), BARK, seed=912, count=2, length=8, tone=0,
                                     direction=(1, 0)))
    save(p + "gold", gold_tex(913))
    j, f = slime_face(914)
    save(p + "jelly", j)
    save(p + "face", f)
    shield = Image.new("RGBA", (16, 16))
    sp = shield.load()
    for y in range(16):                              # heater shield: navy field, gold rim
        for x in range(16):
            half = 7.5 if y < 9 else 7.5 * (1 - (y - 9) / 7.2)
            if abs(x - 7.5) <= half:
                edge = abs(x - 7.5) > half - 1.2 or y == 0
                sp[x, y] = H("f0c430" if edge else ("1d2b52" if (x + y) % 7 else "263662"))
    shield.save(TEX / f"{p}shield.png")
    W, G, J, F, SH = "#wood", "#gold", "#jelly", "#face", "#shield"
    e = [el("foot", (3, 0, 5), (13, 2, 11), faces(W)),
         el("post", (7, 2, 7.5), (9, 6, 9.5), faces(W)),
         el("shield", (1, 3, 7), (15, 16, 8), {"north": {"texture": SH, "uv": [0, 0, 16, 16]},
                                               "south": {"texture": SH, "uv": [16, 0, 0, 16]},
                                               **faces(G, ("west", "east", "up", "down"), uv=[0, 0, 1, 16])}),
         el("slime", (5, 7, 5.2), (11, 12, 7), {"north": {"texture": F, "uv": [0, 0, 16, 16]},
                                                 **faces(J, ("west", "east", "up", "down"))}),
         el("crown", (5.5, 12, 5.6), (10.5, 13, 7), faces(G))]
    for i, x in enumerate((5.5, 7.5, 9.5)):
        e.append(el(f"crown_spike_{i}", (x, 13, 5.6), (x + 1, 14.5, 7), faces(G)))
    write_model("king_slime_trophy_b", "King Slime trophy B: shield plaque with the slime in relief",
                {"particle": p + "gold", "wood": p + "wood", "gold": p + "gold", "jelly": p + "jelly",
                 "face": p + "face", "shield": p + "shield"}, e)


def trophy_c():
    p = pref("king_slime_trophy", "c")
    save(p + "gold", gold_tex(921))
    save(p + "base", calm(["2a2a30", "323238", "3a3a42", "44444c", "50505a"], seed=922, cell=3.0))
    j, f = slime_face(923)
    save(p + "jelly", j)
    save(p + "face", f)
    G, B, J, F = "#gold", "#base", "#jelly", "#face"
    e = [el("base", (3, 0, 3), (13, 2, 13), faces(B)),
         el("foot", (5.5, 2, 5.5), (10.5, 3, 10.5), faces(G)),
         el("stem", (7, 3, 7), (9, 6, 9), faces(G)),
         el("cup_low", (4.5, 6, 4.5), (11.5, 7, 11.5), faces(G)),
         el("cup_n", (3, 7, 3), (13, 11, 4), faces(G)), el("cup_s", (3, 7, 12), (13, 11, 13), faces(G)),
         el("cup_w", (3, 7, 4), (4, 11, 12), faces(G)), el("cup_e", (12, 7, 4), (13, 11, 12), faces(G)),
         el("handle_l", (1, 7.5, 7), (3, 10.5, 9), faces(G, ("north", "south", "west", "up", "down"))),
         el("handle_r", (13, 7.5, 7), (15, 10.5, 9), faces(G, ("north", "south", "east", "up", "down"))),
         el("slime", (5, 9, 5), (11, 14, 11), {"north": {"texture": F, "uv": [0, 0, 16, 16]},
                                               **faces(J, ("south", "west", "east", "up"))}),
         el("crown", (5.5, 14, 5.5), (10.5, 14.8, 10.5), faces(G, ("north", "south", "west", "east", "up")))]
    for i, (x, z) in enumerate(((5.5, 5.5), (9.5, 5.5), (5.5, 9.5), (9.5, 9.5))):
        e.append(el(f"crown_spike_{i}", (x, 14.8, z), (x + 1, 16, z + 1), faces(G)))
    write_model(mname("king_slime_trophy", "c"), "King Slime trophy C: gold cup with the crowned slime inside",
                {"particle": p + "gold", "gold": p + "gold", "base": p + "base", "jelly": p + "jelly",
                 "face": p + "face"}, e)


def main():
    if INSTALL:      # Momik's picks become the game blocks (HD textures)
        for fn in (void_b, celestial_b, living_b, trophy_c):
            fn()
        print("installed: void B, celestial B, living B, trophy C (textures %d px)" % NN())
        return
    for fn in (void_b, void_c, celestial_b, celestial_c, living_b, living_c, trophy_b, trophy_c):
        fn()
    print("variants B/C written")


if __name__ == "__main__":
    main()
