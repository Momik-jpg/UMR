package com.Momik.usless_mobs.compat.curios;

import com.Momik.usless_mobs.item.BearclawNecklaceItem;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import top.theillusivec4.curios.api.SlotContext;
import top.theillusivec4.curios.api.type.capability.ICurio;

public class BearclawNecklaceCurio implements ICurio {
    private final ItemStack stack;

    public BearclawNecklaceCurio(ItemStack stack) {
        this.stack = stack;
    }

    @Override
    public ItemStack getStack() {
        return stack;
    }

    @Override
    public void curioTick(SlotContext slotContext) {
        if (slotContext.entity() instanceof Player player) {
            BearclawNecklaceItem.tryBerserk(player, this.stack);
        }
    }

    @Override
    public boolean canEquipFromUse(SlotContext slotContext) {
        return true;
    }
}
