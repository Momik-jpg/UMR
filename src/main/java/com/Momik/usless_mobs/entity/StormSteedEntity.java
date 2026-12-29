package com.Momik.usless_mobs.entity;

import com.Momik.usless_mobs.event.CoreAdvancements;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModSounds;
import java.util.UUID;
import javax.annotation.Nullable;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.TickTask;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.FluidTags;
import net.minecraft.world.DifficultyInstance;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.AgeableMob;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LightningBolt;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.MobType;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.animal.horse.SkeletonHorse;
import net.minecraft.world.entity.animal.horse.SkeletonTrapGoal;
import net.minecraft.world.entity.monster.Skeleton;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.LiquidBlock;
import net.minecraft.world.level.material.FluidState;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraftforge.common.Tags;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.util.GeckoLibUtil;

/**
 * Storm Steed, the UMR rework of the skeleton horse. With a rider it gallops across water and dives when he looks
 * steeply down; thunderstorms and lightning charge it, and the undead leave its rider alone until he strikes them.
 */
public class StormSteedEntity extends SkeletonHorse implements UmrBlockbenchMob {
    /** The rider looks down at least this far to dive. */
    public static final float DIVE_PITCH = 50.0F;
    public static final double CHARGE_SPEED = 0.25D;
    /** Ticks a direct hit by lightning keeps it charged, storm or not. */
    public static final int LIGHTNING_CHARGE = 2400;
    public static final float BONE_REPAIR = 6.0F;
    public static final float BONE_MEAL_REPAIR = 2.0F;
    /** Undead tougher than this are bosses and fear nobody's horse. */
    private static final BabyShape BABY = new BabyShape(1.22F, 0.78F, 0.9F, 1.14F, 14.75F, 0.0F);
    private static final float BOSS_HEALTH = 100.0F;
    private static final int WATER_RIDE_TICKS = 100;
    private static final UUID CHARGE_ID = UUID.fromString("5b0a7f1e-6d0c-4b0e-9a63-2f6d1c1c7e52");
    private static final EntityDataAccessor<Boolean> DATA_CHARGED = SynchedEntityData.defineId(StormSteedEntity.class, EntityDataSerializers.BOOLEAN);

    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);
    private int lightningCharge;
    private int waterRide;

    public StormSteedEntity(EntityType<? extends SkeletonHorse> type, Level level) {
        super(type, level);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return SkeletonHorse.createAttributes().add(Attributes.MAX_HEALTH, 24.0D).add(Attributes.MOVEMENT_SPEED, 0.225D);
    }

    @Override
    protected void defineSynchedData() {
        super.defineSynchedData();
        this.entityData.define(DATA_CHARGED, false);
    }

    // ------------------------------------------------------------------ water

    /** True while the rider steers it under water. */
    public boolean isDiving() {
        return this.getControllingPassenger() instanceof Player rider && rider.getXRot() > DIVE_PITCH;
    }

    @Override
    public boolean canStandOnFluid(FluidState fluid) {
        return fluid.is(FluidTags.WATER) && this.isVehicle() && !this.isDiving();
    }

    @Override
    public void tick() {
        super.tick();
        if (this.isInWater() && this.isVehicle() && !this.isDiving()) {
            boolean surface = CollisionContext.of(this).isAbove(LiquidBlock.STABLE_SHAPE, this.blockPosition(), true)
                    && !this.level().getFluidState(this.blockPosition().above()).is(FluidTags.WATER);
            if (surface) {
                this.setOnGround(true);
            } else { // come up again after a dive
                this.setDeltaMovement(this.getDeltaMovement().multiply(0.9D, 0.5D, 0.9D).add(0.0D, 0.08D, 0.0D));
            }
        }
    }

    // ------------------------------------------------------------------ storm

    public boolean isCharged() {
        return this.entityData.get(DATA_CHARGED);
    }

    public void setCharged(boolean charged) {
        if (charged == this.isCharged()) {
            return;
        }
        this.entityData.set(DATA_CHARGED, charged);
        AttributeInstance speed = this.getAttribute(Attributes.MOVEMENT_SPEED);
        speed.removeModifier(CHARGE_ID);
        if (charged) {
            speed.addTransientModifier(new AttributeModifier(CHARGE_ID, "UMR storm charge", CHARGE_SPEED, AttributeModifier.Operation.MULTIPLY_TOTAL));
            this.playSound(ModSounds.STORM_STEED_CHARGE.get(), 0.7F, 1.2F);
        }
    }

    /** Lightning does it no harm, it feeds it. */
    @Override
    public void thunderHit(ServerLevel level, LightningBolt lightning) {
        this.lightningCharge = LIGHTNING_CHARGE;
        this.heal(this.getMaxHealth());
        this.setCharged(true);
    }

    @Override
    public void aiStep() {
        super.aiStep();
        if (this.level().isClientSide) {
            if (this.isCharged() && this.random.nextInt(4) == 0) {
                this.level().addParticle(ParticleTypes.ELECTRIC_SPARK, this.getRandomX(0.6D), this.getRandomY(), this.getRandomZ(0.6D), 0.0D, 0.0D, 0.0D);
            }
            return;
        }
        if (this.lightningCharge > 0) {
            this.lightningCharge--;
        }
        if (this.tickCount % 20 == 0) {
            this.setCharged(this.lightningCharge > 0 || this.level().isThundering() && this.level().canSeeSky(this.blockPosition()));
            if (this.getControllingPassenger() instanceof Player rider) {
                this.calmUndead(rider);
            }
        }
        if (this.isInWater() && this.getControllingPassenger() instanceof Player rider && !this.isDiving()
                && UmrGait.groundSpeed(this, 0.0F) > 3.0D && ++this.waterRide == WATER_RIDE_TICKS) {
            CoreAdvancements.grant(rider, CoreAdvancements.STORM_STEED_WATER);
        }
    }

    // ------------------------------------------------------------------ undead

    /** Whether this mob lets the rider pass: undead, no boss, and not struck by him just now. */
    public static boolean ignoresRider(Mob mob, LivingEntity rider) {
        return rider instanceof Player && rider.getVehicle() instanceof StormSteedEntity && mob.getMobType() == MobType.UNDEAD
                && !mob.getType().is(Tags.EntityTypes.BOSSES) && mob.getMaxHealth() < BOSS_HEALTH && mob.getLastHurtByMob() != rider;
    }

    /** Undead that were already after him when he mounted. */
    public void calmUndead(Player rider) {
        for (Mob mob : this.level().getEntitiesOfClass(Mob.class, this.getBoundingBox().inflate(24.0D), mob -> mob.getTarget() == rider && ignoresRider(mob, rider))) {
            mob.setTarget(null);
        }
    }

    // ------------------------------------------------------------------ trap

    @Override
    public void setTrap(boolean trap) {
        super.setTrap(trap);
        // vanilla's trap goal would send three vanilla horses along
        this.goalSelector.removeAllGoals(goal -> goal instanceof SkeletonTrapGoal || goal instanceof StormTrapGoal);
        if (trap) {
            this.goalSelector.addGoal(1, new StormTrapGoal(this));
        }
    }

    /** Springs the trap: a bolt, and four skeleton riders on storm steeds. */
    public void springTrap(ServerLevel level) {
        DifficultyInstance difficulty = level.getCurrentDifficultyAt(this.blockPosition());
        this.setTrap(false);
        this.setTamed(true);
        this.setAge(0);
        LightningBolt bolt = EntityType.LIGHTNING_BOLT.create(level);
        if (bolt != null) {
            bolt.moveTo(this.position());
            bolt.setVisualOnly(true);
            level.addFreshEntity(bolt);
        }
        this.mountSkeleton(level, difficulty, this);
        for (int i = 0; i < 3; i++) {
            StormSteedEntity steed = ModEntities.STORM_STEED.get().create(level);
            if (steed == null) {
                continue;
            }
            steed.moveTo(this.getX(), this.getY(), this.getZ(), this.getYRot(), 0.0F);
            steed.finalizeSpawn(level, difficulty, MobSpawnType.TRIGGERED, null, null);
            steed.invulnerableTime = 60;
            steed.setPersistenceRequired();
            steed.setTamed(true);
            steed.setAge(0);
            steed.push(this.random.triangle(0.0D, 1.1485D), 0.0D, this.random.triangle(0.0D, 1.1485D));
            level.addFreshEntity(steed);
            this.mountSkeleton(level, difficulty, steed);
        }
    }

    private void mountSkeleton(ServerLevel level, DifficultyInstance difficulty, StormSteedEntity steed) {
        Skeleton skeleton = EntityType.SKELETON.create(level);
        if (skeleton == null) {
            return;
        }
        skeleton.moveTo(steed.getX(), steed.getY(), steed.getZ(), steed.getYRot(), 0.0F);
        skeleton.finalizeSpawn(level, difficulty, MobSpawnType.TRIGGERED, null, null);
        skeleton.invulnerableTime = 60;
        skeleton.setPersistenceRequired();
        ItemStack helmet = skeleton.getItemBySlot(EquipmentSlot.HEAD);
        int power = (int) (5.0F + difficulty.getSpecialMultiplier() * this.random.nextInt(18));
        skeleton.setItemSlot(EquipmentSlot.HEAD, this.enchant(helmet.isEmpty() ? new ItemStack(Items.IRON_HELMET) : helmet, power));
        skeleton.setItemSlot(EquipmentSlot.MAINHAND, this.enchant(skeleton.getMainHandItem(), power));
        level.addFreshEntity(skeleton);
        skeleton.startRiding(steed, true);
    }

    private ItemStack enchant(ItemStack stack, int power) {
        stack.removeTagKey("Enchantments");
        return EnchantmentHelper.enchantItem(this.random, stack, power, false);
    }

    private static final class StormTrapGoal extends Goal {
        private final StormSteedEntity steed;

        StormTrapGoal(StormSteedEntity steed) {
            this.steed = steed;
        }

        @Override
        public boolean canUse() {
            return this.steed.level().hasNearbyAlivePlayer(this.steed.getX(), this.steed.getY(), this.steed.getZ(), 10.0D);
        }

        @Override
        public void start() {
            // not while the goals are running: the trap removes this goal
            ServerLevel level = (ServerLevel) this.steed.level();
            level.getServer().tell(new TickTask(level.getServer().getTickCount(), () -> {
                if (this.steed.isAlive() && this.steed.isTrap()) {
                    this.steed.springTrap(level);
                }
            }));
        }
    }

    // ------------------------------------------------------------------ care, young, saving

    @Override
    public InteractionResult mobInteract(Player player, InteractionHand hand) {
        ItemStack stack = player.getItemInHand(hand);
        float repair = stack.is(Items.BONE) ? BONE_REPAIR : stack.is(Items.BONE_MEAL) ? BONE_MEAL_REPAIR : 0.0F;
        if (repair > 0.0F && this.isTamed() && this.getHealth() < this.getMaxHealth()) {
            if (!this.level().isClientSide) {
                this.heal(repair);
                this.playSound(ModSounds.STORM_STEED_MEND.get(), 0.8F, 1.0F);
                if (!player.getAbilities().instabuild) {
                    stack.shrink(1);
                }
            }
            return InteractionResult.sidedSuccess(this.level().isClientSide);
        }
        return super.mobInteract(player, hand);
    }

    @Override
    public void setStanding(boolean standing) {
        if (standing && !this.isStanding() && !this.level().isClientSide) {
            this.triggerAnim(ACTION, "rear");
        }
        super.setStanding(standing);
    }

    @Nullable
    @Override
    public AgeableMob getBreedOffspring(ServerLevel level, AgeableMob partner) {
        return ModEntities.STORM_STEED.get().create(level);
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putInt("UmrLightningCharge", this.lightningCharge);
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        this.lightningCharge = tag.getInt("UmrLightningCharge");
    }

    // ------------------------------------------------------------------ GeckoLib

    @Override
    public String umrAssetId() {
        return "storm_steed";
    }

    @Override
    public String[] umrAbilityClips() {
        return new String[] {"rear", "graze"};
    }

    @Override
    public boolean umrHasOptionalBones() {
        return true;
    }

    @Override
    public boolean umrShowBone(String bone) {
        return switch (bone) {
            case "saddle" -> this.isSaddled();
            case "charge" -> this.isCharged();
            default -> true;
        };
    }

    @Override
    public float umrGlowAlpha(float partialTick) {
        return this.isCharged() ? 0.8F + 0.2F * (float) Math.sin((this.tickCount + partialTick) * 0.9F) : 0.75F;
    }

    @Override
    public String umrLocomotionClip(boolean moving) {
        return !moving ? "idle" : UmrGait.groundSpeed(this, 0.0F) > 3.0D ? "run" : "walk";
    }

    /** Blocks/s that the planted feet sweep back at rate 1 (tools/blockbench/audit_ground_speed.py). */
    @Override
    public double umrClipGroundSpeed(String clip) {
        return "walk".equals(clip) ? 1.110D : "run".equals(clip) ? 6.080D : 0.0D;
    }

    @Override
    public float umrHeadLook() {
        return this.isVehicle() ? 0.0F : 0.7F;
    }

    /** Development QA (BlockbenchMobQa). */
    @Override
    public boolean umrQaAction(String action) {
        switch (action) {
            case "saddle" -> this.equipSaddle(null);
            case "charge" -> {
                this.lightningCharge = LIGHTNING_CHARGE;
                this.setCharged(true);
            }
            default -> {
                return false;
            }
        }
        return true;
    }

    /** Foal: long legs, short neck. */
    @Override
    public BabyShape umrBabyShape() {
        return BABY;
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return this.geoCache;
    }
}
