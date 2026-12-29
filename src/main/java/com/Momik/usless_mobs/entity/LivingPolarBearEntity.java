package com.Momik.usless_mobs.entity;

import com.Momik.usless_mobs.event.KingSlimeAdvancements;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModSounds;
import java.util.EnumSet;
import java.util.HashSet;
import java.util.List;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.tags.FluidTags;
import net.minecraft.util.Mth;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.AgeableMob;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.PlayerRideableJumping;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.ai.goal.target.TargetGoal;
import net.minecraft.world.entity.ai.targeting.TargetingConditions;
import net.minecraft.world.entity.animal.Animal;
import net.minecraft.world.entity.animal.Fox;
import net.minecraft.world.entity.animal.PolarBear;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.monster.Creeper;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.material.FluidState;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.util.GeckoLibUtil;

/**
 * Dedicated UMR polar bear; vanilla polar bears keep their vanilla model.
 * Mobliste "Sprintangriff": from 5-12 blocks the bear roars (warning), then gallops at its target and slams into
 * it ({@link #CHARGE_DAMAGE_FACTOR}x damage, knockback, slowness and frost), then needs {@link #CHARGE_COOLDOWN}
 * ticks to recover. A charge stopped by a raised shield stuns the bear.
 *
 * <p>Usefulness: fish (cod, salmon, tropical fish, cooked too) befriend a calm bear (1 in 3 per fish). A befriended
 * bear follows its owner, defends it, never turns on players, eats fish to heal and breed, sometimes catches a fish
 * for its owner when water is near, and an adult carries its owner: fast over snow and through icy water, and the
 * jump key starts a ridden charge that knocks back everything in front.
 */
public final class LivingPolarBearEntity extends PolarBear implements UmrBlockbenchMob, PlayerRideableJumping {
    public static final String BEFRIEND_ADVANCEMENT = "wilds/befriend_polar_bear";
    public static final String FISH_GIFT_ADVANCEMENT = "wilds/polar_bear_fish_gift";
    static final float CHARGE_DAMAGE_FACTOR = 1.35F;
    static final int CHARGE_WINDUP = 10;
    static final int SHIELD_STUN_TICKS = 50;
    static final int RIDE_CHARGE_COOLDOWN = 100;
    static final int FISH_GIFT_MIN = 3600;
    static final int FISH_GIFT_RANGE = 2400;
    private static final BabyShape BABY = new BabyShape(1.35F, 0.8F, 1.1F, 0.8F, 15.0F, 2.5F);
    private static final int CHARGE_COOLDOWN = 160;
    private static final int CHARGE_MAX_TICKS = 50;
    /** Synced: the client needs the owner too, or it would neither steer the ridden bear nor offer the jump charge. */
    private static final EntityDataAccessor<Optional<UUID>> DATA_OWNER =
            SynchedEntityData.defineId(LivingPolarBearEntity.class, EntityDataSerializers.OPTIONAL_UUID);
    private static final EntityDataAccessor<Boolean> DATA_RIDE_CHARGE =
            SynchedEntityData.defineId(LivingPolarBearEntity.class, EntityDataSerializers.BOOLEAN);
    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);
    private final Set<UUID> rideChargeHits = new HashSet<>();
    private int chargeCooldown = 60;
    private int lastRearTick = -100;
    private boolean stay;
    private int fishGiftCooldown = FISH_GIFT_MIN;
    private int rideChargeTicks;
    private int rideChargeCooldown;

    public LivingPolarBearEntity(EntityType<? extends PolarBear> type, Level level) {
        super(type, level);
    }

    @Override
    protected void defineSynchedData() {
        super.defineSynchedData();
        this.entityData.define(DATA_RIDE_CHARGE, false);
        this.entityData.define(DATA_OWNER, Optional.empty());
    }

    @Override
    protected void registerGoals() {
        super.registerGoals();
        this.goalSelector.addGoal(0, new ChargeGoal());
        this.goalSelector.addGoal(1, new StayGoal());
        this.goalSelector.addGoal(3, new FollowOwnerGoal());
        this.targetSelector.addGoal(0, new DefendOwnerGoal());
    }

    @Override
    public void aiStep() {
        super.aiStep();
        if (this.chargeCooldown > 0) {
            this.chargeCooldown--;
        }
        if (this.level().isClientSide) {
            return;
        }
        if (this.rideChargeCooldown > 0) {
            this.rideChargeCooldown--;
        }
        if (this.isVehicle()) {
            // the rider steers; the bear's own goals must not pick fights or walk off
            if (this.getTarget() != null) {
                this.setTarget(null);
            }
            this.getNavigation().stop();
        }
        if (this.rideChargeTicks > 0) {
            this.tickRideCharge();
        }
        if (this.isBefriended()) {
            this.tickFishGift();
        }
    }

    // ---------------------------------------------------------------- befriending

    public boolean isBefriended() {
        return this.getOwnerId() != null;
    }

    public UUID getOwnerId() {
        return this.entityData.get(DATA_OWNER).orElse(null);
    }

    private void setOwnerId(UUID owner) {
        this.entityData.set(DATA_OWNER, Optional.ofNullable(owner));
    }

    public Player getOwner() {
        UUID owner = this.getOwnerId();
        return owner == null ? null : this.level().getPlayerByUUID(owner);
    }

    public boolean isOwnedBy(Entity entity) {
        UUID owner = this.getOwnerId();
        return owner != null && entity != null && owner.equals(entity.getUUID());
    }

    public boolean isStaying() {
        return this.stay;
    }

    public void setStaying(boolean stay) {
        this.stay = stay;
    }

    public void befriend(Player player) {
        this.setOwnerId(player.getUUID());
        this.stay = false;
        this.setTarget(null);
        this.stopBeingAngry();
        this.setPersistenceRequired();
        if (player instanceof ServerPlayer serverPlayer) {
            KingSlimeAdvancements.grant(serverPlayer, BEFRIEND_ADVANCEMENT);
        }
    }

    public static boolean isBearFood(ItemStack stack) {
        return stack.is(Items.COD) || stack.is(Items.SALMON) || stack.is(Items.TROPICAL_FISH)
                || stack.is(Items.COOKED_COD) || stack.is(Items.COOKED_SALMON);
    }

    @Override
    public boolean isFood(ItemStack stack) {
        return isBearFood(stack);
    }

    @Override
    public InteractionResult mobInteract(Player player, InteractionHand hand) {
        ItemStack stack = player.getItemInHand(hand);
        if (!this.isBefriended()) {
            if (isBearFood(stack)) {
                if (this.getTarget() != null || this.isAngry()) {
                    return InteractionResult.PASS; // an angry bear takes no gifts
                }
                if (!this.level().isClientSide) {
                    this.usePlayerItem(player, hand, stack);
                    if (this.random.nextInt(3) == 0) {
                        this.befriend(player);
                        this.level().broadcastEntityEvent(this, (byte) 7);
                        player.displayClientMessage(Component.translatable("entity.usless_mobs.living_polar_bear.befriended"), true);
                    } else {
                        this.level().broadcastEntityEvent(this, (byte) 6);
                    }
                    this.playSound(ModSounds.POLAR_BEAR_AMBIENT.get(), 1.0F, 1.2F);
                }
                return InteractionResult.sidedSuccess(this.level().isClientSide);
            }
            return super.mobInteract(player, hand);
        }
        if (!this.isOwnedBy(player)) {
            return isBearFood(stack) ? InteractionResult.PASS : super.mobInteract(player, hand);
        }
        if (isBearFood(stack) && this.getHealth() < this.getMaxHealth()) {
            if (!this.level().isClientSide) {
                this.usePlayerItem(player, hand, stack);
                this.heal(stack.is(Items.COOKED_COD) || stack.is(Items.COOKED_SALMON) ? 8.0F : 5.0F);
                this.level().broadcastEntityEvent(this, (byte) 7);
            }
            return InteractionResult.sidedSuccess(this.level().isClientSide);
        }
        if (stack.isEmpty()) {
            if (player.isSecondaryUseActive()) {
                if (!this.level().isClientSide) {
                    this.stay = !this.stay;
                    this.getNavigation().stop();
                    this.setTarget(null);
                    player.displayClientMessage(Component.translatable(this.stay
                            ? "entity.usless_mobs.living_polar_bear.stay" : "entity.usless_mobs.living_polar_bear.follow"), true);
                }
                return InteractionResult.sidedSuccess(this.level().isClientSide);
            }
            if (!this.isBaby() && !this.isVehicle()) {
                if (!this.level().isClientSide) {
                    this.stay = false;
                    this.setTarget(null);
                    player.setYRot(this.getYRot());
                    player.setXRot(this.getXRot());
                    player.startRiding(this);
                }
                return InteractionResult.sidedSuccess(this.level().isClientSide);
            }
        }
        return super.mobInteract(player, hand);
    }

    @Override
    public void setTarget(LivingEntity target) {
        if (this.isBefriended() && target != null && (target instanceof Player
                || target instanceof LivingPolarBearEntity other && other.isBefriended()
                || target instanceof Fox
                || this.isVehicle())) {
            return; // a befriended bear never turns on players, its own kind, foxes (vanilla hunt) or anything while carrying a rider
        }
        super.setTarget(target);
    }

    @Override
    public boolean removeWhenFarAway(double distance) {
        return !this.isBefriended() && super.removeWhenFarAway(distance);
    }

    @Override
    public AgeableMob getBreedOffspring(ServerLevel level, AgeableMob partner) {
        LivingPolarBearEntity cub = ModEntities.LIVING_POLAR_BEAR.get().create(level);
        if (cub != null && this.isBefriended()) {
            cub.setOwnerId(this.getOwnerId());
            cub.setPersistenceRequired();
        }
        return cub;
    }

    @Override
    public boolean canMate(Animal other) {
        return other instanceof LivingPolarBearEntity bear && bear.isBefriended() && this.isBefriended() && super.canMate(other);
    }

    private void tickFishGift() {
        if (this.isBaby() || --this.fishGiftCooldown > 0) {
            return;
        }
        this.fishGiftCooldown = FISH_GIFT_MIN + this.random.nextInt(FISH_GIFT_RANGE);
        if (!this.isNearWater()) {
            return;
        }
        this.catchFishForOwner();
    }

    public boolean isNearWater() {
        BlockPos origin = this.blockPosition();
        for (BlockPos pos : BlockPos.betweenClosed(origin.offset(-4, -2, -4), origin.offset(4, 1, 4))) {
            FluidState fluid = this.level().getFluidState(pos);
            if (fluid.is(FluidTags.WATER) && fluid.isSource()) {
                return true;
            }
        }
        return false;
    }

    /** One raw fish (70 % cod, 30 % salmon) at the owner's feet, or at the bear when the owner is far away. */
    public ItemEntity catchFishForOwner() {
        ItemStack fish = new ItemStack(this.random.nextFloat() < 0.3F ? Items.SALMON : Items.COD);
        Player owner = this.getOwner();
        Entity at = owner != null && owner.distanceToSqr(this) < 16.0D * 16.0D ? owner : this;
        ItemEntity item = new ItemEntity(this.level(), at.getX(), at.getY() + 0.3D, at.getZ(), fish);
        item.setPickUpDelay(10);
        this.level().addFreshEntity(item);
        if (this.level() instanceof ServerLevel serverLevel) {
            serverLevel.sendParticles(ParticleTypes.SPLASH, this.getX(), this.getY(0.4D), this.getZ(), 12, 0.4D, 0.2D, 0.4D, 0.1D);
        }
        this.playSound(ModSounds.WATER_SHOT_SPLASH.get(), 0.8F, 1.1F);
        if (owner instanceof ServerPlayer serverPlayer && at == owner) {
            KingSlimeAdvancements.grant(serverPlayer, FISH_GIFT_ADVANCEMENT);
        }
        return item;
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        if (this.isBefriended()) {
            tag.putUUID("UmrBearOwner", this.getOwnerId());
        }
        tag.putBoolean("UmrBearStay", this.stay);
        tag.putInt("UmrBearFishGift", this.fishGiftCooldown);
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        this.setOwnerId(tag.hasUUID("UmrBearOwner") ? tag.getUUID("UmrBearOwner") : null);
        this.stay = tag.getBoolean("UmrBearStay");
        if (tag.contains("UmrBearFishGift")) {
            this.fishGiftCooldown = tag.getInt("UmrBearFishGift");
        }
    }

    // ---------------------------------------------------------------- riding

    @Override
    public LivingEntity getControllingPassenger() {
        return this.isBefriended() && !this.isBaby() && this.getFirstPassenger() instanceof Player player && this.isOwnedBy(player)
                ? player : null;
    }

    @Override
    protected boolean canAddPassenger(Entity passenger) {
        return this.getPassengers().isEmpty() && this.isBefriended() && !this.isBaby();
    }

    @Override
    public double getPassengersRidingOffset() {
        return this.getBbHeight() * 0.78D;
    }

    /** Like a horse, a ridden bear steps up full blocks; otherwise every snow layer edge would stop the ride. */
    @Override
    public float maxUpStep() {
        return this.isVehicle() ? Math.max(1.0F, super.maxUpStep()) : super.maxUpStep();
    }

    @Override
    protected void tickRidden(Player player, Vec3 input) {
        super.tickRidden(player, input);
        this.setRot(player.getYRot(), player.getXRot() * 0.5F);
        this.yRotO = this.yBodyRot = this.yHeadRot = this.getYRot();
        if (this.isInWater() && this.getFluidHeight(FluidTags.WATER) > this.getBbHeight() * 0.45D) {
            // a polar bear swims at the surface with its rider instead of sinking like a horse
            this.setDeltaMovement(this.getDeltaMovement().add(0.0D, 0.045D, 0.0D));
        }
    }

    @Override
    protected Vec3 getRiddenInput(Player player, Vec3 input) {
        float strafe = player.xxa * 0.5F;
        float forward = player.zza < 0.0F ? player.zza * 0.4F : player.zza;
        if (this.isRideCharging()) {
            forward = 1.0F;
        }
        return new Vec3(strafe, 0.0D, forward);
    }

    @Override
    protected float getRiddenSpeed(Player player) {
        float speed = (float) this.getAttributeValue(Attributes.MOVEMENT_SPEED) * 0.85F;
        return this.isRideCharging() ? speed * 1.5F : speed;
    }

    public boolean isRideCharging() {
        return this.entityData.get(DATA_RIDE_CHARGE);
    }

    @Override
    public void onPlayerJump(int power) {
    }

    @Override
    public boolean canJump() {
        return this.isBefriended() && !this.isBaby();
    }

    @Override
    public void handleStartJump(int power) {
        this.startRideCharge(power);
    }

    @Override
    public void handleStopJump() {
    }

    /** Ridden charge: the longer the jump key was held, the longer the dash (0.75 to 1.25 s, about 8 to 14 blocks). */
    public boolean startRideCharge(int power) {
        if (this.level().isClientSide || this.rideChargeCooldown > 0 || this.rideChargeTicks > 0 || !this.isVehicle()) {
            return false;
        }
        this.rideChargeTicks = 15 + Mth.clamp(power, 0, 100) / 10;
        this.rideChargeHits.clear();
        this.entityData.set(DATA_RIDE_CHARGE, true);
        this.setSprinting(true);
        this.playSound(ModSounds.POLAR_BEAR_CHARGE.get(), 1.2F, this.getVoicePitch());
        return true;
    }

    private void tickRideCharge() {
        Vec3 look = Vec3.directionFromRotation(0.0F, this.getYRot());
        AABB front = this.getBoundingBox().move(look.scale(0.9D)).inflate(0.4D, 0.2D, 0.4D);
        List<LivingEntity> victims = this.level().getEntitiesOfClass(LivingEntity.class, front, e -> e != this
                && e.isAlive() && !this.hasPassenger(e) && !this.isOwnedBy(e)
                && !Companions.belongsTo(e, this.getOwnerId())
                && !(e instanceof LivingPolarBearEntity bear && bear.isBefriended())
                && !this.rideChargeHits.contains(e.getUUID()));
        for (LivingEntity victim : victims) {
            this.rideChargeHits.add(victim.getUUID());
            Entity rider = this.getControllingPassenger();
            float damage = (float) this.getAttributeValue(Attributes.ATTACK_DAMAGE);
            if (victim.hurt(rider instanceof Player p ? this.damageSources().playerAttack(p) : this.damageSources().mobAttack(this), damage)) {
                victim.knockback(1.2D, -look.x, -look.z);
                victim.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 60, 1));
                if (this.level() instanceof ServerLevel serverLevel) {
                    serverLevel.sendParticles(ParticleTypes.SNOWFLAKE, victim.getX(), victim.getY(0.6D), victim.getZ(), 14, 0.3D, 0.2D, 0.3D, 0.04D);
                }
            }
        }
        if (this.tickCount % 3 == 0 && this.level() instanceof ServerLevel serverLevel) {
            serverLevel.sendParticles(ParticleTypes.SNOWFLAKE, this.getX(), this.getY(0.1D), this.getZ(), 5, 0.35D, 0.05D, 0.35D, 0.03D);
        }
        if (--this.rideChargeTicks <= 0 || !this.isVehicle()) {
            this.rideChargeTicks = 0;
            this.rideChargeCooldown = RIDE_CHARGE_COOLDOWN;
            this.entityData.set(DATA_RIDE_CHARGE, false);
            this.setSprinting(false);
        }
    }

    // ---------------------------------------------------------------- fighting

    /** The rearing paw strike starts when the bear stands up for its warning (~10 ticks before the hit). */
    @Override
    public void setStanding(boolean standing) {
        if (standing && !this.isStanding() && !this.level().isClientSide) {
            this.lastRearTick = this.tickCount;
            this.triggerAnim(UmrBlockbenchMob.ACTION, "attack");
        }
        super.setStanding(standing);
    }

    @Override
    public boolean doHurtTarget(Entity target) {
        boolean hit = super.doHurtTarget(target);
        if (hit && !this.level().isClientSide && this.tickCount - this.lastRearTick > 15) {
            this.triggerAnim(UmrBlockbenchMob.ACTION, "attack"); // hit without a warning stand
        }
        return hit;
    }

    @Override
    public boolean umrAutoAttackAnimation() {
        return false; // see setStanding / doHurtTarget; the charge impact plays "charge"
    }

    @Override
    public String[] umrAbilityClips() {
        return new String[] {"charge"};
    }

    @Override
    public String umrLocomotionClip(boolean moving) {
        if (!moving) {
            return "idle";
        }
        return this.isSprinting() || this.isRideCharging() ? "run" : "walk";
    }

    /**
     * Planted paws: walk 12.5 px stride / 0.33 s stance = 37.9 px/s, run (gallop) 13 px / 0.065 s =
     * 200 px/s at render scale 1.0. Ground speed = 43.17 * speed^2 b/s: wander 0.27 -> 3.15 b/s (walk
     * x1.33), melee chase 0.27 * 1.25 -> 4.92 b/s (walk x2.08), charge 0.27 * 1.3 (sprinting) * 2.1
     * -> 23.4 b/s (run x1.87).
     */
    @Override
    public double umrClipGroundSpeed(String clip) {
        return switch (clip) {
            case "walk" -> 37.9D / 16.0D;
            case "run" -> 200.6D / 16.0D;
            default -> 0.0D;
        };
    }

    @Override
    public double[] umrLocomotionRateLimits(String clip) {
        return "run".equals(clip) ? new double[] {0.6D, 2.0D} : new double[] {0.5D, 2.2D};
    }

    /**
     * Roar ({@link #CHARGE_WINDUP} ticks, the bear stops and paws the snow), then gallop at the target and slam into
     * it once; ends on impact, on timeout or when the target is lost. A raised shield stops the slam and stuns the bear.
     */
    private final class ChargeGoal extends Goal {
        private int ticks;
        private int windup;
        private boolean hit;

        ChargeGoal() {
            this.setFlags(EnumSet.of(Goal.Flag.MOVE, Goal.Flag.LOOK));
        }

        private LivingEntity target() {
            LivingEntity target = LivingPolarBearEntity.this.getTarget();
            return target != null && target.isAlive() ? target : null;
        }

        @Override
        public boolean canUse() {
            LivingEntity target = this.target();
            LivingPolarBearEntity bear = LivingPolarBearEntity.this;
            if (target == null || bear.chargeCooldown > 0 || bear.isBaby() || bear.isVehicle()
                    || bear.hasEffect(MobEffects.MOVEMENT_SLOWDOWN)) {
                return false;
            }
            double distance = bear.distanceToSqr(target);
            return distance > 25.0D && distance < 144.0D && bear.hasLineOfSight(target);
        }

        @Override
        public boolean canContinueToUse() {
            return !this.hit && this.ticks > 0 && this.target() != null && !LivingPolarBearEntity.this.isVehicle();
        }

        @Override
        public void start() {
            LivingPolarBearEntity bear = LivingPolarBearEntity.this;
            this.ticks = CHARGE_MAX_TICKS + CHARGE_WINDUP;
            this.windup = CHARGE_WINDUP;
            this.hit = false;
            bear.getNavigation().stop();
            bear.playSound(ModSounds.POLAR_BEAR_CHARGE.get(), 1.3F, 0.7F); // fair warning before the gallop
            if (bear.level() instanceof ServerLevel serverLevel) {
                serverLevel.sendParticles(ParticleTypes.SNOWFLAKE, bear.getX(), bear.getY(0.1D), bear.getZ(),
                        16, 0.5D, 0.05D, 0.5D, 0.05D);
            }
        }

        @Override
        public void stop() {
            LivingPolarBearEntity.this.setSprinting(false);
            if (LivingPolarBearEntity.this.chargeCooldown < CHARGE_COOLDOWN) {
                LivingPolarBearEntity.this.chargeCooldown = CHARGE_COOLDOWN;
            }
            LivingPolarBearEntity.this.getNavigation().stop();
        }

        @Override
        public boolean requiresUpdateEveryTick() {
            return true;
        }

        @Override
        public void tick() {
            LivingEntity target = this.target();
            if (target == null) {
                return;
            }
            this.ticks--;
            LivingPolarBearEntity bear = LivingPolarBearEntity.this;
            bear.getLookControl().setLookAt(target, 30.0F, 30.0F);
            if (this.windup > 0) {
                if (--this.windup == 0) {
                    bear.setSprinting(true);
                }
                return;
            }
            bear.getNavigation().moveTo(target, 2.1D);
            double reach = bear.getBbWidth() * 0.5D + target.getBbWidth() * 0.5D + 0.9D;
            if (bear.distanceToSqr(target) <= reach * reach) {
                this.hit = true;
                bear.slam(target);
            }
        }
    }

    /** The charge impact; package-private for the GameTests. Returns false when a shield stopped it. */
    public boolean slam(LivingEntity target) {
        this.triggerAnim(UmrBlockbenchMob.ACTION, "charge");
        this.playSound(ModSounds.POLAR_BEAR_CHARGE.get(), 1.2F, this.getVoicePitch()); // roar on the slam key
        DamageSource source = this.damageSources().mobAttack(this);
        if (target.isBlocking() && target.isDamageSourceBlocked(source)) {
            target.hurt(source, 1.0F); // lets the shield take its durability hit and play its sound
            this.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, SHIELD_STUN_TICKS, 3));
            this.addEffect(new MobEffectInstance(MobEffects.WEAKNESS, SHIELD_STUN_TICKS, 0));
            this.chargeCooldown = CHARGE_COOLDOWN + SHIELD_STUN_TICKS;
            float yaw = this.getYRot() * Mth.DEG_TO_RAD;
            this.knockback(0.6D, -Mth.sin(yaw), Mth.cos(yaw));
            if (this.level() instanceof ServerLevel serverLevel) {
                serverLevel.sendParticles(ParticleTypes.CRIT, this.getX(), this.getY(1.1D), this.getZ(), 10, 0.3D, 0.2D, 0.3D, 0.1D);
            }
            return false;
        }
        float damage = (float) this.getAttributeValue(Attributes.ATTACK_DAMAGE) * CHARGE_DAMAGE_FACTOR;
        if (target.hurt(source, damage)) {
            float yaw = this.getYRot() * Mth.DEG_TO_RAD;
            target.knockback(1.4D, Mth.sin(yaw), -Mth.cos(yaw));
            target.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 40, 1));
            target.setTicksFrozen(Math.max(target.getTicksFrozen(), 120));
            this.doEnchantDamageEffects(this, target);
            if (this.level() instanceof ServerLevel serverLevel) {
                serverLevel.sendParticles(ParticleTypes.SNOWFLAKE, target.getX(), target.getY(0.65D), target.getZ(),
                        18, 0.35D, 0.25D, 0.35D, 0.04D);
            }
        }
        return true;
    }

    /** "Stay": a befriended bear that was told to wait does not wander or follow. */
    private final class StayGoal extends Goal {
        StayGoal() {
            this.setFlags(EnumSet.of(Goal.Flag.MOVE, Goal.Flag.JUMP));
        }

        @Override
        public boolean canUse() {
            LivingPolarBearEntity bear = LivingPolarBearEntity.this;
            return bear.isBefriended() && bear.stay && bear.getTarget() == null && !bear.isInWater();
        }

        @Override
        public void start() {
            LivingPolarBearEntity.this.getNavigation().stop();
        }
    }

    private final class FollowOwnerGoal extends Goal {
        private Player owner;
        private int recalc;

        FollowOwnerGoal() {
            this.setFlags(EnumSet.of(Goal.Flag.MOVE, Goal.Flag.LOOK));
        }

        @Override
        public boolean canUse() {
            LivingPolarBearEntity bear = LivingPolarBearEntity.this;
            if (!bear.isBefriended() || bear.stay || bear.isVehicle() || bear.getTarget() != null) {
                return false;
            }
            Player owner = bear.getOwner();
            if (owner == null || owner.isSpectator() || bear.distanceToSqr(owner) < 10.0D * 10.0D) {
                return false;
            }
            this.owner = owner;
            return true;
        }

        @Override
        public boolean canContinueToUse() {
            LivingPolarBearEntity bear = LivingPolarBearEntity.this;
            return this.owner != null && this.owner.isAlive() && !bear.stay && bear.getTarget() == null
                    && bear.distanceToSqr(this.owner) > 4.0D * 4.0D;
        }

        @Override
        public void start() {
            this.recalc = 0;
        }

        @Override
        public void stop() {
            this.owner = null;
            LivingPolarBearEntity.this.getNavigation().stop();
        }

        @Override
        public void tick() {
            LivingPolarBearEntity bear = LivingPolarBearEntity.this;
            bear.getLookControl().setLookAt(this.owner, 10.0F, bear.getMaxHeadXRot());
            if (--this.recalc > 0) {
                return;
            }
            this.recalc = 10;
            if (bear.distanceToSqr(this.owner) > 24.0D * 24.0D && Companions.toOwner(bear, this.owner)) {
                return;
            }
            bear.getNavigation().moveTo(this.owner, 1.25D);
        }
    }

    /** Like a wolf: attacks what hurt its owner and what its owner attacks (never creepers or players). */
    private final class DefendOwnerGoal extends TargetGoal {
        private LivingEntity candidate;
        private int lastHurtBy;
        private int lastHurt;

        DefendOwnerGoal() {
            super(LivingPolarBearEntity.this, false);
            this.setFlags(EnumSet.of(Goal.Flag.TARGET));
        }

        @Override
        public boolean canUse() {
            LivingPolarBearEntity bear = LivingPolarBearEntity.this;
            if (!bear.isBefriended() || bear.stay || bear.isVehicle() || bear.isBaby()) {
                return false;
            }
            Player owner = bear.getOwner();
            if (owner == null) {
                return false;
            }
            LivingEntity attacker = owner.getLastHurtByMob();
            if (attacker != null && owner.getLastHurtByMobTimestamp() != this.lastHurtBy && this.wanted(attacker)) {
                this.candidate = attacker;
                this.lastHurtBy = owner.getLastHurtByMobTimestamp();
                return this.canAttack(attacker, TargetingConditions.DEFAULT);
            }
            LivingEntity victim = owner.getLastHurtMob();
            if (victim != null && owner.getLastHurtMobTimestamp() != this.lastHurt && this.wanted(victim)) {
                this.candidate = victim;
                this.lastHurt = owner.getLastHurtMobTimestamp();
                return this.canAttack(victim, TargetingConditions.DEFAULT);
            }
            return false;
        }

        private boolean wanted(LivingEntity entity) {
            return !(entity instanceof Creeper) && !(entity instanceof Player) && entity != LivingPolarBearEntity.this
                    && !(entity instanceof LivingPolarBearEntity bear && bear.isBefriended());
        }

        @Override
        public void start() {
            this.mob.setTarget(this.candidate);
            super.start();
        }
    }

    public static AttributeSupplier.Builder createAttributes() {
        return PolarBear.createAttributes()
                .add(Attributes.MAX_HEALTH, 36.0D)
                .add(Attributes.ATTACK_DAMAGE, 7.0D)
                .add(Attributes.MOVEMENT_SPEED, 0.27D);
    }

    @Override
    protected SoundEvent getAmbientSound() {
        return ModSounds.POLAR_BEAR_AMBIENT.get();
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return ModSounds.POLAR_BEAR_HURT.get();
    }

    @Override
    protected SoundEvent getDeathSound() {
        return ModSounds.POLAR_BEAR_DEATH.get();
    }

    @Override
    public String umrAssetId() {
        return "living_polar_bear";
    }

    @Override
    public float umrHeadLook() {
        return 0.8F;
    }

    /** Cub. */
    @Override
    public BabyShape umrBabyShape() {
        return BABY;
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return this.geoCache;
    }
}
