package com.Momik.usless_mobs.block;

import com.Momik.usless_mobs.entity.LivingGlowSquidEntity;
import com.Momik.usless_mobs.registry.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.SimpleWaterloggedBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.level.block.state.properties.IntegerProperty;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.material.Fluids;
import net.minecraft.world.level.material.FluidState;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * The light a Living Glow Squid leaves in the water around it. Invisible, without collision and almost always
 * waterlogged: to swimmers it is plain water that glows. It removes itself on a scheduled tick once no Living Glow
 * Squid is next to it, so a trail never stays behind, also not after the chunk was unloaded and loaded again.
 */
public class GlowSquidLightBlock extends Block implements SimpleWaterloggedBlock {
    public static final BooleanProperty WATERLOGGED = BlockStateProperties.WATERLOGGED;
    public static final IntegerProperty LIGHT = BlockStateProperties.LEVEL;
    /** Ticks a light stays once its squid has swum on. */
    public static final int LINGER_TICKS = 40;

    public GlowSquidLightBlock(Properties properties) {
        super(properties);
        this.registerDefaultState(this.stateDefinition.any().setValue(WATERLOGGED, Boolean.TRUE).setValue(LIGHT, 10));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(WATERLOGGED, LIGHT);
    }

    @Override
    public RenderShape getRenderShape(BlockState state) {
        return RenderShape.INVISIBLE;
    }

    @Override
    public VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return Shapes.empty();
    }

    @Override
    public VoxelShape getCollisionShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return Shapes.empty();
    }

    @Override
    public boolean canBeReplaced(BlockState state, BlockPlaceContext context) {
        return true;
    }

    @Override
    public boolean propagatesSkylightDown(BlockState state, BlockGetter level, BlockPos pos) {
        return true;
    }

    @Override
    public FluidState getFluidState(BlockState state) {
        return state.getValue(WATERLOGGED) ? Fluids.WATER.getSource(false) : super.getFluidState(state);
    }

    @Override
    public BlockState updateShape(BlockState state, Direction direction, BlockState neighbor, LevelAccessor level,
                                  BlockPos pos, BlockPos neighborPos) {
        if (state.getValue(WATERLOGGED)) {
            level.scheduleTick(pos, Fluids.WATER, Fluids.WATER.getTickDelay(level));
        }
        return state;
    }

    @Override
    public ItemStack getCloneItemStack(BlockGetter level, BlockPos pos, BlockState state) {
        return ItemStack.EMPTY;
    }

    @Override
    public void tick(BlockState state, ServerLevel level, BlockPos pos, RandomSource random) {
        if (!level.getEntitiesOfClass(LivingGlowSquidEntity.class, new AABB(pos).inflate(1.5D),
                LivingGlowSquidEntity::isAlive).isEmpty()) {
            level.scheduleTick(pos, this, LINGER_TICKS);
            return;
        }
        level.setBlock(pos, state.getValue(WATERLOGGED) ? Blocks.WATER.defaultBlockState() : Blocks.AIR.defaultBlockState(),
                Block.UPDATE_ALL);
    }

    /** Lights {@code pos} if it is still water (or already a weaker squid light there); returns whether it glows now. */
    public static boolean light(ServerLevel level, BlockPos pos, int brightness) {
        Block self = ModBlocks.GLOW_SQUID_LIGHT.get();
        BlockState here = level.getBlockState(pos);
        if (here.is(self)) {
            if (here.getValue(LIGHT) < brightness) {
                level.setBlock(pos, here.setValue(LIGHT, brightness), Block.UPDATE_CLIENTS);
            }
            return true;
        }
        if (!here.is(Blocks.WATER) || !here.getFluidState().isSource()) {
            return false;
        }
        level.setBlock(pos, self.defaultBlockState().setValue(LIGHT, Math.max(1, Math.min(15, brightness))),
                Block.UPDATE_CLIENTS);
        level.scheduleTick(pos, self, LINGER_TICKS);
        return true;
    }
}
