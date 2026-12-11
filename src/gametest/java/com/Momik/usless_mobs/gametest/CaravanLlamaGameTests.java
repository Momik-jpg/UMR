package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.entity.LivingLlamaEntity;
import com.Momik.usless_mobs.registry.ModEntities;
import java.util.List;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.animal.horse.Llama;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;

/** Caravan Llama rework: riding with a carpet, pack collecting, rider caravan, shearing, sure-footedness. */
@GameTestHolder("usless_mobs")
@PrefixGameTestTemplate(false)
public final class CaravanLlamaGameTests {
    private CaravanLlamaGameTests() {
    }

    private static LivingLlamaEntity tamedLlama(GameTestHelper helper, ServerPlayer owner, double x, double z) {
        LivingLlamaEntity llama = ModEntities.LIVING_LLAMA.get().create(helper.getLevel());
        Vec3 at = helper.absoluteVec(new Vec3(x, 1, z));
        llama.moveTo(at.x, at.y, at.z, 0.0F, 0.0F);
        llama.setNoAi(true);
        llama.setTamed(true);
        llama.setOwnerUUID(owner.getUUID());
        helper.getLevel().addFreshEntity(llama);
        return llama;
    }

    /** Only a tamed llama wearing a carpet obeys its rider; the carpet also gives 4 armour. */
    @GameTest(template = "umr_combat_empty")
    public static void caravanLlamaWithACarpetCanBeSteered(GameTestHelper helper) {
        ServerPlayer player = TestPlayers.survival(helper);
        LivingLlamaEntity llama = tamedLlama(helper, player, 2.5, 2.5);
        player.startRiding(llama, true);
        helper.assertTrue(llama.getControllingPassenger() == null, "no carpet: the llama ignores its rider");
        helper.assertTrue(llama.getAttributeValue(Attributes.ARMOR) < 0.01D, "no carpet, no armour");
        llama.getSlot(401).set(new ItemStack(Items.RED_CARPET)); // the decor (carpet) slot
        helper.assertTrue(llama.getSwag() != null, "the carpet is worn");
        helper.assertTrue(llama.getControllingPassenger() == player, "with a carpet the rider steers");
        helper.assertTrue(llama.canJump(), "a steered llama can jump");
        helper.assertTrue(Math.abs(llama.getAttributeValue(Attributes.ARMOR) - 4.0D) < 0.01D,
                "carpet armour " + llama.getAttributeValue(Attributes.ARMOR));
        player.stopRiding();
        helper.succeed();
    }

    /** A tamed llama with a chest packs items lying next to it into its chest, a bell switches it off. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 120)
    public static void caravanLlamaPacksNearbyItemsIntoItsChest(GameTestHelper helper) {
        ServerPlayer player = TestPlayers.survival(helper);
        LivingLlamaEntity llama = tamedLlama(helper, player, 2.5, 2.5);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.CHEST));
        llama.mobInteract(player, InteractionHand.MAIN_HAND); // equips the chest and grows the inventory
        helper.assertTrue(llama.hasChest(), "the chest is on");
        Vec3 drop = helper.absoluteVec(new Vec3(3.5, 1.2, 2.5));
        ItemEntity item = new ItemEntity(helper.getLevel(), drop.x, drop.y, drop.z, new ItemStack(Items.IRON_INGOT, 5));
        item.setNoPickUpDelay();
        helper.getLevel().addFreshEntity(item);
        helper.assertTrue(llama.collectNearbyItems() == 0, "a fresh drop is left alone for a moment");
        helper.runAtTickTime(LivingLlamaEntity.COLLECT_MIN_ITEM_AGE + 5, () -> {
            llama.setCollecting(false);
            helper.assertTrue(llama.collectNearbyItems() == 0, "switched off it collects nothing");
            llama.setCollecting(true);
            int taken = llama.collectNearbyItems();
            helper.assertTrue(taken == 5, "taken " + taken);
            int stored = 0;
            for (int slot = 0; slot < 3 * LivingLlamaEntity.CHEST_COLUMNS; slot++) {
                ItemStack stack = llama.getSlot(500 + slot).get(); // chest slots
                if (stack.is(Items.IRON_INGOT)) {
                    stored += stack.getCount();
                }
            }
            helper.assertTrue(stored == 5, "iron in the chest " + stored);
            helper.assertTrue(!item.isAlive(), "the item entity is gone");
            helper.succeed();
        });
    }

    /** While the owner rides one llama, the others line up behind it one after another. */
    @GameTest(template = "umr_combat_empty")
    public static void tamedLlamasLineUpBehindTheRiddenLlama(GameTestHelper helper) {
        ServerPlayer player = TestPlayers.survival(helper);
        LivingLlamaEntity lead = tamedLlama(helper, player, 1.5, 1.5);
        LivingLlamaEntity second = tamedLlama(helper, player, 3.5, 1.5);
        LivingLlamaEntity third = tamedLlama(helper, player, 5.5, 1.5);
        LivingLlamaEntity.joinRiderCaravan(second, lead);
        LivingLlamaEntity.joinRiderCaravan(third, lead);
        helper.assertTrue(second.getCaravanHead() == lead, "the second follows the lead");
        helper.assertTrue(third.getCaravanHead() == second, "the third follows the second");
        helper.assertTrue(LivingLlamaEntity.inChainOf(third, lead), "the third is in the lead's caravan");
        LivingLlamaEntity.joinRiderCaravan(third, lead);
        helper.assertTrue(third.getCaravanHead() == second, "joining twice keeps the place");
        helper.succeed();
    }

    /** Shears give wool of the coat colour; the fleece is gone until the llama eats wheat. */
    @GameTest(template = "umr_combat_empty")
    public static void caravanLlamaCanBeShornAndRegrowsWithWheat(GameTestHelper helper) {
        ServerPlayer player = TestPlayers.survival(helper);
        LivingLlamaEntity llama = tamedLlama(helper, player, 2.5, 2.5);
        llama.setVariant(Llama.Variant.BROWN);
        helper.assertTrue(llama.isShearable(new ItemStack(Items.SHEARS), helper.getLevel(), llama.blockPosition()), "shearable");
        List<ItemStack> wool = llama.onSheared(player, new ItemStack(Items.SHEARS), helper.getLevel(), llama.blockPosition(), 0);
        helper.assertTrue(wool.size() == 1 && wool.get(0).is(Items.BROWN_WOOL) && wool.get(0).getCount() >= 1, "brown wool " + wool);
        helper.assertTrue(llama.isShorn(), "shorn");
        helper.assertTrue(!llama.isShearable(new ItemStack(Items.SHEARS), helper.getLevel(), llama.blockPosition()), "not twice");
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.WHEAT, 4));
        llama.mobInteract(player, InteractionHand.MAIN_HAND);
        helper.assertTrue(!llama.isShorn(), "wheat regrows the fleece");
        helper.succeed();
    }

    /** Sure-footed: a 10-block fall costs nothing, a 14-block fall still hurts. */
    @GameTest(template = "umr_combat_empty")
    public static void caravanLlamaIsSureFooted(GameTestHelper helper) {
        ServerPlayer player = TestPlayers.survival(helper);
        LivingLlamaEntity llama = tamedLlama(helper, player, 2.5, 2.5);
        float before = llama.getHealth();
        llama.causeFallDamage(10.0F, 1.0F, helper.getLevel().damageSources().fall());
        helper.assertTrue(llama.getHealth() == before, "10 blocks hurt: " + (before - llama.getHealth()));
        llama.causeFallDamage(14.0F, 1.0F, helper.getLevel().damageSources().fall());
        helper.assertTrue(llama.getHealth() < before, "14 blocks do hurt");
        helper.succeed();
    }
}
