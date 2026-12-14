package com.Momik.usless_mobs.client.weapon;

import com.Momik.usless_mobs.item.weapon.WeaponKind;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.item.ItemStack;

/**
 * First-person hand animation of the UMR weapons (replaces vanilla's item-in-hand transform):
 * <ul>
 *   <li>equip: the weapon rises from below with a short turn instead of sliding straight up;</li>
 *   <li>idle: slow breathing sway, so a held weapon is never frozen;</li>
 *   <li>swing: a keyframed cut per {@link WeaponKind} (anticipation, fast strike, follow-through, recover);</li>
 *   <li>use: the scythe charge pulls the blade back over the shoulder and trembles harder the longer it charges.</li>
 * </ul>
 * Keyframes are offsets (x, y, z in screen units, rotations in degrees around x, y, z) applied at the grip,
 * mirrored for the left hand.
 */
public final class WeaponHandAnimations {
    private WeaponHandAnimations() {
    }

    /** One pose: time in the swing (0..1), translation, rotation (degrees), easing into this key. */
    private record Key(float t, float x, float y, float z, float rx, float ry, float rz, Ease ease) {
    }

    private enum Ease { LINEAR, IN, OUT, IN_OUT }

    private static Key k(float t, float x, float y, float z, float rx, float ry, float rz, Ease e) {
        return new Key(t, x, y, z, rx, ry, rz, e);
    }

    private static final Key REST = k(0, 0, 0, 0, 0, 0, 0, Ease.LINEAR);

    // Rotations are in camera space at the grip: +x tips the blade back over the shoulder, -x forward and down;
    // -z leans the tip to the right, +y turns it to the left.

    /** Diagonal cut from the upper right down to the lower left. */
    private static final Key[] BLADE = {
            REST,
            k(0.16F, -0.03F, 0.10F, 0.04F, 10F, 0F, 4F, Ease.OUT),        // lift: the weapon sits at the right edge, so up, not out
            k(0.48F, -0.28F, -0.12F, -0.10F, -35F, -10F, 35F, Ease.IN),     // the cut, flat of the blade to the view
            k(0.62F, -0.32F, -0.16F, -0.08F, -40F, -12F, 42F, Ease.OUT),    // follow-through
            k(1.00F, 0, 0, 0, 0, 0, 0, Ease.IN_OUT)};
    /** Heavy two-handed cut: bigger wind-up, slower recover. */
    private static final Key[] GREATSWORD = {
            REST,
            k(0.22F, -0.04F, 0.13F, 0.05F, 12F, 0F, 5F, Ease.OUT),
            k(0.52F, -0.30F, -0.16F, -0.14F, -40F, -10F, 40F, Ease.IN),
            k(0.70F, -0.34F, -0.20F, -0.10F, -44F, -12F, 46F, Ease.OUT),
            k(1.00F, 0, 0, 0, 0, 0, 0, Ease.IN_OUT)};
    /** Overhead chop. */
    private static final Key[] AXE = {
            REST,
            k(0.20F, -0.02F, 0.12F, 0.06F, 10F, 0F, 2F, Ease.OUT),
            k(0.46F, -0.04F, -0.14F, -0.08F, -46F, 0F, 6F, Ease.IN),
            k(0.60F, -0.05F, -0.16F, -0.06F, -50F, 0F, 8F, Ease.OUT),
            k(1.00F, 0, 0, 0, 0, 0, 0, Ease.IN_OUT)};
    /** Heavier chop with both hands. */
    private static final Key[] GREATAXE = {
            REST,
            k(0.24F, -0.03F, 0.15F, 0.08F, 12F, 0F, 2F, Ease.OUT),
            k(0.52F, -0.06F, -0.16F, -0.08F, -50F, 0F, 6F, Ease.IN),
            k(0.70F, -0.07F, -0.18F, -0.06F, -54F, 0F, 8F, Ease.OUT),
            k(1.00F, 0, 0, 0, 0, 0, 0, Ease.IN_OUT)};
    /** Wide reap from right to left at chest height. */
    private static final Key[] SCYTHE = {
            REST,
            // rest: staff straight up out of the hand in the lower right, blade pointing forward away from the player.
            // Wind-up: the whole scythe is drawn up into the upper right, blade high and leaning right.
            k(0.24F, -0.06F, 0.14F, 0.0F, 6F, -12F, -30F, Ease.OUT),
            k(0.36F, -0.05F, 0.16F, 0.0F, 8F, -14F, -34F, Ease.IN),
            // the reap: the hand travels across and down the view while the scythe turns, so the blade really
            // cuts in one big arc from the upper right to the lower left and forward into the target, pushed out
            // away from the player (it never passes back through rest)
            k(0.48F, -0.20F, 0.06F, -0.26F, -20F, 6F, 18F, Ease.LINEAR),
            k(0.60F, -0.46F, -0.12F, -0.40F, -34F, 14F, 54F, Ease.OUT),
            k(0.74F, -0.50F, -0.16F, -0.42F, -36F, 16F, 58F, Ease.OUT),
            k(1.00F, 0, 0, 0, 0, 0, 0, Ease.IN_OUT)};

    private static Key[] keys(WeaponKind kind) {
        return switch (kind) {
            case BLADE -> BLADE;
            case GREATSWORD -> GREATSWORD;
            case AXE -> AXE;
            case GREATAXE -> GREATAXE;
            case SCYTHE -> SCYTHE;
        };
    }

    /** Rest offset per kind (heavy weapons sit lower and more upright). */
    private static void rest(PoseStack ps, WeaponKind kind) {
        switch (kind) {
            case GREATSWORD -> { ps.translate(0.0F, -0.04F, 0.02F); ps.mulPose(Axis.XP.rotationDegrees(-6F)); }
            case GREATAXE -> { ps.translate(0.0F, -0.05F, 0.02F); ps.mulPose(Axis.XP.rotationDegrees(-8F)); }
            case SCYTHE -> { ps.translate(-0.04F, -0.03F, 0.0F); ps.mulPose(Axis.ZP.rotationDegrees(6F)); }
            default -> { }
        }
    }

    public static boolean apply(WeaponKind kind, PoseStack ps, LocalPlayer player, HumanoidArm arm, ItemStack stack,
                                float partialTick, float equipProcess, float swingProcess) {
        int side = arm == HumanoidArm.RIGHT ? 1 : -1;
        float time = player.tickCount + partialTick;

        // vanilla grip position, with an eased equip (rise + quarter turn) instead of the straight slide
        float equip = equipProcess * equipProcess * (3F - 2F * equipProcess);
        ps.translate(side * 0.56F, -0.52F - equip * 0.6F, -0.72F);
        ps.mulPose(Axis.ZP.rotationDegrees(side * equip * -35F));
        ps.mulPose(Axis.XP.rotationDegrees(equip * 25F));

        // idle breathing: tiny, slow and out of phase between the axes
        float still = 1F - Mth.clamp(swingProcess * 4F, 0F, 1F);
        ps.translate(0F, Mth.sin(time * 0.09F) * 0.006F * still, 0F);
        ps.mulPose(Axis.ZP.rotationDegrees(side * Mth.sin(time * 0.07F) * 1.1F * still));
        ps.mulPose(Axis.XP.rotationDegrees(Mth.sin(time * 0.05F + 1.3F) * 0.8F * still));

        rest(ps, kind);

        if (player.isUsingItem() && player.getUseItem() == stack && kind == WeaponKind.SCYTHE) {
            charge(ps, side, player.getTicksUsingItem() + partialTick, time);
        } else if (swingProcess > 0F) {
            pose(ps, side, sample(keys(kind), swingProcess));
        }
        return true;
    }

    /** Scythe charge: lifted and turned back in ~10 ticks, then a tremble that grows to full power (60 ticks). */
    private static void charge(PoseStack ps, int side, float used, float time) {
        float draw = Mth.clamp(used / 10F, 0F, 1F);
        draw = draw * draw * (3F - 2F * draw);
        float power = Mth.clamp(used / 60F, 0F, 1F);
        float shake = (0.15F + 0.85F * power) * (power >= 1F ? 1.4F : 1F);
        float jx = Mth.sin(time * 2.3F) * 0.006F * shake, jy = Mth.cos(time * 3.1F) * 0.006F * shake;
        // held ready: lifted high and pushed out, the blade leaning slightly to the right, trembling with power
        pose(ps, side, new float[]{jx, 0.09F * draw + jy, -0.05F * draw,
                2F * draw + Mth.sin(time * 2.7F) * 1.5F * shake, -4F * draw, -6F * draw + Mth.cos(time * 2.1F) * 1.2F * shake});
    }

    private static void pose(PoseStack ps, int side, float[] p) {
        ps.translate(side * p[0], p[1], p[2]);
        ps.mulPose(Axis.YP.rotationDegrees(side * p[4]));
        ps.mulPose(Axis.XP.rotationDegrees(p[3]));
        ps.mulPose(Axis.ZP.rotationDegrees(side * p[5]));
    }

    /** Interpolated pose at swing time t: x, y, z, rx, ry, rz. */
    static float[] sample(Key[] keys, float t) {
        for (int i = 1; i < keys.length; i++) {
            Key a = keys[i - 1], b = keys[i];
            if (t <= b.t || i == keys.length - 1) {
                float u = Mth.clamp((t - a.t) / Math.max(1e-4F, b.t - a.t), 0F, 1F);
                u = switch (b.ease) {
                    case LINEAR -> u;
                    case IN -> u * u * u;
                    case OUT -> 1F - (1F - u) * (1F - u) * (1F - u);
                    case IN_OUT -> u * u * (3F - 2F * u);
                };
                return new float[]{Mth.lerp(u, a.x, b.x), Mth.lerp(u, a.y, b.y), Mth.lerp(u, a.z, b.z),
                        Mth.lerp(u, a.rx, b.rx), Mth.lerp(u, a.ry, b.ry), Mth.lerp(u, a.rz, b.rz)};
            }
        }
        return new float[6];
    }
}
