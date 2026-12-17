package com.Momik.usless_mobs.entity;

import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.util.GeckoLibUtil;
import com.Momik.usless_mobs.registry.ModSounds;
import java.util.List;
import java.util.UUID;
import net.minecraft.advancements.Advancement;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.Difficulty;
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
import net.minecraft.world.entity.ambient.Bat;
import net.minecraft.world.entity.monster.Enemy;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

/**
 * The Living Bat. In UMR Core it replaces every vanilla bat, so it has to be a good neighbour and worth meeting:
 * <ul>
 *     <li>Neutral: it never bites first. Hit it (or its colony) and it swoops at the attacker for a while.</li>
 *     <li>Tameable with glow berries. A tame bat flutters around its owner and sends an echo ping that makes nearby
 *     monsters glow, so cave fights and dark corners lose their surprise. It also defends its owner.</li>
 *     <li>A roosting bat now and then drops guano (bone meal) or a seed it carried through the dark.</li>
 * </ul>
 */
public final class LivingBatEntity extends Bat implements UmrBlockbenchMob {
    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);

    public static final double MAX_HEALTH = 10.0D;
    static final int BITE_COOLDOWN_TICKS = 40;
    static final int ANGER_TICKS = 200;
    static final double COLONY_RADIUS = 10.0D;
    public static final int ECHO_INTERVAL_TICKS = 120;
    public static final double ECHO_RADIUS = 16.0D;
    public static final int ECHO_GLOW_TICKS = 80;
    static final float TAME_CHANCE = 1.0F / 3.0F;
    static final double FOLLOW_TELEPORT_DISTANCE = 24.0D;
    /** About one drop per 10 minutes of roosting. */
    static final int GUANO_ROLL = 12000;
    static final int ECHO_ADVANCEMENT_MONSTERS = 5;

    public static final ResourceLocation TAME_ADVANCEMENT = ResourceLocation.tryBuild("usless_mobs", "living_bat/tame");
    public static final ResourceLocation ECHO_ADVANCEMENT = ResourceLocation.tryBuild("usless_mobs", "living_bat/echo");

    private int biteCooldown;
    private int angerTicks;
    @Nullable private UUID angerTargetId;
    @Nullable private LivingEntity angerTarget;
    @Nullable private UUID ownerId;
    /** Cached owner, also lets GameTests hand in a FakePlayer that is not in the level's player list. */
    @Nullable private Player ownerCache;
    private boolean following = true;
    private int echoCooldown = ECHO_INTERVAL_TICKS;

    public LivingBatEntity(EntityType<? extends Bat> type, Level level) {
        super(type, level);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Bat.createAttributes()
                .add(Attributes.MAX_HEALTH, MAX_HEALTH);
    }

    // ---------------------------------------------------------------- taming

    public boolean isTame() {
        return this.ownerId != null;
    }

    @Nullable
    public UUID getOwnerId() {
        return this.ownerId;
    }

    public boolean isFollowing() {
        return this.isTame() && this.following;
    }

    @Nullable
    public Player getOwner() {
        if (this.ownerId == null) {
            return null;
        }
        if (this.ownerCache != null && !this.ownerCache.isRemoved() && this.ownerCache.level() == this.level()) {
            return this.ownerCache;
        }
        Player player = this.level().getPlayerByUUID(this.ownerId);
        this.ownerCache = player;
        return player;
    }

    public boolean isOwnedBy(@Nullable Entity entity) {
        return entity != null && this.ownerId != null && this.ownerId.equals(entity.getUUID());
    }

    /** Tames the bat for the given player; also used by GameTests. */
    public void tameFor(Player player) {
        this.ownerId = player.getUUID();
        this.ownerCache = player;
        this.following = true;
        this.clearAnger();
        this.setResting(false);
        this.setPersistenceRequired();
        if (player instanceof ServerPlayer serverPlayer) {
            award(serverPlayer, TAME_ADVANCEMENT);
        }
    }

    public static boolean isTameFood(ItemStack stack) {
        return stack.is(Items.GLOW_BERRIES);
    }

    public static boolean isHealFood(ItemStack stack) {
        return stack.is(Items.GLOW_BERRIES) || stack.is(Items.SWEET_BERRIES);
    }

    @Override
    protected InteractionResult mobInteract(Player player, InteractionHand hand) {
        ItemStack stack = player.getItemInHand(hand);
        if (this.isTame()) {
            if (!this.isOwnedBy(player)) {
                return InteractionResult.PASS;
            }
            if (isHealFood(stack) && this.getHealth() < this.getMaxHealth()) {
                if (!this.level().isClientSide) {
                    consume(player, stack);
                    this.heal(4.0F);
                    this.burst(ParticleTypes.HAPPY_VILLAGER, 6);
                }
                return InteractionResult.sidedSuccess(this.level().isClientSide);
            }
            if (stack.isEmpty() && player.isShiftKeyDown()) {
                if (!this.level().isClientSide) {
                    this.following = !this.following;
                    this.ownerCache = player;
                    player.displayClientMessage(Component.translatable(this.following
                            ? "entity.usless_mobs.living_bat.follow"
                            : "entity.usless_mobs.living_bat.free"), true);
                }
                return InteractionResult.sidedSuccess(this.level().isClientSide);
            }
            return InteractionResult.PASS;
        }
        if (isTameFood(stack) && this.angerTicks <= 0) {
            if (!this.level().isClientSide) {
                consume(player, stack);
                if (this.random.nextFloat() < TAME_CHANCE) {
                    this.tameFor(player);
                    this.burst(ParticleTypes.HEART, 7);
                } else {
                    this.burst(ParticleTypes.SMOKE, 7);
                }
            }
            return InteractionResult.sidedSuccess(this.level().isClientSide);
        }
        return super.mobInteract(player, hand);
    }

    private static void consume(Player player, ItemStack stack) {
        if (!player.getAbilities().instabuild) {
            stack.shrink(1);
        }
    }

    private void burst(net.minecraft.core.particles.ParticleOptions particle, int count) {
        if (this.level() instanceof ServerLevel serverLevel) {
            serverLevel.sendParticles(particle, this.getX(), this.getY(0.5D), this.getZ(),
                    count, 0.3D, 0.3D, 0.3D, 0.02D);
        }
    }

    @Override
    public boolean removeWhenFarAway(double distance) {
        return !this.isTame() && super.removeWhenFarAway(distance);
    }

    // ---------------------------------------------------------------- anger

    public boolean isAngry() {
        return this.angerTicks > 0;
    }

    @Nullable
    public LivingEntity getAngerTarget() {
        return this.angerTarget;
    }

    /** Makes the bat swoop at the target for a while; also used by GameTests. */
    public void angerAt(LivingEntity target) {
        if (target == this || this.isOwnedBy(target) || !canBite(target)) {
            return;
        }
        if (target instanceof LivingBatEntity) {
            return;
        }
        this.angerTarget = target;
        this.angerTargetId = target.getUUID();
        this.angerTicks = ANGER_TICKS;
        this.setResting(false);
    }

    private void clearAnger() {
        this.angerTarget = null;
        this.angerTargetId = null;
        this.angerTicks = 0;
    }

    private boolean canBite(LivingEntity target) {
        if (!target.isAlive() || target.level() != this.level()) {
            return false;
        }
        if (target instanceof Player player) {
            return !player.getAbilities().instabuild && !player.isSpectator()
                    && this.level().getDifficulty() != Difficulty.PEACEFUL;
        }
        return true;
    }

    @Override
    public boolean hurt(DamageSource source, float amount) {
        boolean hurt = super.hurt(source, amount);
        if (hurt && !this.level().isClientSide && source.getEntity() instanceof LivingEntity attacker
                && !this.isOwnedBy(attacker)) {
            this.angerAt(attacker);
            this.callColony(attacker);
        }
        return hurt;
    }

    /** Wild bats nearby join the defence of their colony mate. */
    private void callColony(LivingEntity attacker) {
        if (this.isTame()) {
            return;
        }
        AABB box = this.getBoundingBox().inflate(COLONY_RADIUS);
        for (LivingBatEntity mate : this.level().getEntitiesOfClass(LivingBatEntity.class, box,
                bat -> bat != this && !bat.isTame() && !bat.isAngry())) {
            mate.angerAt(attacker);
        }
    }

    /**
     * Bites the target if it is in reach; also used by GameTests.
     * @return true when the bite landed
     */
    public boolean tryBite(LivingEntity target) {
        if (!(this.level() instanceof ServerLevel serverLevel) || this.biteCooldown > 0 || !this.canBite(target)) {
            return false;
        }
        if (this.distanceToSqr(target.getX(), target.getY(0.6D), target.getZ()) > 2.6D * 2.6D) {
            return false;
        }
        this.biteCooldown = BITE_COOLDOWN_TICKS;
        this.triggerAnim(ACTION, "attack");
        boolean night = isNight(serverLevel);
        boolean hurt = target.hurt(this.damageSources().mobAttack(this), night ? 3.0F : 2.0F);
        Difficulty difficulty = serverLevel.getDifficulty();
        if (hurt && difficulty != Difficulty.EASY && !(target instanceof Enemy && this.isTame())) {
            // like the cave spider: no poison on Easy, longer on Hard
            target.addEffect(new MobEffectInstance(MobEffects.POISON, difficulty == Difficulty.HARD ? 80 : 40, 0), this);
        }
        serverLevel.sendParticles(
                net.mysith.registry.ModParticles.ECHO_RING.get(),
                target.getX(), target.getY(0.55D), target.getZ(),
                night ? 5 : 3, 0.2D, 0.2D, 0.2D, 0.0D); // a few echo rings, not a cloud
        serverLevel.playSound(
                null,
                target.blockPosition(),
                ModSounds.LIVING_BAT_BITE.get(),
                this.isTame() ? SoundSource.NEUTRAL : SoundSource.HOSTILE,
                0.8F,
                0.9F); // snap transient at ~0.25 s = the jaw snap of the attack clip
        return hurt;
    }

    // ---------------------------------------------------------------- echo

    /**
     * Echo ping: every monster within {@link #ECHO_RADIUS} of the centre glows for a few seconds; also used by
     * GameTests.
     * @return how many monsters were revealed
     */
    public int echoPing(Entity center) {
        if (!(this.level() instanceof ServerLevel serverLevel)) {
            return 0;
        }
        List<Mob> monsters = serverLevel.getEntitiesOfClass(Mob.class,
                center.getBoundingBox().inflate(ECHO_RADIUS),
                mob -> mob instanceof Enemy && mob.isAlive() && center.distanceToSqr(mob) <= ECHO_RADIUS * ECHO_RADIUS);
        int fresh = 0;
        for (Mob mob : monsters) {
            if (!mob.hasEffect(MobEffects.GLOWING)) {
                fresh++;
            }
            mob.addEffect(new MobEffectInstance(MobEffects.GLOWING, ECHO_GLOW_TICKS, 0, false, false), this);
        }
        if (fresh > 0) {
            // only a new find makes the bat call out, so a long fight is not one squeak every six seconds
            serverLevel.sendParticles(net.mysith.registry.ModParticles.ECHO_RING.get(),
                    this.getX(), this.getY(0.5D), this.getZ(), 4, 0.15D, 0.15D, 0.15D, 0.0D);
            serverLevel.playSound(null, this.blockPosition(), ModSounds.LIVING_BAT_AMBIENT.get(),
                    SoundSource.NEUTRAL, 0.6F, 1.6F);
            Player owner = this.getOwner();
            if (owner instanceof ServerPlayer serverPlayer && monsters.size() >= ECHO_ADVANCEMENT_MONSTERS) {
                award(serverPlayer, ECHO_ADVANCEMENT);
            }
        }
        return monsters.size();
    }

    private static void award(ServerPlayer player, ResourceLocation id) {
        if (player.getServer() == null) {
            return;
        }
        Advancement advancement = player.getServer().getAdvancements().getAdvancement(id);
        if (advancement != null) {
            for (String criterion : player.getAdvancements().getOrStartProgress(advancement).getRemainingCriteria()) {
                player.getAdvancements().award(advancement, criterion);
            }
        }
    }

    // ---------------------------------------------------------------- ticking

    @Override
    public void aiStep() {
        super.aiStep();
        if (!(this.level() instanceof ServerLevel serverLevel)) {
            return;
        }
        if (this.biteCooldown > 0) {
            this.biteCooldown--;
        }

        if (serverLevel.getDifficulty() == Difficulty.PEACEFUL && this.angerTarget instanceof Player) {
            this.clearAnger();
        }
        if (this.angerTicks > 0) {
            this.angerTicks--;
            if (this.angerTarget == null && this.angerTargetId != null) {
                Entity entity = serverLevel.getEntity(this.angerTargetId);
                this.angerTarget = entity instanceof LivingEntity living ? living : null;
            }
            if (this.angerTarget == null || !this.canBite(this.angerTarget)
                    || this.distanceToSqr(this.angerTarget) > 32.0D * 32.0D) {
                this.clearAnger();
            } else {
                this.tryBite(this.angerTarget);
            }
            if (this.angerTicks == 0) {
                this.clearAnger();
            }
        }

        Player owner = this.getOwner();
        if (owner != null) {
            // a tame bat defends its owner against whatever just hurt them
            LivingEntity threat = owner.getLastHurtByMob();
            if (threat != null && threat != this.angerTarget && threat.isAlive()
                    && owner.tickCount - owner.getLastHurtByMobTimestamp() < 60
                    && !(threat instanceof LivingBatEntity) && !isOwnersPet(threat)
                    && this.distanceToSqr(threat) < 16.0D * 16.0D) {
                this.angerAt(threat);
            }
            if (this.following && --this.echoCooldown <= 0) {
                this.echoCooldown = ECHO_INTERVAL_TICKS;
                if (this.distanceToSqr(owner) < ECHO_RADIUS * ECHO_RADIUS) {
                    this.echoPing(owner);
                }
            }
        }

        if (this.isResting() && this.random.nextInt(GUANO_ROLL) == 0) {
            this.dropGuano();
        }
    }

    private boolean isOwnersPet(LivingEntity entity) {
        return entity instanceof net.minecraft.world.entity.OwnableEntity pet
                && this.ownerId != null && this.ownerId.equals(pet.getOwnerUUID());
    }

    /** Guano (bone meal), or a seed the bat carried through the dark. Also used by GameTests. */
    public void dropGuano() {
        int roll = this.random.nextInt(10);
        ItemStack drop = switch (roll) {
            case 0 -> new ItemStack(Items.WHEAT_SEEDS);
            case 1 -> new ItemStack(Items.MELON_SEEDS);
            case 2 -> new ItemStack(Items.PUMPKIN_SEEDS);
            case 3 -> new ItemStack(Items.GLOW_BERRIES);
            default -> new ItemStack(Items.BONE_MEAL);
        };
        this.spawnAtLocation(drop, -0.3F);
    }

    @Override
    protected void customServerAiStep() {
        LivingEntity target = this.angerTarget;
        if (this.angerTicks > 0 && target != null) {
            this.flyTowards(target.getX(), target.getY(0.75D), target.getZ(), 0.9D);
            return;
        }
        Player owner = this.getOwner();
        if (this.following && owner != null && owner.level() == this.level() && !owner.isSpectator()) {
            if (this.isResting()) {
                this.setResting(false);
            }
            double distance = this.distanceTo(owner);
            if (distance > FOLLOW_TELEPORT_DISTANCE) {
                this.moveTo(owner.getX(), owner.getEyeY() + 1.0D, owner.getZ(), this.getYRot(), this.getXRot());
                this.setDeltaMovement(Vec3.ZERO);
                return;
            }
            // circle loosely above the owner's head
            double angle = (this.tickCount % 120) / 120.0D * Math.PI * 2.0D + (this.getId() % 7);
            double tx = owner.getX() + Math.cos(angle) * 1.8D;
            double tz = owner.getZ() + Math.sin(angle) * 1.8D;
            double ty = owner.getEyeY() + 0.8D;
            this.flyTowards(tx, ty, tz, distance > 6.0D ? 0.8D : 0.5D);
            return;
        }
        super.customServerAiStep();
    }

    private void flyTowards(double x, double y, double z, double speed) {
        if (this.isResting()) {
            this.setResting(false);
        }
        double dx = x - this.getX();
        double dy = y - this.getY();
        double dz = z - this.getZ();
        Vec3 motion = this.getDeltaMovement();
        Vec3 next = motion.add(
                (Math.signum(dx) * speed - motion.x) * 0.1D,
                (Math.signum(dy) * 0.7D - motion.y) * 0.1D,
                (Math.signum(dz) * speed - motion.z) * 0.1D);
        this.setDeltaMovement(next);
        float yaw = (float) (Mth.atan2(next.z, next.x) * (180.0D / Math.PI)) - 90.0F;
        this.zza = 0.5F;
        this.setYRot(this.getYRot() + Mth.wrapDegrees(yaw - this.getYRot()));
    }

    @Override
    protected void dropCustomDeathLoot(DamageSource damageSource, int looting, boolean recentlyHit) {
        super.dropCustomDeathLoot(damageSource, looting, recentlyHit);
        int safeLooting = Math.max(0, looting);
        // a second, looting-scaled wing on top of the general bat drop; never from a tame bat
        if (recentlyHit && !this.isTame()
                && this.random.nextFloat() < Math.min(0.40F, 0.12F + safeLooting * 0.04F)) {
            this.spawnAtLocation(new ItemStack(com.Momik.usless_mobs.registry.ModItems.BAT_WING.get()));
        }
    }

    private static boolean isNight(ServerLevel level) {
        long time = level.getDayTime() % 24000L;
        return time >= 13000L && time <= 23000L;
    }

    // ---------------------------------------------------------------- saving

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        if (this.ownerId != null) {
            tag.putUUID("UmrOwner", this.ownerId);
            tag.putBoolean("UmrFollowing", this.following);
        }
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        if (tag.hasUUID("UmrOwner")) {
            this.ownerId = tag.getUUID("UmrOwner");
            this.following = !tag.contains("UmrFollowing") || tag.getBoolean("UmrFollowing");
            this.setPersistenceRequired();
        }
    }

    // ---------------------------------------------------------------- sounds and model

    @Override
    public SoundEvent getAmbientSound() {
        return ModSounds.LIVING_BAT_AMBIENT.get();
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return ModSounds.LIVING_BAT_HURT.get();
    }

    @Override
    protected SoundEvent getDeathSound() {
        return ModSounds.LIVING_BAT_DEATH.get();
    }

    /** The wings never stop: one-shots blend in and back out on the wingbeat controller (no pop). */
    @Override
    public boolean umrActionsBlendIntoLoop() {
        return true;
    }

    @Override
    public String umrAssetId() {
        return "living_bat";
    }

    @Override
    public boolean umrAutoAttackAnimation() {
        return false; // the bite is triggered in tryBite when it lands
    }

    @Override
    public String umrLocomotionClip(boolean moving) {
        // a resting bat hangs head down from the ceiling; flying: level flight or hovering
        return this.isResting() ? "roost" : moving ? "walk" : "idle";
    }

    @Override
    public double umrLocomotionSpeed(String clip, float limbSwingAmount) {
        return 1.0D; // wingbeats keep their natural rate, a flyer has no limb swing to match
    }

    @Override
    public boolean umrIsMoving(boolean geckoMoving) {
        // Swimmers and fliers move by impulse; GeckoLib's limb-swing test stays false.
        return this.getDeltaMovement().lengthSqr() > 1.0E-4D;
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return this.geoCache;
    }
}
