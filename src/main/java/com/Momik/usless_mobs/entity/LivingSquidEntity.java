package com.Momik.usless_mobs.entity;

import com.Momik.usless_mobs.event.KingSlimeAdvancements;
import com.Momik.usless_mobs.registry.ModItems;
import com.Momik.usless_mobs.registry.ModSounds;
import java.util.EnumSet;
import java.util.UUID;
import javax.annotation.Nullable;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.animal.Squid;
import net.minecraft.world.entity.monster.Enemy;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.util.GeckoLibUtil;

/**
 * The Living Squid: the UMR squid that replaces the vanilla one in UMR Core. Peaceful on its own, but a diving
 * companion once befriended: fed raw fish it bonds with the player, follows them under water, turns the fish into
 * ink, blinds monsters that hunt its friend and hides a badly hurt friend in an ink cloud.
 */
public final class LivingSquidEntity extends Squid implements UmrBlockbenchMob {
    /** How close (blocks) a monster must be to the owner, and the squid to the owner, for the ink guard. */
    public static final double GUARD_RANGE = 10.0D;
    /** Ticks between two ink guards. */
    public static final int GUARD_COOLDOWN = 200;
    /** Ticks between two rescue clouds. */
    public static final int RESCUE_COOLDOWN = 1200;
    /** The owner is rescued once a hit leaves them at or below this health. */
    public static final float RESCUE_HEALTH = 6.0F;
    /** Ticks a fed fish takes to come back as ink. */
    public static final int DIGEST_TICKS = 600;
    /** Ticks between two ink bursts when the squid itself is hit. */
    public static final int INK_BURST_COOLDOWN = 140;

    private static final String OWNER_KEY = "UmrSquidOwner";
    private static final String STAY_KEY = "UmrSquidStay";
    private static final String DIGEST_UNTIL_KEY = "UmrSquidDigestUntil";
    private static final String DIGEST_FISH_KEY = "UmrSquidDigestFish";
    private static final String GUARD_READY_KEY = "UmrSquidGuardReady";
    private static final String RESCUE_READY_KEY = "UmrSquidRescueReady";
    private static final String INK_READY_KEY = "UmrSquidInkReady";

    public static final String ADV_BEFRIEND = "wilds/befriend_living_squid";
    public static final String ADV_INK_GUARD = "wilds/living_squid_ink_guard";

    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);

    @Nullable
    private UUID ownerId;
    private boolean staying;
    private long digestUntil;
    /** 0 = nothing in the belly, 1 = cod, 2 = salmon. */
    private int digestFish;
    private long guardReady;
    private long rescueReady;
    private long inkReady;

    public LivingSquidEntity(EntityType<? extends Squid> type, Level level) {
        super(type, level);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Squid.createAttributes()
                .add(Attributes.MAX_HEALTH, 14.0D);
    }

    @Override
    protected void registerGoals() {
        super.registerGoals();
        // vanilla squid goals have no flags, so this runs beside the random swim and simply wins the movement vector
        this.goalSelector.addGoal(0, new FollowOwnerSwimGoal(this));
    }

    // ---------------------------------------------------------------- bond

    @Nullable
    public UUID getOwnerId() {
        return this.ownerId;
    }

    public boolean isBefriended() {
        return this.ownerId != null;
    }

    public boolean isOwnedBy(Entity entity) {
        return this.ownerId != null && this.ownerId.equals(entity.getUUID());
    }

    public boolean isStaying() {
        return this.staying;
    }

    @Nullable
    public Player getOwner() {
        return this.ownerId == null ? null : this.level().getPlayerByUUID(this.ownerId);
    }

    public boolean isDigesting() {
        return this.digestFish != 0;
    }

    private static boolean isSquidFood(ItemStack stack) {
        return stack.is(Items.COD) || stack.is(Items.SALMON);
    }

    @Override
    public InteractionResult mobInteract(Player player, InteractionHand hand) {
        ItemStack stack = player.getItemInHand(hand);
        boolean owned = this.isOwnedBy(player);

        if (owned && stack.isEmpty() && player.isShiftKeyDown()) {
            if (!this.level().isClientSide) {
                this.staying = !this.staying;
                player.displayClientMessage(Component.translatable(this.staying
                        ? "entity.usless_mobs.living_squid.stay" : "entity.usless_mobs.living_squid.follow"), true);
            }
            return InteractionResult.sidedSuccess(this.level().isClientSide);
        }

        if (!isSquidFood(stack) || (this.isBefriended() && !owned)) {
            return super.mobInteract(player, hand);
        }
        if (this.isDigesting()) {
            if (!this.level().isClientSide) {
                player.displayClientMessage(Component.translatable("entity.usless_mobs.living_squid.full"), true);
            }
            return InteractionResult.FAIL;
        }
        if (this.level().isClientSide) {
            return InteractionResult.SUCCESS;
        }

        ServerLevel level = (ServerLevel) this.level();
        boolean firstBond = !owned;
        this.ownerId = player.getUUID();
        this.staying = false;
        this.setPersistenceRequired();
        this.digestFish = stack.is(Items.SALMON) ? 2 : 1;
        this.digestUntil = level.getGameTime() + DIGEST_TICKS;
        if (!player.getAbilities().instabuild) {
            stack.shrink(1);
        }
        this.heal(4.0F);
        level.sendParticles(firstBond ? ParticleTypes.HEART : ParticleTypes.HAPPY_VILLAGER,
                this.getX(), this.getY(0.8D), this.getZ(), firstBond ? 7 : 5, 0.5D, 0.3D, 0.5D, 0.02D);
        level.playSound(null, this.blockPosition(), ModSounds.LIVING_SQUID_AMBIENT.get(), SoundSource.NEUTRAL, 0.8F, 1.4F);
        if (firstBond && player instanceof ServerPlayer serverPlayer) {
            KingSlimeAdvancements.grant(serverPlayer, ADV_BEFRIEND);
            player.displayClientMessage(Component.translatable("entity.usless_mobs.living_squid.befriended"), true);
        }
        return InteractionResult.CONSUME;
    }

    // ---------------------------------------------------------------- ticking

    @Override
    public void aiStep() {
        float bodyBefore = this.yBodyRot;
        super.aiStep();
        SquidHeading.apply(this, bodyBefore, false); // peaceful: always mantle first

        if (this.level() instanceof ServerLevel level && this.isAlive()) {
            long now = level.getGameTime();
            if (this.digestFish != 0 && now >= this.digestUntil) {
                this.finishDigesting(level);
            }
            if (this.tickCount % 5 == 0 && this.ownerId != null) {
                Player owner = this.getOwner();
                if (owner != null) {
                    this.tickCompanion(owner, this.tickCount % 10 == 0);
                }
            }
        }
    }

    /** The companion checks for its friend: rescue cloud, and (when {@code guard}) the ink guard. */
    public void tickCompanion(Player owner, boolean guard) {
        if (!(this.level() instanceof ServerLevel level) || !this.isAlive() || !this.isOwnedBy(owner)
                || !owner.isAlive() || owner.isSpectator()) {
            return;
        }
        long now = level.getGameTime();
        this.tryRescue(level, owner, now);
        if (guard) {
            this.tryInkGuard(level, owner, now);
        }
    }

    /** The fed fish comes back as ink: cod gives 1-2 ink sacs, salmon 2 and a chance at pressurized ink. */
    private void finishDigesting(ServerLevel level) {
        int fish = this.digestFish;
        this.digestFish = 0;
        this.spawnAtLocation(new ItemStack(Items.INK_SAC, fish == 2 ? 2 : 1 + this.random.nextInt(2)));
        if (fish == 2 && this.random.nextFloat() < 0.25F) {
            this.spawnAtLocation(new ItemStack(ModItems.PRESSURIZED_INK_SAC.get()));
        }
        level.sendParticles(ParticleTypes.SQUID_INK, this.getX(), this.getY(0.5D), this.getZ(),
                12, 0.3D, 0.2D, 0.3D, 0.02D);
        level.playSound(null, this.blockPosition(), this.getSquirtSound(), SoundSource.NEUTRAL, 0.6F, 1.2F);
    }

    /** A monster that hunts the owner under water gets ink in the eyes: blinded, slowed, pushed off and distracted. */
    private void tryInkGuard(ServerLevel level, Player owner, long now) {
        if (now < this.guardReady || !owner.isInWaterOrBubble() || !this.isInWaterOrBubble()
                || this.distanceToSqr(owner) > GUARD_RANGE * GUARD_RANGE) {
            return;
        }
        AABB area = owner.getBoundingBox().inflate(GUARD_RANGE);
        Mob hunter = null;
        double best = Double.MAX_VALUE;
        for (Mob mob : level.getEntitiesOfClass(Mob.class, area,
                m -> m.isAlive() && m instanceof Enemy && m.getTarget() == owner)) {
            double d = mob.distanceToSqr(owner);
            if (d < best) {
                best = d;
                hunter = mob;
            }
        }
        if (hunter == null) {
            return;
        }
        this.guardReady = now + GUARD_COOLDOWN;
        inkMob(level, hunter, owner, 80);
        Vec3 from = this.position().add(0.0D, this.getBbHeight() * 0.5D, 0.0D);
        Vec3 step = hunter.position().add(0.0D, hunter.getBbHeight() * 0.5D, 0.0D).subtract(from).scale(1.0D / 6.0D);
        for (int i = 1; i <= 6; i++) {
            Vec3 p = from.add(step.scale(i));
            level.sendParticles(ParticleTypes.SQUID_INK, p.x, p.y, p.z, 3, 0.08D, 0.08D, 0.08D, 0.0D);
        }
        level.playSound(null, this.blockPosition(), this.getSquirtSound(), SoundSource.NEUTRAL, 0.9F, 0.9F);
        this.triggerAnim(UmrBlockbenchMob.ACTION, "ink");
        if (owner instanceof ServerPlayer serverPlayer) {
            KingSlimeAdvancements.grant(serverPlayer, ADV_INK_GUARD);
        }
    }

    /** A hit that leaves the owner low hides them in an ink cloud and lets them dart away. */
    private void tryRescue(ServerLevel level, Player owner, long now) {
        if (now < this.rescueReady || owner.hurtTime <= 0 || owner.getHealth() > RESCUE_HEALTH
                || !owner.isInWaterOrBubble() || this.distanceToSqr(owner) > GUARD_RANGE * GUARD_RANGE) {
            return;
        }
        this.rescueReady = now + RESCUE_COOLDOWN;
        owner.addEffect(new MobEffectInstance(MobEffects.INVISIBILITY, 100, 0, false, true));
        owner.addEffect(new MobEffectInstance(MobEffects.DOLPHINS_GRACE, 100, 0, false, true));
        AABB area = owner.getBoundingBox().inflate(GUARD_RANGE);
        for (Mob mob : level.getEntitiesOfClass(Mob.class, area, m -> m.isAlive() && m.getTarget() == owner)) {
            inkMob(level, mob, owner, 100);
        }
        level.sendParticles(ParticleTypes.SQUID_INK, owner.getX(), owner.getY(0.5D), owner.getZ(),
                60, 1.2D, 0.8D, 1.2D, 0.05D);
        level.playSound(null, owner.blockPosition(), this.getSquirtSound(), SoundSource.NEUTRAL, 1.0F, 0.7F);
        this.triggerAnim(UmrBlockbenchMob.ACTION, "ink");
    }

    private static void inkMob(ServerLevel level, Mob mob, LivingEntity from, int ticks) {
        mob.addEffect(new MobEffectInstance(MobEffects.BLINDNESS, ticks, 0));
        mob.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, ticks, 1));
        mob.setTarget(null);
        Vec3 push = mob.position().subtract(from.position());
        if (push.lengthSqr() > 1.0E-4D) {
            push = push.normalize().scale(0.6D);
            mob.setDeltaMovement(mob.getDeltaMovement().add(push.x, 0.05D, push.z));
            mob.hurtMarked = true;
        }
        level.sendParticles(ParticleTypes.SQUID_INK, mob.getX(), mob.getY(0.6D), mob.getZ(),
                24, 0.4D, 0.3D, 0.4D, 0.03D);
    }

    // ---------------------------------------------------------------- combat and loot

    @Override
    public boolean hurt(DamageSource source, float amount) {
        boolean hurt = super.hurt(source, amount);
        if (hurt && this.level() instanceof ServerLevel level && this.isAlive()
                && source.getEntity() instanceof LivingEntity attacker) {
            // vanilla squirts ink with the squirt sound right now: play the jet clip with it (replaces "hurt")
            this.triggerAnim(UmrBlockbenchMob.ACTION, "ink");
            this.inkBurst(level, attacker);
        }
        return hurt;
    }

    /** Ink burst when hit: blinds the attacker (never its friend) and everything hunting the squid, then darts off. */
    private void inkBurst(ServerLevel level, LivingEntity attacker) {
        long now = level.getGameTime();
        if (now < this.inkReady) {
            return;
        }
        this.inkReady = now + INK_BURST_COOLDOWN;
        AABB area = this.getBoundingBox().inflate(4.8D);
        for (Mob mob : level.getEntitiesOfClass(Mob.class, area, m -> m.isAlive() && m.getTarget() == this)) {
            mob.addEffect(new MobEffectInstance(MobEffects.BLINDNESS, 70, 0));
            mob.setTarget(null);
        }
        if (!this.isOwnedBy(attacker)) {
            attacker.addEffect(new MobEffectInstance(MobEffects.BLINDNESS, 55, 0));
        }
        Vec3 flee = this.position().subtract(attacker.position());
        if (flee.lengthSqr() > 1.0E-4D) {
            flee = flee.normalize().scale(0.45D);
            this.setDeltaMovement(this.getDeltaMovement().add(flee.x, 0.05D, flee.z));
            this.hurtMarked = true;
        }
        level.sendParticles(ParticleTypes.SQUID_INK, this.getX(), this.getY(0.5D), this.getZ(),
                36, 0.65D, 0.35D, 0.65D, 0.07D);
    }

    @Override
    protected void dropCustomDeathLoot(DamageSource damageSource, int looting, boolean recentlyHit) {
        super.dropCustomDeathLoot(damageSource, looting, recentlyHit);
        if (recentlyHit) {
            // about one in two kills, looting adds up to one more each level; a befriended squid gives ink by feeding
            int count = this.random.nextInt(2 + Math.max(0, looting));
            if (count > 0) {
                this.spawnAtLocation(new ItemStack(ModItems.PRESSURIZED_INK_SAC.get(), count));
            }
        }
    }

    @Override
    public boolean removeWhenFarAway(double distanceToClosestPlayer) {
        return !this.isBefriended() && super.removeWhenFarAway(distanceToClosestPlayer);
    }

    // ---------------------------------------------------------------- save

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        if (this.ownerId != null) {
            tag.putUUID(OWNER_KEY, this.ownerId);
        }
        tag.putBoolean(STAY_KEY, this.staying);
        tag.putLong(DIGEST_UNTIL_KEY, this.digestUntil);
        tag.putInt(DIGEST_FISH_KEY, this.digestFish);
        tag.putLong(GUARD_READY_KEY, this.guardReady);
        tag.putLong(RESCUE_READY_KEY, this.rescueReady);
        tag.putLong(INK_READY_KEY, this.inkReady);
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        this.ownerId = tag.hasUUID(OWNER_KEY) ? tag.getUUID(OWNER_KEY) : null;
        this.staying = tag.getBoolean(STAY_KEY);
        this.digestUntil = tag.getLong(DIGEST_UNTIL_KEY);
        this.digestFish = tag.getInt(DIGEST_FISH_KEY);
        this.guardReady = tag.getLong(GUARD_READY_KEY);
        this.rescueReady = tag.getLong(RESCUE_READY_KEY);
        this.inkReady = tag.getLong(INK_READY_KEY);
    }

    // ---------------------------------------------------------------- model, sounds

    @Override
    public String umrAssetId() {
        return "living_squid";
    }

    @Override
    public boolean umrIsMoving(boolean geckoMoving) {
        // Squids swim by impulse; GeckoLib's limb-swing test stays false in water.
        return this.getDeltaMovement().lengthSqr() > 1.0E-4D;
    }

    @Override
    public String[] umrAbilityClips() {
        return new String[] {"ink"};
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return this.geoCache;
    }

    @Override
    protected SoundEvent getAmbientSound() {
        return ModSounds.LIVING_SQUID_AMBIENT.get();
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return ModSounds.LIVING_SQUID_HURT.get();
    }

    @Override
    protected SoundEvent getDeathSound() {
        return ModSounds.LIVING_SQUID_DEATH.get();
    }

    @Override
    protected SoundEvent getSquirtSound() {
        return ModSounds.LIVING_SQUID_SQUIRT.get();
    }

    /** Swims after its friend while both are in water and the friend is more than four blocks away. */
    static final class FollowOwnerSwimGoal extends Goal {
        private static final double START_DISTANCE = 4.0D;
        private static final double MAX_DISTANCE = 32.0D;
        private final LivingSquidEntity squid;
        @Nullable
        private Player owner;

        FollowOwnerSwimGoal(LivingSquidEntity squid) {
            this.squid = squid;
            this.setFlags(EnumSet.noneOf(Goal.Flag.class));
        }

        @Override
        public boolean canUse() {
            if (!this.squid.isBefriended() || this.squid.isStaying() || !this.squid.isInWaterOrBubble()) {
                return false;
            }
            Player player = this.squid.getOwner();
            if (player == null || !player.isAlive() || player.isSpectator() || !player.isInWaterOrBubble()) {
                return false;
            }
            double d = this.squid.distanceToSqr(player);
            if (d < START_DISTANCE * START_DISTANCE || d > MAX_DISTANCE * MAX_DISTANCE) {
                return false;
            }
            this.owner = player;
            return true;
        }

        @Override
        public boolean canContinueToUse() {
            return this.owner != null && this.owner.isAlive() && this.owner.isInWaterOrBubble()
                    && !this.squid.isStaying() && this.squid.isInWaterOrBubble()
                    && this.squid.distanceToSqr(this.owner) > 2.5D * 2.5D
                    && this.squid.distanceToSqr(this.owner) < MAX_DISTANCE * MAX_DISTANCE;
        }

        @Override
        public void stop() {
            this.owner = null;
        }

        @Override
        public boolean requiresUpdateEveryTick() {
            return true;
        }

        @Override
        public void tick() {
            if (this.owner == null) {
                return;
            }
            Vec3 dir = this.owner.getEyePosition().subtract(this.squid.position());
            if (dir.lengthSqr() < 1.0E-4D) {
                return;
            }
            // a random swim vector has length 0.2; a friend in a hurry swims a little faster
            double speed = this.squid.distanceToSqr(this.owner) > 12.0D * 12.0D ? 0.32D : 0.24D;
            dir = dir.normalize().scale(speed);
            this.squid.setMovementVector((float) dir.x, (float) dir.y, (float) dir.z);
        }
    }
}
