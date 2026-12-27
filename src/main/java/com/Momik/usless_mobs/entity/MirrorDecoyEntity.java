package com.Momik.usless_mobs.entity;

import com.Momik.usless_mobs.registry.ModSounds;
import java.util.Optional;
import java.util.UUID;
import javax.annotation.Nullable;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.PathfinderMob;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.monster.Enemy;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;

/** The player's own image out of a mirror shard: it stands there in his gear and draws monsters onto itself. */
public class MirrorDecoyEntity extends PathfinderMob {
    public static final int LIFE = 200;
    public static final double LURE_RANGE = 16.0D;
    private static final EntityDataAccessor<Optional<UUID>> DATA_OWNER = SynchedEntityData.defineId(MirrorDecoyEntity.class, EntityDataSerializers.OPTIONAL_UUID);

    public MirrorDecoyEntity(EntityType<? extends MirrorDecoyEntity> type, Level level) {
        super(type, level);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Mob.createMobAttributes().add(Attributes.MAX_HEALTH, 20.0D).add(Attributes.KNOCKBACK_RESISTANCE, 1.0D);
    }

    @Override
    protected void defineSynchedData() {
        super.defineSynchedData();
        this.entityData.define(DATA_OWNER, Optional.empty());
    }

    /** Whose image this is; the renderer takes the skin from here. */
    @Nullable
    public UUID getOwnerId() {
        return this.entityData.get(DATA_OWNER).orElse(null);
    }

    public void mirror(Player player) {
        this.entityData.set(DATA_OWNER, Optional.of(player.getUUID()));
        this.moveTo(player.getX(), player.getY(), player.getZ(), player.getYRot(), player.getXRot());
        this.setYBodyRot(player.yBodyRot);
        this.setYHeadRot(player.getYHeadRot());
        for (EquipmentSlot slot : EquipmentSlot.values()) {
            this.setItemSlot(slot, player.getItemBySlot(slot).copy());
            this.setDropChance(slot, 0.0F);
        }
    }

    /** Monsters around that are after nobody or after the owner turn to the image. Returns how many. */
    public int lure() {
        int lured = 0;
        UUID owner = this.getOwnerId();
        for (Mob mob : this.level().getEntitiesOfClass(Mob.class, this.getBoundingBox().inflate(LURE_RANGE), mob -> mob instanceof Enemy && mob.isAlive())) {
            if (mob.getTarget() != this && (mob.getTarget() == null || mob.getTarget().getUUID().equals(owner))) {
                mob.setTarget(this);
                lured++;
            }
        }
        return lured;
    }

    @Override
    public void tick() {
        super.tick();
        if (this.level().isClientSide) {
            return;
        }
        if (this.tickCount >= LIFE) {
            this.shatter();
        } else if (this.tickCount % 10 == 1) {
            this.lure();
        }
    }

    public void shatter() {
        if (this.level() instanceof ServerLevel level && !this.isRemoved()) {
            level.sendParticles(ParticleTypes.CLOUD, this.getX(), this.getY(0.5D), this.getZ(), 16, 0.3D, 0.6D, 0.3D, 0.02D);
            this.playSound(ModSounds.MIRROR_MAGE_BURST.get(), 1.0F, 1.0F);
            this.discard();
        }
    }

    /** It holds copies of the owner's gear, so it never dies the ordinary way and drops nothing. */
    @Override
    public void die(DamageSource source) {
        this.shatter();
    }

    @Override
    public boolean hurt(DamageSource source, float amount) {
        return !(source.getEntity() instanceof Player) && super.hurt(source, amount);
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return ModSounds.MIRROR_DECOY_HURT.get();
    }

    @Override
    public boolean canPickUpLoot() {
        return false;
    }

    @Override
    public boolean canBeLeashed(Player player) {
        return false;
    }

    @Override
    public boolean isPushable() {
        return false;
    }

    @Override
    public boolean shouldBeSaved() {
        return false;
    }

    @Override
    public boolean removeWhenFarAway(double distance) {
        return true;
    }
}
