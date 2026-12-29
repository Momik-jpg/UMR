package com.Momik.usless_mobs.entity;

import com.Momik.usless_mobs.registry.ModItems;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.util.RandomSource;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.trading.MerchantOffer;
import net.minecraft.world.item.trading.MerchantOffers;
import net.minecraft.world.level.ItemLike;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.biome.Biome;
import net.minecraftforge.common.Tags;
import net.minecraft.tags.BiomeTags;

/**
 * What the Caravan Trader deals in. Every region has goods it exports and things its people have in plenty: the trader
 * buys the plenty of the region he stands in and sells the exports of the others.
 */
public enum CaravanGoods {
    DRY(new Sale[] {sale(Items.CACTUS, 2, 1), sale(Items.RED_SAND, 8, 1), sale(Items.TERRACOTTA, 8, 1), sale(Items.ACACIA_SAPLING, 1, 2)},
            new Buy[] {buy(Items.CACTUS, 16), buy(Items.SAND, 32), buy(Items.RABBIT_HIDE, 4), buy(Items.DEAD_BUSH, 4)}),
    COLD(new Sale[] {sale(Items.BLUE_ICE, 1, 3), sale(Items.PACKED_ICE, 3, 1), sale(Items.SWEET_BERRIES, 6, 1), sale(Items.SPRUCE_SAPLING, 1, 2), sale(Items.POWDER_SNOW_BUCKET, 1, 4)},
            new Buy[] {buy(Items.SNOWBALL, 16), buy(Items.SWEET_BERRIES, 12), buy(Items.SPRUCE_LOG, 16)}),
    JUNGLE(new Sale[] {sale(Items.COCOA_BEANS, 3, 1), sale(Items.BAMBOO, 6, 1), sale(Items.JUNGLE_SAPLING, 1, 2), sale(Items.MELON_SEEDS, 2, 1)},
            new Buy[] {buy(Items.BAMBOO, 32), buy(Items.COCOA_BEANS, 12), buy(Items.MELON_SLICE, 16)}),
    SWAMP(new Sale[] {sale(Items.SLIME_BALL, 1, 2), sale(Items.LILY_PAD, 3, 1), sale(Items.MANGROVE_PROPAGULE, 1, 2), sale(Items.CLAY_BALL, 6, 1)},
            new Buy[] {buy(Items.LILY_PAD, 8), buy(Items.VINE, 12), buy(Items.CLAY_BALL, 16)}),
    COAST(new Sale[] {sale(Items.NAUTILUS_SHELL, 1, 4), sale(Items.SEA_PICKLE, 2, 1), sale(Items.PRISMARINE_CRYSTALS, 2, 2), sale(Items.GLOW_INK_SAC, 2, 1)},
            new Buy[] {buy(Items.KELP, 24), buy(Items.COD, 10), buy(Items.INK_SAC, 6)}),
    HEARTLAND(new Sale[] {sale(Items.HONEYCOMB, 2, 1), sale(Items.CHERRY_SAPLING, 1, 2), sale(Items.MOSS_BLOCK, 3, 1), sale(Items.APPLE, 4, 1)},
            new Buy[] {buy(Items.APPLE, 8), buy(Items.WHEAT, 18), buy(Items.RED_MUSHROOM, 8), buy(Items.EGG, 12)});

    /** One of these is always in the pack: hard to come by, wherever you live. */
    private static final Sale[] RARITIES = {sale(Items.BELL, 1, 8), sale(Items.SADDLE, 1, 6), sale(Items.NAME_TAG, 1, 8), sale(Items.SPYGLASS, 1, 4), sale(Items.LEAD, 2, 1)};
    public static final int TRUFFLE_PRICE = 2;

    private final Sale[] sales;
    private final Buy[] buys;

    CaravanGoods(Sale[] sales, Buy[] buys) {
        this.sales = sales;
        this.buys = buys;
    }

    private record Sale(ItemLike item, int count, int emeralds) {
        MerchantOffer offer() {
            return new MerchantOffer(new ItemStack(Items.EMERALD, this.emeralds), new ItemStack(this.item, this.count), 8, 1, 0.05F);
        }
    }

    private record Buy(ItemLike item, int count) {
        MerchantOffer offer() {
            return new MerchantOffer(new ItemStack(this.item, this.count), new ItemStack(Items.EMERALD), 8, 1, 0.05F);
        }
    }

    private static Sale sale(ItemLike item, int count, int emeralds) {
        return new Sale(item, count, emeralds);
    }

    private static Buy buy(ItemLike item, int count) {
        return new Buy(item, count);
    }

    public static CaravanGoods regionAt(Level level, BlockPos pos) {
        Holder<Biome> biome = level.getBiome(pos);
        if (biome.is(BiomeTags.IS_OCEAN) || biome.is(BiomeTags.IS_DEEP_OCEAN) || biome.is(BiomeTags.IS_BEACH)) {
            return COAST;
        }
        if (biome.is(Tags.Biomes.IS_SWAMP)) {
            return SWAMP;
        }
        if (biome.is(BiomeTags.IS_JUNGLE)) {
            return JUNGLE;
        }
        float temperature = biome.value().getBaseTemperature();
        return temperature <= 0.3F ? COLD : temperature >= 1.2F ? DRY : HEARTLAND;
    }

    /** Truffles everywhere, and two things people here have too much of. */
    static void addPurchases(MerchantOffers offers, Level level, BlockPos pos, RandomSource random) {
        offers.add(new MerchantOffer(new ItemStack(ModItems.TRUFFLE.get()), new ItemStack(Items.EMERALD, TRUFFLE_PRICE), 6, 2, 0.05F));
        for (Buy buy : pick(regionAt(level, pos).buys, 2, random)) {
            offers.add(buy.offer());
        }
    }

    /** Exports of three other regions and one rarity. */
    static void addSales(MerchantOffers offers, Level level, BlockPos pos, RandomSource random) {
        CaravanGoods here = regionAt(level, pos);
        CaravanGoods[] elsewhere = java.util.Arrays.stream(values()).filter(region -> region != here).toArray(CaravanGoods[]::new);
        for (CaravanGoods region : pick(elsewhere, 3, random)) {
            offers.add(pick(region.sales, 1, random).get(0).offer());
        }
        offers.add(pick(RARITIES, 1, random).get(0).offer());
    }

    /** Whether this region exports the item (tests). */
    public boolean exports(ItemStack stack) {
        return java.util.Arrays.stream(this.sales).anyMatch(sale -> stack.is(sale.item().asItem()) && stack.getCount() == sale.count());
    }

    /** Whether the trader buys the item in this region (tests). */
    public boolean wants(ItemStack stack) {
        return java.util.Arrays.stream(this.buys).anyMatch(buy -> stack.is(buy.item().asItem()));
    }

    private static <T> List<T> pick(T[] from, int count, RandomSource random) {
        List<T> pool = new ArrayList<>(List.of(from));
        List<T> out = new ArrayList<>(count);
        while (out.size() < count && !pool.isEmpty()) {
            out.add(pool.remove(random.nextInt(pool.size())));
        }
        return out;
    }
}
