package com.Momik.usless_mobs.entity;

import com.Momik.usless_mobs.UmrEdition;
import net.minecraft.world.entity.player.Player;
import com.Momik.usless_mobs.event.CoreAdvancements;
import com.Momik.usless_mobs.registry.ModItems;
import com.Momik.usless_mobs.registry.ModSounds;
import java.util.UUID;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.world.Difficulty;
import net.minecraft.world.DifficultyInstance;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.SpawnGroupData;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.monster.Stray;
import net.minecraft.world.entity.projectile.AbstractArrow;
import net.minecraft.world.entity.projectile.Arrow;
import net.minecraft.world.item.BowItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.enchantment.FrostWalkerEnchantment;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.ServerLevelAccessor;
import net.minecraft.world.phys.Vec3;
import net.mysith.registry.ModParticles;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.util.GeckoLibUtil;

public class FrostStrayEntity extends Stray implements UmrBlockbenchMob {
    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);
    private static final int ICE_VOLLEY_WARMUP_TICKS = 18;
    private static final EntityDataAccessor<Boolean> ICE_VOLLEY_CHARGING =
            SynchedEntityData.defineId(FrostStrayEntity.class, EntityDataSerializers.BOOLEAN);
    /** Kristallbrecher-Stray: the Living-Raid attacker, drawn with the ice-plated "_raid" texture. */
    private static final EntityDataAccessor<Boolean> CRYSTAL_BREAKER =
            SynchedEntityData.defineId(FrostStrayEntity.class, EntityDataSerializers.BOOLEAN);
    /** Natural leader of a frost pack, drawn with the ice-plated "_raid" look; raid strays are not leaders. */
    private static final String FROST_CAPTAIN_TAG = "FrostCaptain";
    private static final UUID CAPTAIN_HEALTH_ID = UUID.fromString("6f1c2b52-5a0e-4c7e-9d3a-1f0c4b6f7a21");
    private static final UUID CAPTAIN_ARMOR_ID = UUID.fromString("0d7e4f16-8a2b-4d9c-b3e5-7c1a9e2f4b30");
    private static final UUID CAPTAIN_KNOCKBACK_ID = UUID.fromString("9b3a5c71-2e4d-4f80-a6b1-5d8c0e7f3a42");
    /** Health of a common Frost-Stray: it replaces most Strays in UMR Core, so it stays close to the vanilla 20. */
    public static final double BASE_HEALTH = 26.0D;
    public static final double CAPTAIN_EXTRA_HEALTH = 22.0D;
    private int iceVolleyCooldown = 110;
    private int iceVolleyWarmup = 0;
    private UUID iceVolleyTargetId = null;
    private boolean frostCaptain = false;

    public FrostStrayEntity(EntityType<? extends Stray> entityType, Level level) {
        super(entityType, level);
        this.xpReward = 8;
    }

    @Override
    protected void defineSynchedData() {
        super.defineSynchedData();
        this.entityData.define(ICE_VOLLEY_CHARGING, false);
        this.entityData.define(CRYSTAL_BREAKER, false);
    }

    public boolean isCrystalBreaker() {
        return this.entityData.get(CRYSTAL_BREAKER);
    }

    public void setCrystalBreaker(boolean crystalBreaker) {
        this.entityData.set(CRYSTAL_BREAKER, crystalBreaker);
    }

    @Override
    public String umrTextureVariant() {
        return isCrystalBreaker() ? "_raid" : "";
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putBoolean("CrystalBreaker", isCrystalBreaker());
        tag.putBoolean(FROST_CAPTAIN_TAG, this.frostCaptain);
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        setCrystalBreaker(tag.getBoolean("CrystalBreaker"));
        this.frostCaptain = tag.getBoolean(FROST_CAPTAIN_TAG);
        if (this.frostCaptain) {
            this.xpReward = 20;
        }
    }

    public boolean isFrostCaptain() {
        return this.frostCaptain;
    }

    /**
     * Makes this stray the leader of its pack: more health, armor and a steadier stance, the ice-plated look, a
     * faster and wider ice volley, and a richer drop. The attribute modifiers are saved with the entity.
     */
    public void makeFrostCaptain() {
        if (this.frostCaptain) {
            return;
        }
        this.frostCaptain = true;
        this.xpReward = 20;
        setCrystalBreaker(true);
        addPermanent(Attributes.MAX_HEALTH, CAPTAIN_HEALTH_ID, "Frost captain health", CAPTAIN_EXTRA_HEALTH);
        addPermanent(Attributes.ARMOR, CAPTAIN_ARMOR_ID, "Frost captain armor", 4.0D);
        addPermanent(Attributes.KNOCKBACK_RESISTANCE, CAPTAIN_KNOCKBACK_ID, "Frost captain stance", 0.5D);
        this.setHealth(this.getMaxHealth());
        this.setCustomName(Component.translatable("entity.usless_mobs.frost_stray.captain"));
    }

    private void addPermanent(Attribute attribute, UUID id, String name, double amount) {
        AttributeInstance instance = this.getAttribute(attribute);
        if (instance != null && instance.getModifier(id) == null) {
            instance.addPermanentModifier(new AttributeModifier(
                    id, name, amount, AttributeModifier.Operation.ADDITION));
        }
    }

    /** Chance that a naturally spawned Frost-Stray leads a pack: 3 % on calm ground, up to 7 % at full regional difficulty. */
    public static float captainChance(float clampedRegionalDifficulty) {
        return 0.03F + 0.04F * Math.max(0.0F, Math.min(1.0F, clampedRegionalDifficulty));
    }

    @Override
    public SpawnGroupData finalizeSpawn(ServerLevelAccessor level,
            DifficultyInstance difficulty, MobSpawnType reason,
            SpawnGroupData spawnData, CompoundTag tag) {
        SpawnGroupData data = super.finalizeSpawn(level, difficulty, reason, spawnData, tag);
        boolean wild = reason == MobSpawnType.NATURAL
                || reason == MobSpawnType.CHUNK_GENERATION
                || reason == MobSpawnType.CONVERSION;
        if (wild && !isCrystalBreaker() && this.random.nextFloat() < captainChance(difficulty.getSpecialMultiplier())) {
            makeFrostCaptain();
        }
        return data;
    }

    public boolean isIceVolleyCharging() {
        return this.entityData.get(ICE_VOLLEY_CHARGING);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Monster.createMonsterAttributes()
                .add(Attributes.MAX_HEALTH, BASE_HEALTH)
                .add(Attributes.MOVEMENT_SPEED, 0.25D)
                .add(Attributes.ATTACK_DAMAGE, 4.0D)
                .add(Attributes.FOLLOW_RANGE, 36.0D);
    }

    @Override
    protected AbstractArrow getArrow(ItemStack arrowStack, float velocity) {
        AbstractArrow arrow = super.getArrow(arrowStack, velocity);
        // the vanilla Stray arrow already slows (Slowness I, 30 s); the frost adds a short, harder bite
        arrow.setBaseDamage(arrow.getBaseDamage() + 0.5D);
        if (arrow instanceof Arrow tippedArrow) {
            tippedArrow.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 80, 1));
        }
        return arrow;
    }

    @Override
    public void aiStep() {
        super.aiStep();
        if (!(this.level() instanceof ServerLevel serverLevel)) {
            return;
        }

        if (this.tickCount % 12 == 0) {
            serverLevel.sendParticles(ModParticles.FROST_SHARD.get(),
                    this.getX(), this.getY(0.75D), this.getZ(),
                    4, 0.25D, 0.45D, 0.25D, 0.01D);
        }
        if (this.onGround() && this.tickCount % 4 == 0 && serverLevel.getGameRules().getBoolean(GameRules.RULE_MOBGRIEFING)) {
            // frost path: still water under its feet turns to frosted ice that melts again, so packs cross frozen rivers
            FrostWalkerEnchantment.onEntityMoved(this, serverLevel, this.blockPosition(), 0);
        }
        if (this.frostCaptain && this.tickCount % 20 == 0) {
            rallyPack(serverLevel);
        }
        if (this.iceVolleyCooldown > 0) {
            this.iceVolleyCooldown--;
        }
        if (this.iceVolleyWarmup > 0) {
            tickIceVolley(serverLevel);
            return;
        }

        LivingEntity target = this.getTarget();
        if (target != null && target.isAlive() && this.iceVolleyCooldown <= 0
                && this.distanceToSqr(target) >= 6.0D * 6.0D && this.distanceToSqr(target) <= 25.0D * 25.0D
                && this.hasLineOfSight(target)) {
            startIceVolley(target, serverLevel);
        }
    }

    /** A captain shares its target with the Frost-Strays around it, so a pack attacks together. */
    private void rallyPack(ServerLevel serverLevel) {
        LivingEntity target = this.getTarget();
        if (target == null || !target.isAlive()) {
            return;
        }
        for (FrostStrayEntity stray : serverLevel.getEntitiesOfClass(FrostStrayEntity.class, this.getBoundingBox().inflate(16.0D),
                other -> other != this && other.isAlive() && other.getTarget() == null)) {
            stray.setTarget(target);
        }
    }

    /** Ice-volley cooldown in ticks: rarer on Easy, a captain fires more often. */
    int iceVolleyCooldownTicks() {
        int ticks = switch (this.level().getDifficulty()) {
            case HARD -> 170;
            case EASY -> 260;
            default -> 220;
        };
        return this.frostCaptain ? ticks * 3 / 4 : ticks;
    }

    /** Arrows of one ice volley: 2 on Easy, 3 on Normal, 4 on Hard, one more for a captain. */
    public int iceVolleyArrowCount() {
        int arrows = switch (this.level().getDifficulty()) {
            case HARD -> 4;
            case EASY -> 2;
            default -> 3;
        };
        return this.frostCaptain ? arrows + 1 : arrows;
    }

    /** Hitting a Frost-Stray while it gathers its volley shatters the ice: the volley is lost and comes back sooner. */
    private void interruptIceVolley(ServerLevel serverLevel, DamageSource source) {
        this.iceVolleyWarmup = 0;
        this.iceVolleyTargetId = null;
        this.entityData.set(ICE_VOLLEY_CHARGING, false);
        this.iceVolleyCooldown = iceVolleyCooldownTicks() / 2;
        serverLevel.sendParticles(ModParticles.FROST_SHARD.get(),
                this.getX(), this.getEyeY(), this.getZ(), 14, 0.3D, 0.3D, 0.3D, 0.08D);
        serverLevel.playSound(null, this.blockPosition(), ModSounds.FROST_STRAY_HURT.get(), SoundSource.HOSTILE, 0.9F, 1.6F); // the gathered ice cracks
        if (source.getEntity() instanceof Player player) {
            CoreAdvancements.grant(player, CoreAdvancements.SHATTER_VOLLEY);
        }
    }

    public boolean isGatheringIceVolley() {
        return this.iceVolleyWarmup > 0;
    }

    @Override
    public boolean hurt(DamageSource source, float amount) {
        float dealt = amount;
        if (source.is(DamageTypeTags.IS_FIRE)) {
            dealt = amount * 1.5F; // frost melts: fire and flame arrows hit harder
        }
        boolean hurt = super.hurt(source, dealt);
        if (hurt && this.iceVolleyWarmup > 0 && source.getEntity() instanceof LivingEntity
                && this.level() instanceof ServerLevel serverLevel) {
            interruptIceVolley(serverLevel, source);
        }
        return hurt;
    }

    /** Starts gathering an ice volley at this target now (the ice volley's AI and the GameTests use it). */
    public void beginIceVolley(LivingEntity target) {
        if (this.level() instanceof ServerLevel serverLevel) {
            startIceVolley(target, serverLevel);
        }
    }

    private void startIceVolley(LivingEntity target, ServerLevel serverLevel) {
        this.iceVolleyTargetId = target.getUUID();
        this.iceVolleyWarmup = ICE_VOLLEY_WARMUP_TICKS;
        this.entityData.set(ICE_VOLLEY_CHARGING, true);
        this.triggerAnim(UmrBlockbenchMob.ACTION, "volley");
        this.iceVolleyCooldown = iceVolleyCooldownTicks();
        // the volley sound swells for ~1.1 s into its burst: at pitch 1.2 the burst lands on the release (18 ticks)
        serverLevel.playSound(null, this.blockPosition(), ModSounds.FROST_STRAY_VOLLEY.get(), SoundSource.HOSTILE, 0.9F, 1.2F);
    }

    private void tickIceVolley(ServerLevel serverLevel) {
        if (this.iceVolleyTargetId == null) {
            this.iceVolleyWarmup = 0;
            this.entityData.set(ICE_VOLLEY_CHARGING, false);
            return;
        }

        Entity entity = serverLevel.getEntity(this.iceVolleyTargetId);
        if (!(entity instanceof LivingEntity target) || !target.isAlive() || this.distanceToSqr(target) > 28.0D * 28.0D) {
            this.iceVolleyWarmup = 0;
            this.iceVolleyTargetId = null;
            this.entityData.set(ICE_VOLLEY_CHARGING, false);
            return;
        }

        if (this.iceVolleyWarmup % 3 == 0) {
            serverLevel.sendParticles(ModParticles.FROST_SHARD.get(),
                    target.getX(), target.getY(0.9D), target.getZ(),
                    9, 0.45D, 0.6D, 0.45D, 0.02D);
            serverLevel.sendParticles(ModParticles.FROST_MIST.get(),
                    this.getX(), this.getEyeY(), this.getZ(),
                    5, 0.18D, 0.18D, 0.18D, 0.02D);
        }

        this.iceVolleyWarmup--;
        if (this.iceVolleyWarmup <= 0) {
            shootIceVolley(target, serverLevel);
            this.iceVolleyTargetId = null;
            this.entityData.set(ICE_VOLLEY_CHARGING, false);
        }
    }

    private void shootIceVolley(LivingEntity target, ServerLevel serverLevel) {
        Vec3 origin = new Vec3(this.getX(), this.getEyeY() - 0.1D, this.getZ());
        Vec3 aim = target.getEyePosition().subtract(origin).normalize();
        Vec3 side = aim.cross(new Vec3(0.0D, 1.0D, 0.0D));
        if (side.lengthSqr() < 0.01D) {
            side = new Vec3(1.0D, 0.0D, 0.0D);
        } else {
            side = side.normalize();
        }

        int arrows = iceVolleyArrowCount();
        boolean hard = this.level().getDifficulty() == Difficulty.HARD;
        double center = (arrows - 1) / 2.0D;
        for (int i = 0; i < arrows; i++) {
            double offset = (i - center) * 0.13D;
            Arrow arrow = new Arrow(this.level(), this);
            arrow.setPos(origin.x, origin.y, origin.z);
            arrow.setBaseDamage(arrow.getBaseDamage() + 0.5D);
            arrow.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 100, 1));
            if (hard) {
                arrow.addEffect(new MobEffectInstance(MobEffects.WEAKNESS, 80, 0));
            }
            arrow.pickup = AbstractArrow.Pickup.DISALLOWED; // volley ice shatters, no free arrows
            Vec3 direction = aim.add(side.scale(offset)).normalize();
            arrow.shoot(direction.x, direction.y + 0.03D, direction.z, 1.75F, 0.75F);
            this.level().addFreshEntity(arrow);
        }

        serverLevel.sendParticles(ModParticles.FROST_SHARD.get(),
                this.getX(), this.getEyeY(), this.getZ(),
                18, 0.35D, 0.25D, 0.35D, 0.04D);
        // the arrows leave the string: a heavy, deep bowstring snap (the swell already peaks here)
        serverLevel.playSound(null, this.blockPosition(), ModSounds.FROST_STRAY_SHOOT.get(), SoundSource.HOSTILE, 1.0F, 0.75F);
    }

    @Override
    public boolean doHurtTarget(Entity target) {
        boolean hurt = super.doHurtTarget(target);
        if (hurt && target instanceof LivingEntity living) {
            // below the 140 ticks where freezing starts to hurt: the frost slows, it does not stack damage
            living.setTicksFrozen(Math.max(living.getTicksFrozen(), 100));
            living.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 60, 1));
            this.playSound(ModSounds.FROST_STRAY_HURT.get(), 0.5F, 1.4F); // ice crackles on the frozen target
        }
        return hurt;
    }

    @Override
    public SoundEvent getAmbientSound() {
        return ModSounds.FROST_STRAY_AMBIENT.get();
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return ModSounds.FROST_STRAY_HURT.get();
    }

    @Override
    protected SoundEvent getDeathSound() {
        return ModSounds.FROST_STRAY_DEATH.get();
    }

    @Override
    protected void dropCustomDeathLoot(DamageSource damageSource, int looting, boolean recentlyHit) {
        super.dropCustomDeathLoot(damageSource, looting, recentlyHit);
        int safeLooting = Math.max(0, Math.min(5, looting));
        if (!recentlyHit) {
            return; // like vanilla rare drops: only kills by a player give the frost loot
        }
        if (this.frostCaptain) {
            this.spawnAtLocation(new ItemStack(ModItems.FROST_CORE.get(), 2 + this.random.nextInt(1 + safeLooting)));
            this.spawnAtLocation(new ItemStack(ModItems.ICE_ARROW.get(), 4 + this.random.nextInt(5)));
            this.spawnAtLocation(new ItemStack(Items.BLUE_ICE, 1 + this.random.nextInt(2)));
            return;
        }
        if (this.random.nextFloat() < frostCoreChance(safeLooting)) {
            this.spawnAtLocation(new ItemStack(ModItems.FROST_CORE.get()));
        }
        if (this.random.nextFloat() < Math.min(0.75F, 0.35F + safeLooting * 0.10F)) {
            this.spawnAtLocation(new ItemStack(ModItems.ICE_ARROW.get(), 1 + this.random.nextInt(3)));
        }
    }

    /** Frost-core chance of a common Frost-Stray kill: 25 %, +8 % per Looting level, at most 65 %. */
    public static float frostCoreChance(int looting) {
        return Math.min(0.65F, 0.25F + Math.max(0, looting) * 0.08F);
    }

    @Override
    public void performRangedAttack(LivingEntity target, float velocity) {
        super.performRangedAttack(target, velocity);
        // icy bowstring, on the release key (1.0 s) of the attack clip started with the draw
        this.playSound(ModSounds.FROST_STRAY_SHOOT.get(), 0.9F, 0.9F + this.random.nextFloat() * 0.2F);
    }

    /**
     * RangedBowAttackGoal starts drawing here and shoots 20 ticks later: the attack clip starts with the
     * draw so its release key (1.0 s) meets the arrow and the bowstring sound.
     */
    @Override
    public void startUsingItem(InteractionHand hand) {
        super.startUsingItem(hand);
        if (!this.level().isClientSide && this.iceVolleyWarmup <= 0
                && this.getItemInHand(hand).getItem() instanceof BowItem) {
            this.triggerAnim(UmrBlockbenchMob.ACTION, "attack");
        }
    }

    @Override
    public String umrAssetId() {
        return "frost_stray";
    }

    @Override
    public String[] umrAbilityClips() {
        return new String[] {"volley"};
    }

    /** Blocks/s that the planted feet sweep back at rate 1 (tools/blockbench/audit_ground_speed.py). */
    @Override
    public double umrClipGroundSpeed(String clip) {
        return "walk".equals(clip) ? 2.03D : 0.0D;
    }

    @Override
    public HeldItemAnchor umrHeldItemAnchor() {
        return UmrEdition.COMPLETE ? null : HeldItemAnchor.fist("hand_right"); // the bow is part of the Complete model; the Core model holds the real one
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
