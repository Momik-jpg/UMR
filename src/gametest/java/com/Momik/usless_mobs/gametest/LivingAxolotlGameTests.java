package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.entity.CoralDrownedEntity;
import com.Momik.usless_mobs.entity.LivingAxolotlEntity;
import com.Momik.usless_mobs.entity.WaterShotProjectile;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModItems;
import com.Momik.usless_mobs.registry.ModPotions;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.TagKey;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.animal.axolotl.Axolotl;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.monster.Drowned;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.MobBucketItem;
import net.minecraft.world.item.alchemy.PotionUtils;
import net.minecraft.world.item.alchemy.Potions;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.common.brewing.BrewingRecipeRegistry;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;

/**
 * The Living Axolotl stands in for the vanilla axolotl in UMR Core: it has to keep the vanilla loop (bucket,
 * breeding, advancements) and its own help (air for divers, a water bolt that spares friends, gills without a kill).
 */
@GameTestHolder("usless_mobs")
@PrefixGameTestTemplate(false)
public final class LivingAxolotlGameTests {
    private static final TagKey<EntityType<?>> AXOLOTLS =
            TagKey.create(Registries.ENTITY_TYPE, ResourceLocation.tryBuild("usless_mobs", "axolotls"));

    private LivingAxolotlGameTests() {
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

    /** Two Living Axolotls breed a Living baby (not a plain axolotl) and each sheds a gill. */
    @GameTest(template = "umr_combat_empty", batch = "isolated_axolotl_breeding", timeoutTicks = 40)
    public static void breedingGivesLivingBabyAndGills(GameTestHelper helper) {
        pool(helper);
        LivingAxolotlEntity mother = helper.spawn(ModEntities.LIVING_AXOLOTL.get(), new Vec3(2.5, 1.5, 2.5));
        LivingAxolotlEntity father = helper.spawn(ModEntities.LIVING_AXOLOTL.get(), new Vec3(3.5, 1.5, 2.5));
        mother.spawnChildFromBreeding(helper.getLevel(), father);
        helper.runAtTickTime(2, () -> {
            AABB box = new AABB(helper.absolutePos(BlockPos.ZERO)).inflate(10.0D);
            long babies = helper.getLevel().getEntitiesOfClass(Axolotl.class, box, Axolotl::isBaby).stream()
                    .filter(baby -> baby instanceof LivingAxolotlEntity).count();
            long plain = helper.getLevel().getEntitiesOfClass(Axolotl.class, box,
                    a -> a.isBaby() && !(a instanceof LivingAxolotlEntity)).size();
            int gills = helper.getLevel().getEntitiesOfClass(ItemEntity.class, box,
                    item -> item.getItem().is(ModItems.AXOLOTL_GILLS.get())).stream().mapToInt(i -> i.getItem().getCount()).sum();
            helper.assertTrue(babies == 1 && plain == 0, "expected one Living baby, got living=" + babies + " plain=" + plain);
            helper.assertTrue(gills == 2, "expected two shed gills, got " + gills);
            helper.succeed();
        });
    }

    /** Caught in a bucket and let out again, it is still a Living Axolotl. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void bucketKeepsTheLivingAxolotl(GameTestHelper helper) {
        pool(helper);
        ServerPlayer player = TestPlayers.survival(helper);
        LivingAxolotlEntity axolotl = helper.spawn(ModEntities.LIVING_AXOLOTL.get(), new Vec3(2.5, 1.5, 2.5));
        ItemStack bucket = axolotl.getBucketItemStack();
        helper.assertTrue(bucket.is(ModItems.LIVING_AXOLOTL_BUCKET.get()), "wrong bucket: " + bucket);
        axolotl.saveToBucketTag(bucket);
        axolotl.discard();
        BlockPos release = helper.absolutePos(new BlockPos(5, 1, 5));
        ((MobBucketItem) bucket.getItem()).checkExtraContent(player, helper.getLevel(), bucket, release);
        helper.runAtTickTime(2, () -> {
            AABB box = new AABB(release).inflate(2.0D);
            helper.assertTrue(helper.getLevel().getEntitiesOfClass(LivingAxolotlEntity.class, box).size() == 1,
                    "the bucket did not release a Living Axolotl");
            helper.assertTrue(helper.getLevel().getEntitiesOfClass(Axolotl.class, box,
                    a -> !(a instanceof LivingAxolotlEntity)).isEmpty(), "the bucket released a plain axolotl");
            helper.succeed();
        });
    }

    /** The axolotl's water bolt spares players and other axolotls; the coral drowned's still hits players. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void waterBoltSparesFriends(GameTestHelper helper) {
        pool(helper);
        ServerPlayer player = TestPlayers.survival(helper);
        LivingAxolotlEntity axolotl = helper.spawn(ModEntities.LIVING_AXOLOTL.get(), new Vec3(2.5, 1.5, 2.5));
        Axolotl plain = helper.spawn(EntityType.AXOLOTL, new Vec3(4.5, 1.5, 4.5));
        Drowned drowned = helper.spawn(EntityType.DROWNED, new Vec3(6.5, 1.0, 6.5));
        CoralDrownedEntity coral = helper.spawn(ModEntities.CORAL_DROWNED.get(), new Vec3(6.5, 1.0, 2.5));
        helper.assertTrue(WaterShotProjectile.isSparedBy(axolotl, player), "the bolt would hit the player");
        helper.assertTrue(WaterShotProjectile.isSparedBy(axolotl, plain), "the bolt would hit another axolotl");
        helper.assertFalse(WaterShotProjectile.isSparedBy(axolotl, drowned), "the bolt would spare the drowned");
        helper.assertFalse(WaterShotProjectile.isSparedBy(coral, player), "the coral drowned's bolt would spare the player");
        helper.succeed();
    }

    /** Atemspende: a diving player low on air gets a full lung, then the axolotl needs 20 s again. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void sharesAirWithADiver(GameTestHelper helper) {
        pool(helper);
        ServerPlayer player = TestPlayers.survival(helper);
        Vec3 p = helper.absoluteVec(new Vec3(3.5, 1.0, 3.5));
        player.moveTo(p.x, p.y, p.z, 0.0F, 0.0F);
        LivingAxolotlEntity axolotl = helper.spawn(ModEntities.LIVING_AXOLOTL.get(), new Vec3(2.5, 1.5, 2.5));
        helper.runAtTickTime(2, () -> {
            // the FakePlayer is not ticked by the level: two base ticks let it see the water on its eyes
            // (Entity#isUnderWater reports the previous tick's eye check)
            player.baseTick();
            player.baseTick();
            helper.assertTrue(player.isUnderWater(), "the test player is not under water");
            player.setAirSupply(player.getMaxAirSupply()); // full lungs: nothing to give
            helper.assertFalse(axolotl.shareAir(player), "shared air with a player who has enough");
            player.setAirSupply(20);
            helper.assertTrue(axolotl.shareAir(player), "no air for a drowning diver");
            helper.assertTrue(player.getAirSupply() == player.getMaxAirSupply(), "air not refilled: " + player.getAirSupply());
            player.setAirSupply(20);
            helper.assertFalse(axolotl.shareAir(player), "shared air again without a cooldown");
            helper.assertTrue(axolotl.getAirShareCooldown() == LivingAxolotlEntity.AIR_SHARE_COOLDOWN, "wrong cooldown");
            helper.succeed();
        });
    }

    /** Vanilla advancements count it (entity tag), it keeps up with its prey and its gills brew Dolphin's Grace. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void vanillaLoopAndGillUse(GameTestHelper helper) {
        pool(helper);
        LivingAxolotlEntity axolotl = helper.spawn(ModEntities.LIVING_AXOLOTL.get(), new Vec3(2.5, 1.5, 2.5));
        helper.assertTrue(axolotl.getType().is(AXOLOTLS), "Living Axolotl missing from #usless_mobs:axolotls");
        helper.assertTrue(EntityType.AXOLOTL.is(AXOLOTLS), "vanilla axolotl missing from #usless_mobs:axolotls");
        double speed = axolotl.getAttributeBaseValue(Attributes.MOVEMENT_SPEED);
        helper.assertTrue(speed >= 0.8D, "too slow to hunt or follow a diver: " + speed);
        ItemStack awkward = PotionUtils.setPotion(new ItemStack(Items.POTION), Potions.AWKWARD);
        ItemStack out = BrewingRecipeRegistry.getOutput(awkward, new ItemStack(ModItems.AXOLOTL_GILLS.get()));
        helper.assertTrue(PotionUtils.getPotion(out) == ModPotions.DOLPHINS_GRACE_POTION.get(), "gills do not brew Dolphin's Grace: " + out);
        ItemStack longer = BrewingRecipeRegistry.getOutput(out, new ItemStack(Items.REDSTONE));
        helper.assertTrue(PotionUtils.getPotion(longer) == ModPotions.LONG_DOLPHINS_GRACE_POTION.get(), "redstone does not extend it");
        helper.succeed();
    }
}
