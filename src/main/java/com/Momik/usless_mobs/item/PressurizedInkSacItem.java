package com.Momik.usless_mobs.item;

import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

public class PressurizedInkSacItem extends Item {
    private static final int COOLDOWN_TICKS = 300;
    /** Speed added along the view when used under water. */
    public static final double JET_STRENGTH = 1.1D;

    public PressurizedInkSacItem(Properties properties) { super(properties); }

    @Override
    public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
        ItemStack stack = player.getItemInHand(hand);
        if (player.getCooldowns().isOnCooldown(this)) return InteractionResultHolder.fail(stack);
        if (!level.isClientSide) {
            int affected = 0;
            for (Mob mob : level.getEntitiesOfClass(Mob.class, player.getBoundingBox().inflate(5.0D),
                    mob -> mob.isAlive() && !mob.isAlliedTo(player))) {
                mob.addEffect(new MobEffectInstance(MobEffects.DARKNESS, 120, 0));
                mob.addEffect(new MobEffectInstance(MobEffects.BLINDNESS, 40, 0));
                if (++affected >= 8) break;
            }
            ((ServerLevel) level).sendParticles(ParticleTypes.SQUID_INK, player.getX(), player.getY(0.6D), player.getZ(),
                    48, 1.8D, 1.0D, 1.8D, 0.04D);
            level.playSound(null, player.blockPosition(), SoundEvents.SQUID_SQUIRT,
                    SoundSource.PLAYERS, 0.9F, 0.75F);
            if (player.isInWaterOrBubble()) {
                // under water the pressure becomes a jet: a short dash along the view, like a fleeing squid
                Vec3 jet = player.getLookAngle().scale(JET_STRENGTH);
                player.setDeltaMovement(player.getDeltaMovement().add(jet));
                player.hurtMarked = true;
                player.addEffect(new MobEffectInstance(MobEffects.DOLPHINS_GRACE, 60, 0));
            }
            player.getCooldowns().addCooldown(this, COOLDOWN_TICKS);
            if (!player.getAbilities().instabuild) stack.shrink(1);
        }
        return InteractionResultHolder.sidedSuccess(stack, level.isClientSide);
    }
}
