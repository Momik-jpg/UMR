"""UMR blocks, designed from scratch (2026-12-15): altar and trophy models + their textures.

Replaces the geometry and textures written by build_altar_blocks.py for the three allegiance altars
and the King Slime trophy. Nothing here starts from the old models or textures:

* Void altar ("void chalice"): obsidian foot, narrow stem, wide bowl with a starry void surface,
  four purpur-trimmed crystal shards leaning out of the bowl, a floating crystal.
* Celestial altar ("sky column"): marble plinth with a gold band, fluted column, gold capital,
  a gold halo (diamond ring) around a floating sky crystal.
* Living altar ("root stump"): cut stump with growth rings, four roots running to the corners,
  a moss cap and a crystal sapling with two leaves.
* King Slime trophy: a figurine of the crowned King Slime on a marble pedestal with a gold band
  (was a flat portrait plaque). The face looks along the block's FACING (north in the model).

Textures follow the calm vanilla recipe (blocktex2.calm: one base tone, soft clumps, glints; no
dark seams). Crystals are full-bright (Forge face data). Run:
    python tools/item_art/build_blocks_neu.py
The collision shapes in AllegianceAltarBlock / KingSlimeTrophyBlock follow the element boxes here.
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import blocktex2 as b2  # noqa: E402
from PIL import Image  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "src/main/resources/assets/usless_mobs"
TEX = ASSETS / "textures/block"
MODELS = ASSETS / "models/block"
NS = "usless_mobs:block/"
DIRS = ("north", "south", "west", "east", "up", "down")


# ------------------------------------------------------------------ model helpers
def faces(tex, only=DIRS, uv=None, rot=None):
    out = {}
    for d in only:
        f = {"texture": tex}
        if uv is not None:
            f["uv"] = uv
        if rot:
            f["rotation"] = rot
        out[d] = f
    return out


def el(name, frm, to, fc, rotation=None, glow=False):
    e = {"name": name, "from": [round(v, 3) for v in frm], "to": [round(v, 3) for v in to]}
    if rotation:
        axis, angle, origin = rotation
        e["rotation"] = {"angle": angle, "axis": axis, "origin": list(origin)}
    if glow:
        e["shade"] = False
        e["forge_data"] = {"block_light": 15, "sky_light": 15, "ambient_occlusion": False}
    e["faces"] = fc
    return e


def write_model(name, credit, textures, elements, render="minecraft:cutout"):
    data = {"credit": credit, "parent": "minecraft:block/block", "render_type": render,
            "textures": {k: (v if ":" in v else NS + v) for k, v in textures.items()}, "elements": elements}
    (MODELS / f"{name}.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def save(name, grid_or_img):
    img = grid_or_img if isinstance(grid_or_img, Image.Image) else b2.image(grid_or_img)
    img.save(TEX / f"{name}.png")
    meta = TEX / f"{name}.png.mcmeta"
    if meta.exists():
        meta.unlink()


H = b2.hx


def rim(g, light, dark, top=True, bottom=True):
    """1-texel lit top row / dark bottom row (trim and slab edges)."""
    for x in range(16):
        if top:
            g[0][x] = H(light)
        if bottom:
            g[15][x] = H(dark)
    return g


def crystal_tex(ramp, glint, seed):
    """Floating crystal: vertical facets (light left, dark right) with a glint, calm."""
    R = [H(c) for c in ramp]
    f = b2.vnoise(seed, 4.0, 1, sy=3.0)
    g = [[None] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            facet = (x // 4) % 4                     # four facets per 16 px
            t = (3, 4, 2, 1)[facet] + (1 if f[y][x] > 0.7 else 0) - (1 if f[y][x] < 0.2 else 0)
            g[y][x] = R[max(0, min(len(R) - 1, t))]
    rng = random.Random(seed)
    for _ in range(3):
        x, y = rng.randrange(1, 15), rng.randrange(1, 15)
        g[y][x] = H(glint)
    return g


# ------------------------------------------------------------------ VOID: chalice
def void_block():
    obs = ["150b22", "1b0f2c", "221436", "2b1a44", "3a2458"]
    save("void_altar_stone", b2.calm(obs, seed=201, cell=2.6))
    trim = ["3a1a5c", "4a2272", "5a2c88", "6a389c", "8a56bc"]
    save("void_altar_trim", rim(b2.calm(trim, seed=202, cell=3.0), "b07ad8", "2a1244"))
    sky = ["07040e", "0a0614", "0e0a1c", "130e24", "1a1430"]
    g = b2.calm(sky, seed=203, cell=3.0)
    rng = random.Random(204)
    for _ in range(9):                              # stars in the void bowl
        x, y = rng.randrange(16), rng.randrange(16)
        g[y][x] = H(rng.choice(("d8b8ff", "a070e0", "ffffff")))
    save("void_altar_surface", g)
    save("void_altar_crystal", crystal_tex(["4a1a7a", "6a2aa6", "8a46c8", "a868e0", "cc9cf4"], "f6e8ff", 205))

    S, T, V, C = "#stone", "#trim", "#void", "#crystal"
    e = [
        el("foot", (2, 0, 2), (14, 2, 14), faces(S)),
        el("foot_trim", (1.5, 1.5, 1.5), (14.5, 2.5, 14.5), faces(T, ("north", "south", "west", "east", "up"))),
        el("stem", (5, 2.5, 5), (11, 7, 11), faces(S, ("north", "south", "west", "east"))),
        el("bowl_base", (3, 5.5, 3), (13, 7, 13), faces(S, ("north", "south", "west", "east", "down"))),
        el("stem_ring", (4.5, 4, 4.5), (11.5, 5, 11.5), faces(T, ("north", "south", "west", "east", "up", "down"))),
        el("bowl", (1, 7, 1), (15, 10, 15), faces(S, ("north", "south", "west", "east", "down"))),
        el("bowl_lip_n", (1, 10, 1), (15, 11, 2.5), faces(T)),
        el("bowl_lip_s", (1, 10, 13.5), (15, 11, 15), faces(T)),
        el("bowl_lip_w", (1, 10, 2.5), (2.5, 11, 13.5), faces(T)),
        el("bowl_lip_e", (13.5, 10, 2.5), (15, 11, 13.5), faces(T)),
        el("void_surface", (2.5, 9.6, 2.5), (13.5, 9.6, 13.5), faces(V, ("up",)), glow=True),
    ]
    # four shards leaning out of the bowl corners
    for i, (x, z, ax, ang) in enumerate(((2.6, 7.2, "z", 22.5), (11.4, 7.2, "z", -22.5),
                                        (7.2, 2.6, "x", -22.5), (7.2, 11.4, "x", 22.5))):
        e.append(el(f"shard_{i}", (x, 9, z), (x + 1.6, 14.5, z + 1.6), faces(C), ("z" if ax == "z" else "x", ang,
                                                                              (x + 0.8, 9, z + 0.8)), glow=True))
    e.append(el("focus", (7, 11.5, 7), (9, 15.5, 9), faces(C), ("y", 45, (8, 13.5, 8)), glow=True))
    e.append(el("focus_tip", (7.5, 15.5, 7.5), (8.5, 16, 8.5), faces(C), ("y", 45, (8, 13.5, 8)), glow=True))
    write_model("void_altar", "Void altar (from scratch): obsidian chalice, starry void bowl, leaning shards",
                {"particle": "void_altar_stone", "stone": "void_altar_stone", "trim": "void_altar_trim",
                 "void": "void_altar_surface", "crystal": "void_altar_crystal"}, e)


# ------------------------------------------------------------------ CELESTIAL: sky column
def celestial_block():
    marble = ["ccd4de", "d8dfe8", "e3e9f0", "edf1f6", "f7f9fb"]
    save("celestial_altar_marble", b2.calm(marble, seed=301, cell=3.0))
    col = b2.calm(marble, seed=302, cell=3.0, sy=3.0)
    for y in range(16):                              # flutes: shaded grooves every 4 px
        for x in (1, 5, 9, 13):
            col[y][x] = H("b8c4d2")
            col[y][(x + 1) % 16] = H("c6d0dc")
    save("celestial_altar_column", col)
    gold = ["d29a18", "e2ae22", "f0c430", "f8d646", "fff09a"]
    g = b2.calm_streaks(b2.calm(gold, seed=303, cell=4.0), gold, seed=304, count=3, length=6)
    save("celestial_altar_gold", rim(g, "fff4b0", "a87410"))
    save("celestial_altar_crystal", crystal_tex(["7ab4e8", "92c6f0", "acd8f6", "c8e8fc", "e8f6ff"], "ffffff", 305))

    M, CO, G, C = "#marble", "#column", "#gold", "#crystal"
    e = [
        el("plinth", (1, 0, 1), (15, 2, 15), faces(M)),
        el("plinth_band", (0.5, 1.2, 0.5), (15.5, 2.2, 15.5), faces(G, ("north", "south", "west", "east", "up"))),
        el("step", (3, 2.2, 3), (13, 3.5, 13), faces(M)),
        el("column", (5, 3.5, 5), (11, 10, 11), faces(CO, ("north", "south", "west", "east"))),
        el("capital", (3.5, 10, 3.5), (12.5, 11.5, 12.5), faces(G)),
        el("abacus", (4, 11.5, 4), (12, 12.5, 12), faces(M)),
    ]
    # halo: a diamond-shaped gold ring (square of four bars turned 45 degrees about Y)
    for i, (frm, to) in enumerate((((5, 13.5, 5), (11, 14.2, 5.7)), ((5, 13.5, 10.3), (11, 14.2, 11)),
                                    ((5, 13.5, 5.7), (5.7, 14.2, 10.3)), ((10.3, 13.5, 5.7), (11, 14.2, 10.3)))):
        e.append(el(f"halo_{i}", frm, to, faces(G), ("y", 45, (8, 13.8, 8)), glow=True))
    e.append(el("focus", (7, 12.8, 7), (9, 15.6, 9), faces(C), ("y", 45, (8, 14, 8)), glow=True))
    write_model("celestial_altar", "Celestial altar (from scratch): fluted marble column, gold capital, halo",
                {"particle": "celestial_altar_marble", "marble": "celestial_altar_marble",
                 "column": "celestial_altar_column", "gold": "celestial_altar_gold",
                 "crystal": "celestial_altar_crystal"}, e)


# ------------------------------------------------------------------ LIVING: root stump
def living_block():
    bark_r = ["4a3018", "5a3c1e", "684626", "785430", "8c663c"]
    bk = b2.calm_streaks(b2.calm(bark_r, seed=401, cell=3.0, sy=4.0), bark_r, seed=402, count=4, length=9, tone=0,
                         direction=(0, 1))
    save("living_altar_bark", bk)
    rings = [[None] * 16 for _ in range(16)]
    ring_r = ["8c6a3e", "a07c4a", "b48e58", "c4a068"]
    for y in range(16):                              # stump top: growth rings around the centre
        for x in range(16):
            d = ((x - 7.5) ** 2 + (y - 7.5) ** 2) ** 0.5
            rings[y][x] = H(ring_r[(int(d) // 2) % 2 + (1 if d < 3 else 0) + (1 if d < 1.5 else 0)])
            if 6.6 < d:
                rings[y][x] = H(bark_r[2])
    save("living_altar_rings", rings)
    save("living_altar_moss", b2.calm(["3a6420", "467426", "52862c", "629a34", "7cb244"], seed=403))
    save("living_altar_crystal", crystal_tex(["4c9a2e", "62b23a", "7cc84a", "9cdc66", "c4f096"], "f0ffd8", 404))
    leaf = Image.new("RGBA", (16, 16))
    lp = leaf.load()
    for y in range(16):                              # one leaf blade, midrib lighter
        for x in range(16):
            w = 6.5 * (1 - abs(y - 8) / 8.5)
            if abs(x - 8) <= w:
                lp[x, y] = H("bfe88a" if x == 8 else ("5ea832" if x < 8 else "4c9028"))
    leaf.save(TEX / "living_altar_leaf.png")

    B, R, MO, C, L = "#bark", "#rings", "#moss", "#crystal", "#leaf"
    e = [
        el("trunk", (3, 0, 3), (13, 8, 13), {**faces(B, ("north", "south", "west", "east")), **faces(R, ("up",))}),
        el("moss_cap", (2.5, 7, 2.5), (8, 8.6, 13.5), faces(MO, ("north", "south", "west", "east", "up"))),
        el("moss_drip", (2.4, 5, 5), (3, 7, 9), faces(MO, ("west", "north", "south"))),
    ]
    for i, ang in enumerate((45, -45)):                # four roots running to the corners
        for j, (frm, to) in enumerate((((8, 0, 6.8), (17, 2.2, 9.2)), ((-1, 0, 6.8), (8, 2, 9.2)))):
            e.append(el(f"root_{i}{j}", frm, to, faces(B, ("north", "south", "up", "west", "east")),
                        ("y", ang, (8, 0, 8))))
    e.append(el("crystal", (7.2, 8, 7.2), (8.8, 13.5, 8.8), faces(C), ("y", 45, (8, 10, 8)), glow=True))
    e.append(el("crystal_tip", (7.6, 13.5, 7.6), (8.4, 14.5, 8.4), faces(C), ("y", 45, (8, 10, 8)), glow=True))
    e.append(el("leaf_l", (4.5, 10, 8), (8, 14, 8), faces(L, ("north", "south"), uv=[0, 0, 16, 16]),
                ("z", 22.5, (8, 10, 8))))
    e.append(el("leaf_r", (8, 10.5, 8), (11.5, 14.5, 8), faces(L, ("north", "south"), uv=[0, 0, 16, 16]),
                ("z", -22.5, (8, 10.5, 8))))
    write_model("living_altar", "Living altar (from scratch): root stump with growth rings, moss, crystal sapling",
                {"particle": "living_altar_bark", "bark": "living_altar_bark", "rings": "living_altar_rings",
                 "moss": "living_altar_moss", "crystal": "living_altar_crystal", "leaf": "living_altar_leaf"}, e)


# ------------------------------------------------------------------ KING SLIME trophy figurine
def trophy_block():
    save("king_slime_trophy_pedestal", b2.calm(["d2cbbf", "ddd7cc", "e7e2d8", "efebe3", "f8f5ef"], seed=501, cell=3.0))
    gold = ["d29a18", "e2ae22", "f0c430", "f8d646", "fff09a"]
    save("king_slime_trophy_gold", rim(b2.calm(gold, seed=502, cell=4.0), "fff4b0", "a87410"))
    jelly = ["3a76c4", "4486d2", "5a9ce0", "66a8e8", "7ebcf2"]
    j = b2.calm(jelly, seed=503, cell=2.6)
    save("king_slime_trophy_jelly", j)
    face = [row[:] for row in j]                     # slime face: two dark eyes, small mouth, lit cheeks
    for (x, y) in ((4, 6), (5, 6), (4, 7), (5, 7), (10, 6), (11, 6), (10, 7), (11, 7)):
        face[y][x] = H("13254a")
    for (x, y) in ((4, 6), (10, 6)):
        face[y][x] = H("dceeff")
    for x in range(6, 10):
        face[11][x] = H("244a86")
    save("king_slime_trophy_face", face)

    P, G, J, F = "#pedestal", "#gold", "#jelly", "#face"
    e = [
        el("pedestal", (2, 0, 2), (14, 3, 14), faces(P)),
        el("gold_band", (1.6, 2.2, 1.6), (14.4, 3.4, 14.4), faces(G, ("north", "south", "west", "east", "up"))),
        el("slime", (3.5, 3.4, 3.5), (12.5, 11.4, 12.5),
           {"north": {"texture": F, "uv": [0, 0, 16, 16]}, **faces(J, ("south", "west", "east", "up"))}),
        el("crown_band", (4.5, 11.4, 4.5), (11.5, 12.6, 11.5), faces(G, ("north", "south", "west", "east", "up"))),
    ]
    for i, (x, z) in enumerate(((4.5, 4.5), (10.3, 4.5), (4.5, 10.3), (10.3, 10.3), (7.4, 4.5), (7.4, 10.3))):
        e.append(el(f"crown_spike_{i}", (x, 12.6, z), (x + 1.2, 14.2, z + 1.2), faces(G)))
    e.append(el("crown_gem", (7.4, 11.6, 4.2), (8.6, 12.4, 4.5), faces("#gem", ("north",), uv=[6, 6, 10, 10]),
                glow=True))
    save("king_slime_trophy_gem", b2.calm(["a01828", "c02032", "e0303e", "f05058", "ff9aa0"], seed=504, cell=3.0))
    write_model("king_slime_trophy", "King Slime trophy (from scratch): crowned slime figurine on a marble pedestal",
                {"particle": "king_slime_trophy_gold", "pedestal": "king_slime_trophy_pedestal",
                 "gold": "king_slime_trophy_gold", "jelly": "king_slime_trophy_jelly",
                 "face": "king_slime_trophy_face", "gem": "king_slime_trophy_gem"}, e)


def main():
    if "--design-a" not in sys.argv:
        raise SystemExit("The game now uses Momik's picks (void B, celestial B, living B, trophy C): run "
                         "tools/item_art/build_blocks_varianten.py --install. Design A: --design-a")
    void_block()
    celestial_block()
    living_block()
    trophy_block()
    print("blocks (from scratch) written:", MODELS)


if __name__ == "__main__":
    main()
