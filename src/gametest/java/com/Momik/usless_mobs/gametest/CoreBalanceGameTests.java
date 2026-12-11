package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.entity.RootedHuskEntity;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModItems;
import java.util.List;
import net.minecraft.advancements.Advancement;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.alchemy.PotionUtils;
import net.minecraft.world.item.alchemy.Potions;
import net.minecraftforge.common.brewing.BrewingRecipeRegistry;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;
import net.mysith.entity.SoulEndermite;

/**
 * The core balance pass: the Rooted Husk axe and the Soul Endermite are no longer early-game killers, living tissue
 * brews regeneration, and every UMR advancement hangs in a vanilla tab (no own tab).
 */
@GameTestHolder("usless_mobs")
@PrefixGameTestTemplate(false)
public final class CoreBalanceGameTests {
    private static final List<String> NEW_ADVANCEMENTS = List.of(
            "corrupted_silverfish", "bear_block", "all_reworked", "recruit_ocelot", "helping_allay",
            "feed_glow_squid", "eat_tentacle", "elder_mite", "nightmare_phantom",
            "caravan_llama", "panda_gift", "lava_rescue", "phase_pearl", "strider_rider_rescue",
            "lava_angler", "panda_personality", "panda_all_genes");

    private CoreBalanceGameTests() {
    }

    @GameTest(template = "umr_combat_empty")
    public static void rootedHuskAxeAndSoulEndermiteAreTamed(GameTestHelper helper) {
        RootedHuskEntity husk = ModEntities.ROOTED_HUSK.get().create(helper.getLevel());
        helper.assertTrue(husk != null, "rooted husk not created");
        // the iron axe adds +8 when equipped, so the base -1 gives a 7 damage hit (3.5 hearts) on Normal
        double base = husk.getAttributeBaseValue(Attributes.ATTACK_DAMAGE);
        double axe = Items.IRON_AXE.getDefaultAttributeModifiers(EquipmentSlot.MAINHAND).get(Attributes.ATTACK_DAMAGE)
                .stream().mapToDouble(m -> m.getAmount()).sum();
        helper.assertTrue(Math.abs(base + axe - 7.0D) < 0.01D, "rooted husk axe hit " + (base + axe));

        SoulEndermite mite = net.mysith.registry.ModEntities.SOUL_ENDERMITE.get().create(helper.getLevel());
        helper.assertTrue(mite != null, "soul endermite not created");
        helper.assertTrue(Math.abs(mite.getMaxHealth() - 24.0F) < 0.01F, "soul endermite health " + mite.getMaxHealth());
        helper.assertTrue(Math.abs(mite.getAttributeValue(Attributes.ATTACK_DAMAGE) - 5.0D) < 0.01D, "soul endermite damage");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty")
    public static void livingTissueBrewsRegeneration(GameTestHelper helper) {
        ItemStack awkward = PotionUtils.setPotion(new ItemStack(Items.POTION), Potions.AWKWARD);
        ItemStack out = BrewingRecipeRegistry.getOutput(awkward, new ItemStack(ModItems.LIVING_TISSUE.get()));
        helper.assertTrue(PotionUtils.getPotion(out) == Potions.REGENERATION, "living tissue did not brew regeneration");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty")
    public static void umrAdvancementsLiveInVanillaTabs(GameTestHelper helper) {
        var advancements = helper.getLevel().getServer().getAdvancements();
        helper.assertTrue(advancements.getAdvancement(new ResourceLocation("usless_mobs", "wilds/root")) == null,
                "the own UMR tab still exists");
        for (String id : NEW_ADVANCEMENTS) {
            Advancement advancement = advancements.getAdvancement(new ResourceLocation("usless_mobs", "wilds/" + id));
            helper.assertTrue(advancement != null, "advancement not loaded: " + id);
            Advancement root = advancement;
            while (root.getParent() != null) {
                root = root.getParent();
            }
            helper.assertTrue("minecraft".equals(root.getId().getNamespace()), id + " is not in a vanilla tab: " + root.getId());
        }
        helper.succeed();
    }

    /** A Nightmare Phantom is bigger and tougher, and beating it counts as a night of sleep. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 60)
    public static void beatingTheNightmarePhantomLetsYouRest(GameTestHelper helper) {
        net.minecraft.world.entity.monster.Phantom phantom = net.minecraft.world.entity.EntityType.PHANTOM.create(helper.getLevel());
        helper.assertTrue(phantom != null, "phantom not created");
        com.Momik.usless_mobs.event.PhantomReworkHandler.makeNightmare(phantom);
        helper.assertTrue(com.Momik.usless_mobs.event.PhantomReworkHandler.isNightmare(phantom), "nightmare flag");
        helper.assertTrue(phantom.getPhantomSize() >= 2, "nightmare size " + phantom.getPhantomSize());
        helper.assertTrue(Math.abs(phantom.getMaxHealth() - 34.0F) < 0.01F, "nightmare health " + phantom.getMaxHealth());
        net.minecraft.world.phys.Vec3 at = helper.absoluteVec(new net.minecraft.world.phys.Vec3(3.5, 3, 3.5));
        phantom.moveTo(at.x, at.y, at.z, 0.0F, 0.0F);
        phantom.setNoAi(true);
        helper.getLevel().addFreshEntity(phantom);

        net.minecraft.server.level.ServerPlayer player = TestPlayers.survival(helper);
        var restStat = net.minecraft.stats.Stats.CUSTOM.get(net.minecraft.stats.Stats.TIME_SINCE_REST);
        player.getStats().setValue(player, restStat, 7 * 24000);
        helper.runAtTickTime(5, () -> phantom.hurt(helper.getLevel().damageSources().playerAttack(player), 100.0F));
        helper.runAtTickTime(15, () -> {
            helper.assertTrue(!phantom.isAlive(), "the nightmare phantom survived");
            int rest = player.getStats().getValue(restStat);
            helper.assertTrue(rest < 24000, "still sleepless after the nightmare: " + rest);
            helper.succeed();
        });
    }
}
