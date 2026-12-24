package com.Momik.usless_mobs.block;

import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.util.RandomSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.monster.Enemy;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.Level;

public class VoidFragmentBlock extends Block {

    public VoidFragmentBlock(Properties properties) {
        super(properties);
    }

    @Override
    public void stepOn(Level level, BlockPos pos, BlockState state, Entity entity) {
        // speeds up players and friendly mobs, monsters get nothing from it
        if (!level.isClientSide && entity instanceof LivingEntity living && !(living instanceof Enemy)) {
            if (living.tickCount % 20 == 0) {
                living.addEffect(new MobEffectInstance(
                        MobEffects.MOVEMENT_SPEED, 60, 0, false, false));
            }
        }
        super.stepOn(level, pos, state, entity);
    }

    @Override
    public void animateTick(BlockState state, Level level, BlockPos pos, RandomSource random) {
        if (random.nextInt(5) != 0) return;
        level.addParticle(ParticleTypes.REVERSE_PORTAL,
                pos.getX() + random.nextDouble(), pos.getY() + 1.02D, pos.getZ() + random.nextDouble(), 0.0D, 0.02D, 0.0D);
    }
}
