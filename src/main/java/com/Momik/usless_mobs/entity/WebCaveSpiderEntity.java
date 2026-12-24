package com.Momik.usless_mobs.entity;

import com.Momik.usless_mobs.registry.ModItems;
import com.Momik.usless_mobs.registry.ModSounds;
import com.Momik.usless_mobs.world.TemporaryWebs;
import net.minecraft.core.BlockPos;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.monster.CaveSpider;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraftforge.event.ForgeEventFactory;
import net.mysith.registry.ModParticles;
import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.core.animation.AnimatableManager;
import software.bernie.geckolib.core.animation.AnimationController;
import software.bernie.geckolib.core.animation.RawAnimation;
import software.bernie.geckolib.core.object.PlayState;
import software.bernie.geckolib.util.GeckoLibUtil;

public class WebCaveSpiderEntity extends CaveSpider implements GeoEntity {
    private static final RawAnimation IDLE_ANIM = RawAnimation.begin().thenLoop("animation.web_cave_spider.idle");
    private static final RawAnimation WALK_ANIM = RawAnimation.begin().thenLoop("animation.web_cave_spider.walk");
    private static final RawAnimation ATTACK_ANIM = RawAnimation.begin().thenPlay("animation.web_cave_spider.attack");
    private static final RawAnimation WEB_CAST_ANIM = RawAnimation.begin().thenPlay("animation.web_cave_spider.web_cast");
    private static final RawAnimation HURT_ANIM = RawAnimation.begin().thenPlay("animation.web_cave_spider.hurt");
    private static final RawAnimation DEATH_ANIM = RawAnimation.begin().thenPlayAndHold("animation.web_cave_spider.death");
    private static final int WEB_CAST_ANIMATION_TICKS = 12;
    private static final EntityDataAccessor<Integer> WEB_CAST_SEQUENCE =
            SynchedEntityData.defineId(WebCaveSpiderEntity.class, EntityDataSerializers.INT);
    /** Ticks between the web cast animation starting and the silk landing: the cue the player can react to. */
    static final int WEB_WINDUP_TICKS = 10;
    /** How long a spun cobweb lasts before it dissolves (5 s). */
    static final int WEB_LIFETIME_TICKS = 100;
    /** Range in which the spider spins at its target (blocks). Closer than the minimum it simply bites. */
    static final double WEB_MIN_RANGE = 3.0D;
    static final double WEB_MAX_RANGE = 12.0D;
    /** Web spiders from one spawner or nest take turns: one web per 2 s in a 10 block radius. */
    static final int GROUP_CAST_GAP_TICKS = 40;
    private int webShotCooldown = 40;
    private int webWindupTicks;
    private long lastCastGameTime = Long.MIN_VALUE / 2;
    private int webCastAnimationTicks;
    private int observedWebCastSequence;
    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);
    /** Blocks per second the walk's planted claws cover at playback rate 1.0 (web_cave_spider_anim.walk). */
    private static final double WALK_GROUND_SPEED = 72.0D * 0.7D / 16.0D;

    public WebCaveSpiderEntity(EntityType<? extends CaveSpider> entityType, Level level) {
        super(entityType, level);
        this.xpReward = 7;
    }

    /**
     * Core replaces the vanilla cave spider (also in mineshaft spawners, where they come in numbers). So the web
     * spider is only a little tougher than a cave spider (12 HP / 2) and its threat is the web, not raw damage.
     */
    public static AttributeSupplier.Builder createAttributes() {
        return CaveSpider.createAttributes()
                .add(Attributes.MAX_HEALTH, 18.0D)
                .add(Attributes.ATTACK_DAMAGE, 3.0D)
                .add(Attributes.MOVEMENT_SPEED, 0.32D);
    }

    @Override
    protected void defineSynchedData() {
        super.defineSynchedData();
        this.entityData.define(WEB_CAST_SEQUENCE, 0);
    }

    @Override
    public void aiStep() {
        super.aiStep();
        if (this.level().isClientSide) {
            syncClientWebCast();
        }
        if (this.webCastAnimationTicks > 0) {
            this.webCastAnimationTicks--;
        }
        if (this.level().isClientSide) {
            return;
        }
        if (this.horizontalCollision && this.getTarget() != null && this.tickCount % 20 == 0) {
            this.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SPEED, 35, 1));
        }
        if (this.webShotCooldown > 0) {
            this.webShotCooldown--;
        }

        LivingEntity target = this.getTarget();
        if (this.webWindupTicks > 0) {
            if (--this.webWindupTicks == 0 && target != null && canStillHit(target)) {
                spinWebAt(target);
            }
            return;
        }
        if (target != null) {
            tryStartWebCast(target);
        }
    }

    /** Starts the wind-up of a web at the target if the cooldown, range, sight and the group turn allow it. */
    public boolean tryStartWebCast(LivingEntity target) {
        if (this.webShotCooldown > 0 || this.webWindupTicks > 0 || !canStartWeb(target)) {
            return false;
        }
        startWebCast();
        return true;
    }

    /** True when the spider would start a web cast at this target right now (cooldown aside). */
    public boolean canStartWeb(LivingEntity target) {
        if (!target.isAlive() || this.isOnFire() || this.isInWaterOrBubble()) {
            return false; // fire burns silk, water washes it away
        }
        if (target instanceof Player player && (player.isCreative() || player.isSpectator())) {
            return false;
        }
        double distanceSqr = this.distanceToSqr(target);
        if (distanceSqr < WEB_MIN_RANGE * WEB_MIN_RANGE || distanceSqr > WEB_MAX_RANGE * WEB_MAX_RANGE || !this.hasLineOfSight(target)) {
            return false;
        }
        if (isWebbed(target)) {
            return false; // never chain-lock a target that is still caught or slowed
        }
        return !aSpiderNearbyJustCast();
    }

    private boolean canStillHit(LivingEntity target) {
        return target.isAlive() && !this.isOnFire()
                && this.distanceToSqr(target) <= (WEB_MAX_RANGE + 2.0D) * (WEB_MAX_RANGE + 2.0D)
                && this.hasLineOfSight(target);
    }

    static boolean isWebbed(LivingEntity target) {
        return target.hasEffect(MobEffects.MOVEMENT_SLOWDOWN)
                || target.level().getBlockState(target.blockPosition()).is(Blocks.COBWEB);
    }

    private boolean aSpiderNearbyJustCast() {
        long now = this.level().getGameTime();
        for (WebCaveSpiderEntity other : this.level().getEntitiesOfClass(WebCaveSpiderEntity.class,
                this.getBoundingBox().inflate(10.0D), spider -> spider != this)) {
            if (now - other.lastCastGameTime < GROUP_CAST_GAP_TICKS) {
                return true;
            }
        }
        return false;
    }

    private void startWebCast() {
        this.webWindupTicks = WEB_WINDUP_TICKS;
        this.lastCastGameTime = this.level().getGameTime();
        this.webShotCooldown = switch (this.level().getDifficulty()) {
            case HARD -> 110;
            case EASY -> 180;
            default -> 140;
        };
        triggerWebCastAnimation();
        this.level().playSound(null, this.blockPosition(), ModSounds.WEB_CAVE_SPIDER_CAST.get(), SoundSource.HOSTILE, 1.0F, 0.8F);
    }

    /**
     * Lands the silk on the target: a real cobweb at its feet that dissolves after 5 s (cut it with a sword or
     * shears to get out sooner). Without mob griefing, or where no web fits (water, a block in the way), the silk
     * only slows. No mining fatigue or weakness: the player must be able to cut themselves free.
     */
    public void spinWebAt(LivingEntity target) {
        if (!(this.level() instanceof ServerLevel serverLevel)) {
            return;
        }
        BlockPos feet = target.blockPosition();
        boolean webbed = ForgeEventFactory.getMobGriefingEvent(serverLevel, this)
                && TemporaryWebs.place(serverLevel, feet, WEB_LIFETIME_TICKS);
        if (!webbed) {
            target.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 60, 1), this);
        }
        if (target instanceof Player player) {
            player.setSprinting(false);
        }
        serverLevel.sendParticles(ModParticles.SILK_STRAND.get(),
                target.getX(), target.getY(0.4D), target.getZ(),
                18, 0.35D, 0.35D, 0.35D, 0.03D);
        serverLevel.playSound(null, feet, ModSounds.WEB_CAVE_SPIDER_CAST.get(), SoundSource.HOSTILE, 0.8F, 1.1F);
    }

    /** Test hook: true while the spider is winding up a web. */
    public boolean isWindingUpWeb() {
        return this.webWindupTicks > 0;
    }

    /** Test hook: allow the next cast right away. */
    public void resetWebCooldown() {
        this.webShotCooldown = 0;
    }

    private void triggerWebCastAnimation() {
        this.webCastAnimationTicks = WEB_CAST_ANIMATION_TICKS;
        this.entityData.set(WEB_CAST_SEQUENCE, this.entityData.get(WEB_CAST_SEQUENCE) + 1);
        this.triggerAnim("action", "web_cast");
    }

    @Override
    public boolean doHurtTarget(Entity target) {
        boolean hurt = super.doHurtTarget(target);
        if (hurt && !this.level().isClientSide) {
            this.triggerAnim("action", "attack");
        }
        return hurt;
    }

    @Override
    public boolean hurt(DamageSource source, float amount) {
        boolean hurt = super.hurt(source, amount);
        if (hurt && !this.level().isClientSide && !this.isDeadOrDying()) {
            this.triggerAnim("action", "hurt");
        }
        return hurt;
    }

    @Override
    public void die(DamageSource source) {
        boolean wasDead = this.dead;
        super.die(source);
        if (!this.level().isClientSide && !wasDead && this.dead) {
            this.triggerAnim("action", "death");
        }
    }

    private void syncClientWebCast() {
        int sequence = this.entityData.get(WEB_CAST_SEQUENCE);
        if (sequence != this.observedWebCastSequence) {
            this.observedWebCastSequence = sequence;
            this.webCastAnimationTicks = WEB_CAST_ANIMATION_TICKS;
        }
    }

    public float getWebCastProgress(float partialTicks) {
        if (this.webCastAnimationTicks <= 0) {
            return 0.0F;
        }
        return Mth.clamp(
                1.0F - (this.webCastAnimationTicks - partialTicks) / WEB_CAST_ANIMATION_TICKS,
                0.0F, 1.0F);
    }

    @Override
    public SoundEvent getAmbientSound() {
        return ModSounds.WEB_CAVE_SPIDER_AMBIENT.get();
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return ModSounds.WEB_CAVE_SPIDER_HURT.get();
    }

    @Override
    protected SoundEvent getDeathSound() {
        return ModSounds.WEB_CAVE_SPIDER_DEATH.get();
    }

    @Override
    protected void dropCustomDeathLoot(DamageSource damageSource, int looting, boolean recentlyHit) {
        super.dropCustomDeathLoot(damageSource, looting, recentlyHit);
        // String and spider eyes come from the loot table (entities/web_cave_spider), like the cave spider it
        // replaces, so spawner farms keep working. Tissue and glands need a player kill.
        int safeLooting = Math.max(0, looting);
        if (!recentlyHit) {
            return;
        }
        this.spawnAtLocation(new ItemStack(ModItems.LIVING_TISSUE.get(), 1 + this.random.nextInt(1 + Math.max(1, safeLooting + 1))));
        if (this.random.nextFloat() < Math.min(0.75F, 0.35F + safeLooting * 0.08F)) {
            this.spawnAtLocation(new ItemStack(ModItems.WEB_GLAND.get()));
        }
    }

    @Override
    public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        controllers.add(new AnimationController<>(this, "movement", 3, state -> {
            if (this.isDeadOrDying()) return PlayState.STOP;
            // Planted claws: the walk sweeps them back at 9 px / 0.125 s = 72 model px/s, at render
            // scale 0.7 3.15 blocks/s at rate 1.0. Play it at the measured ground speed (wander
            // 0.34 * 0.8 -> 3.19 b/s = x1.01, chase 0.34 -> 4.99 b/s = x1.58).
            state.getController().setAnimationSpeed(state.isMoving()
                    ? UmrGait.rate(this, state.getPartialTick(), WALK_GROUND_SPEED, 0.6D, 2.2D) : 1.0D);
            return state.setAndContinue(state.isMoving() ? WALK_ANIM : IDLE_ANIM);
        }));
        controllers.add(new AnimationController<>(this, "action", 2, state -> this.isDeadOrDying()
                ? state.setAndContinue(DEATH_ANIM)
                : PlayState.STOP)
                .triggerableAnim("attack", ATTACK_ANIM)
                .triggerableAnim("web_cast", WEB_CAST_ANIM)
                .triggerableAnim("hurt", HURT_ANIM)
                .triggerableAnim("death", DEATH_ANIM));
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return this.geoCache;
    }
}