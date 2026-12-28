"""Worn crowns and the king's crown items: every crown built from boxes and painted by crown_art.py.

  king_slime_krone, netherite_kings_krone   the King Slime's own crown, helmet slot
  royal_*_crown                             the path crowns, Curios slot (balance also worn as true_crown)

All six share the shape crown_art.crown_parts() and differ in metal, inlay and stone (crown_art.THEMES).

One source of truth: the box lists below produce
  * client/KingCrownWornModel.java and client/RoyalCrownWornModel.java   (worn models, 64 x 64 box UV)
  * textures/models/armor/<id>_worn.png (1024 x 1024, sixteen texels per unit) and <id>_worn_glow.png
  * models/item + textures/item of king_slime_krone and netherite_kings_krone
The icons of the path crowns stay with tools/armor_graphics/build_curio_crowns.py.

Run:  python tools/item_art/build_royal_crowns.py [--repo <root>] [--sheet out.png]
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parent))
import crown_art  # noqa: E402

NS = "usless_mobs"
D = crown_art.D  # texels per model unit (texture 1024 for a 64 UV grid)
BASE = -5.0  # head height (y down) of the foot of every crown: the band sits on the brow


class Box:
    """One part of the crown in head space: y down, front -z, +x = the wearer's left."""

    def __init__(self, part, theme, base=BASE):
        x, y, z = part.pos
        self.part, self.name, self.theme = part, part.name, theme
        self.pos, self.size = (x, base - y - part.size[1], z), part.size
        self.yaw, self.pivot = part.yaw, part.pivot
        self.uv = None


def crown(theme, base=BASE):
    return [Box(p, theme, base) for p in crown_art.crown_parts()]


DESIGNS = {"royal_void_crown": "void", "royal_celestial_crown": "celestial", "royal_living_crown": "living", "royal_balance_crown": "balance"}
KINGS = {"king_slime_krone": "gold", "netherite_kings_krone": "netherite"}


# ----------------------------------------------------------------------------------------------- UV packing
GAP = .25  # units between two boxes: the worn textures are smoothed (client/WornArmorTexture.java)


def uv_size(b):
    w, h, d = b.size                                    # vanilla reads fractional sizes texel-exactly
    return math.ceil(2 * d + 2 * w + GAP), math.ceil(d + h + GAP)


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


def _spread(tex, covered):
    """Let the colours run into the empty texels: the worn crowns are filtered, and no edge may pick up black."""
    near = ndimage.distance_transform_edt(~covered, return_distances=False, return_indices=True)
    return tex[tuple(near)]


def paint(boxes, scale=1):
    """(texture, glow) of a crown. scale 2 = half as fine, for the items: they share one atlas with everything else."""
    tex, glow = np.zeros((64 * D, 64 * D, 3), np.uint8), np.zeros((64 * D, 64 * D, 3), np.uint8)
    covered = np.zeros((64 * D, 64 * D), bool)
    for b in boxes:
        shines = b.part.kind in crown_art.THEMES[b.theme].get("glow", ())
        for fname, (u, v, _, _) in face_rects(b).items():
            x, y = round(u * D), round(v * D)
            face = crown_art.paint(b.part, SIDE[fname], b.theme)
            at = np.s_[y:y + face.shape[0], x:x + face.shape[1]]
            tex[at], covered[at] = face, True
            if shines:                                  # drawn additively on top: less than half keeps the cut visible
                glow[at] = face * 0.32
        if b.part.kind in ("blade", "splinter"):        # the steps of a point are flat: their tops and undersides carry
            u, v = (round(c * D) for c in b.uv)         # on the colours below them, darker, as the game lights
            # every top brighter than the sides: else a line shows at each step
            w, _, d = (round(c * D) for c in b.size)
            for sheet in (tex, glow) if shines else (tex,):
                sheet[v:v + d, u + d:u + d + 2 * w] = sheet[v + d, u + d:u + d + 2 * w] * .55
    tex = Image.fromarray(_spread(tex, covered))
    if scale > 1:
        tex = tex.reduce(scale)
    return tex.convert("RGBA"), Image.fromarray(glow)


def halo(n=64):
    """The light client/CrownLight.java sets on the crystals: a round halo, beside it a star with four long rays."""
    y, x = np.mgrid[:n, :n] / (n - 1) * 2 - 1
    r = np.hypot(x, y)
    fade = np.clip(1 - r, 0, 1) ** 2
    round_ = (.55 * np.exp(-(r / .16) ** 2) + .45 * np.exp(-r / .22)) * np.sqrt(fade)
    rays = np.exp(-(abs(x) / .03) - abs(y) / .3) + np.exp(-(abs(y) / .03) - abs(x) / .3)
    star = np.clip(rays + .9 * np.exp(-(r / .1) ** 2), 0, 1) * fade ** .5
    return Image.fromarray(np.uint8(np.hstack([round_, star]) * 255)).convert("RGB")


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
 * Worn royal path crowns (Curios crown slot), one shape for all paths, the texture makes the difference. GENERATED by tools/item_art/build_royal_crowns.py (do not edit by hand). Texture 64 x 64 box UV at
 * density 16 (textures/models/armor/&lt;id&gt;_worn.png, glow in &lt;id&gt;_worn_glow.png). All boxes are in the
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

def f(v):
    return f"{v:.6g}F" if v != int(v) else f"{int(v)}.0F"


def java_box(b):
    """texOffs(..).addBox(..), PartPose of one box; a turned box hangs on its upright axis."""
    (x, y, z), (w, h, d), (u, v) = b.pos, b.size, b.uv
    pose = "PartPose.ZERO"
    if b.yaw:
        x, z = x - b.pivot[0], z - b.pivot[1]
        pose = f"PartPose.offsetAndRotation({f(b.pivot[0])}, 0.0F, {f(b.pivot[1])}, 0.0F, {f(round(math.radians(b.yaw), 6))}, 0.0F)"
    return f"CubeListBuilder.create().texOffs({u}, {v}).addBox({f(x)}, {f(y)}, {f(z)}, {f(w)}, {f(h)}, {f(d)}), {pose}"


def write_java(designs, path):
    out = [JAVA_HEAD]
    for i, (cid, boxes) in enumerate(designs.items()):
        out.append(f'            case "{cid}" -> {{\n' if i else '            default -> {\n')
        out += [f'                crown.addOrReplaceChild("{b.name}", {java_box(b)});\n' for b in boxes] + ["            }\n"]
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
        body.append(f'        root.getChild("head").addOrReplaceChild("{b.name}", {java_box(b)});\n')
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
            faces[jname] = {"uv": [round(c, 5) for c in uv], "texture": "#main"}
        els.append({"name": b.name, "from": lo, "to": hi, "faces": faces})
        if b.yaw:                                       # item space is head space turned over the front axis
            els[-1]["rotation"] = {"origin": [q(-b.pivot[0]), 0, q(b.pivot[1])], "axis": "y", "angle": -b.yaw}
    return {
        "credit": "Generated by tools/item_art/build_royal_crowns.py from the King Slime's own crown",
        "gui_light": "front",                           # the icon is seen straight from the front
        "textures": {"main": f"{NS}:item/{cid}", "particle": f"{NS}:item/{cid}"},
        "elements": els,
        "display": {
            "gui": {"rotation": [12, 180, 0], "translation": [0, 3.25, 0], "scale": [1.1, 1.1, 1.1]},
            "ground": {"translation": [0, 3, 0], "scale": [0.4, 0.4, 0.4]},
            "fixed": {"rotation": [0, 180, 0], "translation": [0, 2.5, 0], "scale": [0.85, 0.85, 0.85]},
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
        ca, sa = math.cos(math.radians(b.yaw)), math.sin(math.radians(b.yaw))

        def P(a, bb, c):
            dx, dz = x + a * w - b.pivot[0], z + c * d - b.pivot[1]
            return b.pivot[0] + dx * ca + dz * sa, y + bb * h, b.pivot[1] - dx * sa + dz * ca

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
    designs = {cid: crown(theme) for cid, theme in {**DESIGNS, **KINGS}.items()}
    for boxes in designs.values():
        pack(boxes)
    return designs


def build_items():
    """The king's crown as an item: the same crown, seen from the front in the inventory."""
    items = {cid: crown(theme, base=-0.5) for cid, theme in KINGS.items()}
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
        print(f"{cid}: {len(boxes)} boxes, {tex.width} px")
        if a.repo:
            res = a.repo / "src/main/resources/assets" / NS
            tex.save(res / f"textures/models/armor/{cid}_worn.png")
            glow.save(res / f"textures/models/armor/{cid}_worn_glow.png")
        if a.sheet:
            sheets += [preview(cid, boxes, tex, yaw=y) for y in (-30, 30, 160)]
    if a.repo:
        java = a.repo / "src/main/java/com/Momik/usless_mobs/client"
        write_java({cid: designs[cid] for cid in DESIGNS}, java / "RoyalCrownWornModel.java")
        write_king_java(designs["king_slime_krone"], java / "KingCrownWornModel.java")
        (res / "textures/misc").mkdir(exist_ok=True)
        halo().save(res / "textures/misc/crown_halo.png")
        items = build_items()
        for cid, boxes in items.items():
            paint(boxes, scale=2)[0].save(res / f"textures/item/{cid}.png")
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
