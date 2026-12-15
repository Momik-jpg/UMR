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

    # ---- altar / trophy materials ------------------------------------------------------------
    gold = ["d29a18", "e2ae22", "f0c430", "f8d646", "fff09a"]
    for name, seed in (("celestial_altar_gold", 7), ("king_slime_trophy_gold", 9)):
        g = b2.calm_streaks(b2.calm(gold, seed=seed, cell=4.0), gold, seed=seed + 1, count=3, length=7)
        save(name, b2.image(b2.bevel_frame(g, gold[3], gold[1])))   # vanilla gold_block rim

    sky = b2.calm(["c8d2dc", "d4dde6", "dfe6ee", "e8eef4", "f4f7fa"], seed=3, cell=3.0)
    save("celestial_altar_stone", b2.image(sky))
    save("king_slime_trophy_pedestal", b2.image(
        b2.calm(["d2cbbf", "ddd7cc", "e7e2d8", "efebe3", "f8f5ef"], seed=5, cell=3.0)))
    save("king_slime_trophy_backing", b2.image(
        b2.calm(["0f1730", "141e3c", "182446", "1d2b52", "263662"], seed=13, cell=3.0)))

    obs = b2.calm(vo, seed=11, cell=2.6)
    save("void_altar_stone", b2.image(obs))

    bark_ramp = ["4a3018", "5a3c1e", "684626", "785430", "8c663c"]
    bk = b2.calm_streaks(b2.calm(bark_ramp, seed=19, cell=3.0, sy=4.0), bark_ramp, seed=20, count=4,
                         length=9, tone=0, direction=(0, 1))
    save("living_altar_bark", b2.image(b2.vine(bk, "6aac3a", "3f7a24", seed=22, count=1)))
    save("living_altar_moss", b2.image(b2.calm(["3a6420", "467426", "52862c", "629a34", "7cb244"], seed=17)))

    # floating focus crystals (full-bright): calm crystal surface with glints
    for name, ramp, hi, seed in (
            ("void_altar_focus", ["7a3abc", "8848c8", "9a5ad6", "ac6ee2", "c896f0"], "f0d8ff", 31),
            ("celestial_altar_focus", ["8cc0ec", "9accf2", "aad8f6", "bce4fa", "d6f0fe"], "ffffff", 37),
            ("living_altar_focus", ["6cb83c", "7ac446", "8cd052", "a0dc66", "bcea88"], "f0ffd8", 41)):
        g = b2.calm(ramp, seed=seed, cell=3.0, sy=0.5)
        save(name, b2.image(b2.calm_glints(g, ramp + [hi], seed=seed + 1, count=2)))

    # altar side/top layouts from build_altar_blocks.py keep their design, the base gets a surface
    for name, mat in (("celestial_altar_side", sky), ("celestial_altar_top", sky),
                      ("void_altar_side", obs), ("void_altar_top", obs),
                      ("living_altar_top", b2.calm(bark_ramp, seed=21, cell=3.0))):
        save(name, b2.retexture(Image.open(TEX / f"{name}.png"), mat))


if __name__ == "__main__":
    main()
    print("block textures written:", TEX)
