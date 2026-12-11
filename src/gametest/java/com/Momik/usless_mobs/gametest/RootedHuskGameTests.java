package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.entity.RootedHuskEntity;
import com.Momik.usless_mobs.item.LivingTissueItem;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModItems;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.world.Difficulty;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.animal.Pig;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.ComposterBlock;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;

/** The rooted husk rework: root snare, rooting, weak spots, always adult, husk loot, and what living tissue is for. */
@GameTestHolder("usless_mobs")
@PrefixGameTestTemplate(false)
public final class RootedHuskGameTests {
    private RootedHuskGameTests() {
    }

    private static void floor(GameTestHelper helper, net.minecraft.world.level.block.Block block) {
        for (int x = 0; x < 8; x++) for (int z = 0; z < 8; z++) helper.setBlock(x, 0, z, block);
    }

    private static Pig dummy(GameTestHelper helper, double x, double z) {
        Pig pig = helper.spawn(EntityType.PIG, new Vec3(x, 1, z));
        pig.setNoAi(true);
        return pig;
    }

    private static RootedHuskEntity husk(GameTestHelper helper, double x, double z) {
        RootedHuskEntity husk = helper.spawn(ModEntities.ROOTED_HUSK.get(), new Vec3(x, 1, z));
        husk.goalSelector.removeAllGoals(goal -> true);
        husk.targetSelector.removeAllGoals(goal -> true);
        husk.getAttribute(Attributes.MOVEMENT_SPEED).setBaseValue(0);
        return husk;
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 60)
    public static void rootSnareHoldsATargetThatStays(GameTestHelper helper) {
        floor(helper, Blocks.SAND);
        RootedHuskEntity husk = husk(helper, 1.5, 1.5);
        Pig pig = dummy(helper, 6.5, 6.5);
        helper.runAtTickTime(2, () -> {
            husk.setTarget(pig);
            husk.startSnare(pig);
            helper.assertTrue(husk.isSnaring(), "snare did not start");
        });
        helper.runAtTickTime(2 + RootedHuskEntity.SNARE_WARNING_TICKS - 2, () ->
                helper.assertTrue(!pig.hasEffect(MobEffects.MOVEMENT_SLOWDOWN), "roots broke out before the warning ended"));
        helper.runAtTickTime(2 + RootedHuskEntity.SNARE_WARNING_TICKS + 2, () -> {
            MobEffectInstance slow = pig.getEffect(MobEffects.MOVEMENT_SLOWDOWN);
            helper.assertTrue(slow != null && slow.getAmplifier() == 3, "target on the marked spot was not held");
            helper.assertTrue(pig.getHealth() == pig.getMaxHealth(), "the snare must hold, not hurt");
            helper.assertTrue(!husk.isSnaring(), "snare did not end");
            helper.succeed();
        });
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 60)
    public static void rootSnareMissesATargetThatSteppedAway(GameTestHelper helper) {
        floor(helper, Blocks.SAND);
        RootedHuskEntity husk = husk(helper, 1.5, 1.5);
        Pig pig = dummy(helper, 6.5, 6.5);
        helper.runAtTickTime(2, () -> {
            husk.setTarget(pig);
            husk.startSnare(pig);
        });
        helper.runAtTickTime(10, () -> pig.teleportTo(pig.getX() - 2.0D, pig.getY(), pig.getZ()));
        helper.runAtTickTime(2 + RootedHuskEntity.SNARE_WARNING_TICKS + 2, () -> {
            helper.assertTrue(!pig.hasEffect(MobEffects.MOVEMENT_SLOWDOWN), "a dodged snare still held the target");
            helper.succeed();
        });
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 260)
    public static void rootSnareStartsByItselfAtRange(GameTestHelper helper) {
        floor(helper, Blocks.SAND);
        RootedHuskEntity husk = husk(helper, 1.5, 1.5);
        Pig pig = dummy(helper, 6.5, 6.5);
        // keep the target set: squid and octopus tests running next to this one clear the targets of nearby mobs
        helper.onEachTick(() -> {
            if (husk.getTarget() != pig) husk.setTarget(pig);
        });
        // first snare after half the cooldown (100 ticks), so it must be up within 120 ticks
        helper.runAtTickTime(2 + RootedHuskEntity.SNARE_COOLDOWN_TICKS / 2 + 20 + RootedHuskEntity.SNARE_WARNING_TICKS + 4,
                () -> {
                    helper.assertTrue(pig.hasEffect(MobEffects.MOVEMENT_SLOWDOWN), "husk never used its snare at range");
                    helper.succeed();
                });
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 200)
    public static void rootingHealsOnSandOutOfCombat(GameTestHelper helper) {
        floor(helper, Blocks.SAND);
        RootedHuskEntity husk = husk(helper, 3.5, 3.5);
        helper.runAtTickTime(2, () -> husk.setHealth(20.0F));
        int heals = 2;
        helper.runAtTickTime(4 + RootedHuskEntity.ROOTING_DELAY_TICKS + heals * RootedHuskEntity.ROOTING_HEAL_INTERVAL_TICKS, () -> {
            helper.assertTrue(husk.getHealth() > 20.0F, "rooting did not heal: " + husk.getHealth());
            helper.assertTrue(husk.getHealth() <= 20.0F + heals + 1, "rooting heals too fast: " + husk.getHealth());
            helper.assertTrue(RootedHuskEntity.isRootingGround(Blocks.GRASS_BLOCK.defaultBlockState()), "grass");
            helper.assertTrue(!RootedHuskEntity.isRootingGround(Blocks.STONE.defaultBlockState()), "stone must not root");
            helper.succeed();
        });
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 200)
    public static void noRootingOnStone(GameTestHelper helper) {
        floor(helper, Blocks.STONE);
        RootedHuskEntity husk = husk(helper, 3.5, 3.5);
        helper.runAtTickTime(2, () -> husk.setHealth(20.0F));
        helper.runAtTickTime(4 + RootedHuskEntity.ROOTING_DELAY_TICKS + 2 * RootedHuskEntity.ROOTING_HEAL_INTERVAL_TICKS, () -> {
            helper.assertTrue(husk.getHealth() == 20.0F, "husk healed on stone: " + husk.getHealth());
            helper.succeed();
        });
    }

    @GameTest(template = "umr_combat_empty")
    public static void axesAndFireAreWeakSpots(GameTestHelper helper) {
        var sources = helper.getLevel().damageSources();
        helper.assertTrue(RootedHuskEntity.isWeakSpot(sources.inFire()), "fire");
        helper.assertTrue(RootedHuskEntity.isWeakSpot(sources.onFire()), "burning");
        helper.assertTrue(!RootedHuskEntity.isWeakSpot(sources.generic()), "generic damage");
        Player player = helper.makeMockPlayer();
        player.setItemSlot(EquipmentSlot.MAINHAND, new ItemStack(Items.STONE_AXE));
        helper.assertTrue(RootedHuskEntity.isWeakSpot(sources.playerAttack(player)), "axe hit");
        player.setItemSlot(EquipmentSlot.MAINHAND, new ItemStack(Items.IRON_SWORD));
        helper.assertTrue(!RootedHuskEntity.isWeakSpot(sources.playerAttack(player)), "sword hit");

        floor(helper, Blocks.STONE);
        RootedHuskEntity husk = husk(helper, 3.5, 3.5);
        husk.getAttribute(Attributes.ARMOR).setBaseValue(0);
        float before = husk.getHealth();
        husk.hurt(sources.magic(), 4.0F);
        float plain = before - husk.getHealth();
        husk.invulnerableTime = 0;
        float mid = husk.getHealth();
        husk.hurt(sources.inFire(), 4.0F);
        float fire = mid - husk.getHealth();
        helper.assertTrue(Math.abs(plain - 4.0F) < 0.01F, "plain damage " + plain);
        helper.assertTrue(Math.abs(fire - 6.0F) < 0.01F, "fire damage " + fire);
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty")
    public static void alwaysAnAdultWithHuskLoot(GameTestHelper helper) {
        helper.getLevel().getServer().setDifficulty(Difficulty.HARD, true);
        RootedHuskEntity husk = ModEntities.ROOTED_HUSK.get().create(helper.getLevel());
        helper.assertTrue(husk != null, "not created");
        husk.moveTo(helper.absoluteVec(new Vec3(3.5, 1, 3.5)));
        husk.finalizeSpawn(helper.getLevel(), helper.getLevel().getCurrentDifficultyAt(husk.blockPosition()),
                MobSpawnType.NATURAL, new Zombie.ZombieGroupData(true, true), null);
        husk.setBaby(true);
        helper.assertTrue(!husk.isBaby(), "rooted husk became a baby");
        helper.assertTrue(husk.getVehicle() == null, "rooted husk got a chicken jockey");
        helper.assertTrue(husk.getMainHandItem().is(Items.IRON_AXE), "no axe");
        helper.assertTrue(husk.getLootTable().equals(EntityType.HUSK.getDefaultLootTable()), "not the husk loot table");
        // 10 plus the usual equipment bonus for the axe
        helper.assertTrue(husk.getExperienceReward() >= RootedHuskEntity.EXPERIENCE, "xp " + husk.getExperienceReward());
        husk.discard();
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty")
    public static void livingTissueRootsSoilAndComposts(GameTestHelper helper) {
        floor(helper, Blocks.STONE);
        BlockPos rel = new BlockPos(3, 1, 3);
        helper.setBlock(rel, Blocks.DIRT);
        helper.setBlock(rel.east(), Blocks.SAND);
        Player player = helper.makeMockPlayer();
        ItemStack tissue = new ItemStack(ModItems.LIVING_TISSUE.get(), 4);
        player.setItemInHand(InteractionHand.MAIN_HAND, tissue);
        BlockPos abs = helper.absolutePos(rel);
        BlockHitResult hit = new BlockHitResult(Vec3.atCenterOf(abs).add(0, 0.5, 0), Direction.UP, abs, false);
        tissue.useOn(new UseOnContext(player, InteractionHand.MAIN_HAND, hit));
        helper.assertBlockPresent(Blocks.ROOTED_DIRT, rel);
        BlockPos sandAbs = helper.absolutePos(rel.east());
        tissue.useOn(new UseOnContext(player, InteractionHand.MAIN_HAND,
                new BlockHitResult(Vec3.atCenterOf(sandAbs), Direction.UP, sandAbs, false)));
        helper.assertBlockPresent(Blocks.SAND, rel.east());
        helper.assertTrue(LivingTissueItem.canRoot(Blocks.GRASS_BLOCK.defaultBlockState()), "grass must root");
        helper.assertTrue(ComposterBlock.COMPOSTABLES.getFloat(ModItems.LIVING_TISSUE.get()) > 0.0F, "not compostable");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void drownedConversionDropsTheAxe(GameTestHelper helper) {
        floor(helper, Blocks.STONE);
        RootedHuskEntity husk = husk(helper, 3.5, 3.5);
        helper.runAtTickTime(2, () -> {
            husk.setItemSlot(EquipmentSlot.MAINHAND, new ItemStack(Items.IRON_AXE));
            net.minecraft.nbt.CompoundTag tag = new net.minecraft.nbt.CompoundTag();
            husk.addAdditionalSaveData(tag);
            tag.putInt("DrownedConversionTime", 1);
            husk.readAdditionalSaveData(tag);
        });
        helper.runAtTickTime(10, () -> {
            helper.assertTrue(husk.isRemoved(), "husk did not convert");
            var zombies = helper.getLevel().getEntitiesOfClass(Zombie.class,
                    husk.getBoundingBox().inflate(3), // only this test's zombie, not a neighbour test's
                    z -> z.getType() == EntityType.ZOMBIE);
            helper.assertTrue(zombies.size() == 1, "expected one zombie, got " + zombies.size());
            helper.assertTrue(zombies.get(0).getMainHandItem().isEmpty(), "converted zombie kept the axe");
            helper.succeed();
        });
    }
}
