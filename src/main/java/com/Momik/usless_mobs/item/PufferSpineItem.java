package com.Momik.usless_mobs.item;

import com.Momik.usless_mobs.entity.PufferSpineProjectile;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;

/** Giftstachel: thrown like a dart (Poison, Slowness on undead); 8 arrows around one make 8 arrows of poison. */
public class PufferSpineItem extends Item {
    public static final int COOLDOWN_TICKS = 10;

    public PufferSpineItem(Properties properties) {
        super(properties);
    }

    @Override
    public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
        ItemStack stack = player.getItemInHand(hand);
        level.playSound(null, player.getX(), player.getY(), player.getZ(), SoundEvents.TRIDENT_THROW, SoundSource.PLAYERS,
                0.5F, 1.6F + level.random.nextFloat() * 0.2F);
        if (!level.isClientSide) {
            PufferSpineProjectile spine = new PufferSpineProjectile(level, player);
            spine.setItem(stack.copyWithCount(1));
            spine.shootFromRotation(player, player.getXRot(), player.getYRot(), 0.0F, 2.0F, 1.0F);
            level.addFreshEntity(spine);
        }
        player.getCooldowns().addCooldown(this, COOLDOWN_TICKS);
        if (!player.getAbilities().instabuild) {
            stack.shrink(1);
        }
        return InteractionResultHolder.sidedSuccess(stack, level.isClientSide);
    }
}
