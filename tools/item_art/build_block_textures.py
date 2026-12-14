"""Block texture pass (2026-12): calmer, shape-based textures for every UMR block.

Run after build_altar_blocks.py (which still draws the altar side/top/focus/rune layouts):
    python tools/item_art/build_altar_blocks.py
    python tools/item_art/build_block_textures.py
    python tools/item_art/animate_icons.py   # crystal blocks sparkle

This script replaces the plain material textures (stone, gold, marble, moss, backing) and the five
decorative blocks (two slime blocks, living crystal, void fragment, celestial aether) with versions
built in blocktex.py: cells, facets, tufts and veins instead of per-pixel noise.
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import blocktex as bt  # noqa: E402
from PIL import Image  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
TEX = ROOT / "src/main/resources/assets/usless_mobs/textures/block"

GOLD = ["7a4a04", "b8770c", "e2a713", "f8d848", "fff6b0"]
VOID = ["0b0514", "160a24", "1e0d30", "2a1142", "3a1a5a", "7034a0", "a35ad6", "e6b8ff"]


def save(name, img, mcmeta=None):
    img.save(TEX / f"{name}.png")
    meta = TEX / f"{name}.png.mcmeta"
    if mcmeta:
        meta.write_text(json.dumps(mcmeta, indent=2) + "\n", encoding="utf-8")
    elif meta.exists():
        meta.unlink()


def slime_block(outline: str, ramp: list[str], core: list[str], alpha_out=225, alpha_in=150) -> Image.Image:
    """Vanilla slime_block parent: the whole 16x16 is the translucent outer cube, rows/cols 3-12
    are also shown on the inner cube. Outer: firm 1 px rim, translucent jelly with a few lit
    bubbles. Inner (3-12): darker solid core with its own lit edge."""
    R = [bt.hx(c) for c in ramp]
    C = [bt.hx(c) for c in core]
    O = bt.hx(outline)
    im = Image.new("RGBA", (16, 16))
    px = im.load()
    for y in range(16):
        for x in range(16):
            if x in (0, 15) or y in (0, 15):
                c = O if (x == 15 or y == 15) else R[1]
                a = alpha_out
            else:
                c = R[2] if x + y < 22 else R[1]
                if x + y < 6:
                    c = R[3]
                a = alpha_in
            px[x, y] = c[:3] + (a,)
    # inner cube face (also the outer face's middle): solid core
    for y in range(3, 13):
        for x in range(3, 13):
            if x == 12 or y == 12:
                c = C[0]
            elif x == 3 or y == 3:
                c = C[3]
            else:
                c = C[2] if x + y < 18 else C[1]
            px[x, y] = c[:3] + (240,)
    for (x, y) in ((4, 4), (5, 4), (4, 5)):
        px[x, y] = C[4][:3] + (255,)
    # jelly bubbles on the outer rim zone
    for (x, y) in ((2, 1), (1, 2), (13, 2), (2, 13)):
        px[x, y] = R[4][:3] + (alpha_in + 40,)
    return im


def main():
    # ---- slime blocks (blue: bounce, gold: heal) --------------------------------------------
    save("blauer_schleimblock", slime_block("10224e", ["1d3f86", "2a5fb8", "3f82d6", "74b4f2", "d2f0ff"],
                                            ["16306c", "24529e", "3270c4", "5e9ce6", "c4e8ff"]))
    save("goldener_schleimblock", slime_block("6a4004", ["9a650a", "c99014", "e9b72a", "fbe27a", "fff8d0"],
                                              ["805208", "b07a10", "d8a020", "f6d25a", "fff4b8"]))

    # ---- crystal family: same facet language, own colours -------------------------------------
    save("living_crystal_block", bt.image(bt.crystal(["123a12", "1f6a26", "2f9a36", "5cc85a", "c8ffb0"],
                                                      seed=41, n=6, sparkle="f4ffd8", sparkles=3)))
    save("celestial_aether_block", bt.image(bt.crystal(["3a64a0", "5f94d2", "86b8ea", "b8dcfa", "f4fbff"],
                                                        seed=52, n=6, sparkle="fff2a0", sparkles=4)))

    # void fragment: polished obsidian cells; the violet star shards of the old texture stay
    # (they read well), only its noisy dark background is replaced
    g = bt.bevel_cells(VOID[:5], seed=63, n=8, tones=(1, 2, 2, 3))
    old = Image.open(Path(__file__).resolve().parent / "ref" / "void_fragment_shards.png").convert("RGBA")
    for y in range(16):
        for x in range(16):
            r, gg, b, a = old.getpixel((x, y))
            if 0.2126 * r + 0.7152 * gg + 0.0722 * b > 60:
                g[y][x] = (r, gg, b, 255)
    save("void_fragment_block", bt.image(g))

    # ---- altar / trophy materials ------------------------------------------------------------
    save("celestial_altar_gold", bt.image(bt.gold_plate(GOLD)))
    save("king_slime_trophy_gold", bt.image(bt.gold_plate(GOLD, seed=8)))

    # white sky-stone: soft polished slabs with a faint blue-grey vein
    st = bt.soft_cells(["9aacbf", "d4dee8", "e2eaf1", "eef4f8"], seed=71, n=7)
    bt.veins(st, "c0cedb", seed=72, count=1, length=12)
    save("celestial_altar_stone", bt.image(st))

    # marble pedestal: warm white with grey and gold veins
    pd = bt.soft_cells(["a8a398", "dcd7cc", "e8e4da", "f4f1ea"], seed=81, n=7)
    bt.veins(pd, "bdb6a8", seed=82, count=2, length=12)
    bt.veins(pd, "e2b84a", seed=83, count=1, length=6)
    save("king_slime_trophy_pedestal", bt.image(pd))

    # deep navy backing behind the portrait: calm tiles
    bk = bt.bevel_cells(["0b1226", "121c38", "162244", "1b2a52"], seed=91, n=6, tones=(1, 2, 2), light_edge=True)
    save("king_slime_trophy_backing", bt.image(bk))

    # obsidian for the void altar ledge and horns: cut stone, one violet glint vein
    vs = bt.bevel_cells(VOID[:5], seed=101, n=9, tones=(1, 2, 2, 3))
    bt.veins(vs, VOID[5], seed=102, count=1, length=5)
    save("void_altar_stone", bt.image(vs))

    # moss cushion of the living altar
    save("living_altar_moss", bt.image(bt.blobs("2a5218", ["1f4012", "3c7224", "4f8e2c", "6aac3a", "9ad05a"],
                                                 seed=111, count=26)))


if __name__ == "__main__":
    main()
    print("block textures written:", TEX)
