package com.Momik.usless_mobs.entity;

import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.util.GeckoLibUtil;
import com.Momik.usless_mobs.registry.ModSounds;
import com.Momik.usless_mobs.event.HelpingAllayAdvancements;
import java.util.List;
import java.util.Optional;
import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.ai.memory.MemoryModuleType;
import net.minecraft.world.entity.monster.Creeper;
import java.util.UUID;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.animal.allay.Allay;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;

public final class HelpingAllayEntity extends Allay implements UmrBlockbenchMob {
    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);
    public static final byte ACTION_IDLE = 0;
    public static final byte ACTION_REVEAL = 1;
    public static final byte ACTION_SHIELD = 2;
    public static final byte ACTION_HEAL = 3;
    public static final byte ACTION_BOND = 4;
    public static final byte ACTION_TELEPORT = 5;

    private static final String OWNER_TAG = "HelpingAllayOwner";
    private static final String SUPPORT_UNTIL_TAG = "HelpingAllaySupportUntil";
    private static final String ACTION_TAG = "HelpingAllayAction";
    private static final String END_ANNOUNCED_TAG = "HelpingAllayEndAnnounced";
    private static final String SHIELD_COOLDOWN_TAG = "HelpingAllayShieldCooldown";

    private static final EntityDataAccessor<Optional<UUID>> OWNER =
            SynchedEntityData.defineId(HelpingAllayEntity.class, EntityDataSerializers.OPTIONAL_UUID);
    private static final EntityDataAccessor<Long> SUPPORT_UNTIL =
            SynchedEntityData.defineId(HelpingAllayEntity.class, EntityDataSerializers.LONG);
    private static final EntityDataAccessor<Byte> ACTION =
            SynchedEntityData.defineId(HelpingAllayEntity.class, EntityDataSerializers.BYTE);

    /** Bond length from a Helping Amethyst, and how much a Glow Flare adds. */
    public static final long BOND_TICKS = 20L * 60L * 8L;
    public static final long FLARE_TICKS = 20L * 60L * 5L;
    /** The longest a bond can be topped up to, so a stack of flares is not a permanent buff. */
    public static final long MAX_SUPPORT_TICKS = 20L * 60L * 20L;
    static final long EXPIRY_WARNING_TICKS = 20L * 30L;
    static final double FOLLOW_DISTANCE = 7.0D;
    static final double TELEPORT_DISTANCE = 24.0D;
    static final double SUPPORT_DISTANCE = 10.0D;
    static final double REVEAL_RANGE = 12.0D;
    static final double CREEPER_WARNING_RANGE = 7.0D;
    static final int CREEPER_WARNING_COOLDOWN = 100;
    static final int HEAL_INTERVAL = 100;
    public static final int SHIELD_COOLDOWN = 20 * 30;
    static final int SHIELD_TICKS = 20 * 12;

    private int actionTicks;
    private int shieldCooldown;
    private int creeperCooldown;
    private boolean endAnnounced;

    public HelpingAllayEntity(EntityType<? extends Allay> type, Level level) {
        super(type, level);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Allay.createAttributes();
    }

    @Override
    protected void defineSynchedData() {
        super.defineSynchedData();
        this.entityData.define(OWNER, Optional.empty());
        this.entityData.define(SUPPORT_UNTIL, 0L);
        this.entityData.define(ACTION, ACTION_IDLE);
    }

    public void bind(UUID owner, long supportUntil) {
        this.entityData.set(OWNER, Optional.of(owner));
        this.entityData.set(SUPPORT_UNTIL, supportUntil);
        this.endAnnounced = false;
        likeOwner(owner);
        playAction(ACTION_BOND, 24);
    }

    /** Adds {@code duration} to the bond (from now if it has run out), capped at {@link #MAX_SUPPORT_TICKS} ahead. */
    public void extendSupport(UUID owner, long now, long duration) {
        long current = Math.max(now, this.entityData.get(SUPPORT_UNTIL));
        this.entityData.set(OWNER, Optional.of(owner));
        this.entityData.set(SUPPORT_UNTIL, Math.min(current + duration, now + MAX_SUPPORT_TICKS));
        this.endAnnounced = false;
        likeOwner(owner);
        playAction(ACTION_BOND, 18);
    }

    /** The vanilla allay delivers what it collects to its liked player: the bound owner. */
    private void likeOwner(UUID owner) {
        this.getBrain().setMemory(MemoryModuleType.LIKED_PLAYER, owner);
    }

    public Optional<UUID> ownerId() {
        return this.entityData.get(OWNER);
    }

    public long supportUntil() {
        return this.entityData.get(SUPPORT_UNTIL);
    }

    public byte action() {
        return this.entityData.get(ACTION);
    }

    public void playAction(byte action, int ticks) {
        switch (action) {
            case ACTION_REVEAL -> this.triggerAnim(UmrBlockbenchMob.ACTION, "reveal");
            case ACTION_SHIELD -> this.triggerAnim(UmrBlockbenchMob.ACTION, "shield");
            case ACTION_HEAL -> this.triggerAnim(UmrBlockbenchMob.ACTION, "heal");
            case ACTION_BOND -> this.triggerAnim(UmrBlockbenchMob.ACTION, "bond");
            case ACTION_TELEPORT -> this.triggerAnim(UmrBlockbenchMob.ACTION, "teleport");
            default -> { }
        }
        this.entityData.set(ACTION, action);
        this.actionTicks = Math.max(1, ticks);
    }

    @Override
    public void aiStep() {
        super.aiStep();
        if (this.level().isClientSide) {
            if (this.random.nextFloat() < 0.08F) { // a few soft light motes drift off the spirit
                this.level().addParticle(net.mysith.registry.ModParticles.ALLAY_MOTE.get(),
                        this.getRandomX(0.6D), this.getRandomY(), this.getRandomZ(0.6D), 0.0D, 0.01D, 0.0D);
            }
            return;
        }
        if (!(this.level() instanceof ServerLevel serverLevel)) {
            return;
        }

        if (this.actionTicks > 0 && --this.actionTicks == 0) {
            this.entityData.set(ACTION, ACTION_IDLE);
        }
        if (this.shieldCooldown > 0) {
            this.shieldCooldown--;
        }
        if (this.creeperCooldown > 0) {
            this.creeperCooldown--;
        }

        if (this.ownerId().isEmpty()) {
            return; // a wild Helping Allay is an ordinary allay until someone gives it a Helping Amethyst
        }
        long now = serverLevel.getGameTime();
        Player owner = this.ownerId().map(serverLevel::getPlayerByUUID).orElse(null);
        supportTick(serverLevel, owner, now);
    }

    /**
     * One tick of the bond: follow, heal, reveal threats, shield, warn about creepers, and say goodbye when the song
     * runs out. Public so GameTests can drive it with a FakePlayer (which is not in the level's player list).
     */
    public void supportTick(ServerLevel serverLevel, Player owner, long now) {
        long until = this.supportUntil();
        if (until <= now) {
            if (until > 0L && !this.endAnnounced) {
                this.endAnnounced = true;
                if (owner != null) {
                    owner.displayClientMessage(Component.translatable("entity.usless_mobs.helping_allay.support_ended")
                            .withStyle(ChatFormatting.GRAY), true);
                }
            }
            return;
        }
        this.endAnnounced = false;
        if (owner == null || !owner.isAlive() || owner.isSpectator()) {
            return;
        }
        if (until - now == EXPIRY_WARNING_TICKS) {
            owner.displayClientMessage(Component.translatable("entity.usless_mobs.helping_allay.support_ending")
                    .withStyle(ChatFormatting.AQUA), true);
        }

        double distance = this.distanceToSqr(owner);
        if (distance > TELEPORT_DISTANCE * TELEPORT_DISTANCE) {
            this.teleportTo(owner.getX(), owner.getY() + 1.5D, owner.getZ());
            this.getNavigation().stop();
            playAction(ACTION_TELEPORT, 10);
            serverLevel.playSound(null, this.blockPosition(), ModSounds.HELPING_ALLAY_RETURN.get(), SoundSource.NEUTRAL, 0.75F, 1.35F);
        } else if (distance > FOLLOW_DISTANCE * FOLLOW_DISTANCE) {
            this.getNavigation().moveTo(owner, 1.15D);
        }

        // Several Helping Allays on one player do not stack: only the nearest one heals, shields and warns.
        if (!isLeadHelper(serverLevel, owner)) {
            return;
        }
        boolean close = owner.distanceToSqr(this) < SUPPORT_DISTANCE * SUPPORT_DISTANCE;

        if (this.tickCount % 5 == 0 && close) {
            warnAboutCreepers(serverLevel, owner);
        }
        if (this.tickCount % 40 == 0) {
            revealThreats(serverLevel, owner, close);
        }
        if (this.tickCount % HEAL_INTERVAL == 0 && close && owner.getHealth() < owner.getMaxHealth()) {
            owner.heal(1.0F);
            playAction(ACTION_HEAL, 26);
            serverLevel.playSound(null, this.blockPosition(), ModSounds.HELPING_ALLAY_HEAL.get(), SoundSource.NEUTRAL, 0.70F, 1.25F);
        }
    }

    /** The nearest active Helping Allay of this owner (lowest id breaks ties) is the one that supports. */
    public boolean isLeadHelper(ServerLevel serverLevel, Player owner) {
        UUID ownerId = owner.getUUID();
        long now = serverLevel.getGameTime();
        double mine = this.distanceToSqr(owner);
        for (HelpingAllayEntity other : serverLevel.getEntitiesOfClass(HelpingAllayEntity.class,
                owner.getBoundingBox().inflate(TELEPORT_DISTANCE),
                other -> other != this && other.isAlive() && other.supportUntil() > now
                        && other.ownerId().filter(ownerId::equals).isPresent())) {
            double theirs = other.distanceToSqr(owner);
            if (theirs < mine || (theirs == mine && other.getId() < this.getId())) {
                return false;
            }
        }
        return true;
    }

    /** A creeper hissing near the owner: the allay rings, marks it and gives the owner a burst of speed to get away. */
    private void warnAboutCreepers(ServerLevel serverLevel, Player owner) {
        if (this.creeperCooldown > 0) {
            return;
        }
        List<Creeper> hissing = serverLevel.getEntitiesOfClass(Creeper.class,
                owner.getBoundingBox().inflate(CREEPER_WARNING_RANGE),
                creeper -> creeper.isAlive() && creeper.getSwellDir() > 0);
        if (hissing.isEmpty()) {
            return;
        }
        this.creeperCooldown = CREEPER_WARNING_COOLDOWN;
        for (Creeper creeper : hissing) {
            creeper.addEffect(new MobEffectInstance(MobEffects.GLOWING, 60, 0));
        }
        owner.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SPEED, 50, 1, true, false, true));
        owner.displayClientMessage(Component.translatable("entity.usless_mobs.helping_allay.creeper_warning")
                .withStyle(ChatFormatting.GOLD), true);
        playAction(ACTION_REVEAL, 18);
        serverLevel.playSound(null, owner.blockPosition(), ModSounds.HELPING_ALLAY_REVEAL.get(), SoundSource.NEUTRAL, 1.0F, 1.7F);
        if (owner instanceof ServerPlayer serverPlayer) {
            HelpingAllayAdvancements.grant(serverPlayer, HelpingAllayAdvancements.CREEPER_WARNING);
        }
    }

    private void revealThreats(ServerLevel serverLevel, Player owner, boolean close) {
        int threats = 0;
        for (Monster monster : serverLevel.getEntitiesOfClass(
                Monster.class,
                owner.getBoundingBox().inflate(REVEAL_RANGE),
                monster -> monster.isAlive() && monster.hasLineOfSight(owner))) {
            monster.addEffect(new MobEffectInstance(MobEffects.GLOWING, 80, 0));
            if (monster.getTarget() == owner) {
                threats++;
            }
        }
        if (threats == 0) {
            return;
        }
        playAction(ACTION_REVEAL, 18);
        serverLevel.playSound(null, this.blockPosition(), ModSounds.HELPING_ALLAY_REVEAL.get(), SoundSource.NEUTRAL, 0.58F, 1.35F);
        serverLevel.sendParticles(
                net.mysith.registry.ModParticles.ALLAY_MOTE.get(),
                this.getX(), this.getY(0.8D), this.getZ(),
                5, 0.18D, 0.18D, 0.18D, 0.0D);
        // A soft shield when something is actually hunting the owner, with a cooldown so it never becomes armour.
        if (close && this.shieldCooldown <= 0 && owner.getAbsorptionAmount() <= 0.0F) {
            this.shieldCooldown = SHIELD_COOLDOWN;
            owner.addEffect(new MobEffectInstance(MobEffects.ABSORPTION, SHIELD_TICKS, 0, true, false, true));
            serverLevel.sendParticles(
                    net.mysith.registry.ModParticles.ALLAY_MOTE.get(),
                    owner.getX(), owner.getY(0.9D), owner.getZ(),
                    9, 0.35D, 0.45D, 0.35D, 0.01D);
            playAction(ACTION_SHIELD, 28);
            serverLevel.playSound(null, this.blockPosition(), ModSounds.HELPING_ALLAY_SHIELD.get(), SoundSource.NEUTRAL, 0.78F, 1.15F);
        }
    }

    /** The owner hears it when their Helping Allay dies while it still sings for them. */
    @Override
    public void die(net.minecraft.world.damagesource.DamageSource source) {
        if (this.level() instanceof ServerLevel serverLevel && isSupporting(serverLevel.getGameTime())) {
            Player owner = this.ownerId().map(serverLevel::getPlayerByUUID).orElse(null);
            if (owner != null) {
                owner.displayClientMessage(Component.translatable("entity.usless_mobs.helping_allay.lost")
                        .withStyle(ChatFormatting.RED), true);
            }
        }
        super.die(source);
    }

    /** Ticks of support left at {@code now}, never negative. */
    public long remainingSupport(long now) {
        return Math.max(0L, this.supportUntil() - now);
    }

    /** Bound to someone and still singing for them. */
    public boolean isSupporting(long now) {
        return this.ownerId().isPresent() && this.supportUntil() > now;
    }

    public int shieldCooldown() {
        return this.shieldCooldown;
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        this.ownerId().ifPresent(owner -> tag.putUUID(OWNER_TAG, owner));
        tag.putLong(SUPPORT_UNTIL_TAG, this.supportUntil());
        tag.putByte(ACTION_TAG, this.action());
        tag.putBoolean(END_ANNOUNCED_TAG, this.endAnnounced);
        tag.putInt(SHIELD_COOLDOWN_TAG, this.shieldCooldown);
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        this.entityData.set(OWNER, tag.hasUUID(OWNER_TAG) ? Optional.of(tag.getUUID(OWNER_TAG)) : Optional.empty());
        this.entityData.set(SUPPORT_UNTIL, tag.getLong(SUPPORT_UNTIL_TAG));
        this.entityData.set(ACTION, tag.getByte(ACTION_TAG));
        this.actionTicks = this.action() == ACTION_IDLE ? 0 : 1;
        this.endAnnounced = tag.getBoolean(END_ANNOUNCED_TAG);
        this.shieldCooldown = tag.getInt(SHIELD_COOLDOWN_TAG);
        this.ownerId().ifPresent(this::likeOwner);
    }

    @Override
    public String[] umrAbilityClips() {
        return new String[] {"reveal", "shield", "heal", "bond", "teleport"};
    }

    @Override
    public boolean umrTranslucent() {
        return true; // insect wings you can see through, like the vanilla allay's
    }

    /** The wings never stop: one-shots blend in and back out on the wingbeat controller (no pop). */
    @Override
    public boolean umrActionsBlendIntoLoop() {
        return true;
    }

    @Override
    public String umrAssetId() {
        return "helping_allay";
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

    @Override
    protected net.minecraft.sounds.SoundEvent getAmbientSound() {
        return com.Momik.usless_mobs.registry.ModSounds.HELPING_ALLAY_AMBIENT.get();
    }

    @Override
    public HeldItemAnchor umrHeldItemAnchor() {
        return HeldItemAnchor.carried("body", 0.0F, 1.0F, -2.8F, 0.5F); // what the allay carries, held in front of its chest like the vanilla allay
    }

    // own bell voice instead of the vanilla allay hurt/death
    @Override
    protected net.minecraft.sounds.SoundEvent getHurtSound(net.minecraft.world.damagesource.DamageSource source) {
        return com.Momik.usless_mobs.registry.ModSounds.HELPING_ALLAY_HURT.get();
    }

    @Override
    protected net.minecraft.sounds.SoundEvent getDeathSound() {
        return com.Momik.usless_mobs.registry.ModSounds.HELPING_ALLAY_DEATH.get();
    }
}
