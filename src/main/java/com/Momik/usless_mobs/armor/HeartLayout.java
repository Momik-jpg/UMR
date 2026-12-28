package com.Momik.usless_mobs.armor;

/**
 * How the health bar splits into special hearts (4 health each, on the left, emptied last) and normal hearts
 * (2 health each). A full best set (+20 health) keeps the usual ten hearts, but each of them holds twice as much.
 *
 * @param special number of special hearts
 * @param normal  number of normal hearts after them
 */
public record HeartLayout(int special, int normal) {
    public static final int SPECIAL_HEALTH = 4;
    public static final int NORMAL_HEALTH = 2;

    /**
     * @param maxHealth  the player's maximum health, everything included
     * @param bonusHealth the part of it that comes from {@link HeartArmor}
     */
    public static HeartLayout of(float maxHealth, float bonusHealth) {
        int upgrades = (int) (Math.max(0.0F, bonusHealth) / NORMAL_HEALTH);
        int base = (int) (Math.max(0.0F, maxHealth - bonusHealth) / NORMAL_HEALTH);
        int special = Math.min(upgrades, base);
        int normal = (int) Math.ceil(Math.max(0.0F, maxHealth - special * SPECIAL_HEALTH) / NORMAL_HEALTH);
        return new HeartLayout(special, normal);
    }

    public int total() {
        return special + normal;
    }

    /** Health still in heart {@code index} (0 = leftmost) when the player has {@code health}: 0 to 4 or 0 to 2. */
    public int filled(int index, int health) {
        boolean isSpecial = index < special;
        int below = isSpecial ? index * SPECIAL_HEALTH
                : special * SPECIAL_HEALTH + (index - special) * NORMAL_HEALTH;
        return Math.max(0, Math.min(isSpecial ? SPECIAL_HEALTH : NORMAL_HEALTH, health - below));
    }
}
