package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.item.CorruptedLureItem;
import com.Momik.usless_mobs.registry.ModItems;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraft.world.level.block.Blocks;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;
import net.mysith.silverfish.CorruptedSilverfishEntity;
import net.mysith.silverfish.CorruptedSilverfishQueenEntity;

/**
 * The Silberfisch-Königin: the lure is crafted from the common corrupted silverfish drops, calls her on deep stone,
 * she hatches brood up to her cap and her death always leaves 9 to 12 corrupted shards.
 */
@GameTestHolder("usless_mobs")
@PrefixGameTestTemplate(false)
public final class SilverfishQueenGameTests {


    @GameTest(template = "umr_combat_empty", batch = "umr_silverfish_queen", timeoutTicks = 20)
    public static void theLureRefusesShallowOrSoftGround(GameTestHelper helper) {
        helper.setBlock(1, 0, 1, Blocks.DIRT);
        ServerPlayer player = TestPlayers.survival(helper);
        helper.assertFalse(CorruptedLureItem.isDeepStone(helper.getLevel(), helper.absolutePos(new BlockPos(1, 0, 1))),
                "dirt is not deep stone");
        helper.succeed();
    }
}
