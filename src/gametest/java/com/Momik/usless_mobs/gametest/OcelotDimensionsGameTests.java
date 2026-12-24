package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.entity.LivingOcelotEntity;
import com.Momik.usless_mobs.registry.ModEntities;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.animal.Chicken;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.SlabBlock;
import net.minecraft.world.level.block.state.properties.SlabType;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;

/** The ocelot's box stays the same through both attacks, also right beside a wall and under a low ceiling. */
@GameTestHolder("usless_mobs")
@PrefixGameTestTemplate(false)
public final class OcelotDimensionsGameTests {
    private static final float WIDTH = 0.90F;
    private static final float HEIGHT = 0.95F;

    private OcelotDimensionsGameTests() {
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 45)
    public static void scratchDimensionsRestore(GameTestHelper helper) {
        attack(helper, false, false, false);
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 45)
    public static void scratchFitsUnderLowCeiling(GameTestHelper helper) {
        attack(helper, false, false, true);
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 45)
    public static void biteDimensionsRestore(GameTestHelper helper) {
        attack(helper, true, false, false);
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 45)
    public static void biteFitsBesideTightWall(GameTestHelper helper) {
        attack(helper, true, true, false);
    }

    private static void attack(GameTestHelper helper, boolean bite, boolean wall, boolean ceiling) {
        for (int x = 0; x < 8; x++) {
            for (int z = 0; z < 8; z++) {
                helper.setBlock(x, 0, z, Blocks.STONE);
            }
        }
        if (wall) {
            helper.setBlock(5, 1, 3, Blocks.STONE);
        }
        if (ceiling) {
            for (int x = 2; x <= 4; x++) {
                for (int z = 2; z <= 4; z++) {
                    helper.setBlock(x, 2, z, Blocks.STONE_SLAB.defaultBlockState().setValue(SlabBlock.TYPE, SlabType.TOP));
                }
            }
        }
        double x = wall ? 5.0D - WIDTH / 2.0D - 0.01D : 3.5D;
        LivingOcelotEntity cat = helper.spawn(ModEntities.LIVING_OCELOT.get(), new Vec3(x, 1.0D, 3.5D));
        cat.setNoAi(true);
        Chicken target = helper.spawn(EntityType.CHICKEN, new Vec3(x, 1.0D, 2.4D));
        target.setNoAi(true);
        target.getAttribute(Attributes.MAX_HEALTH).setBaseValue(100.0D);
        target.getAttribute(Attributes.KNOCKBACK_RESISTANCE).setBaseValue(1.0D);
        target.setHealth(100.0F);

        helper.runAtTickTime(5, () -> {
            assertBox(helper, cat);
            Vec3 before = cat.position();
            helper.assertTrue(bite ? cat.startPounceBite(target) : cat.startRearScratch(target), "Attack did not start");
            helper.assertTrue(cat.getActionState() == (bite ? LivingOcelotEntity.ACTION_POUNCE_BITE
                    : LivingOcelotEntity.ACTION_REAR_SCRATCH), "Wrong attack");
            assertBox(helper, cat);
            helper.assertTrue(cat.position().distanceTo(before) < 0.01D, "Attack displaced the cat");
        });
        helper.runAtTickTime(35, () -> {
            helper.assertTrue(cat.getActionState() == LivingOcelotEntity.ACTION_IDLE, "Attack did not finish");
            assertBox(helper, cat);
            helper.assertTrue(!cat.isInWall(), "Cat is stuck in a block");
            helper.assertTrue(cat.getAttackEffectEvents() == (bite ? 1 : 2), "Wrong hit count");
            helper.assertTrue(Math.abs(target.getHealth() - (bite ? 95.0F : 94.5F)) < 0.001F,
                    "Wrong damage, target has " + target.getHealth());
            helper.succeed();
        });
    }

    private static void assertBox(GameTestHelper helper, LivingOcelotEntity cat) {
        helper.assertTrue(Math.abs(cat.getBbWidth() - WIDTH) < 0.001F && Math.abs(cat.getBbHeight() - HEIGHT) < 0.001F,
                "Wrong box " + cat.getBbWidth() + " x " + cat.getBbHeight());
        helper.assertTrue(!cat.level().getBlockCollisions(cat, cat.getBoundingBox()).iterator().hasNext(), "Box clips a block");
    }
}
