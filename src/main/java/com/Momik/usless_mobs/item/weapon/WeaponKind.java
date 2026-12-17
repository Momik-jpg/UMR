package com.Momik.usless_mobs.item.weapon;

/**
 * How a UMR weapon is held and swung. Drives the first-person hand animation, the third-person arm pose and the
 * shape of the swing trail; the damage logic stays in the item classes.
 */
public enum WeaponKind {
    /** One-handed sword (slime core swords): quick diagonal cut. */
    BLADE(false, 35F, 3, 1.35D),
    /** Two-handed greatsword (true path swords): heavy diagonal cut, both hands on the hilt in third person. */
    GREATSWORD(true, 50F, 4, 1.55D),
    /** One-handed axe (crystal axes): overhead chop. */
    AXE(false, 82F, 3, 1.3D),
    /** Two-handed great axe (true living axe): heavy overhead chop. */
    GREATAXE(true, 86F, 4, 1.45D),
    /** Two-handed scythe: wide horizontal reap. */
    SCYTHE(true, 8F, 5, 1.75D);

    /** Held with both hands in third person. */
    public final boolean twoHanded;
    /** Roll of the slash trail in degrees (0 = horizontal, 90 = vertical). */
    public final float trailRoll;
    /** Crescents along the swing arc. */
    public final int trailCount;
    /** Distance of the swing arc from the eyes. */
    public final double reach;

    WeaponKind(boolean twoHanded, float trailRoll, int trailCount, double reach) {
        this.twoHanded = twoHanded;
        this.trailRoll = trailRoll;
        this.trailCount = trailCount;
        this.reach = reach;
    }
}
