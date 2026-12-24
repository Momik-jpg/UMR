package com.Momik.usless_mobs.item;

import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.monster.Enemy;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;

import java.util.Comparator;
import java.util.List;

public class WebGlandItem extends Item {
    private static final int COOLDOWN_TICKS = 240;
    public static final double RADIUS = 4.0D;
    /** In a crowd the web reaches only the nearest ones. */
    private static final int MAX_BOUND = 8;

    public WebGlandItem(Properties properties) { super(properties); }

    @Override
    public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
        ItemStack stack = player.getItemInHand(hand);
        if (player.getCooldowns().isOnCooldown(this)) return InteractionResultHolder.fail(stack);
        if (!level.isClientSide) {
            // only hostile mobs: villagers, pets and farm animals next to the player stay free
            List<Mob> hostile = level.getEntitiesOfClass(Mob.class, player.getBoundingBox().inflate(RADIUS),
                    mob -> mob.isAlive() && mob instanceof Enemy && !mob.isAlliedTo(player));
            hostile.sort(Comparator.comparingDouble(player::distanceToSqr));
            for (Mob mob : hostile.subList(0, Math.min(MAX_BOUND, hostile.size()))) {
                mob.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 120, 3));
                mob.addEffect(new MobEffectInstance(MobEffects.WEAKNESS, 80, 0));
            }
            ((ServerLevel) level).sendParticles(ParticleTypes.POOF, player.getX(), player.getY(0.2D), player.getZ(),
                    28, 1.4D, 0.15D, 1.4D, 0.02D);
            level.playSound(null, player.blockPosition(), SoundEvents.SLIME_SQUISH_SMALL,
                    SoundSource.PLAYERS, 0.7F, 1.5F);
            player.getCooldowns().addCooldown(this, COOLDOWN_TICKS);
            if (!player.getAbilities().instabuild) stack.shrink(1);
        }
        return InteractionResultHolder.sidedSuccess(stack, level.isClientSide);
    }
}
