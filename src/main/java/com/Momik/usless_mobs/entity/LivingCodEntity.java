package com.Momik.usless_mobs.entity;

import com.Momik.usless_mobs.registry.ModItems;
import java.util.EnumSet;
import java.util.List;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.tags.FluidTags;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.animal.Cod;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.FishingHook;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.util.GeckoLibUtil;

/**
 * Schwarm-Kabeljau: a cod school is curious about fishing hooks. Cod within {@link #BAIT_RANGE} swim to a hook
 * in the water and circle it; a school of {@link #SCHOOL_SIZE} or more around the hook makes the fish bite twice
 * as fast and every catch brings a bonus cod (event/FishReworkHandler). Killed by a player, it sometimes leaves
 * Lebertran (cod liver oil). Own Blockbench model, vanilla voice and vanilla cod loot.
 */
public class LivingCodEntity extends Cod implements UmrBlockbenchMob {
    // ---- own sounds (tools/sounds/generate_umr_sounds.py) instead of the vanilla ones
    @Override
    protected net.minecraft.sounds.SoundEvent getHurtSound(net.minecraft.world.damagesource.DamageSource source) {
        return com.Momik.usless_mobs.registry.ModSounds.LIVING_COD_HURT.get();
    }

    @Override
    protected net.minecraft.sounds.SoundEvent getDeathSound() {
        return com.Momik.usless_mobs.registry.ModSounds.LIVING_COD_DEATH.get();
    }

    @Override
    protected net.minecraft.sounds.SoundEvent getFlopSound() {
        return com.Momik.usless_mobs.registry.ModSounds.LIVING_COD_FLOP.get();
    }

    public static final double BAIT_RANGE = 12.0D;
    public static final double SCHOOL_RANGE = 6.0D;
    public static final int SCHOOL_SIZE = 3;
    public static final float LIVER_OIL_CHANCE = 0.25F;

    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);

    public LivingCodEntity(EntityType<? extends Cod> type, Level level) {
        super(type, level);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Cod.createAttributes().add(Attributes.MAX_HEALTH, 4.0D);
    }

    @Override
    protected void registerGoals() {
        super.registerGoals();
        this.goalSelector.addGoal(1, new SwimToHookGoal(this));
    }

    /** Living cod around the hook that count as its school. */
    public static int schoolAround(FishingHook hook) {
        AABB area = hook.getBoundingBox().inflate(SCHOOL_RANGE);
        return hook.level().getEntitiesOfClass(LivingCodEntity.class, area, LivingCodEntity::isAlive).size();
    }

    @Override
    protected ResourceLocation getDefaultLootTable() {
        return EntityType.COD.getDefaultLootTable();
    }

    @Override
    protected void dropCustomDeathLoot(DamageSource source, int looting, boolean recentlyHit) {
        super.dropCustomDeathLoot(source, looting, recentlyHit);
        int safeLooting = Math.max(0, looting);
        if (recentlyHit && this.random.nextFloat() < LIVER_OIL_CHANCE + 0.1F * safeLooting) {
            this.spawnAtLocation(new ItemStack(ModItems.COD_LIVER_OIL.get()));
        }
    }

    @Override
    public ItemStack getBucketItemStack() {
        return new ItemStack(ModItems.LIVING_COD_BUCKET.get());
    }

    @Override
    public String umrAssetId() {
        return "living_cod";
    }

    @Override
    public boolean umrIsMoving(boolean geckoMoving) {
        // fish swim without limb swing: compare the positions instead
        double dx = this.getX() - this.xo;
        double dz = this.getZ() - this.zo;
        double dy = this.getY() - this.yo;
        return dx * dx + dy * dy + dz * dz > 2.5E-4D;
    }

    @Override
    public String umrLocomotionClip(boolean moving) {
        if (!this.isInWater()) {
            return "flop";
        }
        return moving ? "walk" : "idle";
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return this.geoCache;
    }

    /** Swim to a fishing hook in the water nearby and stay around it while it floats there. */
    static final class SwimToHookGoal extends Goal {
        private final LivingCodEntity cod;
        private FishingHook hook;
        private int recheck;

        SwimToHookGoal(LivingCodEntity cod) {
            this.cod = cod;
            this.setFlags(EnumSet.of(Goal.Flag.MOVE));
        }

        private FishingHook findHook() {
            if (!this.cod.isInWater()) {
                return null;
            }
            List<FishingHook> hooks = this.cod.level().getEntitiesOfClass(FishingHook.class,
                    this.cod.getBoundingBox().inflate(BAIT_RANGE),
                    h -> h.isAlive() && h.getHookedIn() == null
                            && h.level().getFluidState(h.blockPosition()).is(FluidTags.WATER));
            FishingHook best = null;
            double bestDistance = Double.MAX_VALUE;
            for (FishingHook candidate : hooks) {
                double d = candidate.distanceToSqr(this.cod);
                if (d < bestDistance) {
                    best = candidate;
                    bestDistance = d;
                }
            }
            return best;
        }

        @Override
        public boolean canUse() {
            // followers keep following their leader (FollowFlockLeaderGoal paths them there): the leader brings the school
            if (this.cod.isFollower() || this.cod.getLastHurtByMob() instanceof Player || this.cod.random.nextInt(10) != 0) {
                return false;  // a hurt cod flees (panic goal); otherwise look for a hook every half second
            }
            this.hook = findHook();
            return this.hook != null;
        }

        @Override
        public boolean canContinueToUse() {
            return this.hook != null && this.hook.isAlive() && this.cod.isInWater() && !this.cod.isFollower()
                    && this.hook.distanceToSqr(this.cod) < BAIT_RANGE * BAIT_RANGE * 1.5D
                    && this.hook.level().getFluidState(this.hook.blockPosition()).is(FluidTags.WATER);
        }

        @Override
        public void start() {
            this.recheck = 0;
        }

        @Override
        public void stop() {
            this.hook = null;
            this.cod.getNavigation().stop();
        }

        @Override
        public void tick() {
            if (--this.recheck > 0 || this.hook == null) {
                return;
            }
            this.recheck = 10;
            // circle the hook at about 1.5 blocks, a little below it (the bait hangs under the bobber)
            double angle = (this.cod.getId() * 1.7D + this.cod.tickCount * 0.08D) % (Math.PI * 2.0D);
            double x = this.hook.getX() + Math.cos(angle) * 1.5D;
            double z = this.hook.getZ() + Math.sin(angle) * 1.5D;
            double y = this.hook.getY() - 0.8D;
            this.cod.getNavigation().moveTo(x, y, z, 1.4D);
        }
    }
}
