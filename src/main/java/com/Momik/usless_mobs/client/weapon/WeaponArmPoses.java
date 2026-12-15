package com.Momik.usless_mobs.client.weapon;

import com.Momik.usless_mobs.item.weapon.WeaponKind;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.LivingEntity;

import java.util.EnumMap;
import java.util.Map;

/**
 * Third-person arm poses of the UMR weapons (Forge custom {@link HumanoidModel.ArmPose}).
 * <p>Holding: one-handed weapons sit in a ready guard; greatsword, great axe and scythe are held with both hands.
 * Attacking: the pose plays its own cut (wind-up, strike, follow-through, with a body twist) and clears
 * {@code model.attackTime} so vanilla's generic arm flick is not added on top. Walking still swings the arms a
 * little, so the pose does not look glued on.
 */
public final class WeaponArmPoses {
    private WeaponArmPoses() {
    }

    private static final Map<WeaponKind, HumanoidModel.ArmPose> POSES = new EnumMap<>(WeaponKind.class);

    /**
     * Creates every pose. ArmPose.create extends the enum, and HumanoidModel's switch table is sized when it first
     * runs: a pose created after the first player render throws ArrayIndexOutOfBounds. Called from client setup.
     */
    public static synchronized void init() {
        for (WeaponKind k : WeaponKind.values()) {
            POSES.computeIfAbsent(k, kind -> HumanoidModel.ArmPose.create("UMR_" + kind.name(), kind.twoHanded,
                    (model, entity, arm) -> apply(kind, model, entity, arm)));
        }
    }

    /** Pose of a weapon kind; null (vanilla) if client setup has not created the poses yet. */
    public static HumanoidModel.ArmPose get(WeaponKind kind) {
        return POSES.get(kind);
    }

    /** Ease a 0..1 value in and out. */
    private static float smooth(float u) {
        u = Mth.clamp(u, 0F, 1F);
        return u * u * (3F - 2F * u);
    }

    /**
     * Swing curve: 0 at rest, -1 at full wind-up, +1 at the end of the strike, back to 0 after the recover.
     * windEnd/strikeEnd are fractions of the swing.
     */
    private static float cut(float t, float windEnd, float strikeEnd) {
        if (t <= 0F) return 0F;
        if (t < windEnd) return -smooth(t / windEnd);
        if (t < strikeEnd) {
            float u = (t - windEnd) / (strikeEnd - windEnd);
            return -1F + 2F * (u * u * u);   // accelerates into the hit
        }
        return 1F - smooth((t - strikeEnd) / (1F - strikeEnd));
    }

    /** Strike without wind-up: 0 at rest, eases to 1 by strikeEnd, holds until holdEnd, eases back to 0. */
    private static float strike(float t, float strikeEnd, float holdEnd) {
        if (t <= 0F) return 0F;
        if (t < strikeEnd) {
            float u = t / strikeEnd;
            return u * u * (2F - u);       // starts quick, lands softly; no snap
        }
        if (t < holdEnd) return 1F;
        return 1F - smooth((t - holdEnd) / (1F - holdEnd));
    }

    private static void apply(WeaponKind kind, HumanoidModel<?> model, LivingEntity entity, HumanoidArm arm) {
        boolean right = arm == HumanoidArm.RIGHT;
        int s = right ? 1 : -1;               // mirror for left-handed players
        ModelPart main = right ? model.rightArm : model.leftArm;
        ModelPart off = right ? model.leftArm : model.rightArm;
        float walk = main.xRot;               // vanilla's walking swing, already set
        float offWalk = off.xRot;
        float t = model.attackTime;
        model.attackTime = 0F;                // our cut replaces vanilla's arm flick
        float c;
        switch (kind) {
            case BLADE -> {
                c = cut(t, 0.2F, 0.55F);
                // guard: forearm forward, blade up and slightly inward
                main.xRot = walk * 0.5F - 0.55F + (c < 0 ? c * 1.9F : c * 0.75F);
                main.yRot = s * (-0.12F + (c < 0 ? -c * 0.55F : -c * 0.65F));
                main.zRot = s * (c < 0 ? -c * 0.25F : 0F);
                model.body.yRot = s * (c < 0 ? -c * 0.28F : -c * 0.38F);
            }
            case AXE -> {
                c = cut(t, 0.22F, 0.52F);
                main.xRot = walk * 0.5F - 0.5F + (c < 0 ? c * 2.3F : c * 0.6F);
                main.yRot = s * -0.08F;
                model.body.yRot = s * (c < 0 ? -c * 0.12F : -c * 0.2F);
            }
            case GREATSWORD, GREATAXE -> {
                boolean axe = kind == WeaponKind.GREATAXE;
                c = cut(t, axe ? 0.26F : 0.24F, 0.56F);
                float lift = c < 0 ? -c : 0F;      // 1 at full wind-up (overhead)
                float strike = c > 0 ? c : 0F;     // 1 at the end of the cut (low, across)
                // both hands on the hilt in front of the belly, blade leaning forward-up
                float x = walk * 0.15F - 0.85F - lift * 1.75F + strike * 0.45F;
                main.xRot = x;
                main.yRot = s * (-0.32F + lift * 0.25F - strike * (axe ? 0.05F : 0.55F));
                off.xRot = offWalk * 0.15F + x - 0.1F;
                off.yRot = s * (0.62F - lift * 0.35F + strike * (axe ? 0.05F : 0.25F));
                off.zRot = 0F;
                model.body.yRot = s * (lift * 0.22F - strike * (axe ? 0.15F : 0.45F));
            }
            case SCYTHE -> {
                // No wind-up (Momik 2026-12-15): the scythe is already held up, so the arms cut straight from
                // the guard -- from above on the right, sideways, down and forward to the left -- hold briefly
                // and bring it back up. The whole scythe moves with the arms; it never turns inside the hand.
                float reap = strike(t, 0.42F, 0.62F);
                float back = 0F;
                if (entity.isUsingItem()) {
                    // charging: drawn up over the right shoulder, trembling harder with power
                    float used = entity.getTicksUsingItem();
                    float power = Mth.clamp(used / 60F, 0F, 1F);
                    float tremble = Mth.sin((entity.tickCount + used) * 2.3F) * 0.04F * (0.3F + power);
                    back = smooth(used / 10F) * 0.85F + tremble;
                    reap = 0F;
                }
                // reaper guard: staff upright in front of the right half of the body, blade over the head.
                main.xRot = walk * 0.15F - 0.9F - back * 1.1F + reap * 0.55F;
                main.yRot = s * (-0.75F + back * 0.55F + reap * 1.15F);
                main.zRot = s * (reap * 0.25F);
                off.xRot = offWalk * 0.15F - 1.3F - back * 0.9F + reap * 0.7F;
                off.yRot = s * (1.0F + back * 0.2F - reap * 0.55F);
                off.zRot = s * (-0.4F + reap * 0.2F);
                model.body.yRot = s * (back * 0.4F - reap * 0.55F);
            }
        }
        // arms follow the body twist, as vanilla's setupAttackAnimation does
        float by = model.body.yRot;
        if (by != 0F) {
            model.rightArm.z = Mth.sin(by) * 5.0F;
            model.rightArm.x = -Mth.cos(by) * 5.0F;
            model.leftArm.z = -Mth.sin(by) * 5.0F;
            model.leftArm.x = Mth.cos(by) * 5.0F;
            if (!kind.twoHanded) off.yRot += by;
            main.yRot += by;
            if (kind.twoHanded) off.yRot += by;
        }
    }
}
