package com.Momik.usless_mobs.entity;

import com.Momik.usless_mobs.event.CoreAdvancements;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModItems;
import net.minecraft.core.particles.ItemParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.ClientGamePacketListener;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.MobType;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.ThrowableItemProjectile;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraftforge.network.NetworkHooks;

/**
 * A thrown Giftstachel (pufferfish poison spine): 3 damage and Poison for 5 s. Undead are immune to poison, so
 * they get Slowness II instead. Half of the spines that miss stay usable and drop where they land.
 */
public class PufferSpineProjectile extends ThrowableItemProjectile {
    public static final float DAMAGE = 3.0F;
    public static final int POISON_TICKS = 100;
    public static final int UNDEAD_SLOW_TICKS = 60;

    public PufferSpineProjectile(EntityType<? extends PufferSpineProjectile> type, Level level) {
        super(type, level);
    }

    public PufferSpineProjectile(Level level, LivingEntity owner) {
        super(ModEntities.PUFFER_SPINE.get(), owner, level);
    }

    @Override
    protected Item getDefaultItem() {
        return ModItems.PUFFER_SPINE.get();
    }

    @Override
    protected float getGravity() {
        return 0.02F;  // a dart: flies flatter than a snowball
    }

    @Override
    public void handleEntityEvent(byte id) {
        if (id == 3) {
            ItemParticleOption particle = new ItemParticleOption(ParticleTypes.ITEM, new ItemStack(this.getDefaultItem()));
            for (int i = 0; i < 6; i++) {
                this.level().addParticle(particle, this.getX(), this.getY(), this.getZ(), 0.0D, 0.0D, 0.0D);
            }
        }
    }

    @Override
    protected void onHitEntity(EntityHitResult result) {
        super.onHitEntity(result);
        Entity hit = result.getEntity();
        Entity owner = this.getOwner();
        if (hit == owner) {
            return;
        }
        boolean hurt = hit.hurt(this.damageSources().thrown(this, owner), DAMAGE);
        if (hit instanceof LivingEntity living) {
            if (living.getMobType() == MobType.UNDEAD) {
                living.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, UNDEAD_SLOW_TICKS, 1), owner);
            } else {
                living.addEffect(new MobEffectInstance(MobEffects.POISON, POISON_TICKS, 0), owner);
            }
            if (hurt && owner instanceof Player player) {
                CoreAdvancements.grant(player, CoreAdvancements.PUFFER_DART);
            }
        }
    }

    @Override
    protected void onHit(HitResult result) {
        super.onHit(result);
        if (!this.level().isClientSide) {
            if (result.getType() == HitResult.Type.BLOCK && this.random.nextBoolean()) {
                this.spawnAtLocation(new ItemStack(this.getDefaultItem()));
            }
            this.level().broadcastEntityEvent(this, (byte) 3);
            this.discard();
        }
    }

    @Override
    public Packet<ClientGamePacketListener> getAddEntityPacket() {
        return NetworkHooks.getEntitySpawningPacket(this);
    }
}
