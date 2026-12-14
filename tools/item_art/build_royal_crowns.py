"""Royal path crowns (Void, Celestial, Living): one silhouette per path, worn (Curios crown slot) and as item.

Before: the three royal crowns were the king krone's block band in another colour (same posts, points and cap),
so a void, a celestial and a living crown only differed by tint. Now each path has its own outline:

  void       obsidian band, jagged shards that lean outward, tallest in front, magenta glowing tips, floating shard
  celestial  silver band with gold rims, a sunburst of gold rays (3-5-8-5-3 in front), sun disc with a sky gem
  living     bark band with moss, two antlers with tines at the sides, leaf points and a glowing life crystal

One source of truth: the box list below produces
  * src/main/java/.../client/RoyalCrownWornModel.java   (worn model, 64 x 64 box UV, density-2 texture)
  * textures/models/armor/<id>_worn.png + <id>_worn_glow.png (128 x 128; glow drawn additive, RenderType.eyes)
  * models/item/<id>.json only with --item-models (default: icons stay build_curio_crowns.py's royal form)

Groups named cap / orb / point_left / point_right are switched off by PathCrownCurioRenderer over path helms
(CrownFit), like the old crown parts.

Run:  python tools/item_art/build_royal_crowns.py [--repo <root>] [--sheet out.png]
"""
from __future__ import annotations

import argparse
import json
import math
import zlib
from pathlib import Path

from PIL import Image, ImageDraw

NS = "usless_mobs"
D = 2  # texels per model unit (texture 128 for a 64 UV grid)


def hx(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def ramp(*cols):
    return [hx(c) for c in cols]


# ------------------------------------------------------------------------------------------------ materials
# ramp: outline, dark, mid, light, highlight ; pattern decides tone offsets; glow: colour of glowing texels
MAT = {
    "obsidian": dict(ramp=ramp("0b0712", "1a1226", "2a1d3c", "3e2c58", "5a4480"), pat="shard"),
    "voidvel": dict(ramp=ramp("12061c", "240c38", "381454", "4e2070", "6a3090"), pat="cloth"),
    "voidglow": dict(ramp=ramp("4a0a5a", "9a24b0", "d03cdc", "f07cf6", "ffd0ff"), pat="flat", glow=True),
    "silver": dict(ramp=ramp("6a7a94", "c4d0de", "e8eef4", "f8fafc", "ffffff"), pat="brushed"),
    "gold": dict(ramp=ramp("7a4a06", "b07810", "e0a820", "f8d050", "fff4a8"), pat="hammer"),
    "skyvel": dict(ramp=ramp("0e2440", "163a64", "245690", "3a78b8", "58a0e0"), pat="cloth"),
    "skygem": dict(ramp=ramp("1a5a90", "3a9ad8", "7ad0ff", "bfefff", "ffffff"), pat="facet", glow=True),
    "sunglow": dict(ramp=ramp("b07810", "f0c040", "ffe890", "fff6c8", "ffffff"), pat="flat", glow=True),
    "bark": dict(ramp=ramp("1e120a", "3a2414", "5a3a20", "7a5430", "9a7044"), pat="grain"),
    "moss": dict(ramp=ramp("12280a", "234a14", "34681e", "4e8a2c", "70ac40"), pat="clump"),
    "leaf": dict(ramp=ramp("0e3010", "1e5a1c", "34862a", "54ae3c", "86d058"), pat="vein"),
    "lifegem": dict(ramp=ramp("064a24", "0e8a40", "17dd62", "7cf6a8", "dbffeb"), pat="facet", glow=True),
}


def _h(*v):
    return (zlib.crc32(repr(v).encode()) & 0xFFFF) / 65536.0


def pattern(pat, x, y, s):
    """Tone offset (in ramp steps, may be fractional) for texel x, y of a face (seed s)."""
    if pat == "shard":   # obsidian: 3x3 shard cells, lit top-left glint, dark crack
        cx, cy = (x + (y // 3) % 2) // 3, y // 3
        v = _h(cx, cy, s)
        if x % 3 == 0 and y % 3 == 0 and v > 0.75:
            return 1.5
        return -0.6 if v < 0.3 else (0.5 if v > 0.72 else 0.0)
    if pat == "cloth":
        return 0.5 if (x + y) % 4 == 0 else 0.0
    if pat == "brushed":
        L = 4 + int(_h(y, s) * 5)
        v = _h((x + int(_h(y, s, 2) * 7)) // L, y, s)
        return -0.5 if v < 0.25 else (0.5 if v > 0.8 else 0.0)
    if pat == "hammer":
        if _h(x, y, s, 5) > 0.96:
            return 1.5
        lx, ly = (x + (y // 3) % 2) % 3, y % 3
        return 0.6 if (lx, ly) == (0, 0) else (-0.6 if (lx, ly) == (2, 2) else 0.0)
    if pat == "grain":   # vertical bark fibres, broken
        v = _h(x, y // (3 + int(_h(x, s) * 4)), s)
        return -0.8 if x % 3 == 0 and v > 0.3 else (0.5 if v > 0.85 else 0.0)
    if pat == "clump":
        v = _h(x // 2, y // 2, s)
        return 0.6 if v > 0.7 else (-0.6 if v < 0.25 else 0.0)
    if pat == "vein":
        return 0.6 if x == y or x + y == 3 else 0.0
    if pat == "facet":
        u = (x + y) % 4
        return 1.0 if u == 0 else (-0.5 if u == 3 else 0.0)
    return 0.0


def tone(m, t):
    """Ramp colour at fractional index t (0 outline .. 4 highlight), stepped (no blending: pixel art)."""
    r = MAT[m]["ramp"]
    return r[max(0, min(4, int(round(t))))]


# --------------------------------------------------------------------------------------------------- boxes
# Box(name, group, (x, y, z) min corner in head space (y down, front -z, +x = wearer's left), (w, h, d),
#     material, glow_top: model units of the box top that glow, rot: (axis, degrees, pivot) or None,
#     band: paint the band look (rims) on the side faces)
class Box:
    def __init__(self, name, group, pos, size, mat, glow_top=0.0, rot=None, rim=None, cap_mat=None):
        self.name, self.group, self.pos, self.size, self.mat = name, group, pos, size, mat
        self.glow_top, self.rot, self.rim, self.cap_mat = glow_top, rot, rim, cap_mat
        self.uv = None


def band(mat, rim):
    return [Box("band_front", "crown", (-5, -9, -5), (10, 3, 1), mat, rim=rim),
            Box("band_back", "crown", (-5, -9, 4), (10, 3, 1), mat, rim=rim),
            Box("band_left", "crown", (4, -9, -4), (1, 3, 8), mat, rim=rim),
            Box("band_right", "crown", (-5, -9, -4), (1, 3, 8), mat, rim=rim)]


def mirror(boxes):
    """Copy every box to the other side (x -> -x), names _l -> _r, point_left -> point_right."""
    out = []
    for b in boxes:
        x, y, z = b.pos
        w, h, d = b.size
        rot = b.rot
        if rot:
            ax, deg, (px, py, pz) = rot
            rot = (ax, -deg if ax in ("z", "y") else deg, (-px, py, pz))
        g = {"point_left": "point_right"}.get(b.group, b.group)
        out.append(Box(b.name.replace("_l", "_r"), g, (-x - w, y, z), (w, h, d), b.mat, b.glow_top, rot, b.rim,
                       b.cap_mat))
    return boxes + out


def lean(x0, y_bottom, deg_axis, deg):
    return (deg_axis, deg, (x0, y_bottom, None))


def design_void():
    B = band("obsidian", rim="voidglow")
    # front: tall centre shard, flanking shards lean outward
    B += [Box("shard_front", "crown", (-1, -16, -5), (2, 7, 1), "obsidian", glow_top=1.5),
          Box("gem_front", "crown", (-1, -8.5, -5.5), (2, 2, 0.5), "voidglow", glow_top=2)]
    side = [Box("shard_front_l", "crown", (2, -13, -5), (1, 4, 1), "obsidian", glow_top=1,
                rot=("z", 22.5, (2.5, -9, -4.5))),
            Box("shard_corner_l", "crown", (4, -14, -5), (1, 5, 1), "obsidian", glow_top=1,
                rot=("z", 22.5, (4.5, -9, -4.5))),
            Box("shard_back_corner_l", "crown", (4, -12, 4), (1, 3, 1), "obsidian", glow_top=1,
                rot=("z", 22.5, (4.5, -9, 4.5))),
            Box("shard_back_l", "crown", (2, -11, 4), (1, 2, 1), "obsidian", glow_top=1),
            Box("point_l", "point_left", (4, -15, -1), (1, 6, 2), "obsidian", glow_top=1.5),
            Box("point_l_spur", "point_left", (4, -12, 1), (1, 3, 1), "obsidian", glow_top=1)]
    B += mirror(side)
    B += [Box("shard_back", "crown", (-1, -14, 4), (2, 5, 1), "obsidian", glow_top=1.5),
          Box("cap", "cap", (-4, -9.5, -4), (8, 1, 8), "voidvel"),
          Box("orb", "orb", (-1, -14, -1), (2, 3, 2), "voidglow", glow_top=3)]
    return B


def design_celestial():
    B = band("silver", rim="gold")
    # sunburst: heights 3-5-8-5-3 in front, 2-4-6-4-2 at the back
    B += [Box("ray_front", "crown", (-1, -17, -5), (2, 8, 1), "gold", glow_top=1.5),
          Box("sun_disc", "crown", (-2, -14, -6), (4, 4, 1), "gold"),
          Box("sun_gem", "crown", (-1, -13, -6.5), (2, 2, 0.5), "skygem", glow_top=2),
          Box("ray_back", "crown", (-1, -15, 4), (2, 6, 1), "gold", glow_top=1)]
    side = [Box("ray_front_l", "crown", (2, -14, -5), (1, 5, 1), "gold", glow_top=1),
            Box("ray_front_corner_l", "crown", (4, -12, -5), (1, 3, 1), "gold", glow_top=1,
                rot=("z", 22.5, (4.5, -9, -4.5))),
            Box("ray_back_l", "crown", (2, -13, 4), (1, 4, 1), "gold", glow_top=1),
            Box("ray_back_corner_l", "crown", (4, -11, 4), (1, 2, 1), "gold", glow_top=1,
                rot=("z", 22.5, (4.5, -9, 4.5))),
            Box("ray_side_front_l", "crown", (4, -12, -3), (1, 3, 1), "gold", glow_top=1),
            Box("ray_side_back_l", "crown", (4, -12, 2), (1, 3, 1), "gold", glow_top=1),
            Box("point_l", "point_left", (4, -15, -1), (1, 6, 2), "gold", glow_top=1.5),
            Box("gem_side_l", "point_left", (4.5, -11, -0.5), (1, 1, 1), "skygem", glow_top=1)]
    B += mirror(side)
    B += [Box("cap", "cap", (-4, -9.5, -4), (8, 1, 8), "skyvel"),
          Box("orb", "orb", (-1, -12, -1), (2, 2, 2), "sunglow", glow_top=2)]
    return B


def design_living():
    B = band("bark", rim=None)   # a moss rim on top made the band read as a grass block
    B += [Box("life_crystal", "crown", (-1, -14, -5.5), (2, 5, 1), "lifegem", glow_top=5),
          Box("crystal_root", "crown", (-2, -10, -5.5), (4, 1, 1), "bark"),
          Box("twig_back", "crown", (-1, -13, 4), (2, 4, 1), "bark"),
          Box("leaf_back", "crown", (-2, -15, 4), (4, 2, 1), "leaf")]
    side = [Box("leaf_front_l", "crown", (2, -12, -5), (2, 3, 1), "leaf",
                rot=("z", 22.5, (3, -9, -4.5))),
            Box("moss_l", "crown", (3, -9.5, -5.5), (2, 1, 2), "moss"),
            Box("twig_back_l", "crown", (2, -11, 4), (1, 2, 1), "bark"),
            # antler: beam, forward tine, upper back tine, leaf tuft at the tip
            Box("antler_l", "point_left", (4, -16, 0), (1, 7, 1), "bark"),
            Box("antler_tine_l", "point_left", (4, -13, -2), (1, 1, 2), "bark"),
            Box("antler_tine2_l", "point_left", (4, -15, 1), (1, 1, 2), "bark"),
            Box("antler_leaf_l", "point_left", (4, -18, -1), (1, 2, 3), "leaf")]
    B += mirror(side)
    B += [Box("cap", "cap", (-4, -9.5, -4), (8, 1, 8), "moss"),
          Box("orb", "orb", (-1, -12, -1), (2, 2, 2), "leaf")]
    return B


DESIGNS = {"royal_void_crown": design_void, "royal_celestial_crown": design_celestial,
           "royal_living_crown": design_living}


# ----------------------------------------------------------------------------------------------- UV packing
def uv_size(b):
    w, h, d = (math.ceil(v) for v in b.size)
    return 2 * d + 2 * w, d + h


def pack(boxes, grid=64):
    """Shelf packer in the 64 x 64 box-UV grid, largest first."""
    order = sorted(boxes, key=lambda b: -uv_size(b)[1] * 100 - uv_size(b)[0])
    x = y = row = 0
    for b in order:
        w, h = uv_size(b)
        if x + w > grid:
            x, y, row = 0, y + row, 0
        b.uv = (x, y)
        x += w
        row = max(row, h)
    if y + row > grid:
        raise ValueError(f"crown UVs overflow the 64 grid ({y + row})")


def face_rects(b):
    """Box UV rects (u, v, w, h) in model units, vanilla ModelPart layout."""
    u, v = b.uv
    w, h, d = (math.ceil(v_) for v_ in b.size)
    return {"up": (u + d, v, w, d), "down": (u + d + w, v, w, d),
            "west": (u, v + d, d, h),            # -x side
            "north": (u + d, v + d, w, h),       # front (-z)
            "east": (u + d + w, v + d, d, h),    # +x side
            "south": (u + 2 * d + w, v + d, w, h)}


# -------------------------------------------------------------------------------------------------- painting
def paint(boxes, seed):
    tex = Image.new("RGBA", (64 * D, 64 * D), (0, 0, 0, 0))
    glow = Image.new("RGBA", (64 * D, 64 * D), (0, 0, 0, 0))
    tp, gp = tex.load(), glow.load()
    for bi, b in enumerate(boxes):
        m = MAT[b.mat]
        rects = face_rects(b)
        gl = int(round(b.glow_top * D))
        for fname, (u, v, w, h) in rects.items():
            X0, Y0, W, H = u * D, v * D, w * D, h * D
            for j in range(H):
                for i in range(W):
                    s = (seed, bi, fname)
                    p = m["pat"]
                    if fname == "up":
                        t = 3.2 + pattern(p, i, j, s) * 0.6
                        is_glow = gl > 0
                    elif fname == "down":
                        t = 1.0
                        is_glow = False
                    else:
                        # vertical light falloff: lit top row, dark bottom row, outline on the last texel
                        f = j / max(1, H - 1)
                        t = 3.0 - 1.6 * f + pattern(p, i, j, s)
                        if j == 0:
                            t = 4
                        if j == H - 1:
                            t = 0.6
                        if i == 0 or i == W - 1:
                            t -= 0.5
                        is_glow = j < gl
                        if b.rim and (j < 1 or j >= H - 1):   # band: coloured rims top and bottom
                            rm = MAT[b.rim]
                            c = rm["ramp"][3 if j == 0 else 1]
                            tp[X0 + i, Y0 + j] = c + (255,)
                            if rm.get("glow"):
                                gp[X0 + i, Y0 + j] = c + (255,)
                            continue
                    if m.get("glow"):
                        is_glow = True
                    if is_glow and not m.get("glow"):
                        # glowing tip of an obsidian shard / gold ray: the path's glow colour, brighter to the top
                        gcol = {"obsidian": "voidglow", "gold": "sunglow", "bark": "lifegem"}.get(b.mat, "voidglow")
                        c = tone(gcol, 4 - 1.5 * (j / max(1, gl)) if fname != "up" else 4)
                        tp[X0 + i, Y0 + j] = c + (255,)
                        gp[X0 + i, Y0 + j] = c + (255,)
                        continue
                    c = tone(b.mat, t)
                    tp[X0 + i, Y0 + j] = c + (255,)
                    if is_glow:
                        gp[X0 + i, Y0 + j] = c + (255,)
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
 * Worn royal path crowns (Curios crown slot), one silhouette per path: void shards, celestial sunburst, living
 * antlers. GENERATED by tools/item_art/build_royal_crowns.py (do not edit by hand). Texture 64 x 64 box UV at
 * density 2 (textures/models/armor/&lt;id&gt;_worn.png, glow in &lt;id&gt;_worn_glow.png). The groups cap, orb,
 * point_left and point_right are children of the head so PathCrownCurioRenderer can hide them over path helms.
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
        PartDefinition cap = head.addOrReplaceChild("cap", CubeListBuilder.create(), PartPose.ZERO);
        PartDefinition orb = head.addOrReplaceChild("orb", CubeListBuilder.create(), PartPose.ZERO);
        PartDefinition pointLeft = head.addOrReplaceChild("point_left", CubeListBuilder.create(), PartPose.ZERO);
        PartDefinition pointRight = head.addOrReplaceChild("point_right", CubeListBuilder.create(), PartPose.ZERO);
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

GROUP_VAR = {"crown": "crown", "cap": "cap", "orb": "orb", "point_left": "pointLeft", "point_right": "pointRight"}


def f(v):
    return f"{v:.4g}F" if v != int(v) else f"{int(v)}.0F"


def java_case(boxes):
    lines = []
    for b in boxes:
        x, y, z = b.pos
        w, h, d = b.size
        u, v = b.uv
        if b.rot:
            ax, deg, (px, py, pz) = b.rot
            pz = pz if pz is not None else z + d / 2
            r = math.radians(deg)
            rx, ry, rz = (r if ax == "x" else 0, r if ax == "y" else 0, r if ax == "z" else 0)
            # ModelPart: +z rotation turns +x toward +y (down); positive lean = top moves outward to +x
            pose = f"PartPose.offsetAndRotation({f(px)}, {f(py)}, {f(pz)}, {f(rx)}, {f(ry)}, {f(-rz)})"
            ox, oy, oz = x - px, y - py, z - pz
        else:
            pose, ox, oy, oz = "PartPose.ZERO", x, y, z
        lines.append(f'                {GROUP_VAR[b.group]}.addOrReplaceChild("{b.name}", CubeListBuilder.create()'
                     f'.texOffs({u}, {v}).addBox({f(ox)}, {f(oy)}, {f(oz)}, {f(w)}, {f(h)}, {f(d)}), {pose});')
    return lines


def write_java(designs, path):
    out = [JAVA_HEAD]
    for i, (cid, boxes) in enumerate(designs.items()):
        out.append(f'            case "{cid}" -> {{\n' if i else f'            default -> {{\n')
        out.append("\n".join(java_case(boxes)) + "\n            }\n")
    out.append(JAVA_TAIL)
    path.write_text("".join(out), encoding="utf-8")


# ------------------------------------------------------------------------------------------- item model JSON
def to_json_point(x, y, z):
    """Head space (y down, front -z, +x = wearer's left) -> item space 0..16 (y up); crown centred."""
    return (8 - x, -y - 6 + 1.5, 8 + z)


def item_model(cid, boxes):
    els = []
    for b in boxes:
        x, y, z = b.pos
        w, h, d = b.size
        a = to_json_point(x + w, y + h, z)
        c = to_json_point(x, y, z + d)
        fr, to = [min(a[i], c[i]) for i in range(3)], [max(a[i], c[i]) for i in range(3)]
        rects = face_rects(b)
        faces = {}
        for name, jname in (("north", "north"), ("south", "south"), ("up", "up"), ("down", "down"),
                            ("east", "west"), ("west", "east")):
            u, v, rw, rh = rects[name]
            k = 16 / 64
            faces[jname] = {"uv": [round(u * k, 4), round(v * k, 4), round((u + rw) * k, 4), round((v + rh) * k, 4)],
                            "texture": "#main"}
        el = {"name": b.name, "from": [round(v, 4) for v in fr], "to": [round(v, 4) for v in to], "faces": faces}
        if b.rot:
            ax, deg, (px, py, pz) = b.rot
            pz = pz if pz is not None else z + d / 2
            o = to_json_point(px, py, pz)
            # x flips and y flips: a z rotation keeps its sense, an x rotation flips
            el["rotation"] = {"angle": deg if ax == "z" else -deg, "axis": ax, "origin": [round(v, 4) for v in o]}
        if MAT[b.mat].get("glow") or b.glow_top >= max(b.size[1], 1):
            el["shade"] = False
            el["forge_data"] = {"block_light": 15, "sky_light": 15}
        els.append(el)
    return {
        "credit": "Generated by tools/item_art/build_royal_crowns.py (same boxes as RoyalCrownWornModel)",
        "gui_light": "front",
        "textures": {"main": f"{NS}:models/armor/{cid}_worn", "particle": f"{NS}:item/{cid}"},
        "elements": els,
        "display": {
            "gui": {"rotation": [20, 200, 0], "translation": [0, -1, 0], "scale": [0.95, 0.95, 0.95]},
            "ground": {"translation": [0, 2, 0], "scale": [0.4, 0.4, 0.4]},
            "fixed": {"rotation": [0, 180, 0], "scale": [0.8, 0.8, 0.8]},
            "head": {"translation": [0, 14.5, 0], "scale": [1.0, 1.0, 1.0]},
            "thirdperson_righthand": {"rotation": [75, 45, 0], "translation": [0, 2.5, 0], "scale": [0.5, 0.5, 0.5]},
            "thirdperson_lefthand": {"rotation": [75, -45, 0], "translation": [0, 2.5, 0], "scale": [0.5, 0.5, 0.5]},
            "firstperson_righthand": {"rotation": [0, 45, 0], "translation": [0, 1.5, 0], "scale": [0.6, 0.6, 0.6]},
            "firstperson_lefthand": {"rotation": [0, -45, 0], "translation": [0, 1.5, 0], "scale": [0.6, 0.6, 0.6]},
        },
    }


# --------------------------------------------------------------------------------------------- preview sheet
def preview(cid, boxes, tex, size=360, yaw=-30, pitch=18):
    """Painter's-algorithm preview of the textured boxes (front three-quarter), for a quick look offline."""
    img = Image.new("RGBA", (size, size), (139, 139, 139, 255))
    dr = ImageDraw.Draw(img)
    cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))

    def rot(p, b):
        if not b.rot:
            return p
        ax, deg, (px, py, pz) = b.rot
        pz = pz if pz is not None else b.pos[2] + b.size[2] / 2
        q = [p[0] - px, p[1] - py, p[2] - pz]
        r = math.radians(deg)
        if ax == "z":   # positive = top leans to +x (y is down)
            q = [q[0] * math.cos(r) - q[1] * math.sin(r), q[0] * math.sin(r) + q[1] * math.cos(r), q[2]]
        return (q[0] + px, q[1] + py, q[2] + pz)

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
        P = lambda a, bb, c: rot((x + a * w, y + bb * h, z + c * d), b)  # noqa: E731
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
            col = tex.getpixel((int((u + rw / 2) * D), int((v + rh / 2) * D)))
            # sample several texels: draw the face as a small grid so patterns show
            n, m = max(1, int(rw * D)), max(1, int(rh * D))
            for j in range(m):
                for i in range(n):
                    def L(a, c):
                        top = [pp[0][k] + (pp[1][k] - pp[0][k]) * a for k in range(2)]
                        bot = [pp[3][k] + (pp[2][k] - pp[3][k]) * a for k in range(2)]
                        return tuple(top[k] + (bot[k] - top[k]) * c for k in range(2))
                    col = tex.getpixel((min(127, int(u * D) + i), min(127, int(v * D) + j)))
                    sh = {"up": 1.0, "north": 0.85, "south": 0.85, "east": 0.7, "west": 0.7}[name]
                    col = tuple(int(c * sh) for c in col[:3]) + (255,)
                    quads.append((sum(p[2] for p in pp) / 4, [L(i / n, j / m), L((i + 1) / n, j / m),
                                                              L((i + 1) / n, (j + 1) / m), L(i / n, (j + 1) / m)], col))
    for _, poly, col in sorted(quads, key=lambda q: -q[0]):
        dr.polygon(poly, fill=col)
    return img


def build():
    designs = {}
    for cid, fn in DESIGNS.items():
        boxes = fn()
        pack(boxes)
        designs[cid] = boxes
    return designs


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--repo", type=Path, help="write into this repo root (src/main/...)")
    ap.add_argument("--item-models", action="store_true", help="also write item models from the same boxes")
    ap.add_argument("--sheet", type=Path, help="offline preview sheet png")
    a = ap.parse_args(argv)
    designs = build()
    sheets = []
    for k, (cid, boxes) in enumerate(designs.items()):
        tex, glow = paint(boxes, seed=k)
        cols = len({c for c in tex.get_flattened_data() if c[3]}) if hasattr(tex, 'get_flattened_data') else len({c for c in tex.getdata() if c[3]})
        print(f"{cid}: {len(boxes)} boxes, {cols} colours")
        if a.repo:
            res = a.repo / "src/main/resources/assets" / NS
            tex.save(res / f"textures/models/armor/{cid}_worn.png")
            glow.save(res / f"textures/models/armor/{cid}_worn_glow.png")
            if a.item_models:   # off by default: the 16 px icons stay build_curio_crowns.py's royal form
                (res / f"models/item/{cid}.json").write_text(json.dumps(item_model(cid, boxes), indent=1) + "\n")
        if a.sheet:
            sheets += [preview(cid, boxes, tex, yaw=y) for y in (-30, 30, 160)]
    if a.repo:
        write_java(designs, a.repo / "src/main/java/com/Momik/usless_mobs/client/RoyalCrownWornModel.java")
    if a.sheet:
        W = Image.new("RGBA", (360 * 3, 360 * len(designs)))
        for i, s in enumerate(sheets):
            W.paste(s, ((i % 3) * 360, (i // 3) * 360))
        W.save(a.sheet)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
