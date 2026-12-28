package com.Momik.usless_mobs.armor;

import net.minecraft.world.item.ArmorItem;
import net.minecraft.world.item.ArmorMaterials;

/** Durability of the endgame armour as a multiple of netherite. */
public final class ArmorStats {
    /** Crystal pieces, Slime Reactor, Armor of Balance and the balanced crown. */
    public static final int CRYSTAL = 2;
    /** The three final path sets. */
    public static final int TRUE_PATH = 3;

    private ArmorStats() {
    }

    public static int durability(ArmorItem.Type type, int timesNetherite) {
        return ArmorMaterials.NETHERITE.getDurabilityForType(type) * timesNetherite;
    }
}
