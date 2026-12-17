package com.Momik.usless_mobs.item.weapon;

/**
 * Colour family of a weapon's effects (swing trail, glints, hit flash). {@code light} tints the bright core of a
 * sprite, {@code dark} the second particle set (rim sparks, shadow side). Taken from the item textures.
 */
public enum WeaponFx {
    SLIME(0x6FE85A, 0x2E8C2A),
    NETHERITE(0x9BEA5A, 0xC8743C),
    VOID(0xD65CFF, 0x6A2AB0),
    CELESTIAL(0x9EE8FF, 0xFFC64A),
    LIVING(0x8EE05A, 0x3E8A2A),
    BALANCE(0xFFE08A, 0x8C80B0),
    /** Balance sword before a shadow hit (additive light cannot be black: a dim violet reads as shadow). */
    BALANCE_SHADOW(0x8E72D8, 0x4A3E66),
    SITH(0xFF3040, 0x8A0A18);

    public final int light;
    public final int dark;

    WeaponFx(int light, int dark) {
        this.light = light;
        this.dark = dark;
    }
}
