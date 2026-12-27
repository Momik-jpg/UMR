package com.Momik.usless_mobs.client;

import com.Momik.usless_mobs.compat.curios.CuriosCrowns;
import net.minecraft.world.entity.LivingEntity;
import net.minecraftforge.fml.ModList;

/** Whether a crown is drawn on somebody's head from the Curios crown slot. False without Curios. */
public final class WornCrowns {
    private static final boolean CURIOS = ModList.get().isLoaded("curios");

    private WornCrowns() {
    }

    public static boolean isCrowned(LivingEntity wearer) {
        return CURIOS && CuriosCrowns.isShown(wearer);
    }
}
