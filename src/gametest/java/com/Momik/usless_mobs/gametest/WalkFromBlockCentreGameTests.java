package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.registry.ModEntities;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;

/** Natural spawns stand exactly in the middle of a block; a walker must be able to follow a path from there. */
@GameTestHolder("usless_mobs")
@PrefixGameTestTemplate(false)
public final class WalkFromBlockCentreGameTests {
    private WalkFromBlockCentreGameTests() {
    }

    private static void walks(GameTestHelper helper, EntityType<? extends Mob> type) {
        for (int x = 0; x < 8; x++) {
            for (int z = 0; z < 8; z++) {
                helper.setBlock(x, 0, z, Blocks.STONE);
            }
        }
        Mob mob = helper.spawn(type, new Vec3(1.5, 1, 1.5));
        mob.goalSelector.removeAllGoals(goal -> true);
        mob.targetSelector.removeAllGoals(goal -> true);
        Vec3 goal = helper.absoluteVec(new Vec3(5.5, 1, 5.5));
        helper.runAtTickTime(10, () ->
                helper.assertTrue(mob.getNavigation().moveTo(goal.x, goal.y, goal.z, 1.0D), "no path found"));
        helper.succeedWhen(() -> helper.assertTrue(mob.position().distanceTo(goal) < 1.5D,
                "still at " + helper.relativeVec(mob.position())));
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_walk", timeoutTicks = 200)
    public static void rootedHuskWalksFromABlockCentre(GameTestHelper helper) {
        walks(helper, ModEntities.ROOTED_HUSK.get());
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_walk", timeoutTicks = 200)
    public static void frostStrayWalksFromABlockCentre(GameTestHelper helper) {
        walks(helper, ModEntities.FROST_STRAY.get());
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_walk", timeoutTicks = 200)
    public static void coralDrownedWalksFromABlockCentre(GameTestHelper helper) {
        walks(helper, ModEntities.CORAL_DROWNED.get());
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_walk", timeoutTicks = 200)
    public static void webCaveSpiderWalksFromABlockCentre(GameTestHelper helper) {
        walks(helper, ModEntities.WEB_CAVE_SPIDER.get());
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_walk", timeoutTicks = 200)
    public static void ocelotWalksFromABlockCentre(GameTestHelper helper) {
        walks(helper, ModEntities.LIVING_OCELOT.get());
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_walk", timeoutTicks = 200)
    public static void llamaWalksFromABlockCentre(GameTestHelper helper) {
        walks(helper, ModEntities.LIVING_LLAMA.get());
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_walk", timeoutTicks = 200)
    public static void pigWalksFromABlockCentre(GameTestHelper helper) {
        walks(helper, ModEntities.LIVING_PIG.get());
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_walk", timeoutTicks = 200)
    public static void cowWalksFromABlockCentre(GameTestHelper helper) {
        walks(helper, ModEntities.LIVING_COW.get());
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_walk", timeoutTicks = 200)
    public static void mooshroomWalksFromABlockCentre(GameTestHelper helper) {
        walks(helper, ModEntities.LIVING_MOOSHROOM.get());
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_walk", timeoutTicks = 200)
    public static void sheepWalksFromABlockCentre(GameTestHelper helper) {
        walks(helper, ModEntities.LIVING_SHEEP.get());
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_walk", timeoutTicks = 200)
    public static void snowGuardWalksFromABlockCentre(GameTestHelper helper) {
        walks(helper, ModEntities.SNOW_GUARD.get());
    }
}
