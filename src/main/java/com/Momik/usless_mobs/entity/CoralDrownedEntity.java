package com.Momik.usless_mobs.entity;

import com.Momik.usless_mobs.event.LivingDropsHandler;
import com.Momik.usless_mobs.registry.EditionRegister;
import com.Momik.usless_mobs.registry.ModItems;
import com.Momik.usless_mobs.registry.ModSounds;
import java.util.Map;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.FluidTags;
import net.minecraft.util.RandomSource;
import net.minecraft.world.Difficulty;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.RemoveBlockGoal;
import net.minecraft.world.entity.animal.Turtle;
import net.minecraft.world.entity.animal.axolotl.Axolotl;
import net.minecraft.world.entity.monster.Drowned;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.ServerLevelAccessor;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.mysith.registry.ModParticles;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.util.GeckoLibUtil;

/**
 * Korallen-Ertrunkener, the Core replacement for most Drowned.
 *
 * <p>Because Core swaps about two out of three Drowned for this mob, it is tuned as an improved
 * everyday Drowned and not as a mini boss: a little tougher than vanilla (26 HP), clearly
 * telegraphed water tricks, and a reason to hunt it (coral scales, living coral, nautilus shells).
 * As a reef keeper it spares sea turtles and their eggs and slowly brings dead coral back to life
 * while it has nothing to fight.
 */
public class CoralDrownedEntity extends Drowned implements UmrBlockbenchMob {
    public static final double MAX_HEALTH = 26.0D;
    public static final double ATTACK_DAMAGE = 3.5D;
    /** Blocks around the mob that the reef keeper looks at for dead coral. */
    public static final int REEF_RADIUS = 4;
    /** Dead coral of every kind and the living block it turns back into. */
    public static final Map<Block, Block> DEAD_TO_LIVING_CORAL = Map.ofEntries(
            Map.entry(Blocks.DEAD_TUBE_CORAL_BLOCK, Blocks.TUBE_CORAL_BLOCK),
            Map.entry(Blocks.DEAD_BRAIN_CORAL_BLOCK, Blocks.BRAIN_CORAL_BLOCK),
            Map.entry(Blocks.DEAD_BUBBLE_CORAL_BLOCK, Blocks.BUBBLE_CORAL_BLOCK),
            Map.entry(Blocks.DEAD_FIRE_CORAL_BLOCK, Blocks.FIRE_CORAL_BLOCK),
            Map.entry(Blocks.DEAD_HORN_CORAL_BLOCK, Blocks.HORN_CORAL_BLOCK),
            Map.entry(Blocks.DEAD_TUBE_CORAL, Blocks.TUBE_CORAL),
            Map.entry(Blocks.DEAD_BRAIN_CORAL, Blocks.BRAIN_CORAL),
            Map.entry(Blocks.DEAD_BUBBLE_CORAL, Blocks.BUBBLE_CORAL),
            Map.entry(Blocks.DEAD_FIRE_CORAL, Blocks.FIRE_CORAL),
            Map.entry(Blocks.DEAD_HORN_CORAL, Blocks.HORN_CORAL),
            Map.entry(Blocks.DEAD_TUBE_CORAL_FAN, Blocks.TUBE_CORAL_FAN),
            Map.entry(Blocks.DEAD_BRAIN_CORAL_FAN, Blocks.BRAIN_CORAL_FAN),
            Map.entry(Blocks.DEAD_BUBBLE_CORAL_FAN, Blocks.BUBBLE_CORAL_FAN),
            Map.entry(Blocks.DEAD_FIRE_CORAL_FAN, Blocks.FIRE_CORAL_FAN),
            Map.entry(Blocks.DEAD_HORN_CORAL_FAN, Blocks.HORN_CORAL_FAN),
            Map.entry(Blocks.DEAD_TUBE_CORAL_WALL_FAN, Blocks.TUBE_CORAL_WALL_FAN),
            Map.entry(Blocks.DEAD_BRAIN_CORAL_WALL_FAN, Blocks.BRAIN_CORAL_WALL_FAN),
            Map.entry(Blocks.DEAD_BUBBLE_CORAL_WALL_FAN, Blocks.BUBBLE_CORAL_WALL_FAN),
            Map.entry(Blocks.DEAD_FIRE_CORAL_WALL_FAN, Blocks.FIRE_CORAL_WALL_FAN),
            Map.entry(Blocks.DEAD_HORN_CORAL_WALL_FAN, Blocks.HORN_CORAL_WALL_FAN));
    private static final Item[] CORAL_FANS = {Items.TUBE_CORAL_FAN, Items.BRAIN_CORAL_FAN, Items.BUBBLE_CORAL_FAN,
            Items.FIRE_CORAL_FAN, Items.HORN_CORAL_FAN};

    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);
    private int waterGripCooldown = 80;
    private int coralGuardCooldown = 140;
    private int coralSurgeCooldown = 160;
    /** Mobliste "Wasserbändigen": a water bolt from 4-12 blocks (a fan of three on Hard), also on land. */
    private int waterBendCooldown = 60;
    private int reefCareCooldown = 200;
    private int coralSurgeWarmup = 0;
    private Vec3 coralSurgeOrigin = Vec3.ZERO;
    private Vec3 coralSurgeDirection = Vec3.ZERO;

    // Kein setCustomName im Konstruktor: der Anzeigename kommt aus dem EntityType-Lang-Key.
    // Ein Custom Name würde jeden Coral Drowned vom Despawnen ausnehmen (Ozean läuft voll).
    public CoralDrownedEntity(EntityType<? extends Drowned> entityType, Level level) {
        super(entityType, level);
        this.xpReward = 8;
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Drowned.createAttributes()
                .add(Attributes.MAX_HEALTH, MAX_HEALTH)
                .add(Attributes.MOVEMENT_SPEED, 0.26D)
                .add(Attributes.ATTACK_DAMAGE, ATTACK_DAMAGE)
                .add(Attributes.FOLLOW_RANGE, 32.0D)
                .add(Attributes.KNOCKBACK_RESISTANCE, 0.15D);
    }

    // Vanilla Zombie.handleAttributes() randomisiert Reinforcement-Chance + Difficulty-Modifier
    // und greift dabei auf SPAWN_REINFORCEMENTS_CHANCE/ARMOR zu. Beim Coral Drowned führte das
    // beim finalizeSpawn (Ei, Naturspawn, OceanMobSpawnHandler) zu einer NPE. Wir nutzen feste,
    // in createAttributes() definierte Werte und überschreiben das null-sicher: kein Zombie-
    // Reinforcement, keine zufälligen Modifier.
    @Override
    protected void handleAttributes(float difficulty) {
        AttributeInstance reinforcements = this.getAttribute(Attributes.SPAWN_REINFORCEMENTS_CHANCE);
        if (reinforcements != null) {
            reinforcements.setBaseValue(0.0D);
        }
    }

    @Override
    protected void registerGoals() {
        super.registerGoals();
        // reef keeper: no trampling of turtle eggs (Zombie's egg-breaking goal is a RemoveBlockGoal)
        this.goalSelector.removeAllGoals(goal -> goal instanceof RemoveBlockGoal);
    }

    /** Sea turtles are never a target; an axolotl only when it attacked first. */
    public boolean sparesTarget(LivingEntity target) {
        if (target instanceof Turtle) {
            return true;
        }
        return target instanceof Axolotl && target != this.getLastHurtByMob();
    }

    @Override
    public void setTarget(LivingEntity target) {
        if (target != null && sparesTarget(target)) {
            return;
        }
        super.setTarget(target);
    }

    @SuppressWarnings("unchecked")
    public static boolean checkCoralDrownedSpawnRules(EntityType<CoralDrownedEntity> entityType, LevelAccessor level, MobSpawnType spawnType, BlockPos pos, RandomSource random) {
        if (!(level instanceof ServerLevelAccessor serverLevel)) {
            return false;
        }
        return Monster.checkMonsterSpawnRules((EntityType<? extends Monster>) (EntityType<?>) entityType, serverLevel, spawnType, pos, random);
    }

    /** Number of water bolts per cast: one, a fan of three on Hard. */
    public static int waterBoltCount(Difficulty difficulty) {
        return difficulty == Difficulty.HARD ? 3 : 1;
    }

    /** A Coral Drowned with a trident throws the trident instead of bending water. */
    public boolean canBendWater() {
        return !this.getMainHandItem().is(Items.TRIDENT);
    }

    @Override
    public void aiStep() {
        super.aiStep();
        if (this.level().isClientSide) {
            return;
        }

        if (this.waterGripCooldown > 0) {
            this.waterGripCooldown--;
        }
        if (this.coralGuardCooldown > 0) {
            this.coralGuardCooldown--;
        }
        if (this.coralSurgeCooldown > 0) {
            this.coralSurgeCooldown--;
        }
        tickCoralSurgeWarmup();

        // a better swimmer than a plain Drowned, but no permanent damage resistance
        if (this.isInWaterOrBubble() && this.tickCount % 70 == 0) {
            this.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SPEED, 90, 0, false, false));
        }

        if (this.isInWaterOrBubble() && this.level() instanceof ServerLevel serverLevel && this.tickCount % 14 == 0) {
            serverLevel.sendParticles(ModParticles.CORAL_FLECK.get(),
                    this.getX(), this.getY(0.75D), this.getZ(),
                    4, 0.24D, 0.28D, 0.24D, 0.015D);
        }

        LivingEntity target = this.getTarget();
        boolean fighting = target != null && target.isAlive();
        if (!fighting) {
            tickReefCare();
            return;
        }
        Difficulty difficulty = this.level().getDifficulty();
        if (difficulty != Difficulty.EASY && this.waterGripCooldown <= 0
                && this.isInWaterOrBubble() && this.distanceToSqr(target) > 2.5D * 2.5D
                && this.distanceToSqr(target) <= 10.0D * 10.0D && this.hasLineOfSight(target)) {
            waterGrip(target);
            this.waterGripCooldown = difficulty == Difficulty.HARD ? 100 : 140;
        }
        if (this.waterBendCooldown > 0) {
            this.waterBendCooldown--;
        } else if (canBendWater() && this.coralSurgeWarmup <= 0 && this.hasLineOfSight(target)
                && this.distanceToSqr(target) > 4.0D * 4.0D && this.distanceToSqr(target) <= 12.0D * 12.0D) {
            bendWater(target);
            this.waterBendCooldown = difficulty == Difficulty.HARD ? 55 : 75;
        }
        if (difficulty != Difficulty.EASY && this.coralSurgeCooldown <= 0 && this.coralSurgeWarmup <= 0
                && this.isInWaterOrBubble() && this.distanceToSqr(target) > 4.0D * 4.0D
                && this.distanceToSqr(target) <= 12.0D * 12.0D && this.hasLineOfSight(target)) {
            startCoralSurge(target);
            this.coralSurgeCooldown = difficulty == Difficulty.HARD ? 160 : 220;
        }
    }

    @Override
    public boolean hurt(DamageSource source, float amount) {
        boolean hurt = super.hurt(source, amount);
        if (hurt && !this.level().isClientSide && this.coralGuardCooldown <= 0 && this.isAlive()
                && this.getHealth() <= this.getMaxHealth() * 0.4F) {
            this.coralGuardCooldown = 400;
            this.addEffect(new MobEffectInstance(MobEffects.DAMAGE_RESISTANCE, 80, 0));
            this.addEffect(new MobEffectInstance(MobEffects.ABSORPTION, 80, 0));
            if (this.level() instanceof ServerLevel serverLevel) {
                serverLevel.sendParticles(ModParticles.CORAL_FLECK.get(),
                        this.getX(), this.getY(0.8D), this.getZ(),
                        32, 0.55D, 0.45D, 0.55D, 0.03D);
            }
            this.playSound(ModSounds.CORAL_DROWNED_BOLT.get(), 1.0F, 0.9F);
        }
        return hurt;
    }

    private void waterGrip(LivingEntity target) {
        Vec3 pull = this.position().subtract(target.position()).multiply(1.0D, 0.0D, 1.0D);
        if (pull.lengthSqr() > 0.01D) {
            pull = pull.normalize().scale(0.6D);
            target.setDeltaMovement(target.getDeltaMovement().add(pull.x, 0.1D, pull.z));
            target.hurtMarked = true;
        }
        target.hurt(this.damageSources().mobAttack(this), this.level().getDifficulty() == Difficulty.HARD ? 3.0F : 2.0F);
        target.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 60, 0));
        if (this.level() instanceof ServerLevel serverLevel) {
            serverLevel.sendParticles(ModParticles.CORAL_FLECK.get(),
                    target.getX(), target.getY(0.55D), target.getZ(),
                    30, 0.45D, 0.22D, 0.45D, 0.055D);
            serverLevel.playSound(null, target.blockPosition(), ModSounds.CORAL_DROWNED_BOLT.get(), SoundSource.HOSTILE, 1.0F, 0.85F);
        }
    }

    private void bendWater(LivingEntity target) {
        this.triggerAnim(UmrBlockbenchMob.ACTION, "bend");
        // the bolts leave now: a short water whoosh (0.5 s, instant attack) instead of silence
        this.playSound(ModSounds.CORAL_DROWNED_BOLT.get(), 0.7F, 1.15F);
        int bolts = waterBoltCount(this.level().getDifficulty());
        int half = bolts / 2;
        for (int i = -half; i <= half; i++) {
            WaterShotProjectile shot = new WaterShotProjectile(this.level(), this, i == 0 ? 3.0F : 1.5F, 40);
            shot.setPos(this.getX(), this.getEyeY() - 0.3D, this.getZ());
            shot.aimAt(target, 1.15F);
            // spread the side bolts a little to the left and right of the aim
            shot.setDeltaMovement(shot.getDeltaMovement().yRot(i * 0.16F));
            this.level().addFreshEntity(shot);
        }
    }

    private void startCoralSurge(LivingEntity target) {
        Vec3 direction = target.position().subtract(this.position()).multiply(1.0D, 0.0D, 1.0D);
        if (direction.lengthSqr() < 0.01D) {
            direction = this.getLookAngle().multiply(1.0D, 0.0D, 1.0D);
        }
        this.coralSurgeDirection = direction.normalize();
        this.coralSurgeOrigin = this.position().add(this.coralSurgeDirection.scale(0.8D));
        this.coralSurgeWarmup = 24;
        this.triggerAnim(UmrBlockbenchMob.ACTION, "surge");
        this.playSound(ModSounds.CORAL_DROWNED_SURGE.get(), 0.9F, 0.72F);
    }

    private void tickCoralSurgeWarmup() {
        if (this.coralSurgeWarmup <= 0 || !(this.level() instanceof ServerLevel serverLevel)) {
            return;
        }
        this.coralSurgeWarmup--;
        for (double step = 0.7D; step <= 7.5D; step += 0.8D) {
            Vec3 pos = this.coralSurgeOrigin.add(this.coralSurgeDirection.scale(step));
            serverLevel.sendParticles(ModParticles.CORAL_FLECK.get(), pos.x, this.getY(0.35D), pos.z,
                    2, 0.2D, 0.12D, 0.2D, 0.01D);
        }
        if (this.coralSurgeWarmup <= 0) {
            releaseCoralSurge(serverLevel);
        }
    }

    private void releaseCoralSurge(ServerLevel serverLevel) {
        if (this.coralSurgeDirection.lengthSqr() < 0.01D) {
            return;
        }
        AABB area = new AABB(this.coralSurgeOrigin, this.coralSurgeOrigin.add(this.coralSurgeDirection.scale(7.5D))).inflate(1.2D, 1.0D, 1.2D);
        Vec3 side = new Vec3(-this.coralSurgeDirection.z, 0.0D, this.coralSurgeDirection.x);
        for (LivingEntity living : this.level().getEntitiesOfClass(LivingEntity.class, area,
                living -> living.isAlive() && living != this && !(living instanceof Drowned)
                        && !sparesTarget(living) && this.hasLineOfSight(living))) {
            Vec3 offset = living.position().subtract(this.coralSurgeOrigin).multiply(1.0D, 0.0D, 1.0D);
            double along = offset.dot(this.coralSurgeDirection);
            double sideDistance = Math.abs(offset.dot(side));
            if (along < 0.0D || along > 7.5D || sideDistance > 1.15D) {
                continue;
            }
            living.hurt(this.damageSources().mobAttack(this), this.level().getDifficulty() == Difficulty.HARD ? 5.0F : 3.0F);
            living.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 60, 0));
            living.setDeltaMovement(living.getDeltaMovement().add(this.coralSurgeDirection.x * 0.7D, 0.12D, this.coralSurgeDirection.z * 0.7D));
            living.hurtMarked = true;
        }
        for (double step = 0.5D; step <= 7.5D; step += 0.45D) {
            Vec3 pos = this.coralSurgeOrigin.add(this.coralSurgeDirection.scale(step));
            serverLevel.sendParticles(ParticleTypes.SPLASH, pos.x, this.getY(0.35D), pos.z,
                    5, 0.28D, 0.15D, 0.28D, 0.06D);
        }
        serverLevel.playSound(null, this.blockPosition(), ModSounds.CORAL_DROWNED_SURGE.get(), SoundSource.HOSTILE, 1.0F, 1.0F);
    }

    /** Idle reef care: now and then one dead coral within {@link #REEF_RADIUS} blocks comes back to life. */
    private void tickReefCare() {
        if (this.reefCareCooldown > 0) {
            this.reefCareCooldown--;
            return;
        }
        this.reefCareCooldown = 160 + this.random.nextInt(120);
        if (!this.isInWaterOrBubble()) {
            return;
        }
        BlockPos origin = this.blockPosition();
        // a few random looks per try keep it cheap; a reef with dead coral is still healed within minutes
        for (int attempt = 0; attempt < 12; attempt++) {
            BlockPos pos = origin.offset(this.random.nextInt(REEF_RADIUS * 2 + 1) - REEF_RADIUS,
                    this.random.nextInt(5) - 2, this.random.nextInt(REEF_RADIUS * 2 + 1) - REEF_RADIUS);
            if (reviveCoral(pos)) {
                return;
            }
        }
    }

    /**
     * Turns dead coral at {@code pos} back into living coral when it can survive there (a coral block
     * needs water next to it, a coral plant or fan has to be waterlogged).
     *
     * @return whether a coral was revived
     */
    public boolean reviveCoral(BlockPos pos) {
        Level level = this.level();
        BlockState state = level.getBlockState(pos);
        Block living = DEAD_TO_LIVING_CORAL.get(state.getBlock());
        if (living == null || !coralCanLive(level, pos, state)) {
            return false;
        }
        level.setBlock(pos, living.withPropertiesOf(state), Block.UPDATE_ALL);
        if (level instanceof ServerLevel serverLevel) {
            serverLevel.sendParticles(ModParticles.CORAL_FLECK.get(),
                    pos.getX() + 0.5D, pos.getY() + 0.5D, pos.getZ() + 0.5D,
                    14, 0.35D, 0.35D, 0.35D, 0.02D);
            serverLevel.sendParticles(ParticleTypes.BUBBLE,
                    pos.getX() + 0.5D, pos.getY() + 0.7D, pos.getZ() + 0.5D,
                    8, 0.3D, 0.3D, 0.3D, 0.02D);
        }
        this.triggerAnim(UmrBlockbenchMob.ACTION, "bend");
        return true;
    }

    private static boolean coralCanLive(Level level, BlockPos pos, BlockState state) {
        if (state.hasProperty(BlockStateProperties.WATERLOGGED)) {
            return state.getValue(BlockStateProperties.WATERLOGGED);
        }
        for (Direction direction : Direction.values()) {
            if (level.getFluidState(pos.relative(direction)).is(FluidTags.WATER)) {
                return true;
            }
        }
        return false;
    }

    @Override
    public SoundEvent getAmbientSound() {
        return ModSounds.CORAL_DROWNED_AMBIENT.get();
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return ModSounds.CORAL_DROWNED_HURT.get();
    }

    @Override
    protected SoundEvent getDeathSound() {
        return ModSounds.CORAL_DROWNED_DEATH.get();
    }

    /**
     * The Coral Drowned has no loot table of its own, so the Drowned basics (rotten flesh, sometimes
     * copper) come from here, plus what makes it worth hunting: coral scales, a living coral fan
     * (coral is hard to get without Silk Touch) and now and then a nautilus shell for a conduit.
     * {@link LivingDropsHandler} skips this mob so nothing drops twice.
     */
    @Override
    protected void dropCustomDeathLoot(DamageSource damageSource, int looting, boolean recentlyHit) {
        super.dropCustomDeathLoot(damageSource, looting, recentlyHit);
        int safeLooting = Math.min(5, Math.max(0, looting));
        int flesh = this.random.nextInt(3 + safeLooting);
        if (flesh > 0) {
            this.spawnAtLocation(new ItemStack(Items.ROTTEN_FLESH, flesh));
        }
        this.spawnAtLocation(new ItemStack(ModItems.CORAL_SCALE.get(), 1 + this.random.nextInt(2 + safeLooting)));
        if (!recentlyHit) {
            return;
        }
        if (this.random.nextFloat() < 0.11F + 0.02F * safeLooting) {
            this.spawnAtLocation(new ItemStack(Items.COPPER_INGOT));
        }
        if (this.random.nextFloat() < 0.30F + 0.05F * safeLooting) {
            this.spawnAtLocation(new ItemStack(CORAL_FANS[this.random.nextInt(CORAL_FANS.length)]));
        }
        if (this.random.nextFloat() < 0.04F + 0.02F * safeLooting && !this.getItemBySlot(EquipmentSlot.OFFHAND).is(Items.NAUTILUS_SHELL)) {
            this.spawnAtLocation(new ItemStack(Items.NAUTILUS_SHELL));
        }
        if (this.random.nextFloat() < Math.min(0.55F, 0.18F + safeLooting * 0.08F)) {
            this.spawnAtLocation(EditionRegister.stack(ModItems.NATURE_CRYSTAL));
        }
    }

    @Override
    public String umrAssetId() {
        return "coral_drowned";
    }

    @Override
    public String[] umrAbilityClips() {
        return new String[] {"surge", "bend"};
    }

    /** Blocks/s that the planted feet sweep back at rate 1 (tools/blockbench/audit_ground_speed.py). */
    @Override
    public double umrClipGroundSpeed(String clip) {
        return "walk".equals(clip) ? 1.98D : 0.0D;
    }

    @Override
    public float umrHeadLook() {
        return 1.0F;
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return this.geoCache;
    }

    @Override
    public HeldItemAnchor umrHeldItemAnchor() {
        return HeldItemAnchor.fist("hand_right"); // a drowned's trident or nautilus shell, in the right fist
    }
}
