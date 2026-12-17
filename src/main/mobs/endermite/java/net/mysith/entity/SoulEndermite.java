package net.mysith.entity;

import com.Momik.usless_mobs.registry.EditionRegister;

import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.monster.Endermite;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.levelgen.Heightmap;
import net.mysith.registry.ModItems;
import net.mysith.registry.ModSounds;
import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.core.animation.AnimatableManager;
import software.bernie.geckolib.core.animation.AnimationController;
import software.bernie.geckolib.core.animation.RawAnimation;
import software.bernie.geckolib.core.object.PlayState;
import software.bernie.geckolib.util.GeckoLibUtil;

public class SoulEndermite extends Endermite implements GeoEntity {

    private static final net.minecraft.network.syncher.EntityDataAccessor<Boolean> ELDER =
            net.minecraft.network.syncher.SynchedEntityData.defineId(
                    SoulEndermite.class, net.minecraft.network.syncher.EntityDataSerializers.BOOLEAN);


    private static final RawAnimation IDLE_ANIM = RawAnimation.begin().thenLoop("animation.soul_endermite.idle");
    private static final RawAnimation MOVE_ANIM = RawAnimation.begin().thenLoop("animation.soul_endermite.move");
    private static final RawAnimation ATTACK_ANIM = RawAnimation.begin().thenPlay("animation.soul_endermite.attack");
    private static final RawAnimation HURT_ANIM = RawAnimation.begin().thenPlay("animation.soul_endermite.hurt");
    /** Blocks per second the move clip's planted claws cover at playback rate 1.0 (soul_endermite.py). */
    private static final double MOVE_GROUND_SPEED = 79.4D / 16.0D;
    private static final RawAnimation DEATH_ANIM = RawAnimation.begin().thenPlayAndHold("animation.soul_endermite.death"); // 0.85 s clip, held until removal at 20 ticks
    private static final double VOID_RESCUE_Y = -40.0D;
    private static final int VOID_RESCUE_RADIUS = 192;
    private boolean loggedVoidRescueFailure;
    private int activeTeleportCooldown = 80 + this.random.nextInt(40);
    /** Ticks until the mite can blink away from an arrow again: it dodges some shots, not all of them. */
    private int dodgeCooldown;
    /** Summoned by an Elder: smaller, drops nothing, gives no experience (no farm). */
    private boolean brood;
    /** The Elder calls its brood once, when it drops below half health. */
    private boolean broodCalled;

    /** Outside the End (overworld pearl mites, spawn egg) the mite is a nuisance, not an End threat. */
    public static final float OVERWORLD_HEALTH = 16.0F;
    public static final double OVERWORLD_DAMAGE = 3.0D;
    public static final float BROOD_HEALTH = 10.0F;
    public static final int NORMAL_XP = 6;
    public static final int ELDER_XP = 20;

    private final AnimatableInstanceCache cache = GeckoLibUtil.createInstanceCache(this);

    public SoulEndermite(EntityType<? extends Endermite> type, Level level) {
        super(type, level);
        this.xpReward = NORMAL_XP; // vanilla endermite: 3
    }

    public boolean isBrood() { return this.brood; }

    /** True in the End, where the mite is at full strength (wither bite, Elders). */
    public boolean inEnd() {
        return this.level().dimension().equals(Level.END);
    }

    @Override
    protected void defineSynchedData() {
        super.defineSynchedData();
        this.entityData.define(ELDER, false);
    }

    public boolean isElder() { return this.entityData.get(ELDER); }
    public void setElder(boolean v) { this.entityData.set(ELDER, v); }

    @Override
    public void onSyncedDataUpdated(net.minecraft.network.syncher.EntityDataAccessor<?> key) {
        super.onSyncedDataUpdated(key);
        if (ELDER.equals(key)) {
            this.refreshDimensions(); // the client hitbox follows the Elder size too
        }
    }

    @Override
    public void addAdditionalSaveData(net.minecraft.nbt.CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putBoolean("Elder", isElder());
        tag.putBoolean("Brood", this.brood);
        tag.putBoolean("BroodCalled", this.broodCalled);
    }

    @Override
    public void readAdditionalSaveData(net.minecraft.nbt.CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        setElder(tag.getBoolean("Elder"));
        this.brood = tag.getBoolean("Brood");
        this.broodCalled = tag.getBoolean("BroodCalled");
        if (isElder()) {
            // also for /summon ... {Elder:1b}: before this, only the size changed and health and damage stayed normal
            applyElderStats(!tag.contains("Health"));
        }
    }

    /** Elder stats: 80 health, 11 damage, speed 0.40. A fresh Elder starts at full health. */
    private void applyElderStats(boolean fullHealth) {
        this.getAttribute(Attributes.MAX_HEALTH).setBaseValue(80.0);
        this.getAttribute(Attributes.ATTACK_DAMAGE).setBaseValue(11.0);
        this.getAttribute(Attributes.MOVEMENT_SPEED).setBaseValue(0.40);
        this.xpReward = ELDER_XP;
        if (fullHealth) {
            this.setHealth(this.getMaxHealth());
        }
        this.refreshDimensions();
    }

    @Override
    @SuppressWarnings("deprecation")
    public net.minecraft.world.entity.SpawnGroupData finalizeSpawn(
            net.minecraft.world.level.ServerLevelAccessor world,
            net.minecraft.world.DifficultyInstance difficulty,
            net.minecraft.world.entity.MobSpawnType reason,
            net.minecraft.world.entity.SpawnGroupData data,
            net.minecraft.nbt.CompoundTag tag) {
        if (!world.getLevel().dimension().equals(Level.END)) {
            // overworld mites (pearl, spawn egg) are a step up from the vanilla 8/2 mite, not an End threat; no Elders here
            applyStats(OVERWORLD_HEALTH, OVERWORLD_DAMAGE);
        } else if (this.random.nextFloat() < 0.10F) { // 10% chance to spawn as Elder variant
            setElder(true);
            applyElderStats(true);
        }
        return super.finalizeSpawn(world, difficulty, reason, data, tag);
    }

    private void applyStats(float health, double damage) {
        this.getAttribute(Attributes.MAX_HEALTH).setBaseValue(health);
        this.getAttribute(Attributes.ATTACK_DAMAGE).setBaseValue(damage);
        this.setHealth(this.getMaxHealth());
    }

    /** Makes this mite part of an Elder's brood: weaker, no loot, no experience. */
    public void makeBrood() {
        this.brood = true;
        applyStats(BROOD_HEALTH, 3.0D);
    }

    @Override
    public int getExperienceReward() {
        return this.brood ? 0 : super.getExperienceReward();
    }

    /**
     * Vanilla mites vanish after two minutes. An Elder that is still hunting someone stays, so the fight for its
     * advancement is not cut short by the despawn timer.
     */
    @Override
    public boolean isPersistenceRequired() {
        return super.isPersistenceRequired() || (isElder() && this.getTarget() != null && this.getTarget().isAlive());
    }

    /** The Elder has its own name (death messages, the advancement hunt), so players know which mite they face. */
    @Override
    protected net.minecraft.network.chat.Component getTypeName() {
        return isElder() ? net.minecraft.network.chat.Component.translatable("entity.usless_mobs.soul_endermite.elder")
                : super.getTypeName();
    }

    /** Bigger if Elder, normal otherwise. */
    @Override
    public net.minecraft.world.entity.EntityDimensions getDimensions(net.minecraft.world.entity.Pose pose) {
        net.minecraft.world.entity.EntityDimensions base = super.getDimensions(pose);
        return isElder() ? base.scale(1.6F) : base;
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Endermite.createAttributes()
                // it comes with every pearl through an End gateway: strong for a mite, not a mini boss (the Elder is that)
                .add(Attributes.MAX_HEALTH, 24.0)
                .add(Attributes.ATTACK_DAMAGE, 5.0)
                .add(Attributes.MOVEMENT_SPEED, 0.40)
                .add(Attributes.FOLLOW_RANGE, 48.0);     // was 32
    }

    @Override
    public boolean doHurtTarget(net.minecraft.world.entity.Entity target) {
        boolean hit = super.doHurtTarget(target);
        if (hit && target instanceof Player player && inEnd() && !this.brood) {
            // a short wither bite (2 hearts at most); only the Elder also weakens you
            player.addEffect(new MobEffectInstance(MobEffects.WITHER, isElder() ? 80 : 40, 0));
            if (isElder()) {
                player.addEffect(new MobEffectInstance(MobEffects.WEAKNESS, 80, 0));
            }
        }
        return hit;
    }

    @Override
    public boolean hurt(DamageSource source, float amount) {
        if (source.is(DamageTypeTags.IS_FALL)) {
            this.fallDistance = 0.0F;
            return false;
        }

        // Projectile hit: sometimes the mite blinks behind the shooter and the shot misses. Before, it dodged every
        // projectile, which made bows useless and could teleport it into walls; now it is a chance with a cooldown,
        // only at shooting range, and only onto a safe spot.
        if (!this.level().isClientSide() && source.is(DamageTypeTags.IS_PROJECTILE) && tryDodgeProjectile(source)) {
            return false;
        }

        // Restliche Treffer: 15% Chance auf zufälligen Kurzteleport (existierendes Verhalten).
        if (!this.level().isClientSide() && this.getRandom().nextFloat() < 0.15F) {
            spawnTeleportBurst(this.getX(), this.getY(), this.getZ());
            this.randomTeleport(this.getX() + (this.getRandom().nextDouble() - 0.5) * 6,
                    this.getY(),
                    this.getZ() + (this.getRandom().nextDouble() - 0.5) * 6,
                    false);
            spawnTeleportBurst(this.getX(), this.getY(), this.getZ());
        }
        return super.hurt(source, amount);
    }

    public static final int DODGE_COOLDOWN = 60;
    public static final double DODGE_RANGE = 24.0D;

    private boolean tryDodgeProjectile(DamageSource source) {
        if (this.dodgeCooldown > 0 || this.brood) return false;
        if (!(source.getEntity() instanceof net.minecraft.world.entity.LivingEntity shooter) || shooter == this) return false;
        if (this.distanceToSqr(shooter) > DODGE_RANGE * DODGE_RANGE) return false;
        if (this.getRandom().nextFloat() >= (isElder() ? 0.6F : 0.4F)) return false;
        net.minecraft.world.phys.Vec3 behind = shooter.position().subtract(shooter.getLookAngle().multiply(1.0, 0.0, 1.0).normalize().scale(1.5));
        double fromX = this.getX(), fromY = this.getY(), fromZ = this.getZ();
        if (!this.randomTeleport(behind.x, shooter.getY(), behind.z, false)) {
            return false; // no safe spot behind the shooter: the arrow hits
        }
        spawnTeleportBurst(fromX, fromY, fromZ);
        spawnTeleportBurst(this.getX(), this.getY(), this.getZ());
        this.dodgeCooldown = DODGE_COOLDOWN;
        this.setTarget(shooter);
        return true;
    }

    public int dodgeCooldown() { return this.dodgeCooldown; }

    @Override
    protected void actuallyHurt(DamageSource source, float amount) {
        super.actuallyHurt(source, amount);
        if (isElder() && !this.broodCalled && this.isAlive() && this.getHealth() < this.getMaxHealth() / 2.0F
                && this.level() instanceof net.minecraft.server.level.ServerLevel serverLevel) {
            this.broodCalled = true;
            callBrood(serverLevel, source.getEntity() instanceof net.minecraft.world.entity.LivingEntity attacker ? attacker : null);
        }
    }

    /** Once per Elder: two small mites crawl out of it when it is badly hurt. They drop nothing. */
    private void callBrood(net.minecraft.server.level.ServerLevel level, net.minecraft.world.entity.LivingEntity attacker) {
        for (int i = 0; i < 2; i++) {
            SoulEndermite mite = (SoulEndermite) this.getType().create(level);
            if (mite == null) continue;
            mite.moveTo(this.getX() + (this.random.nextDouble() - 0.5D), this.getY(), this.getZ() + (this.random.nextDouble() - 0.5D),
                    this.random.nextFloat() * 360.0F, 0.0F);
            mite.makeBrood();
            if (attacker != null) mite.setTarget(attacker);
            level.addFreshEntity(mite);
            spawnTeleportBurst(mite.getX(), mite.getY(), mite.getZ());
        }
        this.playSound(ModSounds.SOUL_ENDERMITE_SCREECH.get(), 1.2F, 0.5F);
    }

    @Override
    public void tick() {
        tryRescueFromVoid();
        super.tick();
        tryRescueFromVoid();
    }

    @Override
    public void checkBelowWorld() {
        if (tryRescueFromVoid()) return;
        super.checkBelowWorld();
    }

    @Override
    protected void onBelowWorld() {
        if (tryRescueFromVoid()) return;
        super.onBelowWorld();
    }

    private boolean tryRescueFromVoid() {
        if (!(this.level() instanceof net.minecraft.server.level.ServerLevel)) return false;
        if (!this.level().dimension().equals(net.minecraft.world.level.Level.END)) return false;
        if (this.getY() >= VOID_RESCUE_Y) {
            this.loggedVoidRescueFailure = false;
            return false;
        }

        net.minecraft.core.BlockPos landing = findNearestSafeLanding();
        if (landing == null) {
            if (!this.loggedVoidRescueFailure) {
                net.mysith.MySithMod.LOGGER.warn("[SoulEndermite] Void rescue failed at ({}, {}, {}): no safe block within {} blocks",
                        this.getX(), this.getY(), this.getZ(), VOID_RESCUE_RADIUS);
                this.loggedVoidRescueFailure = true;
            }
            return false;
        }

        this.fallDistance = 0.0F;
        this.setDeltaMovement(net.minecraft.world.phys.Vec3.ZERO);
        this.loggedVoidRescueFailure = false;
        spawnTeleportBurst(this.getX(), this.getY(), this.getZ());
        net.mysith.MySithMod.LOGGER.debug("[SoulEndermite] Void rescue from ({}, {}, {}) to ({}, {}, {})",
                (int) this.getX(), (int) this.getY(), (int) this.getZ(),
                landing.getX(), landing.getY() + 1, landing.getZ());
        this.teleportToWithTicket(landing.getX() + 0.5, landing.getY() + 1.0, landing.getZ() + 0.5);
        spawnTeleportBurst(this.getX(), this.getY(), this.getZ());
        return true;
    }

    private net.minecraft.core.BlockPos findNearestSafeLanding() {
        Level level = this.level();
        net.minecraft.core.BlockPos origin = this.blockPosition();
        net.minecraft.core.BlockPos best = null;
        double bestDistSqr = Double.MAX_VALUE;
        net.minecraft.core.BlockPos fallback = null;
        double fallbackDistSqr = Double.MAX_VALUE;

        for (int radius = 0; radius <= VOID_RESCUE_RADIUS; radius += 8) {
            for (int dx = -radius; dx <= radius; dx += 4) {
                for (int dz = -radius; dz <= radius; dz += 4) {
                    if (radius > 0 && Math.abs(dx) < radius && Math.abs(dz) < radius) continue;

                    net.minecraft.core.BlockPos sample = level.getHeightmapPos(
                            Heightmap.Types.MOTION_BLOCKING,
                            new net.minecraft.core.BlockPos(origin.getX() + dx, 0, origin.getZ() + dz));
                    net.minecraft.core.BlockPos ground = sample.below();

                    if (!isValidLanding(level, ground)) continue;

                    double distSqr = ground.distToCenterSqr(this.position());
                    if (hasStableFooting(level, ground)) {
                        if (distSqr < bestDistSqr) {
                            best = ground;
                            bestDistSqr = distSqr;
                        }
                    } else if (distSqr < fallbackDistSqr) {
                        fallback = ground;
                        fallbackDistSqr = distSqr;
                    }
                }
            }
        }

        return best != null ? best : fallback;
    }

    private boolean hasStableFooting(Level level, net.minecraft.core.BlockPos ground) {
        return isFullCollision(level, ground.north())
                && isFullCollision(level, ground.south())
                && isFullCollision(level, ground.east())
                && isFullCollision(level, ground.west());
    }

    private boolean isFullCollision(Level level, net.minecraft.core.BlockPos pos) {
        return level.getBlockState(pos).isCollisionShapeFullBlock(level, pos);
    }

    private boolean isValidLanding(Level level, net.minecraft.core.BlockPos ground) {
        if (ground.getY() <= (int) VOID_RESCUE_Y) return false;

        BlockState groundState = level.getBlockState(ground);
        if (!groundState.isCollisionShapeFullBlock(level, ground)) return false;
        if (groundState.is(Blocks.BEDROCK)) return false;

        net.minecraft.core.BlockPos above = ground.above();
        net.minecraft.core.BlockPos above2 = ground.above(2);
        return !level.getBlockState(above).isCollisionShapeFullBlock(level, above)
                && !level.getBlockState(above2).isCollisionShapeFullBlock(level, above2);
    }

    private void spawnTeleportBurst(double x, double y, double z) {
        if (!(this.level() instanceof net.minecraft.server.level.ServerLevel sl)) return;
        sl.sendParticles(net.mysith.registry.ModParticles.CRIMSON_MOTE.get(), x, y + 0.3, z, 20, 0.4, 0.4, 0.4, 0.0);
        sl.sendParticles(net.mysith.registry.ModParticles.VOID_WISP.get(), x, y + 0.3, z, 10, 0.3, 0.3, 0.3, 0.0);
    }

    @Override
    public void aiStep() {
        super.aiStep();

        if (this.level().isClientSide()) {
            if (this.random.nextFloat() < 0.12F) { // a faint trail, not a cloud
                this.level().addParticle(net.mysith.registry.ModParticles.CRIMSON_MOTE.get(),
                        this.getX() + (this.random.nextDouble() - 0.5) * 0.3,
                        this.getY() - 0.05,
                        this.getZ() + (this.random.nextDouble() - 0.5) * 0.3,
                        -this.getDeltaMovement().x * 0.5,
                        0.02,
                        -this.getDeltaMovement().z * 0.5);
            }
            if (this.random.nextFloat() < 0.03F) {
                this.level().addParticle(net.mysith.registry.ModParticles.VOID_WISP.get(),
                        this.getX() + (this.random.nextDouble() - 0.5) * 0.4,
                        this.getY() + 0.05,
                        this.getZ() + (this.random.nextDouble() - 0.5) * 0.4,
                    0, 0.0, 0);
            }
        } else {
            if (this.dodgeCooldown > 0) this.dodgeCooldown--;
            tickActiveVoidRift();
        }
    }

    private void tickActiveVoidRift() {
        if (this.activeTeleportCooldown > 0) {
            this.activeTeleportCooldown--;
            return;
        }

        net.minecraft.world.entity.LivingEntity target = this.getTarget();
        if (target == null || !target.isAlive() || this.distanceToSqr(target) < 4.0D * 4.0D || this.distanceToSqr(target) > 16.0D * 16.0D) {
            this.activeTeleportCooldown = 45 + this.random.nextInt(35);
            return;
        }

        net.minecraft.world.phys.Vec3 side = target.position().subtract(this.position()).normalize();
        if (side.lengthSqr() < 0.01D) {
            side = new net.minecraft.world.phys.Vec3(1.0D, 0.0D, 0.0D);
        }
        net.minecraft.world.phys.Vec3 offset = side.scale(2.0D + this.random.nextDouble() * 2.0D)
                .yRot((this.random.nextFloat() - 0.5F) * 1.6F);
        spawnTeleportBurst(this.getX(), this.getY(), this.getZ());
        if (this.randomTeleport(this.getX() + offset.x, this.getY(), this.getZ() + offset.z, false)) { // no vanilla 128-portal burst: our own crimson burst marks the jump
            spawnTeleportBurst(this.getX(), this.getY(), this.getZ());
            if (isElder()) { // the darkness pulse is the Elder's; small mites only jump
                target.addEffect(new MobEffectInstance(MobEffects.DARKNESS, 35, 0));
            }
            this.activeTeleportCooldown = 75 + this.random.nextInt(55);
        } else {
            this.activeTeleportCooldown = 35;
        }
    }

    @Override
    protected void dropCustomDeathLoot(DamageSource source, int looting, boolean recentlyHit) {
        super.dropCustomDeathLoot(source, looting, recentlyHit);
        if (this.brood) return; // an Elder's brood drops nothing, so the Elder cannot be farmed
        net.minecraft.util.RandomSource random = this.getRandom();

        // Mite chitin: the crafting part of the phase pearl (both editions)
        if (isElder()) {
            this.spawnAtLocation(EditionRegister.stack(com.Momik.usless_mobs.registry.ModItems.MITE_CHITIN, 1 + random.nextInt(2)));
        } else if (random.nextFloat() < (inEnd() ? 0.35F : 0.20F) + looting * 0.10F) {
            this.spawnAtLocation(EditionRegister.stack(com.Momik.usless_mobs.registry.ModItems.MITE_CHITIN));
        }

        // Soul fragment (Complete) or the ender pearl the mite came with (core): base 20% + 10% per Looting level
        float chance = 0.20F + (looting * 0.10F);
        if (isElder()) {
            // the Elder has more than three times the health: one is certain, the normal roll can add a second
            this.spawnAtLocation(soulDrop());
            // and the End's best loot for a hard fight: a shulker shell now and then
            if (random.nextFloat() < 0.25F + looting * 0.10F) {
                this.spawnAtLocation(new ItemStack(net.minecraft.world.item.Items.SHULKER_SHELL));
            }
        }
        if (random.nextFloat() < chance) {
            this.spawnAtLocation(soulDrop());
        }
    }

    /** The soul fragment; the core edition has no soul fragment and drops the ender pearl the mite came with. */
    private net.minecraft.world.item.ItemStack soulDrop() {
        net.minecraft.world.item.ItemStack fragment = EditionRegister.stack(ModItems.SOUL_FRAGMENT);
        return fragment.isEmpty() ? new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.ENDER_PEARL) : fragment;
    }

    // ===== Sounds: Custom screech (stumm bis .ogg vorhanden), Vanilla-Fallback =====
    @Override
    protected SoundEvent getAmbientSound() {
        return ModSounds.SOUL_ENDERMITE_SCREECH.get();
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return com.Momik.usless_mobs.registry.ModSounds.SOUL_ENDERMITE_HURT.get();
    }

    @Override
    protected SoundEvent getDeathSound() {
        return com.Momik.usless_mobs.registry.ModSounds.SOUL_ENDERMITE_DEATH.get();
    }

    @Override
    public float getVoicePitch() {
        return 0.6F + this.random.nextFloat() * 0.2F;
    }

    // ===== GeckoLib =====
    @Override
    public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        controllers.add(new AnimationController<>(this, "controller", 2, state -> {
            state.getController().setAnimationSpeed(1.0D);
            if (this.isDeadOrDying()) {
                state.setAnimation(DEATH_ANIM);
            } else if (this.hurtTime > 0) {
                state.setAnimation(HURT_ANIM);
            } else if (this.swinging) {
                state.setAnimation(ATTACK_ANIM);
            } else if (state.isMoving()) {
                // Planted claws: the move clip sweeps them back at 5 px / 0.063 s = 79 px/s = 4.96
                // blocks/s at rate 1.0; it runs at 43.17 * 0.45^2 = 8.74 b/s (x1.76, Elder 0.40: x1.39).
                state.getController().setAnimationSpeed(
                        com.Momik.usless_mobs.entity.UmrGait.rate(this, state.getPartialTick(), MOVE_GROUND_SPEED, 0.6D, 2.2D));
                state.setAnimation(MOVE_ANIM);
                return PlayState.CONTINUE;
            } else {
                state.setAnimation(IDLE_ANIM);
            }
            return PlayState.CONTINUE;
        }));
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return cache;
    }
}
