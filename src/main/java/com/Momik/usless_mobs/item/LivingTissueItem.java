package com.Momik.usless_mobs.item;

import com.Momik.usless_mobs.event.CoreAdvancements;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.gameevent.GameEvent;

/**
 * Living tissue from rooted husks and spiders. Besides brewing regeneration (ModBrewingRecipes) it makes plain soil
 * grow roots: used on dirt, grass, coarse dirt or podzol it turns the block into rooted dirt, which bone meal then
 * grows hanging roots under. A renewable rooted dirt source without azalea trees, and a reason to hunt the desert.
 */
public class LivingTissueItem extends Item {
    public LivingTissueItem(Properties properties) {
        super(properties);
    }

    public static boolean canRoot(BlockState state) {
        return state.is(Blocks.DIRT) || state.is(Blocks.GRASS_BLOCK) || state.is(Blocks.COARSE_DIRT) || state.is(Blocks.PODZOL);
    }

    @Override
    public InteractionResult useOn(UseOnContext context) {
        Level level = context.getLevel();
        BlockPos pos = context.getClickedPos();
        BlockState state = level.getBlockState(pos);
        if (!canRoot(state)) return InteractionResult.PASS;
        if (!level.isClientSide) {
            level.setBlock(pos, Blocks.ROOTED_DIRT.defaultBlockState(), Block.UPDATE_ALL);
            level.gameEvent(context.getPlayer(), GameEvent.BLOCK_CHANGE, pos);
            level.playSound(null, pos, SoundEvents.ROOTED_DIRT_PLACE, SoundSource.BLOCKS, 1.0F, 0.9F);
            if (level instanceof ServerLevel server) {
                server.sendParticles(ParticleTypes.HAPPY_VILLAGER, pos.getX() + 0.5D, pos.getY() + 1.05D,
                        pos.getZ() + 0.5D, 8, 0.35D, 0.1D, 0.35D, 0.0D);
            }
            Player player = context.getPlayer();
            if (player != null) {
                if (!player.getAbilities().instabuild) context.getItemInHand().shrink(1);
                CoreAdvancements.grant(player, CoreAdvancements.ROOT_SOIL);
            }
        }
        return InteractionResult.sidedSuccess(level.isClientSide);
    }
}
