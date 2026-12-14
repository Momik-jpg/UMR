"""Block texture pass (2026-12): vanilla-grade, shape-based textures for every UMR block.

Run after build_altar_blocks.py (which still draws the altar side/top/focus/rune layouts):
    python tools/item_art/build_altar_blocks.py
    python tools/item_art/build_block_textures.py
    python tools/item_art/animate_icons.py   # crystal blocks sparkle

This script replaces the plain material textures (stone, gold, marble, moss, bark, backing, focus
crystals) and the decorative blocks (two slime blocks, living crystal, void fragment, celestial aether).
Round 2 (blocktex2.py) follows how vanilla builds the same materials (quartz/calcite, gold block,
obsidian, amethyst, packed ice, moss block, logs): soft clusters and tone steps instead of the dark
cell seams of round 1, which read as cobblestone. The altar side/top layouts drawn by
build_altar_blocks.py keep their design and only get the new material surface (retexture), so this
script must run right after build_altar_blocks.py, never twice in a row.
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import blocktex as bt  # noqa: E402
import blocktex2 as b2  # noqa: E402
from PIL import Image  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
TEX = ROOT / "src/main/resources/assets/usless_mobs/textures/block"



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

    # ---- crystal family: amethyst-like clusters / packed-ice streaks -----------------------------
    save("living_crystal_block", b2.image(b2.crystal_cluster(
        ["0f3a14", "1d5e22", "2c8030", "44a440", "72c860", "b4ec8c"], seed=23, n=9, highlight="eaffd0")))
    save("celestial_aether_block", b2.image(b2.ice(
        ["3f74c4", "4f86d2", "6098de", "74abe8", "8cc0f0", "c8e6ff"], seed=29, stars="fff4b0", star_count=3)))

    # void fragment: obsidian surface; the violet star shards of the old texture stay
    vo = ["0c0616", "140a22", "1b0e2e", "24133c", "2f1a4c"]
    g = b2.obsidian(vo, seed=43)
    old = Image.open(Path(__file__).resolve().parent / "ref" / "void_fragment_shards.png").convert("RGBA")
    for y in range(16):
        for x in range(16):
            r, gg, b, a = old.getpixel((x, y))
            if 0.2126 * r + 0.7152 * gg + 0.0722 * b > 60:
                g[y][x] = (r, gg, b, 255)
    save("void_fragment_block", b2.image(g))

    # ---- altar / trophy materials ------------------------------------------------------------
    gold = ["7a4a04", "b8770c", "dca018", "f2c22e", "fbe25c", "fff8b8"]
    save("celestial_altar_gold", b2.image(b2.metal_block(gold, seed=7)))
    save("king_slime_trophy_gold", b2.image(b2.metal_block(gold, seed=9)))

    sky = b2.stone(["aab6c4", "c0cad6", "d0d9e3", "dde4ec", "eaeff5"], seed=3, cell=3.2, streak=0.3)
    save("celestial_altar_stone", b2.image(sky))
    save("king_slime_trophy_pedestal", b2.image(
        b2.stone(["c4bcae", "d6cfc2", "e2dcd1", "ece7de", "f6f2eb"], seed=5, cell=5, streak=0.3)))
    save("king_slime_trophy_backing", b2.image(
        b2.stone(["0d1428", "121b36", "172241", "1c2a4e", "22325a"], seed=13, cell=4)))

    obs = b2.obsidian(vo, seed=11, glow=["5a2a8c", "9a52d0"], glow_share=0.04)
    save("void_altar_stone", b2.image(obs))

    bark_ramp = ["2a1a0e", "4a3018", "5e3e20", "74502a", "8a6436"]
    save("living_altar_bark", b2.image(b2.vine(b2.bark(bark_ramp, seed=19), "6aac3a", "2f6a1c", seed=20)))
    save("living_altar_moss", b2.image(b2.moss(["2c4a17", "3d6420", "4f7d27", "64962f", "7fb03c"], seed=17)))

    # floating focus crystals (full-bright): standing prisms instead of flat stripes
    save("void_altar_focus", b2.image(b2.crystal_cluster(
        ["4a1a78", "6a2aa6", "8c44cc", "a862dc", "c488f0", "e4c0ff"], seed=31, n=7, stretch=(0.7, 2.2),
        highlight="f4e0ff")))
    save("celestial_altar_focus", b2.image(b2.crystal_cluster(
        ["4a82c2", "6aa2dc", "8cc2ee", "b0dcf8", "d4eefe", "f2fbff"], seed=37, n=7, stretch=(0.7, 2.2),
        highlight="ffffff")))
    save("living_altar_focus", b2.image(b2.crystal_cluster(
        ["3e8a26", "58a832", "7cc446", "98d65e", "bfec84", "e2fcb8"], seed=41, n=7, stretch=(0.7, 2.2),
        highlight="f6ffe0")))

    # altar side/top layouts from build_altar_blocks.py keep their design, the base gets a surface
    for name, mat in (("celestial_altar_side", sky), ("celestial_altar_top", sky),
                      ("void_altar_side", obs), ("void_altar_top", obs),
                      ("living_altar_top", b2.bark(bark_ramp, seed=19))):
        save(name, b2.retexture(Image.open(TEX / f"{name}.png"), mat))


if __name__ == "__main__":
    main()
    print("block textures written:", TEX)
