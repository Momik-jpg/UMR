package com.Momik.usless_mobs.block;

import net.minecraft.core.BlockPos;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.core.Direction;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.block.BaseEntityBlock;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.DirectionProperty;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;
import org.jetbrains.annotations.Nullable;

public class KingSlimeTrophyBlock extends BaseEntityBlock {
    /** Side the slime's face looks at; placed facing the player. */
    public static final DirectionProperty FACING = BlockStateProperties.HORIZONTAL_FACING;
    /** Gold cup with the crowned slime (tools/item_art/build_blocks_varianten.py); handles along X when facing N/S. */
    private static final VoxelShape SHAPE = Shapes.or(
            box(3.0D, 0.0D, 3.0D, 13.0D, 3.0D, 13.0D),
            box(7.0D, 3.0D, 7.0D, 9.0D, 6.0D, 9.0D),
            box(3.0D, 6.0D, 3.0D, 13.0D, 11.0D, 13.0D),
            box(1.0D, 7.5D, 7.0D, 15.0D, 10.5D, 9.0D),
            box(5.0D, 11.0D, 5.0D, 11.0D, 16.0D, 11.0D));
    private static final VoxelShape SHAPE_X = Shapes.or(
            box(3.0D, 0.0D, 3.0D, 13.0D, 3.0D, 13.0D),
            box(7.0D, 3.0D, 7.0D, 9.0D, 6.0D, 9.0D),
            box(3.0D, 6.0D, 3.0D, 13.0D, 11.0D, 13.0D),
            box(7.0D, 7.5D, 1.0D, 9.0D, 10.5D, 15.0D),
            box(5.0D, 11.0D, 5.0D, 11.0D, 16.0D, 11.0D));

    public KingSlimeTrophyBlock(Properties properties) {
        super(properties);
        registerDefaultState(stateDefinition.any().setValue(FACING, Direction.NORTH));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACING);
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        return defaultBlockState().setValue(FACING, context.getHorizontalDirection().getOpposite());
    }

    @Override
    @SuppressWarnings("deprecation")
    public BlockState rotate(BlockState state, Rotation rotation) {
        return state.setValue(FACING, rotation.rotate(state.getValue(FACING)));
    }

    @Override
    @SuppressWarnings("deprecation")
    public BlockState mirror(BlockState state, Mirror mirror) {
        return state.rotate(mirror.getRotation(state.getValue(FACING)));
    }

    @Override
    @SuppressWarnings("deprecation")
    public VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return state.getValue(FACING).getAxis() == Direction.Axis.X ? SHAPE_X : SHAPE;
    }

    @Override
    public RenderShape getRenderShape(BlockState state) {
        return RenderShape.MODEL;
    }

    @Nullable
    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new KingSlimeTrophyBlockEntity(pos, state);
    }

    @Override
    @SuppressWarnings("deprecation")
    public InteractionResult use(BlockState state, Level level, BlockPos pos, Player player, InteractionHand hand, BlockHitResult hit) {
        if (!level.isClientSide && level.getBlockEntity(pos) instanceof KingSlimeTrophyBlockEntity trophy) {
            player.displayClientMessage(trophy.infoComponent(), false);
            level.playSound(null, pos, SoundEvents.UI_TOAST_CHALLENGE_COMPLETE, SoundSource.BLOCKS, 0.65F, 1.4F);
        }
        return InteractionResult.sidedSuccess(level.isClientSide);
    }
}
