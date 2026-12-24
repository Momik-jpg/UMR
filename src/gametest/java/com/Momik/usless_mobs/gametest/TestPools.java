package com.Momik.usless_mobs.gametest;

import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.world.level.block.Blocks;

/** Water for swimmers: a stone floor and glass walls just outside, so neither water nor mob leaves the arena. */
final class TestPools {
    private TestPools() {
    }

    static void fill(GameTestHelper helper, int height) {
        fill(helper, 8, 8, height);
    }

    static void fill(GameTestHelper helper, int sizeX, int sizeZ, int height) {
        for (int x = -1; x <= sizeX; x++) {
            for (int z = -1; z <= sizeZ; z++) {
                boolean wall = x < 0 || z < 0 || x == sizeX || z == sizeZ;
                if (wall) {
                    for (int y = 0; y <= height + 1; y++) {
                        helper.setBlock(new BlockPos(x, y, z), Blocks.GLASS);
                    }
                } else {
                    helper.setBlock(new BlockPos(x, 0, z), Blocks.STONE);
                }
            }
        }
        for (int x = 0; x < sizeX; x++) {
            for (int z = 0; z < sizeZ; z++) {
                for (int y = 1; y <= height; y++) {
                    helper.setBlock(new BlockPos(x, y, z), Blocks.WATER);
                }
            }
        }
    }
}
