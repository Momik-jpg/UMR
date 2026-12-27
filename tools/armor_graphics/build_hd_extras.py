"""Density-2 (HD) worn textures for the armour that is not part of the True Path sets: crystal helmets, living root
boots, Schleimreaktor, corrupted crystal leggings (vanilla 64 x 32 layout, build_armor_pixel_art.py).
The worn crowns come from tools/item_art/build_royal_crowns.py.

The authored 1x art stays the design source. Like build_true_path_worn.py it is painted at density 2 with
tools/item_art/armor_finish.py: worked plates with eight hue-shifted tones per material (metal, wood, leaves, crystal).
The models keep their UV size (vanilla armour 64 x 32); only the PNGs are twice as large.

    python tools/armor_graphics/build_hd_extras.py --out-dir <assets/usless_mobs>   (proposal)
Without --out-dir nothing is written (the runtime copies are installed by hand on "einbauen").
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "item_art"))
import build_armor_pixel_art as PA  # noqa: E402
import armor_finish  # noqa: E402

PIXEL_RAMPS = [(PA.BARK5, "wood"), (PA.MOSS5, "moss"), (PA.LIFE5, None), (PA.OBSIDIAN5, "obsidian"),
               (PA.AMETHYST5, "amethyst"), (PA.IRON5, "steel"), (PA.BRASS5, "brass"), (PA.SLIME5, "slime"),
               (PA.CHITIN5, "chitin"), (PA.CORRUPT5, None)]


def build() -> dict[str, "Image.Image"]:
    out = {}
    for rel, img in PA.build_layers().items():
        name = rel.split("/textures/", 1)[1]
        out[f"textures/{name}"] = armor_finish.finish(img, PIXEL_RAMPS, armor_finish.vanilla_labels(), factor=2)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out-dir", type=Path, help="assets/usless_mobs root of a proposal")
    a = ap.parse_args(argv)
    images = build()
    for rel, img in images.items():
        print(f"{rel}: {img.size[0]}x{img.size[1]}, {len(img.getcolors(65536)) - 1} colours")
        if a.out_dir:
            p = a.out_dir / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            img.save(p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
