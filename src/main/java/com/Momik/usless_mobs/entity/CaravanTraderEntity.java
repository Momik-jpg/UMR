package com.Momik.usless_mobs.entity;

import com.Momik.usless_mobs.event.CoreAdvancements;
import com.Momik.usless_mobs.registry.ModSounds;
import java.util.UUID;
import javax.annotation.Nullable;
import net.minecraft.ChatFormatting;
import net.minecraft.core.Direction;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.npc.VillagerTrades;
import net.minecraft.world.entity.npc.WanderingTrader;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.trading.MerchantOffer;
import net.minecraft.world.item.trading.MerchantOffers;
import net.minecraft.world.level.Level;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.util.GeckoLibUtil;

/**
 * Caravan Trader, the UMR rework of the wandering trader. He tells players nearby where he has arrived, buys what the
 * land around him yields and sells what grows far away ({@link CaravanGoods}), pays well for truffles, and gives
 * regular customers a discount that every trader of the guild honours.
 */
public class CaravanTraderEntity extends WanderingTrader implements UmrBlockbenchMob {
    public static final double CALL_RANGE = 64.0D;
    /** Trades per discount step, percent per step, and the most he takes off. */
    public static final int TRADES_PER_STEP = 5;
    public static final int PERCENT_PER_STEP = 5;
    public static final int MAX_PERCENT = 30;
    public static final String TRADES_KEY = "UmrCaravanTrades";

    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);
    private boolean announce;
    @Nullable
    private UUID greeted;

    public CaravanTraderEntity(EntityType<? extends WanderingTrader> type, Level level) {
        super(type, level);
    }

    // ------------------------------------------------------------------ goods

    /** Two of vanilla's usual goods and one rare one stay (other mods add theirs there), the rest is the caravan's. */
    @Override
    protected void updateTrades() {
        MerchantOffers offers = this.getOffers();
        VillagerTrades.ItemListing[] usual = VillagerTrades.WANDERING_TRADER_TRADES.get(1);
        VillagerTrades.ItemListing[] rare = VillagerTrades.WANDERING_TRADER_TRADES.get(2);
        CaravanGoods.addPurchases(offers, this.level(), this.blockPosition(), this.random);
        CaravanGoods.addSales(offers, this.level(), this.blockPosition(), this.random);
        if (usual != null) {
            this.addOffersFromItemListings(offers, usual, 2);
        }
        if (rare != null) {
            this.addOffersFromItemListings(offers, rare, 1);
        }
    }

    // ------------------------------------------------------------------ regular customers

    public static int tradesOf(Player player) {
        return player.getPersistentData().getCompound(Player.PERSISTED_NBT_TAG).getInt(TRADES_KEY);
    }

    public static void setTradesOf(Player player, int trades) {
        CompoundTag kept = player.getPersistentData().getCompound(Player.PERSISTED_NBT_TAG);
        kept.putInt(TRADES_KEY, trades);
        player.getPersistentData().put(Player.PERSISTED_NBT_TAG, kept);
    }

    public static int discountPercent(int trades) {
        return Math.min(MAX_PERCENT, trades / TRADES_PER_STEP * PERCENT_PER_STEP);
    }

    /** Emeralds off a price; the first step already takes one off everything that costs more than one. */
    public static int discount(int price, int percent) {
        return percent <= 0 || price <= 1 ? 0 : Math.max(1, Math.round(price * percent / 100.0F));
    }

    @Override
    public void setTradingPlayer(@Nullable Player player) {
        super.setTradingPlayer(player);
        if (this.level().isClientSide) {
            return;
        }
        int percent = player == null ? 0 : discountPercent(tradesOf(player));
        for (MerchantOffer offer : this.getOffers()) {
            offer.resetSpecialPriceDiff();
            if (percent > 0 && offer.getBaseCostA().is(Items.EMERALD)) {
                offer.addToSpecialPriceDiff(-discount(offer.getBaseCostA().getCount(), percent));
            }
        }
        if (percent > 0) {
            player.displayClientMessage(Component.translatable("message.usless_mobs.caravan_trader.discount", percent), true);
        }
    }

    @Override
    public void notifyTrade(MerchantOffer offer) {
        super.notifyTrade(offer);
        Player player = this.getTradingPlayer();
        if (player == null || this.level().isClientSide) {
            return;
        }
        int trades = tradesOf(player) + 1;
        setTradesOf(player, trades);
        this.triggerAnim(UmrBlockbenchMob.ACTION, "trade");
        if (discountPercent(trades) > 0) {
            CoreAdvancements.grant(player, CoreAdvancements.FARM_CARAVAN);
        }
    }

    // ------------------------------------------------------------------ arrival

    /** The next tick tells players nearby that he is here (set for traders that walk into the world by themselves). */
    public void announceArrival() {
        this.announce = true;
    }

    @Override
    public void aiStep() {
        super.aiStep();
        if (!(this.level() instanceof ServerLevel level) || !this.isAlive()) {
            return;
        }
        if (this.announce) {
            this.announce = false;
            this.callOut(level);
        }
        if (this.tickCount % 20 == 0 && !this.isTrading() && !this.isInvisible()) {
            Player near = level.getNearestPlayer(this, 6.0D);
            if (near != null && !near.isSpectator() && !near.getUUID().equals(this.greeted) && this.hasLineOfSight(near)) {
                this.greeted = near.getUUID();
                this.getLookControl().setLookAt(near);
                this.triggerAnim(UmrBlockbenchMob.ACTION, "greet");
            }
        }
    }

    /** Rings the bell and tells everyone in range how far away he stands, and where. Returns how many were told. */
    public int callOut(ServerLevel level) {
        this.playSound(ModSounds.CARAVAN_TRADER_BELL.get(), 3.0F, 1.0F);
        int told = 0;
        for (Player player : level.players()) {
            double distance = player.distanceTo(this);
            if (distance > CALL_RANGE) {
                continue;
            }
            Direction where = Direction.getNearest(this.getX() - player.getX(), 0.0D, this.getZ() - player.getZ());
            player.displayClientMessage(Component.translatable("message.usless_mobs.caravan_trader.arrived", (int) distance,
                    Component.translatable("message.usless_mobs.direction." + where.getName())).withStyle(ChatFormatting.GOLD), false);
            told++;
        }
        return told;
    }

    @Override
    public void startUsingItem(InteractionHand hand) {
        super.startUsingItem(hand);
        if (!this.level().isClientSide) {
            this.triggerAnim(UmrBlockbenchMob.ACTION, "drink");
        }
    }

    // ------------------------------------------------------------------ GeckoLib

    @Override
    public String umrAssetId() {
        return "caravan_trader";
    }

    @Override
    public String[] umrAbilityClips() {
        return new String[] {"greet", "trade", "drink"};
    }

    @Override
    public HeldItemAnchor umrHeldItemAnchor() {
        return HeldItemAnchor.fist("hand_left"); // the right hand never lets go of the staff
    }

    @Override
    public float umrGlowAlpha(float partialTick) {
        return this.isInvisible() ? 0.0F : 1.0F; // an invisible trader hides his lantern too
    }

    @Override
    public String umrLocomotionClip(boolean moving) {
        return !moving ? "idle" : UmrGait.groundSpeed(this, 0.0F) > 2.4D ? "run" : "walk";
    }

    /** Blocks/s that the planted feet sweep back at rate 1 (tools/blockbench/audit_ground_speed.py). */
    @Override
    public double umrClipGroundSpeed(String clip) {
        return "walk".equals(clip) ? 1.232D : "run".equals(clip) ? 3.790D : 0.0D;
    }

    @Override
    public float umrHeadLook() {
        return 0.9F;
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return this.geoCache;
    }
}
