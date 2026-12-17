package com.Momik.usless_mobs.block;

import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;

/**
 * Condensed sky: soft to land on (like a hay bale, falls deal a fifth of their damage) and it
 * sheds a faint starlight sparkle now and then.
 */
public class CelestialAetherBlock extends Block {

    public CelestialAetherBlock(Properties properties) {
        super(properties);
    }

    @Override
    public void fallOn(Level level, BlockState state, BlockPos pos, Entity entity, float fallDistance) {
        entity.causeFallDamage(fallDistance, 0.2F, level.damageSources().fall());
    }

    @Override
    public void animateTick(BlockState state, Level level, BlockPos pos, RandomSource random) {
        if (random.nextInt(4) != 0) return;
        level.addParticle(ParticleTypes.END_ROD,
                pos.getX() + random.nextDouble(), pos.getY() + 1.02D + random.nextDouble() * 0.2D, pos.getZ() + random.nextDouble(),
                0.0D, 0.012D, 0.0D);
    }
}
