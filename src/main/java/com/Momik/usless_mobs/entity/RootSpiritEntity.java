package com.Momik.usless_mobs.entity;

import com.Momik.usless_mobs.registry.ModSounds;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.monster.Vex;
import net.minecraft.world.level.Level;
import net.mysith.registry.ModParticles;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.util.GeckoLibUtil;

/**
 * Wurzelgeist: the spirit the Living Warden and the Witch of Life call up. Vanilla vex behaviour
 * (it flies through walls and charges) with its own model (tools/blockbench/mobs/root_spirit.py), its own creaking
 * voice and a trail of moss spores. Its thorn arm is the blade, so the vex's iron sword is never drawn.
 */
public final class RootSpiritEntity extends Vex implements UmrBlockbenchMob {
    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);

    public RootSpiritEntity(EntityType<? extends Vex> type, Level level) {
        super(type, level);
    }

    @Override
    public String umrAssetId() {
        return "root_spirit";
    }

    /** While it dives at its victim it stretches out, blade first, and its sap boils. */
    @Override
    public String umrLocomotionClip(boolean moving) {
        return this.isCharging() ? "charge" : moving ? "walk" : "idle";
    }

    @Override
    public double umrLocomotionSpeed(String clip, float limbSwingAmount) {
        return 1.0D;
    }

    @Override
    public String umrTextureVariant() {
        return this.isCharging() ? "_charging" : "";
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
    public void aiStep() {
        super.aiStep();
        if (this.level().isClientSide && this.random.nextFloat() < (this.isCharging() ? 0.6F : 0.12F)) {
            this.level().addParticle(ModParticles.MOSS_SPORE.get(),
                    this.getRandomX(0.4D), this.getRandomY(), this.getRandomZ(0.4D), 0.0D, -0.01D, 0.0D);
        }
    }

    @Override
    public void playSound(SoundEvent sound, float volume, float pitch) {
        // the vanilla charge goal plays the vex charge sound directly; a root spirit creaks instead
        super.playSound(sound == SoundEvents.VEX_CHARGE ? ModSounds.ROOT_SPIRIT_CHARGE.get() : sound, volume, pitch);
    }

    @Override
    protected SoundEvent getAmbientSound() {
        return ModSounds.ROOT_SPIRIT_AMBIENT.get();
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return ModSounds.ROOT_SPIRIT_HURT.get();
    }

    @Override
    protected SoundEvent getDeathSound() {
        return ModSounds.ROOT_SPIRIT_DEATH.get();
    }
}
