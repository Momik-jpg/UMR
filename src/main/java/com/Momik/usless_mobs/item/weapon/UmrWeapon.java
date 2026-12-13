package com.Momik.usless_mobs.item.weapon;

import net.minecraft.world.item.ItemStack;

/** A UMR weapon with its own swing animation, arm pose and effects (see {@link WeaponKind}, {@link WeaponFx}). */
public interface UmrWeapon {
    WeaponKind weaponKind();

    WeaponFx weaponFx();

    /** Effects for this stack; the balance sword switches between light and shadow. */
    default WeaponFx weaponFx(ItemStack stack) {
        return weaponFx();
    }
}
