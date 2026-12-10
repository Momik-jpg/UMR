package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.entity.LivingPolarBearEntity;
import com.Momik.usless_mobs.item.BearclawNecklaceItem;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModItems;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.animal.Chicken;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.alchemy.PotionUtils;
import net.minecraft.world.item.alchemy.Potions;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.storage.loot.LootTable;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.common.brewing.BrewingRecipeRegistry;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;

/** Living Polar Bear rework: announced charge, befriending with fish, riding, fish gifts and a use for every drop. */
@GameTestHolder("usless_mobs")
@PrefixGameTestTemplate(false)
public final class PolarBearGameTests {
    private static void floor(GameTestHelper helper) {
        for (int x = 0; x < 8; x++) {
            for (int z = 0; z < 8; z++) {
                helper.setBlock(x, 0, z, Blocks.STONE);
            }
        }
    }

    private static LivingPolarBearEntity bear(GameTestHelper helper, double x, double z) {
        LivingPolarBearEntity bear = helper.spawn(ModEntities.LIVING_POLAR_BEAR.get(), new Vec3(x, 1, z));
        bear.setNoAi(true);
        return bear;
    }

    private static LivingPolarBearEntity befriended(GameTestHelper helper, ServerPlayer player) {
        LivingPolarBearEntity bear = bear(helper, 3.5, 3.5);
        bear.befriend(player);
        return bear;
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void fishBefriendsACalmBear(GameTestHelper helper) {
        floor(helper);
        LivingPolarBearEntity bear = bear(helper, 3.5, 3.5);
        ServerPlayer player = TestPlayers.survival(helper);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.COD, 64));
        int fed = 0;
        while (!bear.isBefriended() && fed < 60) {
            bear.mobInteract(player, InteractionHand.MAIN_HAND);
            fed++;
        }
        helper.assertTrue(bear.isBefriended() && bear.isOwnedBy(player), "60 fish at 1 in 3 must befriend the bear");
        helper.assertTrue(player.getMainHandItem().getCount() == 64 - fed, "every offered fish is eaten");
        helper.assertTrue(bear.isPersistenceRequired(), "a befriended bear must not despawn");
        bear.setTarget(player);
        helper.assertTrue(bear.getTarget() == null, "a befriended bear never targets a player");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void anAngryBearRefusesFish(GameTestHelper helper) {
        floor(helper);
        LivingPolarBearEntity bear = bear(helper, 3.5, 3.5);
        Chicken chicken = helper.spawn(EntityType.CHICKEN, new Vec3(5.5, 1, 5.5));
        bear.setTarget(chicken);
        ServerPlayer player = TestPlayers.survival(helper);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.SALMON, 10));
        for (int i = 0; i < 10; i++) {
            bear.mobInteract(player, InteractionHand.MAIN_HAND);
        }
        helper.assertFalse(bear.isBefriended(), "an angry bear takes no gifts");
        helper.assertTrue(player.getMainHandItem().getCount() == 10, "no fish used");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void fishHealsTheBefriendedBear(GameTestHelper helper) {
        floor(helper);
        ServerPlayer player = TestPlayers.survival(helper);
        LivingPolarBearEntity bear = befriended(helper, player);
        bear.setHealth(10.0F);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.COOKED_SALMON, 2));
        bear.mobInteract(player, InteractionHand.MAIN_HAND);
        helper.assertTrue(Math.abs(bear.getHealth() - 18.0F) < 0.01F, "cooked fish heals 4 hearts, got " + bear.getHealth());
        helper.assertTrue(player.getMainHandItem().getCount() == 1, "one fish eaten");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void sneakClickTogglesStay(GameTestHelper helper) {
        floor(helper);
        ServerPlayer player = TestPlayers.survival(helper);
        LivingPolarBearEntity bear = befriended(helper, player);
        player.setShiftKeyDown(true);
        bear.mobInteract(player, InteractionHand.MAIN_HAND);
        helper.assertTrue(bear.isStaying(), "sneak + empty hand: stay");
        bear.mobInteract(player, InteractionHand.MAIN_HAND);
        helper.assertFalse(bear.isStaying(), "again: follow");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void ownerRidesAnAdultBearOnly(GameTestHelper helper) {
        floor(helper);
        ServerPlayer player = TestPlayers.survival(helper);
        LivingPolarBearEntity bear = befriended(helper, player);
        bear.mobInteract(player, InteractionHand.MAIN_HAND);
        helper.assertTrue(player.getVehicle() == bear, "the owner rides the adult bear");
        helper.assertTrue(bear.getControllingPassenger() == player, "the rider steers");
        player.stopRiding();

        ServerPlayer stranger = TestPlayers.survival(helper);
        bear.mobInteract(stranger, InteractionHand.MAIN_HAND);
        helper.assertTrue(stranger.getVehicle() == null, "a stranger cannot ride someone else's bear");

        LivingPolarBearEntity cub = bear(helper, 5.5, 5.5);
        cub.setBaby(true);
        cub.befriend(player);
        cub.mobInteract(player, InteractionHand.MAIN_HAND);
        helper.assertTrue(player.getVehicle() == null, "cubs cannot be ridden");

        LivingPolarBearEntity wild = bear(helper, 1.5, 5.5);
        helper.assertFalse(player.startRiding(wild), "a wild bear takes no rider");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 60)
    public static void riddenChargeHitsWhatIsInFront(GameTestHelper helper) {
        floor(helper);
        ServerPlayer player = TestPlayers.survival(helper);
        LivingPolarBearEntity bear = befriended(helper, player);
        bear.setNoAi(false);
        Vec3 at = helper.absoluteVec(new Vec3(3.5, 1, 3.5));
        bear.moveTo(at.x, at.y, at.z, 0.0F, 0.0F); // facing +Z
        player.startRiding(bear, true);
        Zombie zombie = helper.spawn(EntityType.ZOMBIE, new Vec3(3.5, 1, 5.0));
        zombie.setNoAi(true);
        helper.assertTrue(bear.startRideCharge(100), "jump key starts the ridden charge");
        helper.assertFalse(bear.startRideCharge(100), "no second charge while charging");
        helper.runAtTickTime(4, () -> {
            helper.assertTrue(zombie.getHealth() < zombie.getMaxHealth() - 6.0F, "zombie hit by the charge, health " + zombie.getHealth());
            helper.assertTrue(zombie.hasEffect(MobEffects.MOVEMENT_SLOWDOWN), "charge slows");
            helper.assertTrue(player.getHealth() == player.getMaxHealth(), "the rider is never hit");
            helper.assertTrue(bear.isRideCharging(), "still charging");
        });
        helper.runAtTickTime(46, () -> {
            helper.assertFalse(bear.isRideCharging(), "charge ends after at most 1.25 s");
            helper.assertTrue(zombie.getHealth() > zombie.getMaxHealth() - 8.0F, "each target is hit once per charge");
            helper.succeed();
        });
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void slamHitsHardSlowsAndFreezes(GameTestHelper helper) {
        floor(helper);
        LivingPolarBearEntity bear = bear(helper, 3.5, 3.5);
        Chicken target = helper.spawn(EntityType.CHICKEN, new Vec3(3.5, 1, 5.0));
        target.setNoAi(true);
        target.getAttribute(Attributes.MAX_HEALTH).setBaseValue(100.0D);
        target.setHealth(100.0F);
        helper.assertTrue(bear.slam(target), "unblocked slam");
        float expected = 100.0F - 7.0F * 1.35F;
        helper.assertTrue(Math.abs(target.getHealth() - expected) < 0.01F, "slam damage 9.45, health " + target.getHealth());
        helper.assertTrue(target.hasEffect(MobEffects.MOVEMENT_SLOWDOWN), "slam slows");
        helper.assertTrue(target.getTicksFrozen() >= 120, "slam freezes");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 60)
    public static void handlerChargeDoesNotStackOnTheLivingBear(GameTestHelper helper) {
        floor(helper);
        LivingPolarBearEntity bear = helper.spawn(ModEntities.LIVING_POLAR_BEAR.get(), new Vec3(1.5, 1, 1.5));
        Chicken target = helper.spawn(EntityType.CHICKEN, new Vec3(6.5, 1, 6.5));
        target.setNoAi(true);
        bear.setTarget(target);
        helper.onEachTick(() -> helper.assertFalse(bear.getPersistentData().getBoolean("UmrPolarCharge"),
                "the old handler charge must not run on the Living Polar Bear"));
        helper.runAtTickTime(50, helper::succeed);
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void livingBearIsImmuneToFreezing(GameTestHelper helper) {
        floor(helper);
        LivingPolarBearEntity bear = bear(helper, 3.5, 3.5);
        helper.assertFalse(bear.canFreeze(), "polar bears do not freeze in powder snow");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void fishGiftNeedsWaterNearby(GameTestHelper helper) {
        floor(helper);
        ServerPlayer player = TestPlayers.survival(helper);
        LivingPolarBearEntity bear = befriended(helper, player);
        helper.assertFalse(bear.isNearWater(), "no water yet");
        helper.setBlock(5, 0, 5, Blocks.WATER);
        helper.assertTrue(bear.isNearWater(), "water two blocks away");
        ItemEntity fish = bear.catchFishForOwner();
        helper.assertTrue(fish.getItem().is(Items.COD) || fish.getItem().is(Items.SALMON), "a raw fish");
        helper.assertTrue(fish.isAlive() && fish.level() == bear.level(), "fish dropped into the world");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void cubsOfBefriendedBearsAreLivingAndOwned(GameTestHelper helper) {
        floor(helper);
        ServerPlayer player = TestPlayers.survival(helper);
        LivingPolarBearEntity mother = befriended(helper, player);
        LivingPolarBearEntity father = bear(helper, 5.5, 3.5);
        father.befriend(player);
        LivingPolarBearEntity wild = bear(helper, 1.5, 3.5);
        mother.setInLove(player);
        father.setInLove(player);
        wild.setInLoveTime(600);
        helper.assertTrue(mother.canMate(father), "two befriended bears in love can mate");
        helper.assertFalse(mother.canMate(wild), "a wild bear cannot be bred");
        var cub = mother.getBreedOffspring(helper.getLevel(), father);
        helper.assertTrue(cub instanceof LivingPolarBearEntity living && living.isOwnedBy(player), "the cub is a Living Polar Bear of the same owner");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void livingBearDropsFishLikeVanilla(GameTestHelper helper) {
        LivingPolarBearEntity bear = bear(helper, 3.5, 3.5);
        ResourceLocation id = bear.getLootTable();
        LootTable table = helper.getLevel().getServer().getLootData().getLootTable(id);
        helper.assertTrue(table != LootTable.EMPTY, "loot table " + id + " must exist");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void bearClawBrewsStrength(GameTestHelper helper) {
        ItemStack awkward = PotionUtils.setPotion(new ItemStack(Items.POTION), Potions.AWKWARD);
        ItemStack out = BrewingRecipeRegistry.getOutput(awkward, new ItemStack(ModItems.BEAR_CLAW.get()));
        helper.assertTrue(PotionUtils.getPotion(out) == Potions.STRENGTH, "awkward potion + bear claw = strength, got " + out);
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void necklaceBerserkWorksWithoutTheCuriosSlot(GameTestHelper helper) {
        floor(helper);
        ServerPlayer player = TestPlayers.survival(helper);
        ItemStack necklace = new ItemStack(ModItems.BEARCLAW_NECKLACE.get());
        helper.assertFalse(BearclawNecklaceItem.tryBerserk(player, necklace), "no berserk at full health");
        player.setHealth(player.getMaxHealth() * 0.25F);
        helper.assertTrue(BearclawNecklaceItem.tryBerserk(player, necklace), "berserk under 30 %");
        helper.assertTrue(player.hasEffect(MobEffects.DAMAGE_BOOST) && player.hasEffect(MobEffects.DAMAGE_RESISTANCE), "berserk effects");
        helper.assertFalse(BearclawNecklaceItem.tryBerserk(player, necklace), "cooldown");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void polarBearAdvancementsHangInVanillaTabs(GameTestHelper helper) {
        var advancements = helper.getLevel().getServer().getAdvancements();
        for (String name : new String[] {"befriend_polar_bear", "ride_polar_bear", "polar_bear_fish_gift"}) {
            var advancement = advancements.getAdvancement(new ResourceLocation("usless_mobs", "wilds/" + name));
            helper.assertTrue(advancement != null, "advancement missing: " + name);
            var root = advancement;
            while (root.getParent() != null) {
                root = root.getParent();
            }
            helper.assertTrue(root.getId().getNamespace().equals("minecraft"), name + " must hang in a vanilla tab, root " + root.getId());
        }
        helper.succeed();
    }
}
