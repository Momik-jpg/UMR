package com.Momik.usless_mobs.event;

import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.registry.ModItems;
import java.util.Map;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.item.enchantment.Enchantments;
import net.minecraftforge.event.AnvilUpdateEvent;
import net.minecraftforge.event.entity.player.AnvilRepairEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/**
 * Frost cores on the anvil: boots plus one frost core learn Frost Walker I, boots with Frost Walker I plus two
 * frost cores learn Frost Walker II. Frost Walker is otherwise only found as treasure, so the Frost-Stray hunt
 * leads to it. The usual anvil rules stay: Depth Strider blocks it, and the work penalty adds to the cost.
 */
@Mod.EventBusSubscriber(modid = Usless_mobs.MODID)
public final class FrostCoreAnvilHandler {
    public static final ResourceLocation ADVANCEMENT = ResourceLocation.tryBuild(Usless_mobs.MODID, "wilds/frost_walker_boots");

    private FrostCoreAnvilHandler() {
    }

    /** Frost cores needed to raise Frost Walker from {@code currentLevel} by one, or 0 when it cannot be raised. */
    public static int coresNeeded(int currentLevel) {
        return switch (currentLevel) {
            case 0 -> 1;
            case 1 -> 2;
            default -> 0;
        };
    }

    /** The anvil result for these boots, or {@link ItemStack#EMPTY} when frost cores do nothing for them. */
    public static ItemStack result(ItemStack boots, ItemStack cores) {
        if (boots.isEmpty() || !cores.is(ModItems.FROST_CORE.get()) || !Enchantments.FROST_WALKER.canEnchant(boots)) {
            return ItemStack.EMPTY;
        }
        Map<Enchantment, Integer> enchantments = EnchantmentHelper.getEnchantments(boots);
        int current = enchantments.getOrDefault(Enchantments.FROST_WALKER, 0);
        int needed = coresNeeded(current);
        if (needed == 0 || cores.getCount() < needed) {
            return ItemStack.EMPTY;
        }
        for (Enchantment other : enchantments.keySet()) {
            if (other != Enchantments.FROST_WALKER && !other.isCompatibleWith(Enchantments.FROST_WALKER)) {
                return ItemStack.EMPTY;
            }
        }
        ItemStack out = boots.copy();
        enchantments.put(Enchantments.FROST_WALKER, current + 1);
        EnchantmentHelper.setEnchantments(enchantments, out);
        out.setRepairCost(boots.getBaseRepairCost() * 2 + 1);
        return out;
    }

    @SubscribeEvent
    public static void onAnvilUpdate(AnvilUpdateEvent event) {
        ItemStack out = result(event.getLeft(), event.getRight());
        if (out.isEmpty()) {
            return;
        }
        int current = EnchantmentHelper.getEnchantments(event.getLeft()).getOrDefault(Enchantments.FROST_WALKER, 0);
        if (event.getName() != null && !event.getName().isBlank() && !event.getName().equals(event.getLeft().getHoverName().getString())) {
            out.setHoverName(net.minecraft.network.chat.Component.literal(event.getName()));
        }
        event.setOutput(out);
        event.setMaterialCost(coresNeeded(current));
        event.setCost(Math.min(39, (current == 0 ? 6 : 12) + event.getLeft().getBaseRepairCost()));
    }

    @SubscribeEvent
    public static void onAnvilRepair(AnvilRepairEvent event) {
        if (event.getEntity() instanceof ServerPlayer player && event.getRight().is(ModItems.FROST_CORE.get())
                && EnchantmentHelper.getItemEnchantmentLevel(Enchantments.FROST_WALKER, event.getOutput()) > 0) {
            var advancement = player.server.getAdvancements().getAdvancement(ADVANCEMENT);
            if (advancement != null) {
                player.getAdvancements().award(advancement, "anvil");
            }
        }
    }
}
