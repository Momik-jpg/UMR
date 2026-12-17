package com.Momik.usless_mobs.item;

import java.util.List;
import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.stats.Stats;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.ThrownEnderpearl;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.Level;

/**
 * An ender pearl bound with Soul Endermite chitin. It flies like a pearl, but the landing costs nothing: no fall
 * damage, and no mite follows it (neither the 5% overworld mite nor the Soul Endermite at an End gateway).
 * The thrown entity is a vanilla pearl with a marker, so gateways, chunk saving and rendering stay vanilla.
 */
public class PhasePearlItem extends Item {
    /** Persistent-data marker on the thrown pearl. */
    public static final String PHASE_KEY = "UmrPhasePearl";

    public PhasePearlItem(Properties properties) {
        super(properties);
    }

    public static boolean isPhasePearl(Entity entity) {
        return entity instanceof ThrownEnderpearl && entity.getPersistentData().getBoolean(PHASE_KEY);
    }

    @Override
    public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
        ItemStack stack = player.getItemInHand(hand);
        level.playSound(null, player.getX(), player.getY(), player.getZ(), SoundEvents.ENDER_PEARL_THROW,
                SoundSource.NEUTRAL, 0.5F, 0.6F / (level.getRandom().nextFloat() * 0.4F + 0.8F));
        // shares the ender pearl cooldown, so mixing both pearls is no faster than plain pearls
        player.getCooldowns().addCooldown(this, 20);
        player.getCooldowns().addCooldown(Items.ENDER_PEARL, 20);
        if (!level.isClientSide()) {
            ThrownEnderpearl pearl = new ThrownEnderpearl(level, player);
            pearl.setItem(stack);
            pearl.getPersistentData().putBoolean(PHASE_KEY, true);
            pearl.shootFromRotation(player, player.getXRot(), player.getYRot(), 0.0F, 1.5F, 1.0F);
            level.addFreshEntity(pearl);
        }
        player.awardStat(Stats.ITEM_USED.get(this));
        if (!player.getAbilities().instabuild) {
            stack.shrink(1);
        }
        return InteractionResultHolder.sidedSuccess(stack, level.isClientSide());
    }

    @Override
    public void appendHoverText(ItemStack stack, Level level, List<Component> tooltip, TooltipFlag flag) {
        tooltip.add(Component.translatable("item.usless_mobs.phase_pearl.tooltip").withStyle(ChatFormatting.DARK_PURPLE));
    }
}
