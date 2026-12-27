package com.Momik.usless_mobs.armor;

/**
 * Armour whose bonus health shows as special hearts: instead of adding a second row, every 2 bonus health turn one
 * normal heart of the first row into a heart that holds 4 health ({@link HeartLayout}).
 */
public interface HeartArmor {
    HeartTheme heartTheme();
}
