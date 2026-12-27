"""Builds the model of the Corrupted Silverfish Queen: geo/silverfish_queen.geo.json, textures/entity/silverfish_queen.png
and its glowmask. She has her own body and shares only the skeleton (bone names, joints of the legs) with the
corrupted silverfish, so the common clips and her own attacks (build_queen_animation.py) fit.

    python tools/silverfish/build_queen_model.py

Character: a brood queen that never leaves the front line. Faces -Z, bone suffix -1 = +X.
* a golden crown with amethysts on a broad dark head, burning magenta eyes, long antennae, sickle mandibles;
* behind the head a royal collar: a fan of upright crystal blades edged in gold;
* two stepped chitin shields over the thorax, each ending in a gold rim;
* a swollen, pale brood sac with glowing eggs under the skin, held by two dark bands, and three tail bristles;
* sturdy legs with a knee spike and golden claws.
"""
from __future__ import annotations

import copy
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "blockbench"))

import umr_mob  # noqa: E402
from mobs._folk import Kinds, tag  # noqa: E402
from mobs._form import finish, light  # noqa: E402
from surface import hash01, hexc  # noqa: E402
from umr_mob import Bone, box  # noqa: E402
from zfight import fix_zfight  # noqa: E402

ASSETS = ROOT / "src/main/mobs/endermite/resources/assets/usless_mobs"
KINDS = Kinds()
SIDES = (-1, 1)                     # bone suffix; -1 is the +X side, as in the corrupted silverfish

# ------------------------------------------------------------------ colours, dark to light, the hue moves with the light
CHITIN = ["#1c0f33", "#2e1850", "#47246f", "#663591", "#8a4db4", "#b478d6", "#dcaef0"]
GOLD = ["#4f2a14", "#83491a", "#b97522", "#e0a035", "#f6cb5c", "#fff0a8"]
SAC = ["#6e2f4e", "#96465f", "#bd6a72", "#d99186", "#edb79c", "#f9d9b8"]
DARK = ["#120a1e", "#1e1130", "#2d1b44", "#412a5c"]
EGG = ["#e8762c", "#ffb14a", "#ffe08a", "#fff7d0"]
GEM = ["#8a1fb0", "#c63ce0", "#f07cff", "#ffd6ff"]
EYE = ["#5a0a4c", "#d61f9c", "#ff5fd0", "#ffe0f8"]
SHIELDS = {"segment_0": (-10.0, -4.0, 5.0), "segment_1": (-5.0, 0.5, 5.5), "segment_2": (-1.0, 4.5, 5.0)}    # z range, half width


def _leg(pair: int, side: int, z: float, segment: str, hip: float, knee: float) -> list[Bone]:
    s = -side                       # +1 on the +X side
    name = f"{pair}_{side}"

    def at(x0, x1, y0, y1, z0, z1):
        a, b = sorted((s * x0, s * x1))
        return box(a, y0, z + z0, b - a, y1 - y0, z1 - z0)
    return [
        Bone(f"leg_{name}", segment, (s * hip, 3.8, z), cubes=[
            *tag("leg", at(hip - 1, knee + 0.5, 2.5, 4.5, -1, 1)),
            *tag("spike", at(knee - 1, knee + 0.5, 4, 6, -0.5, 0.5))]),
        Bone(f"tibia_{name}", f"leg_{name}", (s * knee, 2.1, z), cubes=[
            *tag("leg", at(knee - 0.5, knee + 1, 0.5, 3.5, -0.75, 0.75)),
            *tag("claw", at(knee - 0.5, knee + 1.5, 0, 1, -1.5, 1))])]


def bones() -> list[Bone]:
    out = [
        Bone("root", None, (0, 0, 0)),
        Bone("segment_0", "root", (0, 4.4, -8.8), cubes=[
            *tag("under", box(-3.5, 2.5, -9.5, 7, 4, 6)),
            *tag("shield", box(-5, 5.5, -10, 10, 3, 6)),
            *tag("shield", box(-3.5, 8, -9.5, 7, 1.5, 5.5))]),
        Bone("segment_1", "segment_0", (0, 4.4, -4.7), cubes=[
            *tag("under", box(-3.5, 2.5, -5, 7, 4, 6)),
            *tag("shield", box(-5.5, 5, -5, 11, 3, 5.5)),
            *tag("shield", box(-3.5, 7.5, -4.5, 7, 1.5, 5))]),
        Bone("segment_2", "segment_1", (0, 4.4, -0.4), cubes=[
            *tag("under", box(-3, 2.5, -1, 6, 4, 6)),
            *tag("shield", box(-5, 4.5, -1, 10, 3, 5.5)),
            *tag("shield", box(-3, 7, -0.5, 6, 1.5, 5))]),
        # the brood sac: it grows out of the waist, is widest in the middle and closes at the tail
        Bone("segment_3", "segment_2", (0, 4.4, 3.85), cubes=[
            *tag("sac", box(-4.5, 1.5, 4, 9, 7, 4.5)),
            *tag("band", box(-5, 1, 6.5, 10, 8, 1.5))]),
        Bone("segment_4", "segment_3", (0, 4.4, 7.1), cubes=[
            *tag("sac", box(-6, 0.5, 8, 12, 8.5, 6.5)),
            *tag("sac", box(-4.5, 8.5, 8.5, 9, 1.5, 5.5)),
            *tag("sac", box(-7, 2, 9, 14, 5.5, 4.5))]),
        Bone("segment_5", "segment_4", (0, 4.4, 14), cubes=[
            *tag("band", box(-5, 1, 14, 10, 8, 1.5)),
            *tag("sac", box(-4.5, 1.5, 15, 9, 6.5, 3))]),
        Bone("tail_tip", "segment_5", (0, 4.4, 17.5), cubes=[
            *tag("under", box(-2.5, 2.5, 17.5, 5, 4, 2.5)),
            *tag("bristle", box(-0.5, 4, 19.5, 1, 1, 6))]),
        *[Bone(f"bristle_{k}", "tail_tip", (1.5 * k, 4.5, 19), rotation=(0, 28 * k, 0),
               cubes=tag("bristle", box(1.5 * k - 0.5, 4, 19, 1, 1, 5))) for k in SIDES],
        # head
        Bone("head", "segment_0", (0, 4.2, -9.2), cubes=[
            *tag("head", box(-3.5, 2.5, -15, 7, 5, 6)),
            *tag("head", box(-2.5, 1.5, -14.5, 5, 2, 5)),
            *tag("brow", box(-4, 6.5, -14.5, 8, 1.5, 5))]),
        Bone("crown", "head", (0, 8, -12), rotation=(-6, 0, 0), cubes=[
            *tag("crown", box(-3, 7.5, -14.5, 6, 2, 5)),
            *tag("point", box(-1, 9, -14.5, 2, 4, 1)), *tag("point", box(-3, 9, -14.5, 1, 2.5, 1)), *tag("point", box(2, 9, -14.5, 1, 2.5, 1)),
            *tag("point", box(-3, 9, -12.5, 1, 2, 1)), *tag("point", box(2, 9, -12.5, 1, 2, 1)),
            *tag("point", box(-3, 9, -10.5, 1, 2.5, 1)), *tag("point", box(2, 9, -10.5, 1, 2.5, 1)), *tag("point", box(-0.5, 9, -10.5, 1, 3, 1)),
            *tag("gem", box(-1, 8, -15, 2, 2, 1))]),
    ]
    for side in SIDES:
        s = -side
        out += [
            Bone(f"mandible_{side}", "head", (s * 2.2, 2.4, -14.5), cubes=[
                *tag("jaw", box(min(s * 1.5, s * 3.5), 1.5, -17.5, 2, 2, 3.5)),
                *tag("jaw", box(min(s * 2, s * 3.5), 1.5, -20, 1.5, 1.5, 3)),
                *tag("fang", box(min(s * 0.5, s * 3), 1.5, -21, 2.5, 1.5, 1.5))]),
            Bone(f"antenna_{side}", "head", (s * 3, 7.5, -14), rotation=(-22, -s * 24, 0), cubes=[
                *tag("antenna", box(s * 3 - 0.5, 7, -20.5, 1, 1, 7))]),
            Bone(f"antenna_tip_{side}", f"antenna_{side}", (s * 3, 7.5, -20), rotation=(40, -s * 22, 0), cubes=[
                *tag("antenna", box(s * 3 - 0.5, 7, -25.5, 1, 1, 6))]),
        ]
    # the collar: five blades of crystal, fanned out and leaning back
    for k, (turn, height) in enumerate(((-64, 6.0), (-33, 8.0), (0, 9.5), (33, 8.0), (64, 6.0))):
        out.append(Bone(f"collar_{k}", "segment_0", (0, 7, -5.5), rotation=(-24, 0, turn), cubes=[
            *tag(f"blade{height}", box(-1.5, 7.5, -6, 3, height - 2, 1)),
            *tag(f"blade{height}", box(-1, 5.5 + height, -6, 2, 2, 1))]))
    for pair, z, segment, hip, knee in ((0, -6.2, "segment_0", 3.6, 6.35), (1, -1.8, "segment_1", 3.3, 7.1), (2, 2.8, "segment_2", 3.3, 7.3)):
        for side in SIDES:
            out += _leg(pair, side, z, segment, hip, knee)
    return KINDS.strip(out)


# ------------------------------------------------------------------ paint
EGGS = [(-4.6, 6.0, 10.2), (-1.8, 7.8, 12.2), (2.2, 8.6, 10.0), (4.8, 5.0, 12.4), (-5.2, 3.2, 12.6), (5.4, 6.6, 9.8), (0.2, 9.6, 11.6),
        (-3.4, 9.4, 9.6), (3.2, 9.4, 12.8), (-3.2, 6.6, 5.4), (3.4, 4.4, 5.2), (0.6, 8.4, 5.0), (-3.4, 4.0, 16.6), (3.0, 6.4, 16.8), (0, 3.4, 18)]


def _step(ramp, k: float):
    return hexc(ramp[max(0, min(len(ramp) - 1, math.floor(k)))])


def _paint(kind, bone, p, n):
    x, y, z = p
    cell = hash01(math.floor(x * 1.0), math.floor(y * 1.0 + z * 0.5), 5)
    if kind == "shield":
        z0, z1, half = SHIELDS[bone]
        u = (z - z0) / (z1 - z0)
        if u > 0.89:                                                   # the gold rim at the back
            return _step(GOLD, 4 if n[1] > 0.5 and abs(x) < 2 else 3 if n[1] > 0.5 else 2)
        if u > 0.8:
            return _step(CHITIN, 0)
        ridge = abs(x) < 0.5 and n[1] > 0.5
        k = 2.2 + 2.0 * (1 - abs(x) / half) + (0.9 if n[1] > 0.5 else -1.0) + 1.2 * (0.35 - u) + (0.9 if cell > 0.86 else -0.7 if cell < 0.12 else 0)
        groove = abs(abs(x) - (1.5 + 2.4 * u)) < 0.3                   # two grooves that open to the back
        return _step(CHITIN, k + 1.2 if ridge else k - 1.6 if groove else k)
    if kind == "under":
        return _step(DARK, 1 + (y > 5) + (1 if (z * 0.5) % 1 < 0.3 else 0))
    if kind in ("sac", "band"):
        if kind == "band":
            rim = n[2] < -0.5 or n[2] > 0.5
            if not rim and abs((z % 7.5) - 7.0) < 0.3:
                return _step(GOLD, 3 if n[1] > 0.5 else 2)
            return _step(CHITIN, (3.2 if n[1] > 0.5 else 1.8 if y > 4 else 0.8) + (0.8 if cell > 0.8 else 0))
        for ex, ey, ez in EGGS:                                        # eggs shimmer through the skin
            d = math.sqrt((x - ex) ** 2 + ((y - ey) * 0.8) ** 2 + (z - ez) ** 2)
            if d < 1.75:
                return _step(EGG, 3 - d * 2.0 if d < 1.3 else 0), True
            if d < 2.2:
                return _step(SAC, 1)
        vein = math.sin(z * 1.25 + math.sin(y * 0.9 + x * 0.5) * 1.4)
        k = 1.0 + 0.36 * y + (0.8 if n[1] > 0.5 else 0) + (0.8 if cell > 0.85 else 0)
        return _step(SAC, k - 1.5 if vein > 0.93 else k)
    if kind in ("head", "brow"):
        if kind == "head" and y > 2.5:
            # an almond eye on each front corner, wrapped flat round to the side
            across = 3.5 - abs(x) if n[2] < -0.5 else (z + 15 if abs(n[0]) > 0.5 else 9)
            top = 6.0 - 0.5 * (across > 1) * (n[2] < -0.5)
            reach = 2.0 if n[2] < -0.5 else 2.5
            if across < reach and 4.0 < y < top + 0.01:
                if y > 5.0 and across < 1.0:
                    return _step(EYE, 3 if y > 5.5 and across > 0.5 else 2), True
                return _step(EYE, 2 if y > 5.0 else 1), True
            if across < reach + 0.5 and 3.5 < y < 6.5:
                return _step(DARK, 0)
        if kind == "brow":
            return _step(CHITIN, 3.4 + (n[1] > 0.5) - 0.35 * abs(x) + (0.8 if cell > 0.8 else 0))
        if n[2] < -0.5 and abs(x) < 1 and y > 3:
            return _step(CHITIN, 1 + (y - 3) * 0.7)                    # the snout plate
        return _step(DARK, 0.6 + 0.42 * y)
    if kind == "crown":
        row = y - 7.5
        if 0.5 < row < 1.5 and n[1] < 0.5:                             # jewels in the band
            q = (x if abs(n[2]) > 0.5 else z) % 2
            if q < 1:
                return _step(GEM, 3 if q < 0.5 and row > 1 else 1), True
            return _step(GOLD, 2)
        return _step(GOLD, 4.2 if row > 1.5 else 1.4 if row < 0.5 else 3)
    if kind == "point":
        return _step(GOLD, 1.9 + (y - 9) * 1.1 + (x * 2 % 2 < 1) * 0.6)
    if kind == "gem":
        d = abs(x) + abs(y - 9)
        return _step(GEM, 3 if x < 0 and y > 9 and d < 0.8 else 2 if y > 9 else 1 if d < 1.1 else 0), True
    if kind.startswith("blade"):
        h = (y - 7) / float(kind[5:])
        edge = abs(x) > (1.0 if y < 5.5 + float(kind[5:]) else 0.5)
        if edge or h > 0.97:
            return _step(GOLD, 2 + 2.6 * h)
        if h > 0.62:
            return _step(GEM, (h - 0.6) * 9 + (abs(x) < 0.5) * 0.8), True
        return _step(CHITIN, 1.6 + 4 * h + (abs(x) < 0.5) * 0.9)
    if kind == "leg":
        joint = abs(x) % 2.0 < 0.5
        return _step(DARK if joint else CHITIN, 1 if joint else 1.4 + (1.6 if n[1] > 0.5 else 0) + 0.3 * y)
    if kind in ("claw", "spike"):
        return _step(GOLD, 3.6 if n[1] > 0.5 or y > 5.4 else 2.2 if y > 0.5 else 1.2)
    if kind == "jaw":
        return _step(CHITIN, 2.4 + (1.6 if n[1] > 0.5 else 0) - (z + 17) * 0.35)
    if kind == "fang":
        return _step(GOLD, 4.4 if abs(x) < 1.5 else 3)
    if kind in ("antenna", "bristle"):
        ring = math.floor(abs(z) * 1.0) % 3 == 0
        return _step(GOLD if ring else CHITIN, 3 if ring else 2.4 + (n[1] > 0.5))
    raise ValueError(kind)


def build() -> tuple[dict, object]:
    geo = umr_mob.to_geo_hd(bones(), "geometry.silverfish_queen", 2, bounds=(4, 3))
    finish(geo)
    painter = umr_mob.paint(geo, [("*", KINDS.material(_paint))])
    light()(painter, geo)
    umr_mob.balance_glow(painter)
    out = copy.deepcopy(geo)
    fix_zfight(out)
    umr_mob.game_uv(out)
    out.pop("padded", None)
    return out, painter


def main() -> None:
    geo, painter = build()
    (ASSETS / "geo/silverfish_queen.geo.json").write_text(json.dumps(geo, separators=(",", ":")) + "\n", encoding="utf-8")
    painter.img.save(ASSETS / "textures/entity/silverfish_queen.png")
    painter.glow.save(ASSETS / "textures/entity/silverfish_queen_glowmask.png")
    print("silverfish_queen", painter.img.size, sum(len(b.get("cubes", [])) for b in geo["minecraft:geometry"][0]["bones"]), "cubes")


if __name__ == "__main__":
    main()
