package com.Momik.usless_mobs.entity.boss;

import net.minecraft.world.entity.Mob;

/**
 * What a boss does when nobody fights it any more (all players dead or gone): after ten quiet seconds it recovers
 * 4 % of its health per second. At full health the fight starts over from the first phase.
 */
public final class BossRest {
    public static final int CALM_TICKS = 200;
    private static final float HEAL_SHARE_PER_SECOND = 0.04F;

    private int calm;

    /** Call once per server tick. Returns true on the tick the boss is fully rested again. */
    public boolean tick(Mob boss) {
        if (boss.getTarget() != null || boss.getHealth() >= boss.getMaxHealth()) {
            this.calm = 0;
            return false;
        }
        this.calm++;
        if (this.calm < CALM_TICKS || this.calm % 20 != 0) {
            return false;
        }
        boss.heal(boss.getMaxHealth() * HEAL_SHARE_PER_SECOND);
        return boss.getHealth() >= boss.getMaxHealth();
    }

    /** Somebody hit the boss: the ten seconds start again. */
    public void disturbed() {
        this.calm = 0;
    }
}
