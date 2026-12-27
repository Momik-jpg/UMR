"""Builds the worn True Path armour and the Armor of Balance: Java model and painted atlases from one description.

    worn_materials.py   how steel, leather, leaves, feathers ... are painted
    worn_smith.py       the kit: boxes on the bones, contact shadow, hidden faces
    worn_sets.py        what the four sets look like
    this file           atlas layout, Java source, command line

Run from the repo root: python tools/armor_graphics/build_true_path_worn.py [--check]
"""
from __future__ import annotations

import argparse
import io
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import worn_sets  # noqa: E402
import worn_smith  # noqa: E402
from worn_materials import DENSITY  # noqa: E402
from worn_smith import Cube  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
JAVA_PATH = REPO_ROOT / "src/main/java/com/Momik/usless_mobs/client/WornTruePathArmorModel.java"
ARMOR_DIR = REPO_ROOT / "src/main/resources/assets/usless_mobs/textures/models/armor"
TEX_W, TEX_H = 256, 64                  # UV size of the Java model; the PNG has DENSITY texels per unit
RESERVED = (0, 0, 64, 32)               # sampled by the invisible vanilla cubes, stays empty
CELLS = 4                               # packing grid per unit
BLEED = 3                               # texels of its own colour round every face
GLOW_SHARE = 2                          # the glow masks are painted that much coarser than the armour

SLOT_METHOD = {  # method names kept stable for the Java callers and contracts
    ("void", "HELMET"): "addVoidHelmetDetails", ("void", "CHESTPLATE"): "addVoidCrystalKnightDetails",
    ("void", "LEGGINGS"): "addVoidLegDetails", ("void", "BOOTS"): "addVoidBootDetails",
    ("celestial", "HELMET"): "addCelestialHelmetDetails", ("celestial", "CHESTPLATE"): "addCelestialChestDetails",
    ("celestial", "LEGGINGS"): "addCelestialLegDetails", ("celestial", "BOOTS"): "addCelestialBootDetails",
    ("living", "HELMET"): "addLivingHelmetDetails", ("living", "CHESTPLATE"): "addLivingChestDetails",
    ("living", "LEGGINGS"): "addLivingLegDetails", ("living", "BOOTS"): "addLivingBootDetails",
    ("balance", "HELMET"): "addBalanceHelmetDetails", ("balance", "CHESTPLATE"): "addBalanceChestDetails",
    ("balance", "LEGGINGS"): "addBalanceLegDetails", ("balance", "BOOTS"): "addBalanceBootDetails",
    ("balance", "CROWN"): "addBalancedCrown",
}
LAYER_OF_SLOT = {"HELMET": 1, "CHESTPLATE": 1, "BOOTS": 1, "CROWN": 1, "LEGGINGS": 2}


# ----------------------------------------------------------------------------------------- atlas
def face_rects(u: float, v: float, w: float, h: float, d: float) -> dict[str, tuple[float, float, float, float]]:
    """Vanilla ModelPart.Cube UV rectangles (x, y, width, height)."""
    return {
        "up": (u + d, v, w, d),
        "down": (u + d + w, v, w, d),
        "west": (u, v + d, d, h),
        "north": (u + d, v + d, w, h),
        "east": (u + d + w, v + d, d, h),
        "south": (u + 2 * d + w, v + d, w, h),
    }


def visible_rects(c: Cube) -> dict[str, tuple[int, int, int, int]]:
    """Atlas rectangles of the painted faces of a placed box, in texels."""
    return {f: tuple(round(q * DENSITY) for q in r) for f, r in face_rects(*c.tex, *c.dims).items() if f in c.skin}


def pack(cubes: list[Cube]) -> None:
    """First fit, tallest first. Only painted faces take up room, so a leaf needs no more than its one face."""
    used = np.zeros((TEX_H * CELLS, TEX_W * CELLS), bool)
    x, y, w, h = (q * CELLS for q in RESERVED)
    used[y:y + h, x:x + w] = True
    for c in sorted(cubes, key=lambda c: (-c.dims[1] - c.dims[2], -c.dims[0] - c.dims[2], c.name)):
        if not c.skin:
            c.tex = (0, 0)
            continue
        w, h, d = c.dims
        rows, cols = TEX_H - math.ceil(d + h) + 1, TEX_W - math.ceil(2 * (w + d)) + 1
        full = np.zeros((TEX_H * CELLS + 1, TEX_W * CELLS + 1), np.int32)
        full[1:, 1:] = used.cumsum(0).cumsum(1)
        rects = []
        for f, (fx, fy, fw, fh) in face_rects(0, 0, w, h, d).items():
            if f in c.skin:
                rects.append((math.floor(fx * CELLS + 0.01), math.floor(fy * CELLS + 0.01),
                              math.ceil((fx + fw) * CELLS - 0.01) + 1, math.ceil((fy + fh) * CELLS - 0.01) + 1))
        ys, xs = np.arange(rows)[:, None] * CELLS, np.arange(cols)[None] * CELLS
        taken = np.zeros((rows, cols), np.int64)
        for x0, y0, x1, y1 in rects:
            a, b = np.minimum(ys + y1, TEX_H * CELLS), np.minimum(xs + x1, TEX_W * CELLS)
            taken += full[a, b] - full[ys + y0, b] - full[a, xs + x0] + full[ys + y0, xs + x0]
        free = np.flatnonzero(taken.ravel() == 0)
        if not len(free):
            raise ValueError(f"atlas full: cannot place {c.name}")
        v, u = divmod(int(free[0]), cols)
        c.tex = (u, v)
        for x0, y0, x1, y1 in rects:
            used[v * CELLS + y0:v * CELLS + y1, u * CELLS + x0:u * CELLS + x1] = True


def bleed(a: np.ndarray) -> None:
    """Colour under the transparent texels round everything painted (their alpha stays 0). The game smooths the texture,
    and without it every edge would fade to black."""
    taken = a[..., 3] > 0
    for _ in range(BLEED):
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            near, there = np.roll(a[..., :3], (dy, dx), (0, 1)), np.roll(taken, (dy, dx), (0, 1))
            new = there & ~taken
            a[new, :3] = near[new]
            taken |= new


# ----------------------------------------------------------------------------------------- build
@dataclass
class Build:
    slots: dict[str, dict[str, list[Cube]]]  # set -> slot -> cubes (with tex assigned)
    textures: dict[str, Image.Image]  # file name -> image
    wing_poses: dict[str, tuple]


def build_set(set_name: str):
    worn_sets.WING_POSES.clear()
    cubes = worn_sets.SETS[set_name]().cubes
    if set_name == "balance":
        cubes += worn_sets.crown().cubes
    worn_smith.drop_hidden(cubes)
    cubes = [c for c in cubes if c.skin]
    textures: dict[str, Image.Image] = {}
    for layer in (1, 2):
        mine = [c for c in cubes if LAYER_OF_SLOT[c.slot] == layer]
        pack(mine)
        img = np.zeros((TEX_H * DENSITY, TEX_W * DENSITY, 4), np.uint8)
        shine = np.zeros((*img.shape[:2], 3))
        for c, face, colour, glow in worn_smith.paint(mine):
            x, y, w, h = visible_rects(c)[face]
            img[y:y + h, x:x + w] = colour
            if glow is not None:
                shine[y:y + h, x:x + w] = glow
        bleed(img)
        textures[f"true_{set_name}_layer_{layer}.png"] = Image.fromarray(img, "RGBA")
        if shine.any():
            n = GLOW_SHARE
            shine = shine.reshape(img.shape[0] // n, n, img.shape[1] // n, n, 3).mean((1, 3))
            shine = np.round(shine).astype(np.uint8)
            alpha = np.where(shine.any(-1), 255, 0).astype(np.uint8)
            textures[f"true_{set_name}_layer_{layer}_glow.png"] = Image.fromarray(np.dstack([shine, alpha]), "RGBA")
    slots: dict[str, list[Cube]] = {}
    for c in cubes:
        c.skin = {f: None for f in worn_smith.FACES if f in c.skin}      # painted; the materials are not needed any more
        slots.setdefault(c.slot, []).append(c)
    names = [c.name for c in cubes]
    twice = {n for n in names if names.count(n) > 1}
    if twice:
        raise ValueError(f"duplicate parts in {set_name}: {sorted(twice)}")
    return slots, textures, dict(worn_sets.WING_POSES)


def build() -> Build:
    with ProcessPoolExecutor() as pool:
        done = dict(zip(worn_sets.SETS, pool.map(build_set, worn_sets.SETS)))
    textures = {name: img for _, t, _ in done.values() for name, img in t.items()}
    # The True Void chestplate keeps its own file name in TruePathArmorItem; it is the same atlas.
    for end in ("", "_glow"):
        textures[f"true_void_chestplate_layer_1{end}.png"] = textures[f"true_void_layer_1{end}.png"].copy()
    return Build({n: s for n, (s, _, _) in done.items()}, textures, {k: v for _, _, w in done.values() for k, v in w.items()})


# ----------------------------------------------------------------------------------------- java
def jf(v: float) -> str:
    s = f"{v:.6f}".rstrip("0").rstrip(".")
    if s in ("-0", ""):
        s = "0"
    return s + "F"


def java_cube(c: Cube) -> str:
    x, y, z, w, h, d = c.box
    ox, oy, oz = c.offset
    if any(c.rot):
        pose = "PartPose.offsetAndRotation(" + ", ".join(jf(a) for a in (ox, oy, oz, *c.rot)) + ")"
    else:
        x, y, z, pose = x + ox, y + oy, z + oz, "PartPose.ZERO"
    args = ", ".join(jf(a) for a in (x, y, z, w, h, d))
    shown = "".join(f[0] for f in ("north", "south", "west", "east", "up", "down") if f in c.skin)
    return (f'        root.getChild("{c.bone}").addOrReplaceChild("{c.name}",\n'
            f"                CubeListBuilder.create().texOffs({c.tex[0]}, {c.tex[1]})"
            f'.addBox({args}, faces("{shown}")),\n'
            f"                {pose});\n")


def java_names(names) -> str:
    return "".join(f'            "{n}",\n' for n in names)


def java_source(b: Build) -> str:
    out = [JAVA_HEAD]
    every = [c for slots in b.slots.values() for cubes in slots.values() for c in cubes]
    out.append("    /** Parts that stand on top of a helmet; they make room while a crown is worn over it. */\n")
    out.append("    private static final String[] CREST_PARTS = {\n" + java_names(c.name for c in every if c.crest) + "    };\n")
    out.append("    /** Swinging parts of the cloaks: hanging from the shoulders, and hanging from those. */\n")
    out.append("    private static final String[][] CLOAK_PARTS = {\n"
               + "".join("        {\n" + java_names(c.name for c in every if c.hang == ("cloak", i)) + "        },\n" for i in (0, 1)) + "    };\n")
    out.append(f"    private static final float[] CLOAK_JOINTS = {{{', '.join(jf(v) for v in worn_sets.CLOAK_JOINTS)}}};\n")
    out.append(f"    private static final float CLOAK_BACK = {jf(worn_sets.CLOAK_BACK)};\n")
    out.append("    /** Wing parts without _right/_left, and for the right one: x, y, z turn folded, then the same three open. */\n")
    out.append("    private static final String[] WING_PARTS = {\n" + java_names(b.wing_poses) + "    };\n")
    out.append("    private static final float[][] WING_POSES = {\n"
               + "".join("            {" + ", ".join(jf(v) for v in (*f, *o)) + "},\n" for f, o in b.wing_poses.values()) + "    };\n\n")
    for (set_name, slot), method in SLOT_METHOD.items():
        out.append(f"    private static void {method}(PartDefinition root) {{\n")
        for c in b.slots[set_name][slot]:
            out.append(java_cube(c))
        out.append("    }\n\n")
    out[-1] = "    }\n"
    out.append("}\n")
    return "".join(out)


JAVA_HEAD = '''package com.Momik.usless_mobs.client;

import com.Momik.usless_mobs.item.TruePathArmorItem;
import java.util.EnumSet;
import java.util.Set;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.model.geom.PartPose;
import net.minecraft.client.model.geom.builders.CubeDeformation;
import net.minecraft.client.model.geom.builders.CubeListBuilder;
import net.minecraft.client.model.geom.builders.LayerDefinition;
import net.minecraft.client.model.geom.builders.MeshDefinition;
import net.minecraft.client.model.geom.builders.PartDefinition;
import net.minecraft.core.Direction;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ArmorItem;

/**
 * Worn model of the True Path armour, the Armor of Balance and the worn balanced crown.
 *
 * <p>GENERATED by {@code tools/armor_graphics/build_true_path_worn.py} together with the matching
 * {@code textures/models/armor/true_*_layer_*.png} atlases. Do not edit by hand: change the spec there and
 * rerun the script, otherwise cubes and painted atlas areas drift apart.
 *
 * <p>The vanilla humanoid cubes stay (HumanoidModel needs the parts) but are not inflated and sample the
 * transparent 64 x 32 corner of each atlas, so only the named cuboids below are visible. Every cuboid is a
 * child of the bone it follows, so arm and leg pieces swing with the limbs.
 */
public class WornTruePathArmorModel extends HumanoidModel<LivingEntity> {
    private WornTruePathArmorModel(ModelPart root) {
        super(root);
    }

    public static WornTruePathArmorModel create(TruePathArmorItem.Path path, ArmorItem.Type type) {
        WornArmorTexture.register(path.key, type);
        MeshDefinition mesh = HumanoidModel.createMesh(new CubeDeformation(0.0F), 0.0F);
        PartDefinition root = mesh.getRoot();
        if (path == TruePathArmorItem.Path.VOID) {
            if (type == ArmorItem.Type.HELMET) {
                addVoidHelmetDetails(root);
            } else if (type == ArmorItem.Type.CHESTPLATE) {
                addVoidCrystalKnightDetails(root);
            } else if (type == ArmorItem.Type.LEGGINGS) {
                addVoidLegDetails(root);
            } else {
                addVoidBootDetails(root);
            }
        } else if (path == TruePathArmorItem.Path.CELESTIAL) {
            if (type == ArmorItem.Type.HELMET) {
                addCelestialHelmetDetails(root);
            } else if (type == ArmorItem.Type.CHESTPLATE) {
                addCelestialChestDetails(root);
            } else if (type == ArmorItem.Type.LEGGINGS) {
                addCelestialLegDetails(root);
            } else {
                addCelestialBootDetails(root);
            }
        } else {
            if (type == ArmorItem.Type.HELMET) {
                addLivingHelmetDetails(root);
            } else if (type == ArmorItem.Type.CHESTPLATE) {
                addLivingChestDetails(root);
            } else if (type == ArmorItem.Type.LEGGINGS) {
                addLivingLegDetails(root);
            } else {
                addLivingBootDetails(root);
            }
        }
        return new WornTruePathArmorModel(LayerDefinition.create(mesh, 256, 64).bakeRoot());
    }

    public static WornTruePathArmorModel createBalancedCrown() {
        MeshDefinition mesh = HumanoidModel.createMesh(new CubeDeformation(0.0F), 0.0F);
        PartDefinition root = mesh.getRoot();
        addBalancedCrown(root);
        return new WornTruePathArmorModel(LayerDefinition.create(mesh, 256, 64).bakeRoot());
    }

    public static WornTruePathArmorModel createBalanced(ArmorItem.Type type) {
        WornArmorTexture.register("true_balance", type);
        MeshDefinition mesh = HumanoidModel.createMesh(new CubeDeformation(0.0F), 0.0F);
        PartDefinition root = mesh.getRoot();
        if (type == ArmorItem.Type.HELMET) {
            addBalanceHelmetDetails(root);
        } else if (type == ArmorItem.Type.CHESTPLATE) {
            addBalanceChestDetails(root);
        } else if (type == ArmorItem.Type.LEGGINGS) {
            addBalanceLegDetails(root);
        } else {
            addBalanceBootDetails(root);
        }
        return new WornTruePathArmorModel(LayerDefinition.create(mesh, 256, 64).bakeRoot());
    }

    public static void showForType(HumanoidModel<?> model, ArmorItem.Type type) {
        model.setAllVisible(false);
        switch (type) {
            case HELMET -> {
                model.head.visible = true;
                model.hat.visible = true;
            }
            case CHESTPLATE -> {
                model.body.visible = true;
                model.rightArm.visible = true;
                model.leftArm.visible = true;
            }
            case LEGGINGS -> {
                model.body.visible = true;
                model.rightLeg.visible = true;
                model.leftLeg.visible = true;
            }
            case BOOTS -> {
                model.rightLeg.visible = true;
                model.leftLeg.visible = true;
            }
        }
    }

    /** What depends on the wearer: the helmet's own crest (hidden under a crown), wings and cloak. Call after showForType. */
    public static void showCrest(HumanoidModel<?> model, ArmorItem.Type type, LivingEntity wearer) {
        if (type == ArmorItem.Type.CHESTPLATE) {
            poseWings(model, WornWings.openness(wearer));
            poseCloak(model, wearer);
        }
        if (type != ArmorItem.Type.HELMET) {
            return;
        }
        boolean crest = !WornCrowns.isCrowned(wearer);
        for (String part : CREST_PARTS) {
            if (model.head.hasChild(part)) {
                model.head.getChild(part).visible = crest;
            }
        }
    }

    /** Turns the wings between folded on the back (0) and spread for gliding (1). Does nothing on sets without wings. */
    private static void poseWings(HumanoidModel<?> model, float open) {
        for (int i = 0; i < WING_PARTS.length; i++) {
            if (!model.body.hasChild(WING_PARTS[i] + "_right")) {
                continue;
            }
            float[] pose = WING_POSES[i];
            float x = Mth.lerp(open, pose[0], pose[3]);
            float y = Mth.lerp(open, pose[1], pose[4]);
            float angle = Mth.lerp(open, pose[2], pose[5]);
            ModelPart right = model.body.getChild(WING_PARTS[i] + "_right");
            ModelPart left = model.body.getChild(WING_PARTS[i] + "_left");
            right.x = x;
            left.x = -x;
            right.y = left.y = y;
            right.zRot = angle;
            left.zRot = -angle;
        }
    }

    /** Lets the cloak swing: away from the legs while walking, up while falling, close to the back while sneaking. */
    private static void poseCloak(HumanoidModel<?> model, LivingEntity wearer) {
        float frame = Minecraft.getInstance().getFrameTime();
        float time = wearer.tickCount + frame;
        float walk = Math.min(1.0F, wearer.walkAnimation.speed(frame));
        boolean falling = !wearer.onGround() && !wearer.isFallFlying() && !wearer.isInWater();
        float fall = falling ? Mth.clamp((float) -wearer.getDeltaMovement().y - 0.1F, 0.0F, 1.0F) : 0.0F;
        float upper = 0.09F + walk * 0.55F + fall * 1.1F - (model.crouching ? 0.05F : 0.0F)
                + Mth.sin(time * 0.07F) * (0.02F + walk * 0.05F);
        float lower = 0.05F + walk * 0.12F + Mth.sin(time * 0.07F + 1.3F) * (0.025F + walk * 0.05F);
        for (int i = 0; i < CLOAK_PARTS.length; i++) {
            for (String name : CLOAK_PARTS[i]) {
                if (!model.body.hasChild(name)) {
                    break;   // this suit has no cloak, or another one
                }
                ModelPart part = model.body.getChild(name);
                PartPose rest = part.getInitialPose();
                float y = rest.y;
                float z = rest.z;
                float turn = 0.0F;
                for (int joint = i; joint >= 0; joint--) {
                    float angle = joint == 0 ? upper : lower;
                    float dy = y - CLOAK_JOINTS[joint];
                    float dz = z - CLOAK_BACK;
                    y = CLOAK_JOINTS[joint] + dy * Mth.cos(angle) - dz * Mth.sin(angle);
                    z = CLOAK_BACK + dy * Mth.sin(angle) + dz * Mth.cos(angle);
                    turn += angle;
                }
                part.y = y;
                part.z = z;
                part.xRot = rest.xRot + turn;
            }
        }
    }

    /** Visible faces of a box, by their first letter as the wearer sees them: n is the front, u the upper side. */
    private static Set<Direction> faces(String letters) {
        Set<Direction> out = EnumSet.noneOf(Direction.class);
        for (char letter : letters.toCharArray()) {
            out.add(switch (letter) {
                case 'n' -> Direction.NORTH;
                case 's' -> Direction.SOUTH;
                case 'w' -> Direction.WEST;
                case 'e' -> Direction.EAST;
                case 'u' -> Direction.DOWN;   // model space points down
                default -> Direction.UP;
            });
        }
        return out;
    }

    public static void showCrown(HumanoidModel<?> model) {
        model.setAllVisible(false);
        model.head.visible = true;
        model.hat.visible = true;
    }

'''


def png_bytes(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="PNG", compress_level=9)
    return buf.getvalue()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="only verify that the committed outputs are current")
    ap.add_argument("--out-dir", type=Path, help="write a proposal here (textures/models/armor/*, Java alongside) "
                                                 "instead of into the mod")
    args = ap.parse_args(argv)
    if args.out_dir:
        b = build()
        tex_dir = args.out_dir / "textures/models/armor"
        tex_dir.mkdir(parents=True, exist_ok=True)
        for name, img in b.textures.items():
            (tex_dir / name).write_bytes(png_bytes(img))
        (args.out_dir / "WornTruePathArmorModel.java").write_text(java_source(b), encoding="utf-8", newline="\n")
        print(f"proposal: {len(b.textures)} atlases -> {args.out_dir}")
        return 0
    b = build()
    java = java_source(b)
    stale = []
    if JAVA_PATH.read_text(encoding="utf-8") != java:
        stale.append(JAVA_PATH)
    for name, img in b.textures.items():
        path = ARMOR_DIR / name
        if not path.exists():
            stale.append(path)
            continue
        with Image.open(path) as cur:
            if cur.convert("RGBA").tobytes() != img.tobytes() or cur.size != img.size:
                stale.append(path)
    if args.check:
        for p in stale:
            print(f"stale: {p.relative_to(REPO_ROOT)}")
        return 1 if stale else 0
    JAVA_PATH.write_text(java, encoding="utf-8", newline="\n")
    for name, img in b.textures.items():
        (ARMOR_DIR / name).write_bytes(png_bytes(img))
    parts = sum(len(cs) for s in b.slots.values() for cs in s.values())
    print(f"true path worn armour: {parts} cuboids, {len(b.textures)} atlases -> {JAVA_PATH.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
