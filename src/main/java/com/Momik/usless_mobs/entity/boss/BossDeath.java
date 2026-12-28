package com.Momik.usless_mobs.entity.boss;

import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;

/**
 * The end of a boss in the manner of the ender dragon: it rises slowly while light breaks out of it and small
 * explosions run over its body, then it bursts.
 */
public final class BossDeath {
    public static final int TICKS = 80;
    private static final int RISE_FROM = 12;
    private static final double RISE_SPEED = 0.045D;

    /** Bosses that die this way; the client draws light of this colour (0xRRGGBB) breaking out of them. */
    public interface Light {
        int deathLight();
    }

    private BossDeath() {
    }

    /** Replaces {@link LivingEntity#tickDeath()}; call it on both sides. */
    public static void tick(LivingEntity boss) {
        boss.deathTime++;
        boss.hurtTime = 0;
        boss.setNoGravity(true);
        boss.setDeltaMovement(0.0D, boss.deathTime < RISE_FROM ? 0.0D : RISE_SPEED, 0.0D);
        if (!(boss.level() instanceof ServerLevel level) || boss.isRemoved()) {
            return;
        }
        if (boss.deathTime >= TICKS) {
            level.sendParticles(ParticleTypes.EXPLOSION_EMITTER, boss.getX(), boss.getY(0.5D), boss.getZ(), 2, 0.5D, 0.5D, 0.5D, 0.0D);
            level.playSound(null, boss.getX(), boss.getY(), boss.getZ(), SoundEvents.GENERIC_EXPLODE, SoundSource.HOSTILE, 3.0F, 0.7F);
            boss.remove(Entity.RemovalReason.KILLED);
        } else if (boss.deathTime > RISE_FROM && boss.deathTime % (boss.deathTime > TICKS / 2 ? 4 : 8) == 0) {
            level.sendParticles(ParticleTypes.EXPLOSION, boss.getX(), boss.getY(0.5D), boss.getZ(), 1,
                    boss.getBbWidth() * 0.35D, boss.getBbHeight() * 0.3D, boss.getBbWidth() * 0.35D, 0.0D);
            level.playSound(null, boss.getX(), boss.getY(), boss.getZ(), SoundEvents.GENERIC_EXPLODE, SoundSource.HOSTILE, 0.7F, 1.4F);
        }
    }
}
