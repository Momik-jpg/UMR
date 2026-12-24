package com.Momik.usless_mobs.item;

import com.Momik.usless_mobs.entity.Companions;
import com.Momik.usless_mobs.entity.HelpingAllayEntity;
import com.Momik.usless_mobs.event.HelpingAllayAdvancements;
import com.Momik.usless_mobs.registry.ModSounds;
import java.util.List;
import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.monster.Enemy;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.Level;
import net.mysith.registry.ModParticles;
import org.jetbrains.annotations.Nullable;

/**
 * The Helping Soul an allay gives the player who bonds with it. In UMR Core it is a tool of its own ("Seelenblick"):
 * every hostile within {@link #SIGHT_RANGE} blocks glows through walls, and the user's own Helping Allays fly back.
 */
public class HelpingSoulItem extends Item {
    public static final double SIGHT_RANGE = 32.0D;
    public static final int GLOW_TICKS = 20 * 20;
    public static final int COOLDOWN_TICKS = 20 * 30;

    public HelpingSoulItem(Properties properties) {
        super(properties);
    }

    @Override
    public boolean isFoil(ItemStack stack) {
        return true;
    }

    @Override
    public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
        ItemStack stack = player.getItemInHand(hand);
        if (player.getCooldowns().isOnCooldown(this)) {
            return InteractionResultHolder.fail(stack);
        }
        if (level instanceof ServerLevel serverLevel) {
            int revealed = soulSight(serverLevel, player);
            player.getCooldowns().addCooldown(this, COOLDOWN_TICKS);
            if (!player.getAbilities().instabuild) {
                stack.shrink(1);
            }
            player.displayClientMessage(Component.translatable("item.usless_mobs.helping_soul.sight", revealed)
                    .withStyle(ChatFormatting.AQUA), true);
            if (player instanceof ServerPlayer serverPlayer) {
                HelpingAllayAdvancements.grant(serverPlayer, HelpingAllayAdvancements.SOUL_SIGHT);
            }
        }
        return InteractionResultHolder.sidedSuccess(stack, level.isClientSide);
    }

    /** Marks every hostile in range and calls the player's Helping Allays home. Returns how many hostiles glow. */
    public static int soulSight(ServerLevel level, Player player) {
        int revealed = 0;
        for (LivingEntity hostile : level.getEntitiesOfClass(LivingEntity.class,
                player.getBoundingBox().inflate(SIGHT_RANGE),
                entity -> entity instanceof Enemy && entity.isAlive())) {
            hostile.addEffect(new MobEffectInstance(MobEffects.GLOWING, GLOW_TICKS, 0));
            revealed++;
        }
        long now = level.getGameTime();
        for (HelpingAllayEntity allay : level.getEntitiesOfClass(HelpingAllayEntity.class,
                player.getBoundingBox().inflate(96.0D),
                allay -> allay.isAlive() && allay.ownerId().filter(player.getUUID()::equals).isPresent()
                        && allay.isSupporting(now))) {
            if (Companions.aboveOwner(allay, player, 1.5D)) {
                allay.playAction(HelpingAllayEntity.ACTION_TELEPORT, 10);
            }
        }
        level.sendParticles(ModParticles.ALLAY_MOTE.get(),
                player.getX(), player.getY(0.9D), player.getZ(), 24, 0.6D, 0.6D, 0.6D, 0.04D);
        level.playSound(null, player.blockPosition(), ModSounds.HELPING_ALLAY_REVEAL.get(), SoundSource.PLAYERS, 1.0F, 1.0F);
        return revealed;
    }

    @Override
    public void appendHoverText(ItemStack stack, @Nullable Level level, List<Component> tooltip, TooltipFlag flag) {
        tooltip.add(Component.translatable("item.usless_mobs.helping_soul.tooltip").withStyle(ChatFormatting.AQUA));
    }
}
