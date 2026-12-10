package com.Momik.usless_mobs.entity;

import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.block.GlowSquidLightBlock;
import com.Momik.usless_mobs.registry.ModItems;
import com.Momik.usless_mobs.registry.ModSounds;
import java.util.UUID;
import net.minecraft.ChatFormatting;
import net.minecraft.advancements.Advancement;
import net.minecraft.advancements.AdvancementProgress;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.FluidTags;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.GlowSquid;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.monster.Enemy;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.util.GeckoLibUtil;

/**
 * Dedicated UMR glow squid; vanilla glow squids retain their vanilla model.
 *
 * <p>It stays peaceful: its only weapon is a flash. Hit, it blinds and marks its attacker and the monsters that go for it
 * and darts away. Fed glow berries it may bond with a player and becomes an underwater lantern: it follows its friend
 * through the water and lights the way, gives night vision while the friend dives next to it, flashes monsters that
 * hunt its friend and now and then brings a glow ink sac.
 */
public final class LivingGlowSquidEntity extends GlowSquid implements UmrBlockbenchMob {
    /** Chance that one glow berry bonds a wild glow squid. */
    public static final float BOND_CHANCE = 1.0F / 3.0F;
    public static final int FLASH_COOLDOWN_TICKS = 180;
    public static final double FLASH_RADIUS = 6.0D;
    public static final float FLASH_DAMAGE = 2.0F;
    public static final int WILD_LIGHT = 9;
    public static final int BONDED_LIGHT = 14;
    /** A wild squid only glows into the water while a player is this close. */
    public static final double WILD_LIGHT_PLAYER_RANGE = 12.0D;
    public static final double FOLLOW_START = 4.0D;
    public static final double FOLLOW_RANGE = 32.0D;
    public static final double GUARD_RANGE = 10.0D;
    public static final double LANTERN_RANGE = 10.0D;
    public static final long INK_GIFT_MIN_TICKS = 20L * 60L * 6L;
    public static final String BOND_ADVANCEMENT = "wilds/glow_squid_bond";
    public static final String GUARD_ADVANCEMENT = "wilds/glow_squid_guard";

    private static final String OWNER_KEY = "UmrGlowOwner";
    private static final String STAY_KEY = "UmrGlowStay";
    private static final String NEXT_GIFT_KEY = "UmrGlowNextInkGift";
    private static final String FLASH_READY_KEY = "UmrGlowFlashReady";

    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);
    @Nullable
    private UUID ownerId;
    private boolean staying;
    private long nextInkGift;
    private long flashReadyAt;

    public LivingGlowSquidEntity(EntityType<? extends GlowSquid> type, Level level) {
        super(type, level);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return GlowSquid.createAttributes()
                .add(Attributes.MAX_HEALTH, 16.0D);
    }

    // ---------------------------------------------------------------- bond

    @Nullable
    public UUID getOwnerId() {
        return this.ownerId;
    }

    public boolean isBonded() {
        return this.ownerId != null;
    }

    public boolean isStaying() {
        return this.staying;
    }

    public boolean isOwner(@Nullable LivingEntity entity) {
        return entity != null && this.ownerId != null && this.ownerId.equals(entity.getUUID());
    }

    @Nullable
    public Player getOwner() {
        return this.ownerId == null ? null : this.level().getPlayerByUUID(this.ownerId);
    }

    /** Bonds the squid to {@code player} (used by glow berries and by tests). */
    public void bondWith(Player player) {
        this.ownerId = player.getUUID();
        this.staying = false;
        this.setPersistenceRequired();
        this.nextInkGift = this.level().getGameTime() + INK_GIFT_MIN_TICKS / 2L;
        if (player instanceof ServerPlayer serverPlayer) {
            grant(serverPlayer, BOND_ADVANCEMENT);
        }
    }

    @Override
    public InteractionResult mobInteract(Player player, InteractionHand hand) {
        ItemStack stack = player.getItemInHand(hand);
        if (stack.is(Items.GLOW_BERRIES)) {
            if (this.isBonded() && !this.isOwner(player)) {
                return InteractionResult.PASS; // someone else's lantern
            }
            if (!this.level().isClientSide && this.level() instanceof ServerLevel level) {
                if (!player.getAbilities().instabuild) {
                    stack.shrink(1);
                }
                if (this.isBonded()) {
                    this.heal(4.0F);
                    hearts(level, 5);
                } else if (this.random.nextFloat() < BOND_CHANCE) {
                    this.bondWith(player);
                    hearts(level, 10);
                    player.displayClientMessage(Component.translatable("entity.usless_mobs.living_glow_squid.bonded")
                            .withStyle(ChatFormatting.AQUA), true);
                } else {
                    level.sendParticles(ParticleTypes.SMOKE, this.getX(), this.getY(0.6D), this.getZ(),
                            6, 0.3D, 0.25D, 0.3D, 0.01D);
                }
                level.playSound(null, this.blockPosition(), ModSounds.LIVING_GLOW_SQUID_FEED.get(),
                        SoundSource.NEUTRAL, 0.8F, 1.15F);
            }
            return InteractionResult.sidedSuccess(this.level().isClientSide);
        }
        if (stack.isEmpty() && player.isSecondaryUseActive() && this.isOwner(player)) {
            if (!this.level().isClientSide) {
                this.staying = !this.staying;
                player.displayClientMessage(Component.translatable(this.staying
                        ? "entity.usless_mobs.living_glow_squid.stay"
                        : "entity.usless_mobs.living_glow_squid.follow").withStyle(ChatFormatting.AQUA), true);
            }
            return InteractionResult.sidedSuccess(this.level().isClientSide);
        }
        return super.mobInteract(player, hand);
    }

    private void hearts(ServerLevel level, int count) {
        level.sendParticles(ParticleTypes.HEART, this.getX(), this.getY(0.8D), this.getZ(),
                count, 0.4D, 0.3D, 0.4D, 0.02D);
        level.sendParticles(ParticleTypes.GLOW, this.getX(), this.getY(0.5D), this.getZ(),
                count * 2, 0.45D, 0.35D, 0.45D, 0.03D);
    }

    @Override
    public boolean removeWhenFarAway(double distanceSq) {
        return !this.isBonded() && super.removeWhenFarAway(distanceSq);
    }

    // ---------------------------------------------------------------- flash

    public boolean flashReady() {
        return this.level().getGameTime() >= this.flashReadyAt;
    }

    /**
     * The glow squid's only defence. It blinds and marks {@code threat} and every monster close by (never passive
     * animals, other players or the squid's friend) and makes the mobs that go for the squid or its friend lose their
     * target. In self defence it also scorches the attacker a little and darts away.
     */
    public boolean flash(LivingEntity threat, boolean selfDefence) {
        if (!(this.level() instanceof ServerLevel level) || !this.flashReady()) {
            return false;
        }
        this.flashReadyAt = level.getGameTime() + FLASH_COOLDOWN_TICKS;
        AABB area = this.getBoundingBox().inflate(FLASH_RADIUS);
        for (LivingEntity living : level.getEntitiesOfClass(LivingEntity.class, area, LivingEntity::isAlive)) {
            if (living == this || this.isOwner(living)) {
                continue;
            }
            boolean huntsUs = living instanceof Mob mob && (mob.getTarget() == this || this.isOwner(mob.getTarget()));
            if (living != threat && !huntsUs && !(living instanceof Enemy)) {
                continue; // bystanders: other players, passive animals, other squids
            }
            blind(living, huntsUs || living == threat);
        }
        if (threat.isAlive() && !threat.getBoundingBox().intersects(area)) {
            blind(threat, true);
        }
        if (selfDefence && threat.isAlive()) {
            threat.hurt(this.damageSources().mobAttack(this), FLASH_DAMAGE);
            Vec3 away = this.position().subtract(threat.position());
            if (away.lengthSqr() > 1.0E-4D) {
                Vec3 flee = away.normalize().scale(0.55D);
                this.setDeltaMovement(this.getDeltaMovement().add(flee.x, 0.10D, flee.z));
                this.setMovementVector((float) flee.x, 0.05F, (float) flee.z);
                this.hurtMarked = true;
            }
        }
        level.sendParticles(ParticleTypes.FLASH, this.getX(), this.getY(0.55D), this.getZ(),
                4, 0.28D, 0.20D, 0.28D, 0.0D);
        level.sendParticles(ParticleTypes.END_ROD, this.getX(), this.getY(0.55D), this.getZ(),
                46, 0.85D, 0.55D, 0.85D, 0.12D);
        level.playSound(null, this.blockPosition(), ModSounds.LIVING_GLOW_SQUID_FLASH.get(), SoundSource.NEUTRAL, 1.15F, 1.0F);
        this.triggerAnim(UmrBlockbenchMob.ACTION, "ink");
        return true;
    }

    private void blind(LivingEntity living, boolean dropTarget) {
        living.addEffect(new MobEffectInstance(MobEffects.BLINDNESS, 60, 0), this);
        living.addEffect(new MobEffectInstance(MobEffects.GLOWING, 160, 0), this);
        if (living instanceof Mob mob) {
            mob.addEffect(new MobEffectInstance(MobEffects.WEAKNESS, 80, 0), this);
            if (dropTarget) {
                mob.setTarget(null);
            }
        }
    }

    @Override
    public boolean hurt(DamageSource source, float amount) {
        boolean hurt = super.hurt(source, amount);
        if (hurt && !this.level().isClientSide && this.isAlive() && this.getLastHurtByMob() != null) {
            // vanilla squirts ink with the squirt sound right now: play the jet clip with it (replaces "hurt")
            this.triggerAnim(UmrBlockbenchMob.ACTION, "ink");
            if (source.getEntity() instanceof LivingEntity attacker && attacker != this && !this.isOwner(attacker)) {
                this.flash(attacker, true);
            }
        }
        return hurt;
    }

    // ---------------------------------------------------------------- behaviour

    @Override
    public void aiStep() {
        float bodyBefore = this.yBodyRot;
        super.aiStep();
        if (this.level() instanceof ServerLevel level && this.isAlive()) {
            this.tickBond(level, this.getOwner());
        }
        SquidHeading.apply(this, bodyBefore, false); // peaceful: always mantle first
    }

    /** One server tick of the lantern behaviour; {@code owner} is the bonded player if online (tests pass it in). */
    public void tickBond(ServerLevel level, @Nullable Player owner) {
        boolean ownerNear = owner != null && this.isOwner(owner) && owner.isAlive() && !owner.isSpectator()
                && owner.level() == level && this.distanceToSqr(owner) < FOLLOW_RANGE * FOLLOW_RANGE;
        if (ownerNear && !this.staying) {
            this.followOwner(owner);
        }
        if (this.tickCount % 10 == 0) {
            this.glow(level, ownerNear);
        }
        if (ownerNear) {
            this.serveOwner(level, owner);
        }
    }

    private static boolean inWater(LivingEntity entity) {
        return entity.isInWaterOrBubble()
                || entity.level().getFluidState(BlockPos.containing(entity.getX(), entity.getY() + 0.2D, entity.getZ()))
                        .is(FluidTags.WATER);
    }

    private static boolean underWater(LivingEntity entity) {
        return entity.isUnderWater()
                || entity.level().getFluidState(BlockPos.containing(entity.getEyePosition())).is(FluidTags.WATER);
    }

    private void followOwner(Player owner) {
        if (!inWater(this) || !inWater(owner)) {
            return;
        }
        Vec3 to = owner.getEyePosition().subtract(this.position());
        double distance = to.length();
        if (distance < FOLLOW_START) {
            return;
        }
        double speed = Math.min(0.32D, 0.12D + distance * 0.02D);
        Vec3 step = to.scale(speed / distance);
        this.setMovementVector((float) step.x, (float) step.y, (float) step.z);
        this.setDeltaMovement(this.getDeltaMovement().scale(0.5D).add(step.scale(0.5D)));
    }

    private void glow(ServerLevel level, boolean ownerNear) {
        if (!inWater(this)) {
            return;
        }
        int brightness;
        if (ownerNear) {
            brightness = BONDED_LIGHT;
        } else if (level.getNearestPlayer(this, WILD_LIGHT_PLAYER_RANGE) != null) {
            brightness = WILD_LIGHT;
        } else {
            return;
        }
        GlowSquidLightBlock.light(level, this.blockPosition(), brightness);
        if (this.getBbHeight() > 0.6F) {
            GlowSquidLightBlock.light(level, this.blockPosition().above(), brightness);
        }
    }

    private void serveOwner(ServerLevel level, Player owner) {
        long now = level.getGameTime();
        double distanceSq = this.distanceToSqr(owner);
        if (this.tickCount % 20 == 0 && distanceSq < LANTERN_RANGE * LANTERN_RANGE && underWater(owner)) {
            MobEffectInstance current = owner.getEffect(MobEffects.NIGHT_VISION);
            if (current == null || current.getDuration() < 220) {
                owner.addEffect(new MobEffectInstance(MobEffects.NIGHT_VISION, 300, 0, true, false, true), this);
            }
        }
        if (this.tickCount % 10 == 5 && this.flashReady()) {
            for (Mob mob : level.getEntitiesOfClass(Mob.class, owner.getBoundingBox().inflate(GUARD_RANGE),
                    mob -> mob.isAlive() && mob.getTarget() == owner && mob instanceof Enemy)) {
                if (this.distanceToSqr(mob) < GUARD_RANGE * GUARD_RANGE && this.flash(mob, false)) {
                    if (owner instanceof ServerPlayer serverOwner) {
                        grant(serverOwner, GUARD_ADVANCEMENT);
                    }
                    break;
                }
            }
        }
        if (now >= this.nextInkGift && distanceSq < 8.0D * 8.0D) {
            this.nextInkGift = now + INK_GIFT_MIN_TICKS + this.random.nextInt(20 * 60 * 2);
            ItemEntity gift = new ItemEntity(level, this.getX(), this.getY(0.5D), this.getZ(), new ItemStack(Items.GLOW_INK_SAC));
            Vec3 toward = owner.position().subtract(this.position());
            if (toward.lengthSqr() > 1.0E-4D) {
                gift.setDeltaMovement(toward.normalize().scale(0.25D));
            }
            gift.setPickUpDelay(10);
            level.addFreshEntity(gift);
            hearts(level, 3);
        }
    }

    /** Awards a code-granted UMR advancement (criteria "impossible") if it exists. */
    public static void grant(ServerPlayer player, String path) {
        Advancement advancement = player.server.getAdvancements()
                .getAdvancement(ResourceLocation.tryBuild(Usless_mobs.MODID, path));
        if (advancement == null) {
            return;
        }
        AdvancementProgress progress = player.getAdvancements().getOrStartProgress(advancement);
        for (String criterion : progress.getRemainingCriteria()) {
            player.getAdvancements().award(advancement, criterion);
        }
    }

    // ---------------------------------------------------------------- loot, save

    @Override
    protected void dropCustomDeathLoot(DamageSource damageSource, int looting, boolean recentlyHit) {
        super.dropCustomDeathLoot(damageSource, looting, recentlyHit);
        int safeLooting = Math.max(0, looting);
        // a bonded glow squid brings ink and flares (via glow ink feeding) for free: killing is the worse source
        if (recentlyHit && this.random.nextFloat() < Math.min(0.65F, 0.25F + safeLooting * 0.10F)) {
            this.spawnAtLocation(new ItemStack(ModItems.GLOW_FLARE.get()));
        }
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        if (this.ownerId != null) {
            tag.putUUID(OWNER_KEY, this.ownerId);
            tag.putBoolean(STAY_KEY, this.staying);
            tag.putLong(NEXT_GIFT_KEY, this.nextInkGift);
        }
        tag.putLong(FLASH_READY_KEY, this.flashReadyAt);
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        this.ownerId = tag.hasUUID(OWNER_KEY) ? tag.getUUID(OWNER_KEY) : null;
        this.staying = tag.getBoolean(STAY_KEY);
        this.nextInkGift = tag.getLong(NEXT_GIFT_KEY);
        this.flashReadyAt = tag.getLong(FLASH_READY_KEY);
    }

    // ---------------------------------------------------------------- client, sounds

    @Override
    public String umrAssetId() {
        return "living_glow_squid";
    }

    @Override
    public boolean umrIsMoving(boolean geckoMoving) {
        // Swimmers and fliers move by impulse; GeckoLib's limb-swing test stays false.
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
    protected net.minecraft.sounds.SoundEvent getAmbientSound() {
        return ModSounds.LIVING_GLOW_SQUID_AMBIENT.get();
    }

    @Override
    protected net.minecraft.sounds.SoundEvent getHurtSound(DamageSource source) {
        return ModSounds.LIVING_SQUID_HURT.get();
    }

    @Override
    protected net.minecraft.sounds.SoundEvent getDeathSound() {
        return ModSounds.LIVING_SQUID_DEATH.get();
    }

    @Override
    protected net.minecraft.sounds.SoundEvent getSquirtSound() {
        return ModSounds.LIVING_SQUID_SQUIRT.get();
    }
}
