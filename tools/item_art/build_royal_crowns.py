"""Worn crowns and the king's crown items: every crown built from boxes and painted by crown_art.py.

  king_slime_krone, netherite_kings_krone   the King Slime's own crown (crown_art.king_boxes), helmet slot
  royal_void_crown       obsidian thorns with violet crystal tips
  royal_celestial_crown  plain gold, lily points with balls, a small sun round the front stone
  royal_living_crown     grown wood, shoots with buds, a vine round the band
  royal_balance_crown    half ivory, half onyx, a small pair of golden scales in front (true_crown wears the same crown)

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


class Circlet:
    """Path crown: a chased band between a foot ring and a beaded rim, slender points that taper to a tip, a cut stone
    in front and small ones on the other sides. The paths differ in what grows on this frame (the design_* below).
    No cap, no arches: the helmet or the hair shows inside. Sizes are multiples of 0.25 (one texel)."""
    TOP = 2.5                                           # upper edge of the band
    SIDES = ("front", "back", "left", "right")

    def __init__(self, theme):
        self.theme, self.boxes = theme, []

    def add(self, name, kind, pos, size):
        self.boxes.append(Box(name, kind, pos, size, theme=self.theme))

    def on(self, side, name, kind, along, y, w, h, out, d):
        """A box on one side of the crown: along = its middle along that side, out = distance of its outer face from
        the centre, d = its depth. Seen from outside, along runs the same way on the left and right side (to the back)."""
        if side in ("front", "back"):
            pos, size = (along - w / 2, y, -out if side == "front" else out - d), (w, h, d)
        else:
            pos, size = (-out if side == "right" else out - d, y, along - w / 2), (d, h, w)
        self.add(f"{name}_{side}", kind, pos, size)

    def ring(self, name, kind, y, h, r, t):
        for side in self.SIDES:
            across = side in ("front", "back")
            self.on(side, name, kind, 0, y, 2 * r if across else 2 * (r - t), h, r, t)

    def base(self):
        self.ring("lip", "lip", 0, 0.75, 5.25, 1.25)
        self.ring("band", "engraved", 0.75, 1.5, 5, 1)
        self.ring("rim", "rope", 2.25, 0.5, 5.25, 1.25)
        for side in self.SIDES[1:]:
            self.on(side, "setting", "bezel", 0, 0.5, 2, 2, 5.5, 0.5)
            self.on(side, "stone", "jewel", 0, 1, 1, 1, 5.75, 0.5)
        self.on("front", "setting", "bezel", 0, 0.25, 3, 3, 5.75, 0.75)
        self.on("front", "stone", "jewel", 0, 0.75, 2, 2, 6, 0.5)
        self.on("front", "stone_top", "table", 0, 1.25, 1, 1, 6.25, 0.5)
        for along in (-1.25, 1.25):                     # claws that hold the stone
            for y in (0.25, 2.75):
                self.on("front", f"claw{'a' if along < 0 else 'b'}{'0' if y < 1 else '1'}", "rope", along, y, 0.5, 0.5, 6, 0.5)

    def point(self, side, name, along, steps, y=TOP + 0.25):
        """Stacked steps (kind, width, height, depth) in the middle of the band. Returns the height reached."""
        for i, (kind, w, h, d) in enumerate(steps):
            self.on(side, f"{name}{i}", kind, along, y, w, h, 4.5 + d / 2, d)
            y += h
        return y

    def corner(self, name, steps, y=TOP + 0.25, lean=0.0):
        """The same at the four corners; lean moves every step a bit further out than the one below."""
        for sx in (-1, 1):
            for sz in (-1, 1):
                n, top = f"{name}_{'l' if sx > 0 else 'r'}{'f' if sz < 0 else 'b'}", y
                for i, (kind, w, h) in enumerate(steps):
                    c = 4.25 + lean * i
                    self.add(f"{n}{i}", kind, (c * sx - w / 2, top, c * sz - w / 2), (w, h, w))
                    top += h


def design_void():
    """Obsidian thorns: high points with a collar, bent hooks beside them, every tall one ends in violet crystal."""
    c = Circlet("void")
    c.base()
    for side in c.SIDES:
        k = 1.5 if side == "front" else 0.5
        c.point(side, "mid", 0, (("point", 2.5, 0.75, 1), ("point", 1.5, 1, 1), ("rope", 2, 0.25, 1.25),
                                 ("point", 1, 0.5 + k, 0.75), ("tip", 0.5, 1.25, 0.5)))
        for n, s in (("a", -1), ("b", 1)):
            c.point(side, f"hook{n}", 2.25 * s, (("point", 1, 0.75, 0.75),))
            c.point(side, f"hook{n}_out", 2.5 * s, (("point", 0.75, 0.75, 0.5),), 3.5)
            c.point(side, f"hook{n}_tip", 2.75 * s, (("point", 0.5, 0.75, 0.5),), 4.25)
            c.on(side, f"stud{n}", "rope", 2.75 * s, 1.25, 0.5, 0.5, 5.25, 0.5)
    c.corner("corner", (("point", 1.5, 1), ("point", 1, 1.25), ("point", 0.75, 0.75), ("tip", 0.5, 1)), lean=0.125)
    return c.boxes


def design_celestial():
    """Goldsmith's work: lily points with a ball on top, balls between them, a small sun round the front stone."""
    c = Circlet("celestial")
    c.base()
    for side in c.SIDES:
        k = 0.75 if side == "front" else 0
        y = c.point(side, "mid", 0, (("point", 2, 0.5, 1), ("point", 1, 0.75 + k, 0.75)))
        c.on(side, "petals", "point", 0, y, 2.5, 0.5, 5, 0.75)
        for n, s in (("a", -1), ("b", 1)):
            c.on(side, f"petal{n}", "point", 1.25 * s, y + 0.5, 0.5, 0.5, 5, 0.75)
            c.point(side, f"small{n}", 2.5 * s, (("point", 0.75, 0.5, 0.75), ("pearl", 0.75, 0.75, 0.75)))
            c.on(side, f"stud{n}", "pearl", 2.75 * s, 1.25, 0.5, 0.5, 5.25, 0.5)
        c.point(side, "head", 0, (("point", 1, 0.75, 0.75), ("point", 0.5, 0.5, 0.5), ("pearl", 1, 1, 1)), y + 0.5)
    for i, (x, y, w, h) in enumerate(((-1.75, 1.5, 0.5, 0.5), (1.75, 1.5, 0.5, 0.5), (0, -0.25, 0.5, 0.5), (0, 3.25, 0.5, 0.75))):
        c.on("front", f"ray{i}", "point", x, y, w, h, 5.75, 0.5)
    c.corner("corner", (("point", 1.5, 0.5), ("point", 1, 1), ("point", 1.25, 0.25), ("point", 0.5, 0.5), ("pearl", 1, 1)))
    return c.boxes


def design_living():
    """Grown wood: points like young shoots with a side twig, buds at the ends, a vine with leaves round the band."""
    c = Circlet("living")
    c.base()
    for side in c.SIDES:
        k = 1 if side == "front" else 0
        c.point(side, "mid", 0, (("point", 2, 0.75, 1), ("point", 1.25, 1 + k, 1), ("point", 0.75, 1, 0.75), ("leaf", 1, 0.5, 1),
                                 ("leaf", 0.5, 0.5, 0.5)))
        c.on(side, "twig", "point", 1, 4 + k / 2, 0.75, 0.5, 4.75, 0.5)
        c.on(side, "twig_up", "point", 1.25, 4.5 + k / 2, 0.5, 0.5, 4.75, 0.5)
        c.on(side, "twig_leaf", "leaf", 1.25, 5 + k / 2, 0.75, 0.5, 5, 0.75)
        for n, s, h in (("a", -1, 0.75), ("b", 1, 1.25)):
            c.point(side, f"shoot{n}", 2.5 * s, (("point", 0.75, h, 0.75), ("leaf", 0.5, 0.5, 0.5)))
            c.on(side, f"vine{n}", "leaf", 2.75 * s, 1.25 if s < 0 else 1.75, 1, 0.5, 5.25, 0.5)
            c.on(side, f"vine_tip{n}", "leaf", 3.25 * s, 1.75 if s < 0 else 1.25, 0.5, 0.5, 5.25, 0.5)
    c.corner("corner", (("point", 1.5, 0.75), ("point", 1, 1), ("point", 0.75, 0.75), ("leaf", 1, 0.5), ("leaf", 0.5, 0.5)), lean=0.125)
    return c.boxes


def design_balance():
    """Ivory on the wearer's right, onyx on the left like the armour. Gold rim, gold tips, and a small pair of scales
    on the front point: one pan over each half."""
    c = Circlet("balance")
    c.base()
    for side in c.SIDES:
        k = 1 if side == "front" else 0
        c.point(side, "mid", 0, (("point", 2.5, 0.5, 1), ("point", 1.5, 0.75, 1), ("point", 1, 0.75 + k, 0.75), ("gold", 1.25, 0.25, 1),
                                 ("gold", 0.5, 0.75, 0.5)))
        for n, s in (("a", -1), ("b", 1)):
            c.point(side, f"small{n}", 2.5 * s, (("point", 1, 0.5, 0.75), ("point", 0.5, 0.5, 0.5)))
            c.on(side, f"stud{n}", "gold", 2.75 * s, 1.25, 0.5, 0.5, 5.25, 0.5)
    c.on("front", "beam", "gold", 0, 5, 4, 0.25, 5.25, 0.5)
    for n, s in (("a", -1), ("b", 1)):
        c.on("front", f"chain{n}", "gold", 1.75 * s, 4.25, 0.25, 0.75, 5.125, 0.25)
        c.on("front", f"pan{n}", "gold", 1.75 * s, 4, 1.25, 0.25, 5.625, 1.25)
    c.corner("corner", (("point", 1.5, 0.75), ("point", 1, 1), ("gold", 1.25, 0.25), ("gold", 0.5, 0.75)))
    split = []
    for b in c.boxes:
        x, y, z = b.pos
        w, h, d = b.size
        if b.kind in ("bezel", "jewel", "table", "gold", "rope"):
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
 * Worn royal path crowns (Curios crown slot), a chased band with slender points and a cut stone in front. GENERATED by tools/item_art/build_royal_crowns.py (do not edit by hand). Texture 64 x 64 box UV at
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
