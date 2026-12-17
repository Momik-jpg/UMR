package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.UmrEdition;
import com.Momik.usless_mobs.entity.LivingTropicalFishEntity;
import com.Momik.usless_mobs.event.CoreMobReplacement;
import com.Momik.usless_mobs.event.TropicalFishHandler;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModItems;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.animal.TropicalFish;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.DyeColor;
import net.minecraft.world.item.DyeItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;

/** Riff-Fisch: Core replacement with its look, Riff-Lotse, Putzerfisch and the dye drop. */
@GameTestHolder("usless_mobs")
@PrefixGameTestTemplate(false)
public final class TropicalFishGameTests {
    private TropicalFishGameTests() {
    }

    private static void pool(GameTestHelper helper, int sizeX, int sizeZ, int height) {
        for (int x = 0; x < sizeX; x++) {
            for (int z = 0; z < sizeZ; z++) {
                helper.setBlock(x, 0, z, Blocks.STONE);
                for (int y = 1; y <= height; y++) {
                    helper.setBlock(x, y, z, Blocks.WATER);
                }
            }
        }
    }

    private static AABB area(GameTestHelper helper) {
        return new AABB(helper.absolutePos(BlockPos.ZERO)).inflate(12.0D);
    }

    private static LivingTropicalFishEntity fish(GameTestHelper helper, double x, double y, double z) {
        LivingTropicalFishEntity fish = helper.spawn(ModEntities.LIVING_TROPICAL_FISH.get(), new Vec3(x, y, z));
        fish.setPersistenceRequired();
        return fish;
    }

    /** Core turns vanilla tropical fish into Riff-Fische and keeps their shape, pattern and colours; Complete keeps them. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void coreReplacesTheTropicalFishWithItsLook(GameTestHelper helper) {
        pool(helper, 8, 8, 3);
        helper.assertTrue(CoreMobReplacement.replacementFor(EntityType.TROPICAL_FISH) == ModEntities.LIVING_TROPICAL_FISH.get(), "mapping");
        TropicalFish vanilla = EntityType.TROPICAL_FISH.create(helper.getLevel());
        vanilla.setVariant(TropicalFish.Pattern.STRIPEY);
        net.minecraft.nbt.CompoundTag look = new net.minecraft.nbt.CompoundTag();
        vanilla.addAdditionalSaveData(look);
        int packed = new TropicalFish.Variant(TropicalFish.Pattern.STRIPEY, DyeColor.ORANGE, DyeColor.WHITE).getPackedId();
        look.putInt("Variant", packed);
        vanilla.readAdditionalSaveData(look);
        Vec3 at = helper.absoluteVec(new Vec3(3.5, 2, 3.5));
        vanilla.moveTo(at.x, at.y, at.z, 0.0F, 0.0F);
        helper.getLevel().addFreshEntity(vanilla);
        helper.runAtTickTime(5, () -> {
            var living = helper.getLevel().getEntitiesOfClass(LivingTropicalFishEntity.class, area(helper));
            int vanillaLeft = helper.getLevel().getEntitiesOfClass(TropicalFish.class, area(helper),
                    f -> f.getType() == EntityType.TROPICAL_FISH).size();
            if (UmrEdition.COMPLETE) {
                helper.assertTrue(living.isEmpty() && vanillaLeft == 1, "Complete keeps the vanilla fish");
            } else {
                helper.assertTrue(living.size() == 1 && vanillaLeft == 0, "Core replaces: living " + living.size() + " vanilla " + vanillaLeft);
                LivingTropicalFishEntity fish = living.get(0);
                helper.assertTrue(fish.getVariant() == TropicalFish.Pattern.STRIPEY && fish.getBaseColor() == DyeColor.ORANGE
                        && fish.getPatternColor() == DyeColor.WHITE, "look kept: " + fish.getVariant() + " " + fish.getBaseColor() + " " + fish.getPatternColor());
                helper.assertTrue("living_tropical_fish_large".equals(fish.umrShapeAsset()), "stripey uses the tall model");
            }
            helper.succeed();
        });
    }

    /** Each of the 22 named vanilla looks gets its own species model; every other look keeps the tinted shape. */
    @GameTest(template = "umr_combat_empty")
    public static void namedLooksUseTheirSpeciesModel(GameTestHelper helper) {
        LivingTropicalFishEntity fish = ModEntities.LIVING_TROPICAL_FISH.get().create(helper.getLevel());
        helper.assertTrue(TropicalFish.COMMON_VARIANTS.size() == LivingTropicalFishEntity.SPECIES.size(), "one species per named look");
        for (int i = 0; i < TropicalFish.COMMON_VARIANTS.size(); i++) {
            fish.setLook(TropicalFish.COMMON_VARIANTS.get(i));
            String asset = fish.umrShapeAsset();
            helper.assertTrue(("reef_" + LivingTropicalFishEntity.SPECIES.get(i)).equals(asset), "named look " + i + " -> " + asset);
            for (String file : new String[] {"geo/" + asset + ".geo.json", "textures/entity/" + asset + ".png", "animations/" + asset + ".animation.json"}) {
                helper.assertTrue(LivingTropicalFishEntity.class.getResource("/assets/usless_mobs/" + file) != null, "missing " + file);
            }
        }
        fish.setLook(new TropicalFish.Variant(TropicalFish.Pattern.KOB, DyeColor.LIME, DyeColor.PURPLE));
        helper.assertTrue(fish.umrSpecies() == null && "living_tropical_fish".equals(fish.umrShapeAsset()), "other looks stay tinted");
        helper.assertTrue("clownfish".equals(LivingTropicalFishEntity.speciesFor(
                new TropicalFish.Variant(TropicalFish.Pattern.KOB, DyeColor.ORANGE, DyeColor.WHITE))), "clownfish look");
        helper.succeed();
    }

    /** The bucket gives back a Riff-Fisch with its look. */
    @GameTest(template = "umr_combat_empty")
    public static void bucketKeepsTheReefFishAndItsLook(GameTestHelper helper) {
        LivingTropicalFishEntity fish = ModEntities.LIVING_TROPICAL_FISH.get().create(helper.getLevel());
        fish.setVariant(TropicalFish.Pattern.KOB);
        ItemStack bucket = fish.getBucketItemStack();
        fish.saveToBucketTag(bucket);
        helper.assertTrue(bucket.is(ModItems.LIVING_TROPICAL_FISH_BUCKET.get()), "own bucket");
        helper.assertTrue(bucket.getTag() != null && bucket.getTag().contains(TropicalFish.BUCKET_VARIANT_TAG), "look in the bucket");
        helper.assertTrue("living_tropical_fish".equals(fish.umrShapeAsset()), "kob uses the small model");
        helper.assertTrue(fish.getLootTable().equals(EntityType.TROPICAL_FISH.getDefaultLootTable()), "vanilla loot");
        helper.succeed();
    }

    /** A school of three cleans Poison and Hunger off a swimmer and weakens Mining Fatigue III to I; two fish are not enough. */
    @GameTest(template = "umr_combat_empty", batch = "isolated_reef_cleaning", timeoutTicks = 40)
    public static void schoolCleansTheSwimmer(GameTestHelper helper) {
        pool(helper, 8, 8, 3);
        ServerPlayer diver = TestPlayers.survival(helper);
        Vec3 at = helper.absoluteVec(new Vec3(3.5, 1.2, 3.5));
        diver.moveTo(at.x, at.y, at.z);
        diver.addEffect(new MobEffectInstance(MobEffects.POISON, 600));
        diver.addEffect(new MobEffectInstance(MobEffects.HUNGER, 600));
        diver.addEffect(new MobEffectInstance(MobEffects.DIG_SLOWDOWN, 6000, 2));
        fish(helper, 2.5, 1.5, 3.5);
        fish(helper, 4.5, 1.5, 3.5);
        helper.runAtTickTime(2, () -> {
            helper.assertTrue(!TropicalFishHandler.clean(diver), "two fish do not clean yet");
            helper.assertTrue(diver.hasEffect(MobEffects.POISON), "still poisoned");
            fish(helper, 3.5, 1.5, 4.5);
        });
        helper.runAtTickTime(4, () -> {
            helper.assertTrue(TropicalFishHandler.clean(diver), "the school cleans");
            helper.assertTrue(!diver.hasEffect(MobEffects.POISON) && !diver.hasEffect(MobEffects.HUNGER), "poison and hunger gone");
            MobEffectInstance fatigue = diver.getEffect(MobEffects.DIG_SLOWDOWN);
            helper.assertTrue(fatigue != null && fatigue.getAmplifier() == 0 && fatigue.getDuration() > 5000,
                    "mining fatigue weakened to I: " + fatigue);
            helper.assertTrue(!LivingTropicalFishEntity.needsCleaning(diver), "nothing left to clean");
            helper.succeed();
        });
    }

    /** The Riff-Lotse swims ahead along a channel towards the treasure while its player follows. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 400)
    public static void reefGuideLeadsToTheTreasure(GameTestHelper helper) {
        pool(helper, 3, 15, 3);
        ServerPlayer diver = TestPlayers.survival(helper);
        Vec3 at = helper.absoluteVec(new Vec3(1.5, 1.2, 6.5));
        diver.moveTo(at.x, at.y, at.z);
        LivingTropicalFishEntity guide = fish(helper, 1.5, 1.5, 1.5);
        BlockPos treasure = helper.absolutePos(new BlockPos(1, 0, 14));
        guide.startGuiding(diver, treasure);
        helper.succeedWhen(() -> {
            double dz = treasure.getZ() + 0.5D - guide.getZ();
            helper.assertTrue(Math.abs(dz) < LivingTropicalFishEntity.ARRIVED + 1.0D, "guide still " + dz + " blocks away");
        });
    }

    /**
     * Seagrass starts the guide only when a buried treasure lies in reach: then one seagrass is eaten and the fish has a
     * target, otherwise the player keeps the seagrass (the test world decides which case happens).
     */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 100)
    public static void reefGuideEatsSeagrassOnlyWithATreasure(GameTestHelper helper) {
        pool(helper, 8, 8, 3);
        LivingTropicalFishEntity fish = fish(helper, 3.5, 1.5, 3.5);
        ServerPlayer player = TestPlayers.survival(helper);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.SEAGRASS, 4));
        helper.runAtTickTime(2, () -> {
            player.interactOn(fish, InteractionHand.MAIN_HAND);
            int left = player.getMainHandItem().getCount();
            if (fish.isGuiding()) {
                helper.assertTrue(left == 3 && fish.guideTarget() != null, "guide eats one seagrass: " + left);
            } else {
                helper.assertTrue(left == 4, "no treasure, seagrass kept: " + left);
            }
            helper.succeed();
        });
    }

    /** Killed by a player, Riff-Fische often leave a dye of their base colour. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 60)
    public static void reefFishDropTheirBaseDye(GameTestHelper helper) {
        pool(helper, 8, 8, 3);
        ServerPlayer hunter = TestPlayers.survival(helper);
        for (int i = 0; i < 30; i++) {
            LivingTropicalFishEntity fish = fish(helper, 1.5 + (i % 6), 1.5, 1.5 + (i / 6));
            fish.setLook(new TropicalFish.Variant(TropicalFish.Pattern.KOB, DyeColor.MAGENTA, DyeColor.WHITE));
            fish.hurt(helper.getLevel().damageSources().playerAttack(hunter), 50.0F);
        }
        helper.succeedWhen(() -> {
            int dyes = helper.getLevel().getEntitiesOfClass(ItemEntity.class, area(helper),
                    e -> e.getItem().is(DyeItem.byColor(DyeColor.MAGENTA))).size();
            helper.assertTrue(dyes > 0, "no magenta dye dropped");
        });
    }
}
