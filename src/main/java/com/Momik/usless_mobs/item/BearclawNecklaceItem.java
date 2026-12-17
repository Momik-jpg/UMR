package com.Momik.usless_mobs.item;

import com.Momik.usless_mobs.registry.EditionRegister;
import java.util.List;
import net.minecraft.network.chat.Component;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.Level;
import net.minecraftforge.fml.ModList;

/**
 * Below 30 % health (awakened: 40 %) a short berserk with a cooldown. With Curios it works from its own slot; without
 * Curios (UMR Core often runs without it) it works from anywhere in the inventory, so the necklace is never a dead item.
 */
public class BearclawNecklaceItem extends Item {
    public static final String NEXT_BERSERK_KEY = "UslessMobs_Bearclaw_NextBerserk";

    public BearclawNecklaceItem(Properties properties) {
        super(properties);
    }

    public static boolean curiosLoaded() {
        return ModList.get() != null && ModList.get().isLoaded("curios");
    }

    /** Shared by the Curios slot and the inventory fallback; returns true when the berserk started. */
    public static boolean tryBerserk(Player player, ItemStack stack) {
        if (player.level().isClientSide) {
            return false;
        }
        boolean awakened = EditionRegister.is(stack, com.Momik.usless_mobs.registry.ModItems.AWAKENED_BEARCLAW_NECKLACE);
        float threshold = awakened ? 0.40F : 0.30F;
        if (player.getHealth() > player.getMaxHealth() * threshold) {
            return false;
        }
        int now = player.tickCount;
        int next = player.getPersistentData().getInt(NEXT_BERSERK_KEY);
        if (next > now) {
            return false;
        }
        player.addEffect(new MobEffectInstance(MobEffects.DAMAGE_BOOST, awakened ? 220 : 160, awakened ? 1 : 0, true, false, true));
        player.addEffect(new MobEffectInstance(MobEffects.DAMAGE_RESISTANCE, awakened ? 220 : 160, awakened ? 1 : 0, true, false, true));
        player.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SPEED, awakened ? 220 : 160, 0, true, false, true));
        player.getPersistentData().putInt(NEXT_BERSERK_KEY, now + (awakened ? 650 : 900));
        return true;
    }

    @Override
    public void inventoryTick(ItemStack stack, Level level, Entity entity, int slot, boolean selected) {
        if (!level.isClientSide && entity instanceof Player player && !curiosLoaded()) {
            tryBerserk(player, stack);
        }
    }

    @Override
    public void appendHoverText(ItemStack stack, Level level, List<Component> tooltip, TooltipFlag flag) {
        tooltip.add(Component.translatable(curiosLoaded()
                ? "item.usless_mobs.bearclaw_necklace.tooltip.slot" : "item.usless_mobs.bearclaw_necklace.tooltip.inventory"));
        tooltip.add(Component.translatable("item.usless_mobs.bearclaw_necklace.tooltip.power"));
    }
}
