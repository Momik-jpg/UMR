package com.Momik.usless_mobs.effect;

import net.minecraft.world.entity.player.Player;

/**
 * Cooldown of an emergency effect, kept in the player's data. It counts world time: the player's own tick counter
 * starts at zero again after every login, which used to block the effect for as long as the last session had lasted.
 */
public final class GuardCooldown {
    /** No emergency effect waits longer; anything above is a leftover of another clock. */
    private static final long LONGEST_COOLDOWN = 20L * 60L * 5L;

    private GuardCooldown() {
    }

    public static boolean isReady(Player player, String key) {
        long wait = player.getPersistentData().getLong(key) - player.level().getGameTime();
        return wait <= 0L || wait > LONGEST_COOLDOWN;
    }

    public static void start(Player player, String key, int ticks) {
        player.getPersistentData().putLong(key, player.level().getGameTime() + ticks);
    }
}
