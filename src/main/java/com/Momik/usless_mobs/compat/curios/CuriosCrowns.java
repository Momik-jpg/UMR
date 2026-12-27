package com.Momik.usless_mobs.compat.curios;

import net.minecraft.world.entity.LivingEntity;
import top.theillusivec4.curios.api.CuriosApi;
import top.theillusivec4.curios.api.type.inventory.ICurioStacksHandler;

/** Looks into the Curios crown slot. Only reached when Curios is installed. */
public final class CuriosCrowns {
    private static final String SLOT = "crown";

    private CuriosCrowns() {
    }

    /** True when a crown there is visible: a cosmetic one, or a worn one whose eye button is on. */
    public static boolean isShown(LivingEntity wearer) {
        return CuriosApi.getCuriosInventory(wearer).resolve()
                .flatMap(inventory -> inventory.getStacksHandler(SLOT))
                .map(CuriosCrowns::shows).orElse(false);
    }

    private static boolean shows(ICurioStacksHandler slot) {
        for (int i = 0; i < slot.getSlots(); i++) {
            boolean cosmetic = i < slot.getCosmeticStacks().getSlots() && !slot.getCosmeticStacks().getStackInSlot(i).isEmpty();
            boolean worn = !slot.getStacks().getStackInSlot(i).isEmpty() && (i >= slot.getRenders().size() || slot.getRenders().get(i));
            if (cosmetic || worn) {
                return true;
            }
        }
        return false;
    }
}
