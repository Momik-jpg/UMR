package com.Momik.usless_mobs.block;

import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.monster.Enemy;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.Level;

public class LivingCrystalBlock extends Block {

    public LivingCrystalBlock(Properties properties) {
        super(properties);
    }

    @Override
    public void stepOn(Level level, BlockPos pos, BlockState state, Entity entity) {
        // heals players and friendly mobs standing on it, never monsters
        if (!level.isClientSide && entity instanceof LivingEntity living && !(living instanceof Enemy)) {
            if (living.tickCount % 40 == 0 && living.getHealth() < living.getMaxHealth()) {
                living.heal(0.5F);
            }
        }
        super.stepOn(level, pos, state, entity);
    }

    // BlockBehaviour marks direct calls as deprecated in 1.20.1; overriding the
    // lifecycle hook remains the supported way to react to every placement.
    @SuppressWarnings("deprecation")
    @Override
    public void onPlace(BlockState state, Level level, BlockPos pos,
                        BlockState oldState, boolean isMoving) {
        if (!level.isClientSide) {
            level.playSound(null, pos, SoundEvents.AMETHYST_BLOCK_CHIME,
                    SoundSource.BLOCKS, 0.4F, 0.9F + level.random.nextFloat() * 0.2F);
        }
    }

    @Override
    public void animateTick(BlockState state, Level level, BlockPos pos, RandomSource random) {
        if (random.nextInt(6) != 0) return;
        level.addParticle(ParticleTypes.HAPPY_VILLAGER,
                pos.getX() + random.nextDouble(), pos.getY() + 1.05D, pos.getZ() + random.nextDouble(), 0.0D, 0.0D, 0.0D);
    }
}
