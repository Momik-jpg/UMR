package com.Momik.usless_mobs.entity;

import com.Momik.usless_mobs.registry.ModItems;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.tags.FluidTags;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.animal.Salmon;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.material.FlowingFluid;
import net.minecraft.world.level.material.FluidState;
import net.minecraft.world.phys.Vec3;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.util.GeckoLibUtil;

/**
 * Wanderlachs: a salmon on its spawning run. It swims against the current and climbs up falling water (waterfalls
 * become salmon ladders), now and then leaps out of the water at the surface, and killed by a player it often
 * leaves Lachsrogen (salmon roe) that hatches new salmon in water - the first renewable fish. Own Blockbench model,
 * vanilla voice and vanilla salmon loot.
 */
public class LivingSalmonEntity extends Salmon implements UmrBlockbenchMob {
    // ---- own sounds (tools/sounds/generate_umr_sounds.py) instead of the vanilla ones
    @Override
    protected net.minecraft.sounds.SoundEvent getHurtSound(net.minecraft.world.damagesource.DamageSource source) {
        return com.Momik.usless_mobs.registry.ModSounds.LIVING_SALMON_HURT.get();
    }

    @Override
    protected net.minecraft.sounds.SoundEvent getDeathSound() {
        return com.Momik.usless_mobs.registry.ModSounds.LIVING_SALMON_DEATH.get();
    }

    @Override
    protected net.minecraft.sounds.SoundEvent getFlopSound() {
        return com.Momik.usless_mobs.registry.ModSounds.LIVING_SALMON_FLOP.get();
    }

    public static final float ROE_CHANCE = 0.35F;
    /** Per tick in a falling water column: more than gravity and the downward push of the water. */
    public static final double CLIMB_SPEED = 0.03D;
    public static final double UPSTREAM_PUSH = 0.022D;
    public static final int LEAP_COOLDOWN = 200;

    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);
    private int leapCooldown = LEAP_COOLDOWN;

    public LivingSalmonEntity(EntityType<? extends Salmon> type, Level level) {
        super(type, level);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Salmon.createAttributes().add(Attributes.MAX_HEALTH, 4.0D);
    }

    @Override
    public void aiStep() {
        super.aiStep();
        if (this.level().isClientSide || !this.isAlive() || !this.isInWater()) {
            return;
        }
        BlockPos pos = this.blockPosition();
        FluidState fluid = this.level().getFluidState(pos);
        if (fluid.is(FluidTags.WATER) && !fluid.isSource()) {
            if (isFalling(pos)) {
                // waterfall: climb it
                this.setDeltaMovement(this.getDeltaMovement().multiply(0.6D, 1.0D, 0.6D).add(0.0D, CLIMB_SPEED, 0.0D));
            } else if (fluid.getFlow(this.level(), pos).lengthSqr() > 1.0E-4D) {
                Vec3 flow = fluid.getFlow(this.level(), pos);
                Vec3 against = flow.normalize().scale(-UPSTREAM_PUSH);
                this.setDeltaMovement(this.getDeltaMovement().add(against.x, 0.0D, against.z));
            }
        }
        if (this.leapCooldown > 0) {
            this.leapCooldown--;
        } else if (this.atSurface() && this.random.nextInt(60) == 0) {
            leap();
        }
    }

    private boolean isFalling(BlockPos pos) {
        FluidState here = this.level().getFluidState(pos);
        FluidState above = this.level().getFluidState(pos.above());
        // a falling water block with more water above it (the top of the fall is the source or the river above)
        return here.is(FluidTags.WATER) && above.is(FluidTags.WATER)
                && here.hasProperty(FlowingFluid.FALLING) && here.getValue(FlowingFluid.FALLING);
    }

    /** In water whose surface is right above the fish (the block above the head is air). */
    public boolean atSurface() {
        return this.isInWater() && this.level().getBlockState(BlockPos.containing(this.getX(), this.getEyeY() + 0.6D, this.getZ())).isAir();
    }

    /** Jumps out of the water in the swimming direction. */
    public void leap() {
        Vec3 look = Vec3.directionFromRotation(0.0F, this.getYRot());
        this.setDeltaMovement(look.x * 0.3D, 0.55D, look.z * 0.3D);
        this.leapCooldown = LEAP_COOLDOWN + this.random.nextInt(LEAP_COOLDOWN);
        this.triggerAnim(UmrBlockbenchMob.ACTION, "leap");
    }

    @Override
    protected ResourceLocation getDefaultLootTable() {
        return EntityType.SALMON.getDefaultLootTable();
    }

    @Override
    protected void dropCustomDeathLoot(DamageSource source, int looting, boolean recentlyHit) {
        super.dropCustomDeathLoot(source, looting, recentlyHit);
        int safeLooting = Math.max(0, looting);
        if (recentlyHit && this.random.nextFloat() < ROE_CHANCE + 0.1F * safeLooting) {
            this.spawnAtLocation(new ItemStack(ModItems.SALMON_ROE.get(), 1 + this.random.nextInt(1 + safeLooting)));
        }
    }

    @Override
    public ItemStack getBucketItemStack() {
        return new ItemStack(ModItems.LIVING_SALMON_BUCKET.get());
    }

    @Override
    public String umrAssetId() {
        return "living_salmon";
    }

    @Override
    public String[] umrAbilityClips() {
        return new String[] {"leap"};
    }

    @Override
    public boolean umrIsMoving(boolean geckoMoving) {
        double dx = this.getX() - this.xo;
        double dz = this.getZ() - this.zo;
        double dy = this.getY() - this.yo;
        return dx * dx + dy * dy + dz * dz > 2.5E-4D;
    }

    @Override
    public String umrLocomotionClip(boolean moving) {
        if (!this.isInWater() && this.onGround()) {
            return "flop";
        }
        return moving ? "walk" : "idle";
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return this.geoCache;
    }
}
