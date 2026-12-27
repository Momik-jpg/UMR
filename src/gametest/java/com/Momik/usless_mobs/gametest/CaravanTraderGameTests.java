package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.UmrEdition;
import com.Momik.usless_mobs.entity.CaravanGoods;
import com.Momik.usless_mobs.entity.CaravanTraderEntity;
import com.Momik.usless_mobs.entity.LivingLlamaEntity;
import com.Momik.usless_mobs.event.CaravanTraderReplacement;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModItems;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.animal.horse.TraderLlama;
import net.minecraft.world.entity.npc.WanderingTrader;
import net.minecraft.world.item.DyeColor;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.trading.MerchantOffer;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;

/** The Caravan Trader: takes over from the wandering trader with his llamas, buys and sells by region, rewards regulars. */
@GameTestHolder("usless_mobs")
@PrefixGameTestTemplate(false)
public final class CaravanTraderGameTests {
    private CaravanTraderGameTests() {
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_trader")
    public static void traderBuysLocalPlentyAndSellsForeignGoods(GameTestHelper helper) {
        CaravanTraderEntity trader = helper.spawn(ModEntities.CARAVAN_TRADER.get(), 2, 1, 2);
        CaravanGoods here = CaravanGoods.regionAt(helper.getLevel(), trader.blockPosition());
        var offers = trader.getOffers();
        helper.assertTrue(offers.size() == 10, "offers " + offers.size());
        helper.assertTrue(offers.get(0).getBaseCostA().is(ModItems.TRUFFLE.get())
                && offers.get(0).getResult().getCount() == CaravanGoods.TRUFFLE_PRICE, "he buys truffles");
        for (int i = 1; i <= 2; i++) {
            helper.assertTrue(here.wants(offers.get(i).getBaseCostA()) && offers.get(i).getResult().is(Items.EMERALD), "purchase " + i);
        }
        for (int i = 3; i <= 5; i++) {
            MerchantOffer offer = offers.get(i);
            boolean foreign = java.util.Arrays.stream(CaravanGoods.values()).anyMatch(region -> region != here && region.exports(offer.getResult()));
            helper.assertTrue(foreign && offer.getBaseCostA().is(Items.EMERALD), "foreign goods " + offer.getResult());
        }
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_trader")
    public static void regularCustomersPayLess(GameTestHelper helper) {
        helper.assertTrue(CaravanTraderEntity.discountPercent(4) == 0 && CaravanTraderEntity.discountPercent(5) == 5
                && CaravanTraderEntity.discountPercent(1000) == CaravanTraderEntity.MAX_PERCENT, "discount steps");
        CaravanTraderEntity trader = helper.spawn(ModEntities.CARAVAN_TRADER.get(), 2, 1, 2);
        ServerPlayer player = TestPlayers.survival(helper);
        MerchantOffer rarity = trader.getOffers().get(6);
        int full = rarity.getCostA().getCount();
        CaravanTraderEntity.setTradesOf(player, 30);
        trader.setTradingPlayer(player);
        helper.assertTrue(rarity.getCostA().getCount() == full - CaravanTraderEntity.discount(full, 30), "price " + rarity.getCostA().getCount() + " of " + full);
        trader.notifyTrade(rarity);
        helper.assertTrue(CaravanTraderEntity.tradesOf(player) == 31, "the trade counts");
        trader.setTradingPlayer(null);
        helper.assertTrue(rarity.getCostA().getCount() == full, "others pay the full price");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_trader")
    public static void replacementTakesTheLlamasAlong(GameTestHelper helper) {
        WanderingTrader old = helper.spawn(EntityType.WANDERING_TRADER, 2, 1, 2);
        TraderLlama oldLlama = helper.spawn(EntityType.TRADER_LLAMA, 4, 1, 2);
        oldLlama.setLeashedTo(old, true);
        old.setDespawnDelay(48000);
        CaravanTraderEntity trader = CaravanTraderReplacement.replace(helper.getLevel(), old);
        helper.assertTrue(trader != null && old.isRemoved() && oldLlama.isRemoved(), "the old caravan is gone");
        helper.assertTrue(trader.getDespawnDelay() == 48000, "despawn delay " + trader.getDespawnDelay());
        var llamas = helper.getLevel().getEntitiesOfClass(LivingLlamaEntity.class, trader.getBoundingBox().inflate(6.0D));
        helper.assertTrue(llamas.size() == 1 && llamas.get(0).getLeashHolder() == trader && llamas.get(0).isTraderLlama()
                && llamas.get(0).getSwag() == DyeColor.BLUE, "the llama follows the new trader");
        helper.succeed();
    }

    /** Core always swaps him by himself on his second tick. */
    @GameTest(template = "umr_combat_empty", batch = "umr_trader", timeoutTicks = 60)
    public static void coreReplacesTheWanderingTrader(GameTestHelper helper) {
        helper.spawn(EntityType.WANDERING_TRADER, 2, 1, 2);
        helper.runAtTickTime(20, () -> {
            if (!UmrEdition.COMPLETE) {
                helper.assertEntityPresent(ModEntities.CARAVAN_TRADER.get());
                helper.assertEntityNotPresent(EntityType.WANDERING_TRADER);
            }
            helper.succeed();
        });
    }
}
