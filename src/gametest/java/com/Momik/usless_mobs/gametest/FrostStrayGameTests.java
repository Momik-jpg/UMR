package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.entity.FrostStrayEntity;
import com.Momik.usless_mobs.event.FrostCoreAnvilHandler;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModItems;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.alchemy.PotionUtils;
import net.minecraft.world.item.alchemy.Potions;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.item.enchantment.Enchantments;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.common.brewing.BrewingRecipeRegistry;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;

/**
 * The Frost-Stray as the common Stray replacement of UMR Core: close to vanilla health, a rare Frost Captain that
 * leads the pack, a volley that a hit shatters, weakness to fire, a frost path over water, and frost cores that are
 * worth hunting (Frost Walker on the anvil, Fire Resistance in the brewing stand, ice arrows).
 */
@GameTestHolder("usless_mobs")
@PrefixGameTestTemplate(false)
public final class FrostStrayGameTests {
    private FrostStrayGameTests() {
    }

    private static void floor(GameTestHelper helper) {
        for (int x = 0; x < 8; x++) {
            for (int z = 0; z < 8; z++) {
                helper.setBlock(x, 0, z, Blocks.STONE);
            }
        }
    }

    /** A common Frost-Stray has 26 health; a captain 48 with armor, and both survive a save and load. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void frostStrayAndCaptainStats(GameTestHelper helper) {
        floor(helper);
        FrostStrayEntity stray = helper.spawn(ModEntities.FROST_STRAY.get(), new Vec3(2.5, 1.0, 2.5));
        helper.assertTrue(stray.getMaxHealth() == 26.0F, "common Frost-Stray health 26, got " + stray.getMaxHealth());
        helper.assertTrue(!stray.isFrostCaptain() && !stray.isCrystalBreaker(), "a spawned stray is no captain");

        FrostStrayEntity captain = helper.spawn(ModEntities.FROST_STRAY.get(), new Vec3(5.5, 1.0, 5.5));
        captain.makeFrostCaptain();
        helper.assertTrue(captain.getMaxHealth() == 48.0F && captain.getHealth() == 48.0F, "captain health 48, got " + captain.getMaxHealth());
        helper.assertTrue(captain.getAttributeValue(Attributes.ARMOR) >= 4.0D, "captain armor");
        helper.assertTrue(captain.isCrystalBreaker(), "captain wears the ice plates");
        helper.assertTrue(captain.iceVolleyArrowCount() == stray.iceVolleyArrowCount() + 1, "captain volley has one more arrow");

        CompoundTag saved = captain.saveWithoutId(new CompoundTag());
        FrostStrayEntity loaded = ModEntities.FROST_STRAY.get().create(helper.getLevel());
        loaded.load(saved);
        helper.assertTrue(loaded.isFrostCaptain() && loaded.getMaxHealth() == 48.0F, "captain survives save and load");

        helper.assertTrue(FrostStrayEntity.captainChance(0.0F) == 0.03F, "captain chance 3 % on calm ground");
        helper.assertTrue(Math.abs(FrostStrayEntity.captainChance(1.0F) - 0.07F) < 1.0E-6F, "captain chance 7 % at full difficulty");
        helper.assertTrue(FrostStrayEntity.frostCoreChance(0) == 0.25F && FrostStrayEntity.frostCoreChance(5) == 0.65F,
                "frost core chance 25 % to 65 %");
        helper.succeed();
    }

    /** Fire and flame hurt a Frost-Stray half again as much. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void fireMeltsTheFrostStray(GameTestHelper helper) {
        floor(helper);
        FrostStrayEntity stray = helper.spawn(ModEntities.FROST_STRAY.get(), new Vec3(3.5, 1.0, 3.5));
        float before = stray.getHealth();
        stray.hurt(helper.getLevel().damageSources().inFire(), 4.0F);
        float lost = before - stray.getHealth();
        helper.assertTrue(Math.abs(lost - 6.0F) < 0.01F, "4 fire damage should take 6 health, took " + lost);
        helper.succeed();
    }

    /** A hit while the stray gathers its volley shatters it; the advancements of the rework are loaded. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void aHitShattersTheIceVolley(GameTestHelper helper) {
        floor(helper);
        ServerPlayer player = TestPlayers.survival(helper);
        Vec3 p = helper.absoluteVec(new Vec3(6.5, 1.0, 6.5));
        player.moveTo(p.x, p.y, p.z, 0.0F, 0.0F);
        FrostStrayEntity stray = helper.spawn(ModEntities.FROST_STRAY.get(), new Vec3(1.5, 1.0, 1.5));
        stray.beginIceVolley(player);
        helper.assertTrue(stray.isGatheringIceVolley() && stray.isIceVolleyCharging(), "volley is gathering");
        stray.hurt(helper.getLevel().damageSources().playerAttack(player), 1.0F);
        helper.assertTrue(!stray.isGatheringIceVolley() && !stray.isIceVolleyCharging(), "the hit did not shatter the volley");
        // Forge's FakePlayer keeps no advancement progress, so only check that the granted advancement exists
        for (String id : new String[] {"wilds/shatter_volley", "wilds/frost_captain", "wilds/frost_walker_boots"}) {
            helper.assertTrue(player.server.getAdvancements().getAdvancement(ResourceLocation.tryBuild("usless_mobs", id)) != null,
                    "advancement missing: " + id);
        }
        helper.succeed();
    }

    /** A player's kill of a captain drops at least two frost cores and blue ice. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void captainDropsFrostCoresAndBlueIce(GameTestHelper helper) {
        floor(helper);
        ServerPlayer player = TestPlayers.survival(helper);
        FrostStrayEntity captain = helper.spawn(ModEntities.FROST_STRAY.get(), new Vec3(3.5, 1.0, 3.5));
        captain.makeFrostCaptain();
        captain.hurt(helper.getLevel().damageSources().playerAttack(player), 1000.0F);
        helper.runAfterDelay(2, () -> {
            AABB box = new AABB(helper.absolutePos(BlockPos.ZERO)).inflate(10.0D);
            List<ItemEntity> items = helper.getLevel().getEntitiesOfClass(ItemEntity.class, box);
            int cores = items.stream().filter(i -> i.getItem().is(ModItems.FROST_CORE.get())).mapToInt(i -> i.getItem().getCount()).sum();
            boolean blueIce = items.stream().anyMatch(i -> i.getItem().is(Items.BLUE_ICE));
            helper.assertTrue(cores >= 2, "captain dropped " + cores + " frost cores");
            helper.assertTrue(blueIce, "captain dropped no blue ice");
            helper.succeed();
        });
    }

    /** Still water next to a walking Frost-Stray turns to frosted ice. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 60)
    public static void frostStrayFreezesWaterUnderfoot(GameTestHelper helper) {
        for (int x = 0; x < 8; x++) {
            for (int z = 0; z < 8; z++) {
                helper.setBlock(x, 0, z, Blocks.STONE);
                helper.setBlock(x, 1, z, Blocks.WATER);
            }
        }
        helper.setBlock(3, 1, 3, Blocks.STONE);
        FrostStrayEntity stray = helper.spawn(ModEntities.FROST_STRAY.get(), new Vec3(3.5, 2.0, 3.5));
        stray.setNoAi(false);
        helper.succeedWhen(() -> helper.assertBlockPresent(Blocks.FROSTED_ICE, new BlockPos(4, 1, 3)));
    }

    /** Boots learn Frost Walker from frost cores: 1 core for level I, 2 more for level II, never with Depth Strider. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void frostCoresTeachFrostWalkerOnTheAnvil(GameTestHelper helper) {
        ItemStack boots = new ItemStack(Items.IRON_BOOTS);
        ItemStack first = FrostCoreAnvilHandler.result(boots, new ItemStack(ModItems.FROST_CORE.get(), 1));
        helper.assertTrue(EnchantmentHelper.getItemEnchantmentLevel(Enchantments.FROST_WALKER, first) == 1, "frost walker I");
        helper.assertTrue(FrostCoreAnvilHandler.result(first, new ItemStack(ModItems.FROST_CORE.get(), 1)).isEmpty(),
                "level II needs two cores");
        ItemStack second = FrostCoreAnvilHandler.result(first, new ItemStack(ModItems.FROST_CORE.get(), 2));
        helper.assertTrue(EnchantmentHelper.getItemEnchantmentLevel(Enchantments.FROST_WALKER, second) == 2, "frost walker II");
        helper.assertTrue(FrostCoreAnvilHandler.result(second, new ItemStack(ModItems.FROST_CORE.get(), 8)).isEmpty(), "no level III");

        ItemStack strider = new ItemStack(Items.IRON_BOOTS);
        strider.enchant(Enchantments.DEPTH_STRIDER, 1);
        helper.assertTrue(FrostCoreAnvilHandler.result(strider, new ItemStack(ModItems.FROST_CORE.get(), 1)).isEmpty(),
                "depth strider blocks frost walker");
        helper.assertTrue(FrostCoreAnvilHandler.result(new ItemStack(Items.IRON_HELMET), new ItemStack(ModItems.FROST_CORE.get(), 1)).isEmpty(),
                "only boots");
        helper.succeed();
    }

    /** An awkward potion and a frost core brew Fire Resistance. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void frostCoreBrewsFireResistance(GameTestHelper helper) {
        ItemStack awkward = PotionUtils.setPotion(new ItemStack(Items.POTION), Potions.AWKWARD);
        ItemStack out = BrewingRecipeRegistry.getOutput(awkward, new ItemStack(ModItems.FROST_CORE.get()));
        helper.assertTrue(PotionUtils.getPotion(out) == Potions.FIRE_RESISTANCE, "brewed " + out);
        helper.succeed();
    }
}
