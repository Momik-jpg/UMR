"""Worn crowns and the king's crown items: every crown built from boxes and painted by crown_art.py.

  king_slime_krone, netherite_kings_krone   the King Slime's own crown (crown_art.king_boxes), helmet slot
  royal_void_crown       obsidian shards of uneven height with glowing tips
  royal_celestial_crown  white gold rays, a small sun in front
  royal_living_crown     grown wood with moss, twigs with leaves, an emerald in front
  royal_balance_crown    half ivory, half onyx, golden scales in front (true_crown wears the same crown)

A crown stays a closed ring of even points; what tells the paths apart is material, tips and the front piece.

One source of truth: the box lists below produce
  * client/KingCrownWornModel.java and client/RoyalCrownWornModel.java   (worn models, 64 x 64 box UV)
  * textures/models/armor/<id>_worn.png (256 x 256, four texels per unit); royal crowns also <id>_worn_glow.png
  * models/item + textures/item of king_slime_krone and netherite_kings_krone (taller, with orb and cross)
The icons of the path crowns stay with tools/armor_graphics/build_curio_crowns.py.

Groups named cap / orb / point_left / point_right are switched off by PathCrownCurioRenderer over path helms
(CrownFit).

Run:  python tools/item_art/build_royal_crowns.py [--repo <root>] [--sheet out.png]
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import crown_art  # noqa: E402

NS = "usless_mobs"
D = 4  # texels per model unit (texture 256 for a 64 UV grid), as on the King Slime's own crown
BASE = -5.0  # head height (y down) of the foot of every crown: the band sits on the brow


class Box:
    """One box in head space: y down, front -z, +x = the wearer's left."""

    def __init__(self, name, kind, pos, size, group="crown", theme="gold", base=BASE):
        x, y, z = pos
        self.name, self.kind, self.group, self.theme = name, kind, group, theme
        self.pos, self.size = (x, base - y - size[1], z), size
        self.uv = None


def king(theme, tall=False, base=BASE):
    return [Box(n, k, p, s, theme=theme, base=base) for n, k, p, s in crown_art.king_boxes(tall)]


def circlet(theme, front, side, corner, crest="metal"):
    """Path crown: a low band with a foot ring, slender points that taper to a tip, and a single stone in front.

    Each side has one tall point in the middle and a small one on either side, each corner a spear. front/side/corner =
    heights of these points above the band; crest = what sits on every tall point: "metal" (nothing, a sharp tip),
    "pearl" (a ball) or a kind of crown_art for the last step ("tip" crystal, "leaf" bud, "gold").
    No cap, no arches: the helmet or the hair shows inside."""
    out = []
    top = 2.5

    def add(name, kind, pos, size):
        out.append(Box(name, kind, pos, size, theme=theme))

    def point(name, x, z, height, steps, sharp=True):
        """Steps (width along x, along z, share of the height) stacked on the band, centred on x, z."""
        y = top
        for i, (w, d, part) in enumerate(steps):
            last = i == len(steps) - 1
            h = round(height * part * 4) / 4
            kind = crest if sharp and last and crest not in ("metal", "pearl") else "point"
            add(f"{name}_{i}", kind, (x - w / 2, y, z - d / 2), (w, h, d))
            y += h
        if sharp and crest == "pearl":
            add(f"{name}_ball", "pearl", (x - 0.5, y - 0.25, z - 0.5), (1, 1, 1))

    for name, kind, y, h, r, t in (("lip", "lip", 0, 0.75, 5.25, 1.25), ("band", "band", 0.75, 1.75, 5, 1)):
        add(f"{name}_front", kind, (-r, y, -r), (2 * r, h, t))
        add(f"{name}_back", kind, (-r, y, r - t), (2 * r, h, t))
        add(f"{name}_left", kind, (r - t, y, -r + t), (t, h, 2 * r - 2 * t))
        add(f"{name}_right", kind, (-r, y, -r + t), (t, h, 2 * r - 2 * t))
    tall = ((3, 1, 0.2), (2, 1, 0.25), (1.25, 0.75, 0.3), (0.5, 0.5, 0.25))
    small = ((1.25, 0.75, 0.5), (0.5, 0.5, 0.5))
    for name, height in (("front", front), ("back", side), ("left", side), ("right", side)):
        across = name in ("front", "back")
        turn = (lambda steps: steps) if across else (lambda steps: [(d, w, part) for w, d, part in steps])
        out_at = 4.5 if name in ("back", "left") else -4.5
        for part, along, h, steps, sharp in (("mid", 0, height, tall, True), ("low_a", -2.5, 1.5, small, False),
                                             ("low_b", 2.5, 1.5, small, False)):
            x, z = (along, out_at) if across else (out_at, along)
            point(f"{part}_{name}", x, z, h, turn(steps), sharp)
    for sx in (-1, 1):
        for sz in (-1, 1):
            n = f"{'l' if sx > 0 else 'r'}{'f' if sz < 0 else 'b'}"
            point(f"corner_{n}", 4.25 * sx, 4.25 * sz, corner, ((1.5, 1.5, 0.35), (1, 1, 0.35), (0.5, 0.5, 0.3)))
    add("setting", "bezel", (-1.5, 0.5, -5.5), (3, 3, 0.5))
    add("stone", "jewel", (-1, 1, -5.75), (2, 2, 0.5))
    return out


def design_void():
    """The highest points, each ending in a splinter of violet crystal."""
    return circlet("void", 6, 4, 4.5, "tip")


def design_celestial():
    """Plain gold, a ball on every point, one clear blue stone."""
    return circlet("celestial", 4.5, 3, 3, "pearl")


def design_living():
    """Bark points that end in green buds, a leaf on each side of the stone."""
    t = "living"
    out = circlet(t, 5, 3.5, 3.5, "leaf")
    for s, x in (("l", 1.5), ("r", -3)):
        out.append(Box(f"leaf_{s}", "leaf", (x, 1.5, -5.5), (1.5, 1, 0.75), theme=t))
    return out


def design_balance():
    """Ivory on the wearer's right, onyx on the left like the armour, gold tips and the stone in gold where they meet."""
    split = []
    for b in circlet("balance", 5, 3.5, 3.5, "gold"):
        x, y, z = b.pos
        w, h, d = b.size
        if b.kind in ("bezel", "jewel", "gold"):
            split.append(b)
            continue
        for side, x0, x1 in (("light", x, min(0, x + w)), ("dark", max(0, x), x + w)):
            if x1 - x0 > 0:
                part = Box(f"{side}_{b.name}", b.kind, (x0, 0, z), (x1 - x0, h, d), theme="balance" if side == "light" else "balance_dark")
                part.pos = (x0, y, z)
                split.append(part)
    return split


DESIGNS = {"royal_void_crown": design_void, "royal_celestial_crown": design_celestial,
           "royal_living_crown": design_living, "royal_balance_crown": design_balance}
KINGS = {"king_slime_krone": "gold", "netherite_kings_krone": "netherite"}


# ----------------------------------------------------------------------------------------------- UV packing
def uv_size(b):
    w, h, d = b.size                                    # vanilla reads fractional sizes texel-exactly
    return math.ceil(2 * d + 2 * w), math.ceil(d + h)


def pack(boxes, grid=64):
    """First free place in the 64 x 64 box-UV grid, widest boxes first."""
    free = [[True] * grid for _ in range(grid)]
    for b in sorted(boxes, key=lambda b: (-uv_size(b)[1], -uv_size(b)[0])):
        w, h = uv_size(b)
        b.uv = next(((x, y) for y in range(grid - h + 1) for x in range(grid - w + 1)
                     if all(all(free[r][x:x + w]) for r in range(y, y + h))), None)
        if b.uv is None:
            raise ValueError(f"crown UVs overflow the {grid} grid at {b.name}")
        for r in range(b.uv[1], b.uv[1] + h):
            free[r][b.uv[0]:b.uv[0] + w] = [False] * w


def face_rects(b):
    """Box UV rects (u, v, w, h) in model units, vanilla ModelPart layout."""
    u, v = b.uv
    w, h, d = b.size
    return {"up": (u + d, v, w, d), "down": (u + d + w, v, w, d),
            "west": (u, v + d, d, h),            # -x side
            "north": (u + d, v + d, w, h),       # front (-z)
            "east": (u + d + w, v + d, d, h),    # +x side
            "south": (u + 2 * d + w, v + d, w, h)}


# -------------------------------------------------------------------------------------------------- painting
SIDE = {"up": "up", "down": "down", "north": "front", "south": "back", "east": "left", "west": "right"}


def paint(boxes):
    tex = Image.new("RGBA", (64 * D, 64 * D), (0, 0, 0, 0))
    glow = Image.new("RGBA", (64 * D, 64 * D), (0, 0, 0, 0))
    tp, gp = tex.load(), glow.load()
    for b in boxes:
        shines = b.kind in crown_art.THEMES[b.theme].get("glow", ())
        for fname, (u, v, w, h) in face_rects(b).items():
            x0, y0 = round(u * D), round(v * D)
            for (i, j), c in crown_art.king_face(b.name, b.kind, SIDE[fname], round(w * D), round(h * D), b.theme).items():
                tp[x0 + i, y0 + j] = (*c, 255)
                if shines:                              # drawn additively on top: half strength keeps the cut visible
                    gp[x0 + i, y0 + j] = (*(int(k * 0.55) for k in c), 255)
    return tex, glow


# -------------------------------------------------------------------------------------------------- Java
JAVA_HEAD = '''package com.Momik.usless_mobs.client;

import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.model.geom.PartPose;
import net.minecraft.client.model.geom.builders.CubeListBuilder;
import net.minecraft.client.model.geom.builders.LayerDefinition;
import net.minecraft.client.model.geom.builders.MeshDefinition;
import net.minecraft.client.model.geom.builders.PartDefinition;
import net.minecraft.world.entity.LivingEntity;

/**
 * Worn royal path crowns (Curios crown slot), a low band with one point per side and one stone. GENERATED by tools/item_art/build_royal_crowns.py (do not edit by hand). Texture 64 x 64 box UV at
 * density 4 (textures/models/armor/&lt;id&gt;_worn.png, glow in &lt;id&gt;_worn_glow.png). All boxes are in the
 * group crown, a child of the head that CrownFit lifts.
 */
public class RoyalCrownWornModel extends HumanoidModel<LivingEntity> {
    private RoyalCrownWornModel(ModelPart root) {
        super(root);
    }

    /** @param id item path, e.g. royal_void_crown; unknown ids fall back to the void crown. */
    public static RoyalCrownWornModel create(String id) {
        MeshDefinition mesh = new MeshDefinition();
        PartDefinition root = mesh.getRoot();
        PartDefinition head = root.addOrReplaceChild("head", CubeListBuilder.create(), PartPose.ZERO);
        root.addOrReplaceChild("hat", CubeListBuilder.create(), PartPose.ZERO);
        root.addOrReplaceChild("body", CubeListBuilder.create(), PartPose.ZERO);
        root.addOrReplaceChild("right_arm", CubeListBuilder.create(), PartPose.offset(-5.0F, 2.0F, 0.0F));
        root.addOrReplaceChild("left_arm", CubeListBuilder.create(), PartPose.offset(5.0F, 2.0F, 0.0F));
        root.addOrReplaceChild("right_leg", CubeListBuilder.create(), PartPose.offset(-1.9F, 12.0F, 0.0F));
        root.addOrReplaceChild("left_leg", CubeListBuilder.create(), PartPose.offset(1.9F, 12.0F, 0.0F));
        PartDefinition crown = head.addOrReplaceChild("crown", CubeListBuilder.create(), PartPose.ZERO);
        switch (id) {
'''

JAVA_TAIL = '''        }
        return new RoyalCrownWornModel(LayerDefinition.create(mesh, 64, 64).bakeRoot());
    }

    /** Only the head (crown) is drawn. */
    public static void showCrown(HumanoidModel<?> model) {
        model.setAllVisible(false);
        model.head.visible = true;
    }
}
'''

GROUP_VAR = {"crown": "crown"}


def f(v):
    return f"{v:.6g}F" if v != int(v) else f"{int(v)}.0F"


def java_case(boxes):
    lines = []
    for b in boxes:
        x, y, z = b.pos
        w, h, d = b.size
        u, v = b.uv
        lines.append(f'                {GROUP_VAR[b.group]}.addOrReplaceChild("{b.name}", CubeListBuilder.create()'
                     f'.texOffs({u}, {v}).addBox({f(x)}, {f(y)}, {f(z)}, {f(w)}, {f(h)}, {f(d)}), PartPose.ZERO);')
    return lines


def write_java(designs, path):
    out = [JAVA_HEAD]
    for i, (cid, boxes) in enumerate(designs.items()):
        out.append(f'            case "{cid}" -> {{\n' if i else '            default -> {\n')
        out.append("\n".join(java_case(boxes)) + "\n            }\n")
    out.append(JAVA_TAIL)
    path.write_text("".join(out), encoding="utf-8")


KING_MARK = ("        // crown: generated by tools/item_art/build_royal_crowns.py (do not edit by hand)\n", "    }\n")


def write_king_java(boxes, path):
    """Replace the body of KingCrownWornModel.addCrown."""
    src = path.read_text(encoding="utf-8")
    head = "    private static void addCrown(PartDefinition root) {\n"
    start = src.index(head) + len(head)
    end = src.index(KING_MARK[1], start)
    body = [KING_MARK[0]]
    for b in boxes:
        (x, y, z), (w, h, d), (u, v) = b.pos, b.size, b.uv
        body.append(f'        root.getChild("head").addOrReplaceChild("{b.name}", CubeListBuilder.create().texOffs({u}, {v})'
                    f'.addBox({f(x)}, {f(y)}, {f(z)}, {f(w)}, {f(h)}, {f(d)}), PartPose.ZERO);\n')
    path.write_text(src[:start] + "".join(body) + src[end:], encoding="utf-8")


# ------------------------------------------------------------------------------------------- item model JSON
ITEM_SCALE = 1.3


def item_model(cid, boxes):
    """Head space (y down, front -z, +x = wearer's left) -> item space (y up, centred, front -z)."""
    els = []
    for b in boxes:
        (x, y, z), (w, h, d) = b.pos, b.size
        q = lambda v: round(8 + v * ITEM_SCALE, 4)  # noqa: E731
        lo, hi = [q(-x - w), round((-y - h) * ITEM_SCALE, 4), q(z)], [q(-x), round(-y * ITEM_SCALE, 4), q(z + d)]
        faces = {}
        for name, jname in (("north", "north"), ("south", "south"), ("up", "up"), ("down", "down"),
                            ("east", "west"), ("west", "east")):
            u, v, rw, rh = face_rects(b)[name]
            k = 16 / 64
            uv = [u * k, v * k, (u + rw) * k, (v + rh) * k]
            if name == "up":                            # item faces read up from the back edge
                uv = [uv[0], uv[1], uv[2], uv[3]]
            faces[jname] = {"uv": [round(c, 5) for c in uv], "texture": "#main"}
        els.append({"name": b.name, "from": lo, "to": hi, "faces": faces})
    return {
        "credit": "Generated by tools/item_art/build_royal_crowns.py from the King Slime's own crown",
        "gui_light": "front",                           # the icon is seen straight from the front
        "textures": {"main": f"{NS}:item/{cid}", "particle": f"{NS}:item/{cid}"},
        "elements": els,
        "display": {
            "gui": {"rotation": [8, 180, 0], "translation": [0, 0.75, 0], "scale": [0.95, 0.95, 0.95]},
            "ground": {"translation": [0, 3, 0], "scale": [0.4, 0.4, 0.4]},
            "fixed": {"rotation": [0, 180, 0], "scale": [0.85, 0.85, 0.85]},
            "head": {"translation": [0, 13.5, 0], "scale": [0.78, 0.78, 0.78]},
            "thirdperson_righthand": {"rotation": [60, 0, 0], "translation": [0, 3, 1], "scale": [0.45, 0.45, 0.45]},
            "thirdperson_lefthand": {"rotation": [60, 0, 0], "translation": [0, 3, 1], "scale": [0.45, 0.45, 0.45]},
            "firstperson_righthand": {"rotation": [0, 160, 0], "translation": [1.13, 3.2, 1.13], "scale": [0.55, 0.55, 0.55]},
            "firstperson_lefthand": {"rotation": [0, 160, 0], "translation": [1.13, 3.2, 1.13], "scale": [0.55, 0.55, 0.55]},
        },
    }


# --------------------------------------------------------------------------------------------- preview sheet
def preview(cid, boxes, tex, size=360, yaw=-30, pitch=18, k=15):
    """Painter's-algorithm preview of the textured boxes (front three-quarter), for a quick look offline."""
    img = Image.new("RGBA", (size, size), (139, 139, 139, 255))
    dr = ImageDraw.Draw(img)
    cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))

    def proj(p):
        x, y, z = -p[0], -p[1] - 11, p[2]       # viewer faces the crown front; +x of the wearer to viewer right
        x, z = x * cy - z * sy, x * sy + z * cy
        y, z = y * cp + z * sp, -y * sp + z * cp
        return size / 2 + x * 15, size / 2 - y * 15, z

    quads = []
    for b in boxes:
        x, y, z = b.pos
        w, h, d = b.size
        R = face_rects(b)
        P = lambda a, bb, c: (x + a * w, y + bb * h, z + c * d)  # noqa: E731
        faces = {"north": ([P(1, 0, 0), P(0, 0, 0), P(0, 1, 0), P(1, 1, 0)], R["north"]),
                 "south": ([P(0, 0, 1), P(1, 0, 1), P(1, 1, 1), P(0, 1, 1)], R["south"]),
                 "east": ([P(1, 0, 1), P(1, 0, 0), P(1, 1, 0), P(1, 1, 1)], R["east"]),
                 "west": ([P(0, 0, 0), P(0, 0, 1), P(0, 1, 1), P(0, 1, 0)], R["west"]),
                 "up": ([P(0, 0, 0), P(1, 0, 0), P(1, 0, 1), P(0, 0, 1)], R["up"])}
        for name, (pts, (u, v, rw, rh)) in faces.items():
            pp = [proj(p) for p in pts]
            area = sum(pp[i][0] * pp[(i + 1) % 4][1] - pp[(i + 1) % 4][0] * pp[i][1] for i in range(4))
            if area <= 0:
                continue
            # sample several texels: draw the face as a small grid so patterns show
            n, m = max(1, int(rw * D)), max(1, int(rh * D))
            for j in range(m):
                for i in range(n):
                    def L(a, c):
                        top = [pp[0][k] + (pp[1][k] - pp[0][k]) * a for k in range(2)]
                        bot = [pp[3][k] + (pp[2][k] - pp[3][k]) * a for k in range(2)]
                        return tuple(top[k] + (bot[k] - top[k]) * c for k in range(2))
                    col = tex.getpixel((int(u * D) + i, int(v * D) + j))
                    sh = {"up": 1.0, "north": 0.85, "south": 0.85, "east": 0.7, "west": 0.7}[name]
                    col = tuple(int(c * sh) for c in col[:3]) + (255,)
                    quads.append((sum(p[2] for p in pp) / 4, [L(i / n, j / m), L((i + 1) / n, j / m),
                                                              L((i + 1) / n, (j + 1) / m), L(i / n, (j + 1) / m)], col))
    for _, poly, col in sorted(quads, key=lambda q: -q[0]):
        dr.polygon(poly, fill=col)
    return img


def build():
    designs = {cid: fn() for cid, fn in DESIGNS.items()}
    designs.update({cid: king(theme) for cid, theme in KINGS.items()})
    for boxes in designs.values():
        pack(boxes)
    return designs


def build_items():
    """The king's crown as an item: the tall form with orb and cross."""
    items = {cid: king(theme, tall=True, base=-0.5) for cid, theme in KINGS.items()}
    for boxes in items.values():
        pack(boxes)
    return items


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--repo", type=Path, help="write into this repo root (src/main/...)")
    ap.add_argument("--sheet", type=Path, help="offline preview sheet png")
    a = ap.parse_args(argv)
    designs, sheets = build(), []
    for cid, boxes in designs.items():
        tex, glow = paint(boxes)
        print(f"{cid}: {len(boxes)} boxes, {len(tex.getcolors(65536)) - 1} colours")
        if a.repo:
            res = a.repo / "src/main/resources/assets" / NS
            tex.save(res / f"textures/models/armor/{cid}_worn.png")
            if cid in DESIGNS:
                glow.save(res / f"textures/models/armor/{cid}_worn_glow.png")
        if a.sheet:
            sheets += [preview(cid, boxes, tex, yaw=y) for y in (-30, 30, 160)]
    if a.repo:
        java = a.repo / "src/main/java/com/Momik/usless_mobs/client"
        write_java({cid: designs[cid] for cid in DESIGNS}, java / "RoyalCrownWornModel.java")
        write_king_java(designs["king_slime_krone"], java / "KingCrownWornModel.java")
        items = build_items()
        for cid, boxes in items.items():
            paint(boxes)[0].save(res / f"textures/item/{cid}.png")
        (res / "models/item/king_slime_krone.json").write_text(
            json.dumps(item_model("king_slime_krone", items["king_slime_krone"]), indent=1) + "\n", encoding="utf-8")
        (res / "models/item/netherite_kings_krone.json").write_text(json.dumps({
            "credit": "Same crown as king_slime_krone, forged in netherite",
            "parent": f"{NS}:item/king_slime_krone",
            "textures": {k: f"{NS}:item/netherite_kings_krone" for k in ("main", "particle")}}, indent=2) + "\n", encoding="utf-8")
    if a.sheet:
        sheet = Image.new("RGBA", (360 * 3, 360 * len(designs)))
        for i, im in enumerate(sheets):
            sheet.paste(im, ((i % 3) * 360, (i // 3) * 360))
        sheet.save(a.sheet)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
