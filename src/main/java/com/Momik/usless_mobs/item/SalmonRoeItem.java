package com.Momik.usless_mobs.item;

import com.Momik.usless_mobs.entity.LivingSalmonEntity;
import com.Momik.usless_mobs.event.CoreAdvancements;
import com.Momik.usless_mobs.registry.ModEntities;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.FluidTags;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;

/**
 * Lachsrogen (salmon roe): used on water it hatches {@link #HATCH_COUNT} Wanderlachse - fish become renewable.
 * A stretch of water holds at most {@link #CROWD_LIMIT} salmon (8 blocks around), so farms stay small.
 * Anywhere else it is a quick snack.
 */
public class SalmonRoeItem extends Item {
    public static final int HATCH_COUNT = 2;
    public static final int CROWD_LIMIT = 8;
    public static final double CROWD_RANGE = 8.0D;

    public SalmonRoeItem(Properties properties) {
        super(properties);
    }

    @Override
    public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
        ItemStack stack = player.getItemInHand(hand);
        BlockHitResult hit = getPlayerPOVHitResult(level, player, ClipContext.Fluid.SOURCE_ONLY);
        if (hit.getType() != HitResult.Type.BLOCK || !level.getFluidState(hit.getBlockPos()).is(FluidTags.WATER)) {
            return super.use(level, player, hand);  // not aimed at water: eat it
        }
        BlockPos water = hit.getBlockPos();
        if (level instanceof ServerLevel server) {
            int crowd = server.getEntitiesOfClass(LivingSalmonEntity.class, new AABB(water).inflate(CROWD_RANGE)).size();
            if (crowd >= CROWD_LIMIT) {
                player.displayClientMessage(Component.translatable("message.usless_mobs.salmon_roe.crowded"), true);
                return InteractionResultHolder.fail(stack);
            }
            if (hatch(server, water) > 0) {
                CoreAdvancements.grant(player, CoreAdvancements.SALMON_HATCH);
            }
        }
        if (!player.getAbilities().instabuild) {
            stack.shrink(1);
        }
        return InteractionResultHolder.sidedSuccess(stack, level.isClientSide);
    }

    /** Hatches the young salmon in the water block; returns how many hatched. */
    public static int hatch(ServerLevel level, BlockPos water) {
        int hatched = 0;
        for (int i = 0; i < HATCH_COUNT; i++) {
            LivingSalmonEntity salmon = ModEntities.LIVING_SALMON.get().create(level);
            if (salmon == null) {
                continue;
            }
            salmon.moveTo(water.getX() + 0.3D + level.random.nextDouble() * 0.4D, water.getY() + 0.2D,
                    water.getZ() + 0.3D + level.random.nextDouble() * 0.4D, level.random.nextFloat() * 360.0F, 0.0F);
            salmon.finalizeSpawn(level, level.getCurrentDifficultyAt(water), MobSpawnType.SPAWN_EGG, null, null);
            salmon.setPersistenceRequired();  // bred by a player: stays like a fish released from a bucket
            if (level.addFreshEntity(salmon)) {
                hatched++;
            }
        }
        level.sendParticles(ParticleTypes.BUBBLE_POP, water.getX() + 0.5D, water.getY() + 0.6D, water.getZ() + 0.5D, 12, 0.3D, 0.2D, 0.3D, 0.02D);
        level.playSound(null, water, SoundEvents.BUCKET_EMPTY_FISH, SoundSource.PLAYERS, 0.8F, 1.3F);
        return hatched;
    }
}
