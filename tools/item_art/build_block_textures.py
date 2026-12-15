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


def slime_block(ramp: list[str], seed: int, alpha: int = 180) -> Image.Image:
    """Vanilla slime_block language (round 3): one even translucency (alpha 180) over the whole
    face, a flat mid tone with small soft darker/lighter clumps (2-3 px, never single dots) and a
    faint lighter ring one texel in, where the inner cube shows through. No hard frame, no bevel:
    round 1's dark rim + bevelled core read as a glass button, not as jelly."""
    R = [b2.hx(c) for c in ramp]               # 0 dark .. 4 light, 2 = base
    f = b2.vnoise(seed, 2.6, 2, 0.5)
    vals = sorted(v for r in f for v in r)
    cut = [vals[int(len(vals) * q)] for q in (0.08, 0.27, 0.80, 0.93)]
    im = Image.new("RGBA", (16, 16))
    px = im.load()
    for y in range(16):
        for x in range(16):
            v = f[y][x]
            t = 0 if v < cut[0] else 1 if v < cut[1] else 2 if v < cut[2] else 3 if v < cut[3] else 4
            px[x, y] = R[t][:3] + (alpha,)
    rng = random.Random(seed)
    for i in range(1, 15):                      # inner-cube ring, lit top/left, broken here and there
        for (x, y, tone) in ((i, 1, 4), (1, i, 3), (i, 14, 3), (14, i, 4 if i > 10 else 3)):
            if rng.random() < 0.8:
                px[x, y] = R[tone][:3] + (alpha,)
    return im


def main():
    # ---- slime blocks (blue: bounce, gold: heal) --------------------------------------------
    save("blauer_schleimblock", slime_block(["3a76c4", "4486d2", "5a9ce0", "66a8e8", "7ebcf2"], seed=5))
    save("goldener_schleimblock", slime_block(["c48a1e", "d29a28", "e2b23c", "eabe48", "f4d068"], seed=6))

    # ---- round 3: every surface in the calm vanilla recipe of the slime blocks -----------------
    # (one dominant base tone, small soft clumps, rare glints; no frames, seams or bevels)
    lc = ["2a7a2e", "34903a", "42a848", "5cc05c", "8edc84"]
    g = b2.calm_streaks(b2.calm(lc, seed=23, cell=3.0), lc, seed=25, count=3, length=7, tone=3)
    save("living_crystal_block", b2.image(b2.calm_glints(g, lc + ["d8ffc8"], seed=24, count=3)))

    ae = ["4c84cc", "5690d6", "649ee0", "74ace8", "90c4f2"]
    g = b2.calm_streaks(b2.calm(ae, seed=29, cell=3.0), ae, seed=30, count=3, length=6, tone=-1)
    for (x, y) in ((4, 3), (11, 9), (6, 13)):
        g[y][x] = b2.hx("fff2b0")               # a few stars
    save("celestial_aether_block", b2.image(g))

    vo = ["120a1e", "180d28", "1e1230", "26173c", "322050"]
    g = b2.calm(vo, seed=43, cell=2.6)
    old = Image.open(Path(__file__).resolve().parent / "ref" / "void_fragment_shards.png").convert("RGBA")
    for y in range(16):
        for x in range(16):
            r, gg, b, a = old.getpixel((x, y))
            if 0.2126 * r + 0.7152 * gg + 0.0722 * b > 60:
                g[y][x] = (r, gg, b, 255)
    save("void_fragment_block", b2.image(g))
    # altars and the King Slime trophy: tools/item_art/build_blocks_neu.py (models + textures from scratch)

if __name__ == "__main__":
    main()
    print("block textures written:", TEX)
