"""Armour that a blue or golden slime wears: one sheet per material for SlimeEquipmentLayer.

The boxes and their texture offsets are the ones of SlimeEquipmentLayer#createArmor (vanilla box layout on a
64x64 grid, painted at two texels per pixel). Every plate is bevelled, with a diagonal sheen, gold trim and gems.

Usage: python tools/slime_armor.py
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image

OUT = Path(__file__).resolve().parents[1] / "src/main/resources/assets/usless_mobs/textures/entity/slime_armor"
# name: (u, v, width, height, depth)
BOXES = {
    "cap": (0, 0, 9, 3, 9), "rim": (0, 12, 10, 1, 10), "nose": (40, 0, 1, 2, 1), "crest": (40, 3, 2, 2, 9),
    "shoulder": (0, 23, 2, 3, 5), "lame": (14, 23, 1, 2, 4), "back": (24, 23, 6, 4, 1), "gorget": (38, 23, 7, 2, 1),
    "belt": (0, 31, 9, 1, 9), "buckle": (36, 31, 2, 2, 1), "boot": (0, 42, 3, 2, 3),
}
DENSITY = 2     # texels per model pixel
# seven steps from the glint to the deepest seam, the hue wanders with the light; trim (light, dark); gem or plume (light, mid, dark)
METALS = {
    "leather": (["#f0c48c", "#cf9159", "#b06f42", "#935636", "#75402c", "#572d25", "#3a1c1c"], ("#f3dcaa", "#b98d55"), ("#e8674a", "#b23a34", "#74222b")),
    "chainmail": (["#f4f7fb", "#c6ccd6", "#9ea6b4", "#7b8496", "#5d6579", "#434a5e", "#2b3044"], ("#e9edf2", "#8890a2"), ("#7fb0e6", "#4a74b8", "#2c437e")),
    "iron": (["#ffffff", "#eef3f7", "#d5dde4", "#b4bfca", "#8e9aaa", "#677386", "#434c60"], ("#ffe9a8", "#c8963e"), ("#6fb6ff", "#2f6fd0", "#1c3f86")),
    "gold": (["#fffde0", "#fff08a", "#ffd640", "#f3b023", "#d2811b", "#a05418", "#6a2f16"], ("#ffffff", "#e9d9a0"), ("#ff6f6a", "#cf2740", "#7d1236")),
    "diamond": (["#ffffff", "#c9fff4", "#86f2e4", "#4bd8d2", "#2cafba", "#1f7f98", "#1d5273"], ("#ffe9a8", "#c8963e"), ("#e6b8ff", "#a064e8", "#5b2fa6")),
}


def rgba(h: str) -> tuple:
    return int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16), 255


def faces(u: int, v: int, w: int, h: int, d: int) -> dict:
    return {"up": (u + d, v, w, d), "down": (u + d + w, v, w, d), "east": (u, v + d, d, h), "north": (u + d, v + d, w, h),
            "west": (u + d + w, v + d, d, h), "south": (u + 2 * d + w, v + d, w, h)}


def texel(material: str, part: str, face: str, i: int, j: int, w: int, h: int) -> tuple:
    """Colour of texel (i, j) of a w x h face: bevelled plates with a soft diagonal sheen, gold trim and rivets."""
    ramp, trim, gem = METALS[material]
    last = j == h - 1
    if part == "crest":                                                # a brush of dyed hair in a metal holder
        if face not in ("up", "down") and j >= h - 1:
            return rgba(ramp[1 if i % 4 == 0 else 3])
        return rgba(gem[0 if (i * 3 + j) % 5 == 0 else 2 if (i * 3 + j) % 5 == 3 or face == "down" else 1])
    if part == "buckle":
        if face == "north" and 0 < i < w - 1 and 0 < j < h - 1:
            return rgba(gem[0 if i + j == 2 else 2 if i + j == 4 else 1])
        return rgba(trim[0 if j == 0 or i == 0 else 1])
    if part == "rim":
        if face == "down":
            return rgba(ramp[6])
        if face == "up":
            return rgba(trim[0])
        return rgba(ramp[0] if i % 6 == 2 and j == 0 else trim[1] if last else trim[0])
    if part == "belt":
        return rgba(ramp[6] if i % 5 == 4 or last else ramp[4 if i % 5 == 0 else 5])
    if face == "down":
        return rgba(ramp[5])
    if material == "chainmail" and part in ("cap", "back", "lame", "gorget"):
        if j == 0 and face != "up":
            return rgba(ramp[1])
        return rgba(ramp[[1, 3, 5, 4][(i + 2 * (j % 2)) % 4]])          # rows of linked rings
    edge = min(i, j, w - 1 - i, h - 1 - j)
    if material == "leather" and edge == 1 and (i + j) % 2 == 0:
        return rgba(trim[1])                                            # stitches
    if face == "up":
        return rgba(ramp[1] if edge == 0 else ramp[0] if (i - j) % 9 == 3 and edge > 1 else ramp[2 if (i - j) % 9 < 6 else 3])
    if j == 0:
        return rgba(ramp[0] if i < w * 0.6 else ramp[1])
    if last:
        return rgba(ramp[6] if part in ("boot", "shoulder", "lame") else ramp[5])
    if j == h - 2 and part in ("shoulder", "gorget", "boot"):
        return rgba(trim[0] if i % 4 < 2 else trim[1])                  # engraved gold hem
    if i == 0 or i == w - 1:
        return rgba(ramp[2 if i == 0 else 5])
    if part in ("cap", "back") and j == 2 and i % 6 == 2:
        return rgba(ramp[0])                                            # rivets with a shadow below
    if part in ("cap", "back") and j == 3 and i % 6 == 2:
        return rgba(ramp[6])
    sheen = (i + 2 * j) % 13
    return rgba(ramp[1 if sheen == 4 else 2 if sheen in (3, 5) else 4 if j > h * 0.65 else 3])


def build(material: str) -> Image.Image:
    img = Image.new("RGBA", (64 * DENSITY, 64 * DENSITY), (0, 0, 0, 0))
    for part, spec in BOXES.items():
        for face, rect in faces(*spec).items():
            u, v, w, h = (DENSITY * k for k in rect)
            for i in range(w):
                for j in range(h):
                    img.putpixel((u + i, v + j), texel(material, part, face, i, j, w, h))
    return img


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name in METALS:
        build(name).save(OUT / f"{name}.png")
        print("wrote", OUT / f"{name}.png")
