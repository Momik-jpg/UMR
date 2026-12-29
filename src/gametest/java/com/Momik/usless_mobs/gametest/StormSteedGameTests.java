package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.UmrEdition;
import com.Momik.usless_mobs.entity.StormSteedEntity;
import com.Momik.usless_mobs.registry.ModEntities;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LightningBolt;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.animal.horse.SkeletonHorse;
import net.minecraft.world.entity.monster.Skeleton;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.material.Fluids;
import net.minecraft.world.phys.AABB;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;

/** The Storm Steed: water, lightning, the undead, its trap and its place instead of the skeleton horse. */
@GameTestHolder("usless_mobs")
@PrefixGameTestTemplate(false)
public final class StormSteedGameTests {
    private StormSteedGameTests() {
    }

    private static StormSteedEntity steed(GameTestHelper helper) {
        StormSteedEntity steed = helper.spawn(ModEntities.STORM_STEED.get(), 3, 1, 3);
        steed.setTamed(true);
        steed.equipSaddle(null);
        return steed;
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_storm_steed")
    public static void riderCrossesWaterAndDives(GameTestHelper helper) {
        StormSteedEntity steed = steed(helper);
        var water = Fluids.WATER.defaultFluidState();
        helper.assertTrue(!steed.canStandOnFluid(water), "without a rider it sinks like vanilla's");
        ServerPlayer player = TestPlayers.survival(helper);
        player.startRiding(steed, true);
        player.setXRot(0.0F);
        helper.assertTrue(steed.canStandOnFluid(water) && !steed.canStandOnFluid(Fluids.LAVA.defaultFluidState()), "water carries it, lava does not");
        player.setXRot(StormSteedEntity.DIVE_PITCH + 10.0F);
        helper.assertTrue(steed.isDiving() && !steed.canStandOnFluid(water), "looking down it dives");
        player.stopRiding();
        helper.succeed();
    }

    /** Real physics: with a rider it comes up from the bottom of a pool and stays at the surface. */
    @GameTest(template = "umr_combat_empty", batch = "umr_storm_steed", timeoutTicks = 200)
    public static void ridersSteedRisesToTheSurface(GameTestHelper helper) {
        for (int x = 0; x < 7; x++) {
            for (int z = 0; z < 7; z++) {
                boolean wall = x == 0 || z == 0 || x == 6 || z == 6;
                for (int y = 1; y <= 4; y++) {
                    helper.setBlock(x, y, z, wall ? Blocks.GLASS : y == 4 ? Blocks.AIR : Blocks.WATER);
                }
            }
        }
        StormSteedEntity steed = steed(helper);
        steed.goalSelector.removeAllGoals(goal -> true);
        Skeleton rider = helper.spawn(EntityType.SKELETON, 3, 4, 3);
        rider.setNoAi(true);
        rider.startRiding(steed, true);
        double surface = helper.absolutePos(new BlockPos(0, 3, 0)).getY() + 0.5D;
        helper.runAtTickTime(150, () -> {
            helper.assertTrue(Math.abs(steed.getY() - surface) < 0.3D, "stands " + (steed.getY() - surface) + " off the surface");
            helper.succeed();
        });
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_storm_steed")
    public static void lightningFeedsIt(GameTestHelper helper) {
        StormSteedEntity steed = steed(helper);
        steed.setHealth(4.0F);
        double speed = steed.getAttributeValue(Attributes.MOVEMENT_SPEED);
        LightningBolt bolt = EntityType.LIGHTNING_BOLT.create(helper.getLevel());
        steed.thunderHit(helper.getLevel(), bolt);
        helper.assertTrue(steed.getHealth() == steed.getMaxHealth() && !steed.isOnFire() && steed.isCharged(), "healed and charged");
        double charged = steed.getAttributeValue(Attributes.MOVEMENT_SPEED);
        helper.assertTrue(Math.abs(charged / speed - 1.0D - StormSteedEntity.CHARGE_SPEED) < 0.001D, "speed " + charged / speed);
        steed.setCharged(false);
        helper.assertTrue(Math.abs(steed.getAttributeValue(Attributes.MOVEMENT_SPEED) - speed) < 0.0001D, "the speed goes back");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_storm_steed")
    public static void undeadLeaveTheRiderAloneUntilStruck(GameTestHelper helper) {
        StormSteedEntity steed = steed(helper);
        ServerPlayer player = TestPlayers.survival(helper);
        Zombie zombie = helper.spawn(EntityType.ZOMBIE, 5, 1, 5);
        zombie.setNoAi(true);
        zombie.setTarget(player);
        helper.assertTrue(zombie.getTarget() == player, "on foot he is prey");
        player.startRiding(steed, true);
        steed.calmUndead(player);
        helper.assertTrue(zombie.getTarget() == null, "mounted he is forgotten");
        zombie.setTarget(player);
        helper.assertTrue(zombie.getTarget() == null, "and not taken up again");
        zombie.setLastHurtByMob(player);
        zombie.setTarget(player);
        helper.assertTrue(zombie.getTarget() == player, "a struck zombie fights back");
        player.stopRiding();
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_storm_steed")
    public static void bonesMendIt(GameTestHelper helper) {
        StormSteedEntity steed = steed(helper);
        ServerPlayer player = TestPlayers.survival(helper);
        steed.setHealth(5.0F);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.BONE));
        player.interactOn(steed, InteractionHand.MAIN_HAND);
        helper.assertTrue(steed.getHealth() == 5.0F + StormSteedEntity.BONE_REPAIR && player.getMainHandItem().isEmpty(), "health " + steed.getHealth());
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_storm_steed_trap", timeoutTicks = 60)
    public static void trapSendsFourRidersOnSteeds(GameTestHelper helper) {
        StormSteedEntity trap = helper.spawn(ModEntities.STORM_STEED.get(), 3, 1, 3);
        trap.setTrap(true);
        trap.springTrap(helper.getLevel());
        helper.runAtTickTime(3, () -> {
            AABB area = trap.getBoundingBox().inflate(12.0D);
            List<StormSteedEntity> steeds = helper.getLevel().getEntitiesOfClass(StormSteedEntity.class, area);
            // steeds left over from the tests next door have no rider, or one without AI
            steeds.removeIf(steed -> !(steed.getFirstPassenger() instanceof Skeleton rider) || rider.isNoAi());
            helper.assertTrue(!trap.isTrap() && steeds.size() == 4 && steeds.contains(trap) && steeds.stream().allMatch(StormSteedEntity::isTamed), steeds.size() + " ridden steeds");
            steeds.forEach(steed -> {
                steed.getPassengers().forEach(Entity::discard);
                steed.discard();
            });
            helper.succeed();
        });
    }

    /** Core always, Complete every second time; the trap stays a trap. */
    @GameTest(template = "umr_combat_empty", batch = "umr_storm_steed", timeoutTicks = 60)
    public static void coreReplacesTheSkeletonHorse(GameTestHelper helper) {
        SkeletonHorse old = EntityType.SKELETON_HORSE.create(helper.getLevel());
        BlockPos at = helper.absolutePos(new BlockPos(3, 1, 3));
        old.moveTo(at.getX() + 0.5D, at.getY(), at.getZ() + 0.5D, 0.0F, 0.0F);
        old.setTrap(true);
        helper.getLevel().addFreshEntity(old);
        helper.runAtTickTime(5, () -> {
            List<SkeletonHorse> horses = helper.getLevel().getEntitiesOfClass(SkeletonHorse.class, new AABB(at).inflate(4.0D));
            helper.assertTrue(horses.size() == 1 && horses.get(0).isTrap(), "one trap: " + horses);
            helper.assertTrue(UmrEdition.COMPLETE || horses.get(0) instanceof StormSteedEntity, "Core has only Storm Steeds");
            horses.get(0).discard();
            helper.succeed();
        });
    }
}
