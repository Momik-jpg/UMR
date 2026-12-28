package com.Momik.usless_mobs.entity.boss;

import net.minecraft.util.Mth;
import net.minecraft.world.Difficulty;

/**
 * Shared combat tuning of the UMR bosses: the harder the world, the harder they hit, the faster the next attack
 * follows and the longer they last. The game multiplies the damage of a mob once more (Easy about half, Hard 1.5).
 * Model scale and collision dimensions deliberately do not belong here:
 * those values come from measured runtime meshes, not game difficulty.
 */
public record BossDifficultyProfile(
        float damageMultiplier,
        float cooldownMultiplier,
        /** Share of the pause between two attacks. */
        float pauseMultiplier,
        double healthMultiplier,
        int livingSummonCap,
        int witchSpiritCount,
        int huntHoundCount,
        int rewardTier) {

    public static BossDifficultyProfile forDifficulty(Difficulty difficulty) {
        return switch (difficulty) {
            case PEACEFUL, EASY -> new BossDifficultyProfile(0.72F, 1.25F, 1.25F, 1.0D, 2, 1, 2, 0);
            case HARD -> new BossDifficultyProfile(1.45F, 0.60F, 0.50F, 1.8D, 6, 3, 4, 2);
            default -> new BossDifficultyProfile(1.15F, 0.90F, 0.85F, 1.3D, 4, 2, 3, 1);
        };
    }

    public float damage(float baseDamage) {
        return Math.max(0.0F, baseDamage) * this.damageMultiplier;
    }

    public int pause(int baseTicks) {
        return Math.max(2, Mth.floor(baseTicks * this.pauseMultiplier));
    }

    public int cooldown(int baseTicks) {
        return Math.max(20, Mth.floor(Math.max(0, baseTicks) * this.cooldownMultiplier));
    }
}
