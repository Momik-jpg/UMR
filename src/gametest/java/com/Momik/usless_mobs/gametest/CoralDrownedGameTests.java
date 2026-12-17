package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.entity.CoralDrownedEntity;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModItems;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.RemoveBlockGoal;
import net.minecraft.world.entity.animal.Turtle;
import net.minecraft.world.entity.animal.axolotl.Axolotl;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.phys.AABB;
import java.util.List;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.alchemy.PotionUtils;
import net.minecraft.world.item.alchemy.Potions;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraftforge.common.brewing.BrewingRecipeRegistry;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;

/**
 * The Coral Drowned as the Core replacement for most Drowned: fair stats for an everyday mob, a reef keeper that
 * spares turtles and revives dead coral, and drops that are worth something without the Repath content.
 */
@GameTestHolder("usless_mobs")
@PrefixGameTestTemplate(false)
public final class CoralDrownedGameTests {
    private CoralDrownedGameTests() {
    }

    private static void pool(GameTestHelper helper) {
        for (int x = 0; x < 8; x++) {
            for (int z = 0; z < 8; z++) {
                helper.setBlock(x, 0, z, Blocks.STONE);
                for (int y = 1; y <= 3; y++) {
                    helper.setBlock(x, y, z, Blocks.WATER);
                }
            }
        }
    }

    private static CoralDrownedEntity coral(GameTestHelper helper) {
        return helper.spawnWithNoFreeWill(ModEntities.CORAL_DROWNED.get(), 4, 1, 4);
    }

    /** About a third tougher than a Drowned (20 HP, 3 damage), no longer a 34 HP mini boss. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void coralDrownedHasEverydayStats(GameTestHelper helper) {
        CoralDrownedEntity coral = coral(helper);
        double health = coral.getAttributeValue(Attributes.MAX_HEALTH);
        double damage = coral.getAttributeBaseValue(Attributes.ATTACK_DAMAGE);
        helper.assertTrue(health > 20.0D && health <= 28.0D, "max health between Drowned and 28, got " + health);
        helper.assertTrue(damage > 3.0D && damage <= 4.0D, "attack damage just above a Drowned, got " + damage);
        helper.assertTrue(CoralDrownedEntity.waterBoltCount(Difficulty.NORMAL) == 1, "one water bolt on Normal");
        helper.assertTrue(CoralDrownedEntity.waterBoltCount(Difficulty.HARD) == 3, "a fan of three bolts on Hard");
        helper.assertTrue(coral.canBendWater(), "bends water with empty hands");
        coral.setItemSlot(EquipmentSlot.MAINHAND, new ItemStack(Items.TRIDENT));
        helper.assertFalse(coral.canBendWater(), "a trident thrower does not also bend water");
        helper.succeed();
    }

    /** The reef keeper spares sea turtles, leaves their eggs alone and only fights an axolotl that bit first. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void coralDrownedSparesTurtlesAndTheirEggs(GameTestHelper helper) {
        pool(helper);
        CoralDrownedEntity coral = coral(helper);
        Turtle turtle = helper.spawnWithNoFreeWill(EntityType.TURTLE, 2, 1, 2);
        Axolotl axolotl = helper.spawnWithNoFreeWill(EntityType.AXOLOTL, 6, 1, 6);

        coral.setTarget(turtle);
        helper.assertTrue(coral.getTarget() == null, "a turtle is never a target");
        coral.setTarget(axolotl);
        helper.assertTrue(coral.getTarget() == null, "a peaceful axolotl is not a target");
        coral.setLastHurtByMob(axolotl);
        coral.setTarget(axolotl);
        helper.assertTrue(coral.getTarget() == axolotl, "an axolotl that attacked is fought back");
        boolean eggGoal = coral.goalSelector.getAvailableGoals().stream().anyMatch(g -> g.getGoal() instanceof RemoveBlockGoal);
        helper.assertFalse(eggGoal, "no turtle egg trampling goal");
        helper.succeed();
    }

    /** Dead coral in water comes back to life; dead coral on dry land stays dead. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void coralDrownedRevivesDeadCoralInWater(GameTestHelper helper) {
        pool(helper);
        CoralDrownedEntity coral = coral(helper);
        helper.setBlock(2, 1, 2, Blocks.DEAD_BRAIN_CORAL_BLOCK);
        helper.setBlock(2, 2, 2, Blocks.DEAD_FIRE_CORAL_FAN.defaultBlockState().setValue(BlockStateProperties.WATERLOGGED, true));
        BlockPos block = helper.absolutePos(new BlockPos(2, 1, 2));
        BlockPos fan = helper.absolutePos(new BlockPos(2, 2, 2));

        helper.assertTrue(coral.reviveCoral(block), "the dead coral block next to water revives");
        helper.assertBlockPresent(Blocks.BRAIN_CORAL_BLOCK, 2, 1, 2);
        helper.assertTrue(coral.reviveCoral(fan), "the waterlogged dead fan revives");
        helper.assertBlockPresent(Blocks.FIRE_CORAL_FAN, 2, 2, 2);
        helper.assertTrue(helper.getBlockState(new BlockPos(2, 2, 2)).getValue(BlockStateProperties.WATERLOGGED), "the fan stays waterlogged");

        // on dry land (air all around) the coral would just die again
        helper.setBlock(7, 5, 7, Blocks.DEAD_TUBE_CORAL_BLOCK);
        helper.assertFalse(coral.reviveCoral(helper.absolutePos(new BlockPos(7, 5, 7))), "no revive without water");
        helper.assertFalse(coral.reviveCoral(helper.absolutePos(new BlockPos(0, 0, 0))), "stone is not coral");
        helper.assertTrue(CoralDrownedEntity.DEAD_TO_LIVING_CORAL.size() == 20, "all 20 dead coral kinds are known");
        helper.succeed();
    }

    /** Coral scales are a second way to Water Breathing in the brewing stand (Core has no Repath recipes). */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void coralScaleBrewsWaterBreathing(GameTestHelper helper) {
        ItemStack awkward = PotionUtils.setPotion(new ItemStack(Items.POTION), Potions.AWKWARD);
        ItemStack out = BrewingRecipeRegistry.getOutput(awkward, new ItemStack(ModItems.CORAL_SCALE.get()));
        helper.assertTrue(!out.isEmpty() && PotionUtils.getPotion(out) == Potions.WATER_BREATHING,
                "awkward potion + coral scale = water breathing, got " + out);
        helper.succeed();
    }

    /** The two new advancements hang below «Korallenbrecher». */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void coralDrownedAdvancementsAreLoaded(GameTestHelper helper) {
        for (String name : new String[] {"coral_drowned", "coral_drowned_in_water", "coral_breath"}) {
            ResourceLocation id = new ResourceLocation("usless_mobs", "wilds/" + name);
            helper.assertTrue(helper.getLevel().getServer().getAdvancements().getAdvancement(id) != null, "advancement missing: " + id);
        }
        helper.succeed();
    }

    /**
     * Twenty kills by a player: every kill gives one or two coral scales (never the extra roll of the drop handler on
     * top), and living coral fans show up regularly.
     */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void coralDrownedDropsAreWorthHunting(GameTestHelper helper) {
        ServerPlayer player = TestPlayers.survival(helper);
        helper.runAtTickTime(2, () -> {
            int fans = 0;
            int flesh = 0;
            for (int i = 0; i < 20; i++) {
                CoralDrownedEntity coral = coral(helper);
                coral.hurt(helper.getLevel().damageSources().playerAttack(player), 1000.0F);
                AABB box = new AABB(helper.absolutePos(new BlockPos(0, 0, 0))).inflate(10.0D);
                List<ItemEntity> drops = helper.getLevel().getEntitiesOfClass(ItemEntity.class, box);
                int scales = 0;
                for (ItemEntity drop : drops) {
                    ItemStack stack = drop.getItem();
                    if (stack.is(ModItems.CORAL_SCALE.get())) {
                        scales += stack.getCount();
                    } else if (stack.is(Items.ROTTEN_FLESH)) {
                        flesh += stack.getCount();
                    } else if (stack.getItem().getDescriptionId().contains("coral_fan")) {
                        fans++;
                    }
                    drop.discard();
                }
                helper.assertTrue(scales >= 1 && scales <= 2, "kill " + i + ": one or two coral scales, got " + scales);
            }
            helper.assertTrue(fans >= 1, "no living coral fan in 20 kills");
            helper.assertTrue(flesh >= 1, "no rotten flesh in 20 kills");
            helper.succeed();
        });
    }
}
