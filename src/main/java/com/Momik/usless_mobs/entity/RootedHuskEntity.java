package com.Momik.usless_mobs.entity;

import com.Momik.usless_mobs.UmrEdition;
import com.Momik.usless_mobs.registry.EditionRegister;
import com.Momik.usless_mobs.registry.ModItems;
import com.Momik.usless_mobs.registry.ModSounds;
import java.util.UUID;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.BlockTags;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.DifficultyInstance;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.SpawnGroupData;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.monster.Husk;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.AxeItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.ServerLevelAccessor;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;
import net.mysith.registry.ModParticles;
import org.jetbrains.annotations.Nullable;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.util.GeckoLibUtil;

/**
 * Dedicated UMR rooted husk, the reworked desert husk. Its kit, chosen so the fight is readable and worth it:
 * <ul>
 *   <li>a telegraphed axe swing (7 damage on Normal, Hunger like a vanilla husk), the axe can still disable a shield;</li>
 *   <li>a root snare: roots break out of the ground under a target at range and hold it there if it does not step
 *       off the marked spot within one second;</li>
 *   <li>rooting: standing still on sand or soil out of combat it slowly heals;</li>
 *   <li>weak spots: axes and fire hurt it 50 % more (dry wood);</li>
 *   <li>always an adult (no baby or chicken jockey with an axe), 10 experience, the vanilla husk loot plus
 *       living tissue, which brews regeneration and lets soil grow roots.</li>
 * </ul>
 */
public final class RootedHuskEntity extends Husk implements UmrBlockbenchMob {
    /** Base attack damage; the iron axe adds +8, so a hit deals 7 (3.5 hearts) on Normal. */
    public static final double BASE_ATTACK_DAMAGE = -1.0D;
    public static final int EXPERIENCE = 10;
    /** Axes and fire deal this much more damage (dry wood). */
    public static final float WEAKNESS_MULTIPLIER = 1.5F;
    public static final int SNARE_WARNING_TICKS = 20;
    public static final int SNARE_HOLD_TICKS = 30;
    public static final int SNARE_COOLDOWN_TICKS = 200;
    public static final double SNARE_MIN_RANGE = 3.0D;
    public static final double SNARE_MAX_RANGE = 10.0D;
    /** Horizontal radius of the marked spot; a target still inside when the roots break out is held. */
    public static final double SNARE_RADIUS = 1.2D;
    public static final int ROOTING_DELAY_TICKS = 60;
    public static final int ROOTING_HEAL_INTERVAL_TICKS = 40;
    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);
    private static final int AXE_DURATION = 12;
    private static final int AXE_CONTACT_REMAINING = 4;
    /**
     * The swing whoosh starts with the swing (tick 0) and plays on a miss too; its air peaks at about
     * 0.29 s at pitch 0.95, just before contact. The chop is a short crack (peak within 0.02 s) that only plays in
     * applyAxeHit, at contact (tick 8, clip 0.30 s after the 2-tick blend), when the hit really lands.
     */
    private static final int AXE_SWING_SOUND_REMAINING = AXE_DURATION;
    private static final EntityDataAccessor<Integer> AXE_TICKS =
            SynchedEntityData.defineId(RootedHuskEntity.class, EntityDataSerializers.INT);
    private UUID axeTargetId;
    private int snareCooldown = SNARE_COOLDOWN_TICKS / 2;
    private int snareTimer;
    @Nullable
    private Vec3 snareSpot;
    @Nullable
    private UUID snareTargetId;
    private int stillTicks;

    public RootedHuskEntity(EntityType<? extends Husk> type, Level level) {
        super(type, level);
        this.xpReward = EXPERIENCE;
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Zombie.createAttributes()
                .add(Attributes.MAX_HEALTH, 32.0D)
                // the iron axe adds +8: base -1 keeps an axe hit at 7 (3.5 hearts) on Normal, a desert mob is met
                // early and the root snare already makes hits more likely (the total is clamped at 0 without axe)
                .add(Attributes.ATTACK_DAMAGE, BASE_ATTACK_DAMAGE)
                .add(Attributes.ARMOR, 5.0D);
    }

    @Override
    protected void defineSynchedData() {
        super.defineSynchedData();
        this.entityData.define(AXE_TICKS, 0);
    }

    public boolean isAxeAttacking() {
        return this.entityData.get(AXE_TICKS) > 0;
    }

    public int getAxeAttackDurationTicks() {
        return AXE_DURATION;
    }

    public float getAxeAttackProgress(float partialTicks) {
        if (!isAxeAttacking()) return 0.0F;
        return Mth.clamp(1.0F - (this.entityData.get(AXE_TICKS) - partialTicks) / AXE_DURATION, 0.0F, 1.0F);
    }

    @Override
    public void aiStep() {
        super.aiStep();
        if (!this.level().isClientSide) {
            tickAxeContact();
            tickRootSnare();
            tickRooting();
        }
    }

    // --- root snare -------------------------------------------------------------------------------------------

    private void tickRootSnare() {
        if (!(this.level() instanceof ServerLevel server)) return;
        if (this.snareTimer > 0) {
            Entity target = this.snareTargetId != null ? server.getEntity(this.snareTargetId) : null;
            if (!this.isAlive() || this.isNoAi() || this.snareSpot == null
                    || !(target instanceof LivingEntity living) || !living.isAlive()) {
                clearSnare();
                return;
            }
            if (this.snareTimer % 4 == 0) {
                server.sendParticles(ModParticles.ROOT_SPLINTER.get(),
                        this.snareSpot.x, this.snareSpot.y + 0.1D, this.snareSpot.z, 6, 0.45D, 0.05D, 0.45D, 0.0D);
            }
            this.snareTimer--;
            if (this.snareTimer == 0) {
                springSnare(server, living);
            }
            return;
        }
        if (this.snareCooldown > 0) {
            this.snareCooldown--;
            return;
        }
        LivingEntity target = this.getTarget();
        if (canStartSnare(target)) {
            startSnare(target);
        }
    }

    private boolean canStartSnare(@Nullable LivingEntity target) {
        if (target == null || !target.isAlive() || this.isNoAi() || isAxeAttacking()) return false;
        if (target instanceof Player player && (player.isCreative() || player.isSpectator())) return false;
        double distance = this.distanceTo(target);
        return distance >= SNARE_MIN_RANGE && distance <= SNARE_MAX_RANGE
                && !target.isInWater() && !target.isFallFlying() && this.hasLineOfSight(target);
    }

    /** Marks the spot under the target; the roots break out {@link #SNARE_WARNING_TICKS} later. */
    public void startSnare(LivingEntity target) {
        this.snareSpot = target.position();
        this.snareTargetId = target.getUUID();
        this.snareTimer = SNARE_WARNING_TICKS;
        this.snareCooldown = SNARE_COOLDOWN_TICKS + this.random.nextInt(60);
        this.level().playSound(null, target.blockPosition(), ModSounds.ROOTED_HUSK_ROOTS.get(), SoundSource.HOSTILE, 1.0F, 1.0F);
        this.triggerAnim(UmrBlockbenchMob.ACTION, "attack");
    }

    private void springSnare(ServerLevel server, LivingEntity target) {
        Vec3 spot = this.snareSpot;
        clearSnare();
        if (spot == null) return;
        server.sendParticles(ModParticles.ROOT_SPLINTER.get(),
                spot.x, spot.y + 0.4D, spot.z, 24, 0.5D, 0.4D, 0.5D, 0.02D);
        server.playSound(null, spot.x, spot.y, spot.z, ModSounds.ROOTED_HUSK_ROOTS_SNAP.get(), SoundSource.HOSTILE, 1.0F, 1.0F);
        if (isInsideSnare(target, spot)) {
            // Slowness IV: held in place, but jumping and blocking still work
            target.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, SNARE_HOLD_TICKS, 3), this);
        }
    }

    public static boolean isInsideSnare(LivingEntity target, Vec3 spot) {
        double dx = target.getX() - spot.x;
        double dz = target.getZ() - spot.z;
        return dx * dx + dz * dz <= SNARE_RADIUS * SNARE_RADIUS && Math.abs(target.getY() - spot.y) < 1.5D;
    }

    private void clearSnare() {
        this.snareTimer = 0;
        this.snareSpot = null;
        this.snareTargetId = null;
    }

    public boolean isSnaring() {
        return this.snareTimer > 0;
    }

    // --- rooting ----------------------------------------------------------------------------------------------

    private void tickRooting() {
        boolean still = this.getTarget() == null && this.onGround()
                && this.getDeltaMovement().horizontalDistanceSqr() < 1.0E-4D && isRootingGround(this.getBlockStateOn());
        this.stillTicks = still ? this.stillTicks + 1 : 0;
        if (this.stillTicks >= ROOTING_DELAY_TICKS && this.stillTicks % ROOTING_HEAL_INTERVAL_TICKS == 0
                && this.getHealth() < this.getMaxHealth()) {
            this.heal(1.0F);
            if (this.level() instanceof ServerLevel server) {
                server.sendParticles(ParticleTypes.HAPPY_VILLAGER, this.getX(), this.getY() + 0.2D, this.getZ(),
                        3, 0.3D, 0.1D, 0.3D, 0.0D);
            }
        }
    }

    public static boolean isRootingGround(BlockState state) {
        return state.is(BlockTags.SAND) || state.is(BlockTags.DIRT);
    }

    // --- weak spots, spawn, loot ------------------------------------------------------------------------------

    @Override
    public boolean hurt(DamageSource source, float amount) {
        return super.hurt(source, isWeakSpot(source) ? amount * WEAKNESS_MULTIPLIER : amount);
    }

    /** Fire, or a melee hit with an axe: the roots are dry wood. */
    public static boolean isWeakSpot(DamageSource source) {
        if (source.is(DamageTypeTags.IS_FIRE)) return true;
        return source.getDirectEntity() instanceof LivingEntity attacker && source.getEntity() == attacker
                && attacker.getMainHandItem().getItem() instanceof AxeItem;
    }

    @Override
    public SpawnGroupData finalizeSpawn(ServerLevelAccessor level, DifficultyInstance difficulty, MobSpawnType reason,
                                        @Nullable SpawnGroupData data, @Nullable CompoundTag tag) {
        // never a baby (a fast baby with an iron axe) and never a chicken jockey
        return super.finalizeSpawn(level, difficulty, reason, new Zombie.ZombieGroupData(false, false), tag);
    }

    @Override
    public void setBaby(boolean baby) {
        super.setBaby(false);
    }

    /**
     * Like a vanilla husk it turns into a zombie under water, but the soaked roots let go of the axe first:
     * vanilla keeps the equipment, and a zombie (base 3) with this axe would hit for 11 on Normal.
     */
    @Override
    protected void doUnderWaterConversion() {
        this.setItemSlot(EquipmentSlot.MAINHAND, ItemStack.EMPTY);
        super.doUnderWaterConversion();
    }

    /** Uses the vanilla husk loot (rotten flesh, rare iron, carrot, potato); UMR adds living tissue on top. */
    @Override
    protected ResourceLocation getDefaultLootTable() {
        return EntityType.HUSK.getDefaultLootTable();
    }

    @Override
    protected void populateDefaultEquipmentSlots(RandomSource random, DifficultyInstance difficulty) {
        super.populateDefaultEquipmentSlots(random, difficulty);
        this.setLeftHanded(false);
        this.setItemSlot(EquipmentSlot.MAINHAND, new ItemStack(Items.IRON_AXE));
        this.setDropChance(EquipmentSlot.MAINHAND, 0.025F);
    }

    @Override
    public boolean doHurtTarget(Entity target) {
        if (this.level().isClientSide || !this.isAlive() || this.isNoAi() || !canAxeContact(target)) return false;
        if (isAxeAttacking()) return true;
        this.axeTargetId = target.getUUID();
        this.entityData.set(AXE_TICKS, AXE_DURATION);
        this.triggerAnim(UmrBlockbenchMob.ACTION, "attack");
        return true;
    }

    private void tickAxeContact() {
        int remaining = this.entityData.get(AXE_TICKS);
        if (remaining <= 0) return;
        Entity target = this.axeTargetId != null && this.level() instanceof ServerLevel server
                ? server.getEntity(this.axeTargetId) : null;
        if (!this.isAlive() || this.isNoAi() || target == null || !target.isAlive() || this.getTarget() != target) {
            this.entityData.set(AXE_TICKS, 0);
            this.axeTargetId = null;
            return;
        }
        if (remaining == AXE_SWING_SOUND_REMAINING) playSwingSound();
        if (remaining == AXE_CONTACT_REMAINING && canAxeContact(target)) applyAxeHit(target);
        this.entityData.set(AXE_TICKS, remaining - 1);
        if (remaining == 1) this.axeTargetId = null;
    }

    private boolean canAxeContact(Entity target) {
        return target instanceof LivingEntity && target.isAlive()
                && this.getBoundingBox().inflate(UmrEdition.COMPLETE ? 0.65D : 0.70D).intersects(target.getBoundingBox())
                && this.hasLineOfSight(target);
    }

    private boolean applyAxeHit(Entity target) {
        boolean hurt = super.doHurtTarget(target);
        if (!hurt || !(target instanceof LivingEntity living)) {
            return hurt;
        }
        playChopSound(target);

        // Hunger like a vanilla husk's bare-handed hit (7 s per regional difficulty), the snare does the slowing
        float regional = this.level().getCurrentDifficultyAt(this.blockPosition()).getEffectiveDifficulty();
        living.addEffect(new MobEffectInstance(MobEffects.HUNGER, 140 * Math.max(1, (int) regional)), this);
        if (this.getHealth() < this.getMaxHealth()) {
            this.heal(1.0F);
        }
        if (this.level() instanceof ServerLevel serverLevel) {
            serverLevel.sendParticles(
                    ModParticles.ROOT_SPLINTER.get(),
                    living.getX(), living.getY(0.65D), living.getZ(),
                    10, 0.3D, 0.3D, 0.3D, 0.01D);
        }
        return true;
    }

    private void playSwingSound() {
        this.level().playSound(null, this.blockPosition(), ModSounds.ROOTED_HUSK_SWING.get(), SoundSource.HOSTILE, 0.8F, 0.95F);
    }

    private void playChopSound(Entity target) {
        this.level().playSound(null, target.blockPosition(), ModSounds.ROOTED_HUSK_CHOP.get(), SoundSource.HOSTILE, 0.8F, 0.85F);
    }

    @Override
    protected SoundEvent getAmbientSound() {
        return ModSounds.ROOTED_HUSK_AMBIENT.get();
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return ModSounds.ROOTED_HUSK_HURT.get();
    }

    @Override
    protected SoundEvent getDeathSound() {
        return ModSounds.ROOTED_HUSK_DEATH.get();
    }

    @Override
    protected void dropCustomDeathLoot(DamageSource damageSource, int looting, boolean recentlyHit) {
        super.dropCustomDeathLoot(damageSource, looting, recentlyHit);
        int safeLooting = Math.max(0, looting);
        if (!recentlyHit) return;
        this.spawnAtLocation(new ItemStack(
                ModItems.LIVING_TISSUE.get(), 1 + this.random.nextInt(2 + safeLooting)));
        if (this.random.nextFloat() < Math.min(0.40F, 0.12F + safeLooting * 0.04F)) {
            // Nature Crystal is a Repath item: absent (empty stack, nothing dropped) in the core edition.
            this.spawnAtLocation(EditionRegister.stack(
                    ModItems.NATURE_CRYSTAL));
        }
    }

    @Override
    public String umrAssetId() {
        return "rooted_husk";
    }

    @Override
    public boolean umrAutoAttackAnimation() {
        return false; // attack is triggered at swing start below
    }

    /** Blocks/s that the planted feet sweep back at rate 1 (tools/blockbench/audit_ground_speed.py). */
    @Override
    public double umrClipGroundSpeed(String clip) {
        return "walk".equals(clip) ? 1.98D : 0.0D;
    }

    @Override
    public HeldItemAnchor umrHeldItemAnchor() {
        return UmrEdition.COMPLETE ? null : HeldItemAnchor.fist("hand_right"); // the axe is part of the Complete model; the Core model holds the real one
    }

    @Override
    public float umrHeadLook() {
        return 1.0F;
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return this.geoCache;
    }
}
