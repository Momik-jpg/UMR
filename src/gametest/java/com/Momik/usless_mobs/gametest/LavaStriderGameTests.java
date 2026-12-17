package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.entity.LivingStriderEntity;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModItems;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.projectile.FishingHook;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.storage.loot.LootTable;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;

import java.util.List;

/** Lava Strider: rider rescue, parking, fire-proof rider, lava fishing, item rescue overflow, drops. */
@GameTestHolder("usless_mobs")
@PrefixGameTestTemplate(false)
public final class LavaStriderGameTests {
    private LavaStriderGameTests() {}

    private static void lavaPool(GameTestHelper helper) {
        for (int x = 0; x < 6; x++) {
            for (int z = 0; z < 6; z++) {
                helper.setBlock(x, 0, z, Blocks.STONE);
                helper.setBlock(x, 1, z, Blocks.LAVA);
            }
        }
    }

    private static LivingStriderEntity saddledStrider(GameTestHelper helper) {
        LivingStriderEntity strider = helper.spawn(ModEntities.LIVING_STRIDER.get(), 2, 2, 2);
        strider.setNoAi(true);
        strider.equipSaddle(SoundSource.NEUTRAL);
        return strider;
    }

    @GameTest(template = "umr_combat_empty")
    public static void lavaStriderPullsItsFallenRiderBackIntoTheSaddle(GameTestHelper helper) {
        lavaPool(helper);
        LivingStriderEntity strider = saddledStrider(helper);
        ServerPlayer rider = TestPlayers.survival(helper);
        helper.assertTrue(rider.startRiding(strider, true), "mounted");
        rider.stopRiding();
        helper.assertTrue(strider.isParked(), "waits after the rider got off");
        Vec3 lava = helper.absoluteVec(new Vec3(4.5, 1.1, 2.5));
        rider.moveTo(lava.x, lava.y, lava.z);
        helper.assertTrue(strider.tryRescueRider(), "rescue");
        helper.assertTrue(rider.getVehicle() == strider, "back in the saddle");
        helper.assertTrue(rider.hasEffect(MobEffects.FIRE_RESISTANCE), "fire resistance after the rescue");
        rider.stopRiding();
        rider.moveTo(lava.x, lava.y, lava.z);
        helper.assertFalse(strider.tryRescueRider(), "cooldown: no second rescue right away");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty")
    public static void lavaStriderStopsWaitingWhenHurt(GameTestHelper helper) {
        lavaPool(helper);
        LivingStriderEntity strider = saddledStrider(helper);
        strider.park(LivingStriderEntity.PARK_TICKS);
        helper.assertTrue(strider.isParked(), "parked");
        strider.hurt(strider.damageSources().generic(), 1.0F);
        helper.assertFalse(strider.isParked(), "a hit ends the waiting");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty")
    public static void lavaStriderRiderIsFireProof(GameTestHelper helper) {
        lavaPool(helper);
        LivingStriderEntity strider = saddledStrider(helper);
        ServerPlayer rider = TestPlayers.vulnerable(helper);
        rider.startRiding(strider, true);
        float health = rider.getHealth();
        helper.assertFalse(rider.hurt(rider.damageSources().lava(), 4.0F), "lava damage cancelled while riding");
        helper.assertFalse(rider.hurt(rider.damageSources().onFire(), 1.0F), "burning cancelled while riding");
        helper.assertTrue(rider.getHealth() == health, "no damage taken");
        rider.stopRiding();
        helper.assertTrue(rider.hurt(rider.damageSources().onFire(), 1.0F), "on foot it burns again");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty")
    public static void lavaStriderRiderCatchesFromTheLava(GameTestHelper helper) {
        lavaPool(helper);
        LivingStriderEntity strider = saddledStrider(helper);
        ServerPlayer rider = TestPlayers.survival(helper);
        rider.startRiding(strider, true);
        rider.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.FISHING_ROD));
        FishingHook hook = new FishingHook(rider, helper.getLevel(), 0, 0);
        Vec3 lava = helper.absoluteVec(new Vec3(4.5, 1.5, 4.5));
        hook.moveTo(lava.x, lava.y, lava.z);
        helper.getLevel().addFreshEntity(hook);
        helper.assertTrue(rider.fishing == hook, "hook cast");
        helper.assertTrue(strider.reelInLava(rider, InteractionHand.MAIN_HAND).isEmpty(), "no catch without a bite");
        strider.forceLavaBite();
        List<ItemStack> loot = strider.reelInLava(rider, InteractionHand.MAIN_HAND);
        helper.assertFalse(loot.isEmpty(), "a catch");
        int caught = loot.stream().mapToInt(ItemStack::getCount).sum();
        int inInventory = 0;
        for (ItemStack stack : loot) {
            inInventory += rider.getInventory().countItem(stack.getItem());
        }
        helper.assertTrue(inInventory >= caught, "catch in the inventory");
        helper.assertTrue(rider.getMainHandItem().getDamageValue() == 1, "rod used");
        helper.assertTrue(!hook.isAlive() && rider.fishing == null, "bobber reeled in");
        helper.assertFalse(strider.isLavaBite(), "bite consumed");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty")
    public static void lavaStriderMakesOverflowItemsLavaProof(GameTestHelper helper) {
        lavaPool(helper);
        LivingStriderEntity strider = saddledStrider(helper);
        ServerPlayer rider = TestPlayers.survival(helper);
        for (int i = 0; i < rider.getInventory().items.size(); i++) {
            rider.getInventory().items.set(i, new ItemStack(Items.COBBLESTONE, 64));
        }
        Vec3 drop = helper.absoluteVec(new Vec3(4.5, 1.2, 4.5));
        ItemEntity item = new ItemEntity(helper.getLevel(), drop.x, drop.y, drop.z, new ItemStack(Items.DIAMOND, 2));
        helper.getLevel().addFreshEntity(item);
        helper.assertTrue(strider.rescueItems(rider) == 0, "no room");
        helper.assertTrue(item.isAlive() && item.isInvulnerable(), "the diamonds float lava-proof");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty")
    public static void lavaStriderDropsAndEmberFish(GameTestHelper helper) {
        LivingStriderEntity strider = helper.spawn(ModEntities.LIVING_STRIDER.get(), 2, 2, 2);
        LootTable drops = helper.getLevel().getServer().getLootData().getLootTable(strider.getLootTable());
        helper.assertTrue(drops != LootTable.EMPTY, "living_strider loot table (string, magma cream)");
        LootTable fishing = helper.getLevel().getServer().getLootData().getLootTable(LivingStriderEntity.LAVA_FISHING);
        helper.assertTrue(fishing != LootTable.EMPTY, "lava fishing table");
        ItemStack fish = new ItemStack(ModItems.EMBER_FISH.get());
        helper.assertTrue(fish.getItem().isFireResistant(), "ember fish does not burn in lava");
        helper.assertTrue(fish.getFoodProperties(null) != null && fish.getFoodProperties(null).getEffects().stream()
                .anyMatch(e -> e.getFirst().getEffect() == MobEffects.FIRE_RESISTANCE), "ember fish gives fire resistance");
        helper.succeed();
    }
}
