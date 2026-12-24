package com.Momik.usless_mobs.entity;

import com.Momik.usless_mobs.event.CoreAdvancements;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModItems;
import com.Momik.usless_mobs.registry.ModSounds;
import java.lang.ref.WeakReference;
import java.util.EnumSet;
import java.util.List;
import java.util.UUID;
import net.minecraft.advancements.CriteriaTriggers;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.stats.Stats;
import net.minecraft.tags.FluidTags;
import net.minecraft.tags.ItemTags;
import net.minecraft.world.DifficultyInstance;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.AgeableMob;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ExperienceOrb;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.SpawnGroupData;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.monster.Strider;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.FishingHook;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.ServerLevelAccessor;
import net.minecraft.world.level.material.FluidState;
import net.minecraft.world.level.storage.loot.LootParams;
import net.minecraft.world.level.storage.loot.LootTable;
import net.minecraft.world.level.storage.loot.parameters.LootContextParamSets;
import net.minecraft.world.level.storage.loot.parameters.LootContextParams;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.util.GeckoLibUtil;

/**
 * Lava Strider (Core's strider): a lava taxi.
 * <ul>
 *   <li>Ridden it is a quarter faster, and the rider does not burn (fire is put out, fire and lava damage is
 *   cancelled in {@code LavaStriderEvents}).</li>
 *   <li>Item rescue: items in or over the lava around it go to the rider; with a full inventory they are made
 *   lava-proof and float until picked up.</li>
 *   <li>Rider rescue: a rider who falls off into the lava within {@link #RIDER_RESCUE_TICKS} is pulled back
 *   into the saddle and gets a few seconds of Fire Resistance (cooldown {@link #RIDER_RESCUE_COOLDOWN}).</li>
 *   <li>Parking: after the rider dismounts it waits {@link #PARK_TICKS} instead of wandering off (ends when
 *   hurt or when someone holds warped fungus near it).</li>
 *   <li>Lava fishing: a rod cast from the saddle floats on the lava; after a bite (lava pops) reeling in
 *   catches from {@link #LAVA_FISHING}.</li>
 * </ul>
 * Own GeckoLib model ({@code living_strider}), cold and saddled texture variants.
 */
public class LivingStriderEntity extends Strider implements UmrBlockbenchMob {
    // ---- own sounds (tools/sounds/generate_umr_sounds.py) instead of the vanilla ones
    @Override
    protected SoundEvent getAmbientSound() {
        return super.getAmbientSound() == null ? null : ModSounds.LIVING_STRIDER_AMBIENT.get();
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return ModSounds.LIVING_STRIDER_HURT.get();
    }

    @Override
    protected SoundEvent getDeathSound() {
        return ModSounds.LIVING_STRIDER_DEATH.get();
    }

    @Override
    public void playSound(SoundEvent sound, float volume, float pitch) {
        super.playSound(UmrSoundSwap.swap(sound), volume, pitch);
    }

    public static final float RIDDEN_SPEED_BONUS = 1.25F;
    public static final double RESCUE_RADIUS = 6.0D;
    public static final int RIDER_RESCUE_TICKS = 200;
    public static final int RIDER_RESCUE_COOLDOWN = 600;
    public static final double RIDER_RESCUE_RADIUS = 5.0D;
    public static final int PARK_TICKS = 2400;
    public static final int BITE_WINDOW = 30;
    public static final ResourceLocation LAVA_FISHING = ResourceLocation.tryBuild("usless_mobs", "gameplay/lava_fishing");

    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);
    private UUID lastRider;
    private WeakReference<Player> lastRiderRef = new WeakReference<>(null);
    private int lastRiderTick = -10000;
    private int riderRescueCooldown;
    private int parkTicks;
    private int rescueAnimCooldown;
    private int fishWait = -1;
    private int biteTicks;

    public LivingStriderEntity(EntityType<? extends Strider> type, Level level) {
        super(type, level);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Strider.createAttributes();
    }

    @Override
    protected void registerGoals() {
        super.registerGoals();
        this.goalSelector.addGoal(0, new ParkGoal());
    }

    @Override
    protected float getRiddenSpeed(Player rider) {
        return super.getRiddenSpeed(rider) * RIDDEN_SPEED_BONUS;
    }

    @Override
    public void tick() {
        super.tick();
        if (this.level().isClientSide) {
            return;
        }
        if (this.riderRescueCooldown > 0) {
            this.riderRescueCooldown--;
        }
        if (this.rescueAnimCooldown > 0) {
            this.rescueAnimCooldown--;
        }
        if (this.parkTicks > 0) {
            this.parkTicks--;
        }
        if (this.getControllingPassenger() instanceof Player rider) {
            this.lastRider = rider.getUUID();
            this.parkTicks = 0;
            rider.clearFire();
            if (rescueItems(rider) > 0) {
                CoreAdvancements.grant(rider, CoreAdvancements.LAVA_RESCUE);
                playRescue();
            }
            tickLavaFishing(rider);
        } else {
            resetFishing();
            tryRescueRider();
        }
    }

    // ------------------------------------------------------------------ item rescue
    /** Items in or falling into lava near the ridden strider go to the rider instead of burning. */
    public int rescueItems(Player rider) {
        if (!(this.level() instanceof ServerLevel level)) {
            return 0;
        }
        AABB area = this.getBoundingBox().inflate(RESCUE_RADIUS, 3.0D, RESCUE_RADIUS);
        int rescued = 0;
        for (ItemEntity item : level.getEntitiesOfClass(ItemEntity.class, area, ItemEntity::isAlive)) {
            boolean lavaRisk = item.isInLava()
                    || level.getFluidState(item.blockPosition()).is(FluidTags.LAVA)
                    || level.getFluidState(item.blockPosition().below()).is(FluidTags.LAVA);
            if (!lavaRisk) {
                continue;
            }
            ItemStack stack = item.getItem().copy();
            int before = stack.getCount();
            rider.getInventory().add(stack);
            if (stack.isEmpty()) {
                item.discard();
            } else {
                // inventory full: the rest is made lava-proof and floats until the rider has room
                item.setItem(stack);
                item.setInvulnerable(true);
                item.clearFire();
            }
            rescued += before - stack.getCount();
        }
        return rescued;
    }

    // ------------------------------------------------------------------ rider rescue and parking
    @Override
    protected void removePassenger(Entity passenger) {
        super.removePassenger(passenger);
        if (!this.level().isClientSide && passenger instanceof Player player && this.isAlive()) {
            this.lastRider = player.getUUID();
            this.lastRiderRef = new WeakReference<>(player);
            this.lastRiderTick = this.tickCount;
            this.parkTicks = PARK_TICKS;
            resetFishing();
        }
    }

    /** Pulls the last rider back into the saddle when they fell into the lava nearby. */
    public boolean tryRescueRider() {
        if (this.lastRider == null || this.riderRescueCooldown > 0 || this.isVehicle() || !this.isSaddled()
                || this.tickCount - this.lastRiderTick > RIDER_RESCUE_TICKS || !this.isAlive()) {
            return false;
        }
        Player player = this.level().getPlayerByUUID(this.lastRider);
        if (player == null && this.lastRiderRef.get() != null && this.lastRider.equals(this.lastRiderRef.get().getUUID())) {
            player = this.lastRiderRef.get(); // a rider the level does not list (e.g. a fake player)
        }
        if (player == null || !player.isAlive() || player.isSpectator() || player.isPassenger()
                || !inLava(player) || player.distanceToSqr(this) > RIDER_RESCUE_RADIUS * RIDER_RESCUE_RADIUS) {
            return false;
        }
        if (!player.startRiding(this, true)) {
            return false;
        }
        player.clearFire();
        player.addEffect(new MobEffectInstance(MobEffects.FIRE_RESISTANCE, 100, 0, false, true));
        this.riderRescueCooldown = RIDER_RESCUE_COOLDOWN;
        this.parkTicks = 0;
        CoreAdvancements.grant(player, CoreAdvancements.STRIDER_RIDER_RESCUE);
        playRescue();
        return true;
    }

    private static boolean inLava(Player player) {
        return player.isInLava() || player.level().getFluidState(player.blockPosition()).is(FluidTags.LAVA);
    }

    public boolean isParked() {
        return this.parkTicks > 0;
    }

    public void park(int ticks) {
        this.parkTicks = ticks;
    }

    @Override
    public boolean hurt(DamageSource source, float amount) {
        boolean hurt = super.hurt(source, amount);
        if (hurt) {
            this.parkTicks = 0;
        }
        return hurt;
    }

    private void playRescue() {
        if (this.rescueAnimCooldown == 0) {
            this.rescueAnimCooldown = 20;
            this.triggerAnim(UmrBlockbenchMob.ACTION, "rescue");
            this.playSound(SoundEvents.STRIDER_HAPPY, 1.0F, 1.0F);
        }
    }

    /** Stands still while parked; someone holding warped fungus nearby calls it away. */
    private final class ParkGoal extends Goal {
        ParkGoal() {
            this.setFlags(EnumSet.of(Goal.Flag.MOVE, Goal.Flag.JUMP));
        }

        private boolean called() {
            Player near = LivingStriderEntity.this.level().getNearestPlayer(LivingStriderEntity.this, 8.0D);
            return near != null && (near.getMainHandItem().is(Items.WARPED_FUNGUS) || near.getOffhandItem().is(Items.WARPED_FUNGUS));
        }

        @Override
        public boolean canUse() {
            return LivingStriderEntity.this.parkTicks > 0 && !LivingStriderEntity.this.isVehicle() && !called();
        }

        @Override
        public boolean canContinueToUse() {
            return canUse();
        }

        @Override
        public void start() {
            LivingStriderEntity.this.getNavigation().stop();
        }

        @Override
        public void tick() {
            LivingStriderEntity.this.getNavigation().stop();
            Vec3 v = LivingStriderEntity.this.getDeltaMovement();
            LivingStriderEntity.this.setDeltaMovement(0.0D, v.y, 0.0D);
        }
    }

    // ------------------------------------------------------------------ lava fishing
    private void resetFishing() {
        this.fishWait = -1;
        this.biteTicks = 0;
    }

    /** Lava surface above or at the hook, or null when the hook is not in lava. */
    private static Vec3 lavaSurface(FishingHook hook) {
        Level level = hook.level();
        BlockPos pos = hook.blockPosition();
        FluidState fluid = level.getFluidState(pos);
        if (!fluid.is(FluidTags.LAVA)) {
            return null;
        }
        for (int i = 0; i < 8 && level.getFluidState(pos.above()).is(FluidTags.LAVA); i++) {
            pos = pos.above();
        }
        float height = level.getFluidState(pos).getHeight(level, pos);
        return new Vec3(hook.getX(), pos.getY() + height - 0.12D, hook.getZ());
    }

    private void tickLavaFishing(Player rider) {
        FishingHook hook = rider.fishing;
        if (hook == null || !hook.isAlive()) {
            resetFishing();
            return;
        }
        Vec3 surface = lavaSurface(hook);
        if (surface == null) {
            resetFishing();
            return;
        }
        // keep the bobber afloat on the lava
        hook.setNoGravity(true);
        hook.setDeltaMovement(Vec3.ZERO);
        hook.clearFire();
        hook.setPos(surface.x, surface.y - (this.biteTicks > 0 ? 0.25D : 0.0D), surface.z);
        ServerLevel level = (ServerLevel) this.level();
        if (this.biteTicks > 0) {
            this.biteTicks--;
            if (this.biteTicks % 4 == 0) {
                level.sendParticles(ParticleTypes.LAVA, surface.x, surface.y + 0.1D, surface.z, 2, 0.15D, 0.0D, 0.15D, 0.0D);
            }
            if (this.biteTicks == 0) {
                this.fishWait = -1; // missed it
            }
            return;
        }
        if (this.fishWait < 0) {
            int lure = EnchantmentHelper.getFishingSpeedBonus(rider.getMainHandItem().is(Items.FISHING_ROD)
                    ? rider.getMainHandItem() : rider.getOffhandItem());
            this.fishWait = Math.max(40, 100 + this.random.nextInt(300) - lure * 100);
        }
        if (--this.fishWait <= 0) {
            this.biteTicks = BITE_WINDOW;
            level.playSound(null, surface.x, surface.y, surface.z, SoundEvents.LAVA_POP, SoundSource.NEUTRAL, 1.2F, 0.8F);
            level.playSound(null, surface.x, surface.y, surface.z, SoundEvents.FISHING_BOBBER_SPLASH, SoundSource.NEUTRAL, 0.6F, 0.6F);
            level.sendParticles(ParticleTypes.FLAME, surface.x, surface.y + 0.1D, surface.z, 8, 0.2D, 0.05D, 0.2D, 0.02D);
        } else if (this.fishWait < 30 && this.fishWait % 6 == 0) {
            level.sendParticles(ParticleTypes.SMOKE, surface.x, surface.y + 0.1D, surface.z, 2, 0.1D, 0.0D, 0.1D, 0.01D);
        }
    }

    public boolean isLavaBite() {
        return this.biteTicks > 0;
    }

    /** Development and test hook: a bite right now. */
    public void forceLavaBite() {
        this.biteTicks = BITE_WINDOW;
    }

    /**
     * The rider reels in during a bite: rolls {@link #LAVA_FISHING} with the rod's Luck of the Sea, hands the catch
     * to the rider, damages the rod and removes the bobber. Returns the catch (empty when there was no bite).
     */
    public List<ItemStack> reelInLava(ServerPlayer rider, InteractionHand hand) {
        FishingHook hook = rider.fishing;
        if (hook == null || !isLavaBite() || !(this.level() instanceof ServerLevel level)) {
            return List.of();
        }
        ItemStack rod = rider.getItemInHand(hand);
        LootParams params = new LootParams.Builder(level)
                .withParameter(LootContextParams.ORIGIN, hook.position())
                .withParameter(LootContextParams.TOOL, rod)
                .withParameter(LootContextParams.THIS_ENTITY, hook)
                .withLuck(EnchantmentHelper.getFishingLuckBonus(rod) + rider.getLuck())
                .create(LootContextParamSets.FISHING);
        LootTable table = level.getServer().getLootData().getLootTable(LAVA_FISHING);
        List<ItemStack> loot = table.getRandomItems(params);
        CriteriaTriggers.FISHING_ROD_HOOKED.trigger(rider, rod, hook, loot);
        for (ItemStack stack : loot) {
            ItemStack give = stack.copy();
            if (!rider.getInventory().add(give) && !give.isEmpty()) {
                ItemEntity drop = new ItemEntity(level, rider.getX(), rider.getY() + 0.5D, rider.getZ(), give);
                drop.setInvulnerable(true); // never into the lava it came from
                level.addFreshEntity(drop);
            }
            if (stack.is(ItemTags.FISHES) || stack.is(ModItems.EMBER_FISH.get())) {
                rider.awardStat(Stats.FISH_CAUGHT, 1);
            }
        }
        level.addFreshEntity(new ExperienceOrb(level, rider.getX(), rider.getY() + 0.5D, rider.getZ(), this.random.nextInt(6) + 1));
        level.playSound(null, rider.getX(), rider.getY(), rider.getZ(), SoundEvents.FISHING_BOBBER_RETRIEVE, SoundSource.NEUTRAL, 1.0F, 0.9F);
        rod.hurtAndBreak(1, rider, p -> p.broadcastBreakEvent(hand));
        rider.swing(hand, true);
        rider.awardStat(Stats.ITEM_USED.get(rod.getItem()));
        hook.discard();
        resetFishing();
        CoreAdvancements.grant(rider, CoreAdvancements.LAVA_ANGLER);
        return loot;
    }

    // ------------------------------------------------------------------ misc
    /**
     * Vanilla sometimes spawns a strider with a baby strider on its back; that baby would be a vanilla strider
     * (and Core skips riding mobs when it replaces), so it becomes a Lava Strider baby here.
     */
    @Override
    public SpawnGroupData finalizeSpawn(ServerLevelAccessor level,
            DifficultyInstance difficulty, MobSpawnType reason,
            SpawnGroupData data, CompoundTag tag) {
        SpawnGroupData out = super.finalizeSpawn(level, difficulty, reason, data, tag);
        for (Entity passenger : List.copyOf(this.getPassengers())) {
            if (passenger.getType() == EntityType.STRIDER && passenger instanceof Strider vanillaBaby) {
                LivingStriderEntity baby = ModEntities.LIVING_STRIDER.get().create(level.getLevel());
                if (baby == null) {
                    continue;
                }
                baby.moveTo(vanillaBaby.getX(), vanillaBaby.getY(), vanillaBaby.getZ(), vanillaBaby.getYRot(), 0.0F);
                baby.setAge(vanillaBaby.getAge());
                baby.finalizeSpawn(level, difficulty, MobSpawnType.JOCKEY, new AgeableMob.AgeableMobGroupData(0.0F), null);
                vanillaBaby.stopRiding();
                vanillaBaby.discard();
                baby.startRiding(this, true);
            }
        }
        return out;
    }

    @Override
    public Strider getBreedOffspring(ServerLevel level, AgeableMob partner) {
        Strider baby = ModEntities.LIVING_STRIDER.get().create(level);
        return baby != null ? baby : super.getBreedOffspring(level, partner);
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putInt("UmrParkTicks", this.parkTicks);
        tag.putInt("UmrRiderRescueCooldown", this.riderRescueCooldown);
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        this.parkTicks = tag.getInt("UmrParkTicks");
        this.riderRescueCooldown = tag.getInt("UmrRiderRescueCooldown");
    }

    // ------------------------------------------------------------------ GeckoLib
    @Override
    public String umrAssetId() {
        return "living_strider";
    }

    @Override
    public String[] umrAbilityClips() {
        return new String[] {"rescue"};
    }

    @Override
    public boolean umrAutoAttackAnimation() {
        return false; // striders never attack
    }

    @Override
    public String umrTextureVariant() {
        return (this.isSuffocating() ? "_cold" : "") + (this.isSaddled() ? "_saddled" : "");
    }

    @Override
    public String umrLocomotionClip(boolean moving) {
        if (moving) {
            return "walk";
        }
        return this.isSuffocating() ? "shiver" : "idle";
    }

    /** Blocks/s that the planted feet sweep back at rate 1 (tools/blockbench/audit_ground_speed.py). */
    @Override
    public double umrClipGroundSpeed(String clip) {
        return "walk".equals(clip) ? 1.99D : 0.0D;
    }

    @Override
    public double[] umrLocomotionRateLimits(String clip) {
        return new double[] {0.4D, 2.4D};
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return this.geoCache;
    }
}
