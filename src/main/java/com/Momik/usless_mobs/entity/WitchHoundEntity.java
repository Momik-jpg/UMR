package com.Momik.usless_mobs.entity;

import com.Momik.usless_mobs.registry.ModSounds;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.animal.Wolf;
import net.minecraft.world.level.Level;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.util.GeckoLibUtil;

/**
 * Hexenhund: the witch's hunting hound. Vanilla wolf behaviour with its own model
 * (tools/blockbench/mobs/witch_hound.py) and voice.
 */
public final class WitchHoundEntity extends Wolf implements UmrBlockbenchMob {
    private static final float RUN_LIMB_SWING = 0.8F;
    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);

    public WitchHoundEntity(EntityType<? extends Wolf> type, Level level) {
        super(type, level);
    }

    @Override
    public String umrAssetId() {
        return "witch_hound";
    }

    /** Wolves never set the sprint flag, so the gait follows the pace. */
    @Override
    public String umrLocomotionClip(boolean moving) {
        return !moving ? "idle" : this.walkAnimation.speed() > RUN_LIMB_SWING ? "run" : "walk";
    }

    /** Blocks/s that the planted paws of each gait sweep back at rate 1 (tools/blockbench/audit_ground_speed.py). */
    @Override
    public double umrClipGroundSpeed(String clip) {
        return switch (clip) {
            case "walk" -> 1.278D;
            case "run" -> 5.081D;
            default -> 0.0D;
        };
    }

    @Override
    public double[] umrLocomotionRateLimits(String clip) {
        return "walk".equals(clip) ? new double[] {0.5D, 3.0D} : new double[] {0.6D, 2.0D};
    }

    @Override
    public float umrHeadLook() {
        return 0.8F;
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return this.geoCache;
    }

    @Override
    protected SoundEvent getAmbientSound() {
        return ModSounds.WITCH_HOUND_AMBIENT.get(); // a low growl, never the pet wolf's whine or pant
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return ModSounds.WITCH_HOUND_HURT.get();
    }

    @Override
    protected SoundEvent getDeathSound() {
        return ModSounds.WITCH_HOUND_DEATH.get();
    }
}
