package net.mysith.enchantment;

import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.AxeItem;
import net.minecraft.world.item.HoeItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.SwordItem;
import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.item.enchantment.EnchantmentCategory;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.mysith.registry.ModEnchantments;

/**
 * Curse of Slippery: a weapon out of a slime is still covered in jelly. Now and then it slips out of the hand when its
 * holder hits something or is hit. Only slimes give it, and only a bubble column washes it off
 * ({@link net.mysith.event.SlipperyCurseHandler}).
 */
public class SlipperyCurseEnchantment extends Enchantment {
    /** Per hit dealt or taken. */
    public static final float SLIP_CHANCE = 0.08F;
    private static final int PICKUP_DELAY = 15;

    public SlipperyCurseEnchantment() {
        super(Rarity.VERY_RARE, EnchantmentCategory.WEAPON, new EquipmentSlot[]{EquipmentSlot.MAINHAND});
    }

    public static boolean isOn(ItemStack stack) {
        return ModEnchantments.SLIPPERY_CURSE.isPresent() && !stack.isEmpty()
                && EnchantmentHelper.getTagEnchantmentLevel(ModEnchantments.SLIPPERY_CURSE.get(), stack) > 0;
    }

    /** Lets the weapon in the main hand fall at the holder's feet. False if it is not slippery. */
    public static boolean slip(ServerPlayer player) {
        ItemStack weapon = player.getMainHandItem();
        if (!isOn(weapon)) {
            return false;
        }
        ItemEntity dropped = player.drop(weapon.copy(), false, true);
        if (dropped == null) {
            return false;
        }
        player.getInventory().setItem(player.getInventory().selected, ItemStack.EMPTY);
        dropped.setPickUpDelay(PICKUP_DELAY);
        dropped.setDeltaMovement(dropped.getDeltaMovement().multiply(0.4D, 0.0D, 0.4D).add(0.0D, 0.2D, 0.0D));
        player.level().playSound(null, player.blockPosition(), SoundEvents.SLIME_SQUISH_SMALL, SoundSource.PLAYERS, 1.0F, 1.2F);
        player.displayClientMessage(Component.translatable("message.usless_mobs.slippery_curse.slipped", weapon.getHoverName())
                .withStyle(ChatFormatting.AQUA), true);
        return true;
    }

    @Override public int getMinCost(int level) { return 25; }
    @Override public int getMaxCost(int level) { return 50; }
    @Override public boolean isCurse() { return true; }
    @Override public boolean isTreasureOnly() { return true; }
    @Override public boolean isTradeable() { return false; }
    @Override public boolean isDiscoverable() { return false; }

    @Override
    public boolean canEnchant(ItemStack stack) {
        return stack.getItem() instanceof SwordItem || stack.getItem() instanceof AxeItem || stack.getItem() instanceof HoeItem;
    }
}
