package com.Momik.usless_mobs.entity.boss;

import javax.annotation.Nullable;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;

/** The frame of the last four seconds of a boss. What happens in them is different for every boss, see its playDeath. */
public final class BossDeath {
    /** Length of every death clip. */
    public static final int TICKS = 80;

    /** Every boss that plays such a death. */
    public interface Dying {
    }

    /** Bosses that end in light like the ender dragon; the client draws beams of this colour (0xRRGGBB) breaking out of them. */
    public interface Light extends Dying {
        int deathLight();
    }

    /** What one tick (1 to {@link #TICKS}) of the death looks and sounds like. */
    @FunctionalInterface
    public interface Scene {
        void play(ServerLevel level, int tick);
    }

    private BossDeath() {
    }

    /**
     * Replaces {@link LivingEntity#tickDeath()}; call it on both sides.
     *
     * @param stage its bar and titles, null for a boss without them
     * @param rise blocks per tick it is lifted off the ground, 0 to stay where it fell
     */
    public static void tick(LivingEntity boss, @Nullable BossStage stage, double rise, Scene scene) {
        boss.deathTime++;
        boss.hurtTime = 0;
        if (rise > 0.0D) {
            boss.setNoGravity(true);
        }
        boss.setDeltaMovement(0.0D, rise > 0.0D ? rise : Math.min(0.0D, boss.getDeltaMovement().y), 0.0D);
        if (!(boss.level() instanceof ServerLevel level) || boss.isRemoved()) {
            return;
        }
        scene.play(level, boss.deathTime);
        if (boss.deathTime >= TICKS) {
            if (stage != null) {
                stage.showResult(); // while the players are still on its boss bar
            }
            boss.remove(Entity.RemovalReason.KILLED);
        }
    }
}
