package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.entity.HelpingAllayEntity;
import com.Momik.usless_mobs.event.HelpingAllayAdvancements;
import com.Momik.usless_mobs.event.HelpingSoulHandler;
import com.Momik.usless_mobs.item.HelpingSoulItem;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModItems;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.animal.allay.Allay;
import net.minecraft.world.entity.monster.Creeper;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.entity.player.PlayerInteractEvent;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;

/**
 * The Helping Allay as Core's allay: a wild one bonds with a Helping Amethyst, gives its Helping Soul once, refuses a
 * second player, caps its song at 20 minutes, shields with a cooldown instead of permanent buffs, warns about creepers,
 * does not stack with a second allay, and the Helping Soul reveals every hostile around.
 */
@GameTestHolder("usless_mobs")
@PrefixGameTestTemplate(false)
public final class HelpingAllayGameTests {
    private HelpingAllayGameTests() {
    }

    private static void floor(GameTestHelper helper) {
        for (int x = 0; x < 8; x++) {
            for (int z = 0; z < 8; z++) {
                helper.setBlock(x, 0, z, Blocks.STONE);
            }
        }
    }

    private static int count(ServerPlayer player, net.minecraft.world.item.Item item) {
        int n = 0;
        for (ItemStack stack : player.getInventory().items) {
            if (stack.is(item)) {
                n += stack.getCount();
            }
        }
        return n;
    }

    private static HelpingAllayEntity bound(GameTestHelper helper, ServerPlayer owner, Vec3 at) {
        HelpingAllayEntity allay = helper.spawn(ModEntities.HELPING_ALLAY.get(), at);
        allay.bind(owner.getUUID(), helper.getLevel().getGameTime() + HelpingAllayEntity.BOND_TICKS);
        return allay;
    }

    /** A vanilla allay still becomes a Helping Allay through the interact event, and the player gets a Helping Soul. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void vanillaAllayBecomesHelpingAllay(GameTestHelper helper) {
        floor(helper);
        ServerPlayer player = TestPlayers.survival(helper);
        Allay allay = helper.spawn(EntityType.ALLAY, new Vec3(3.5, 2.0, 3.5));
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(ModItems.HELPING_AMETHYST.get(), 2));
        helper.runAtTickTime(5, () -> {
            MinecraftForge.EVENT_BUS.post(new PlayerInteractEvent.EntityInteract(player, InteractionHand.MAIN_HAND, allay));
            HelpingAllayEntity helping = helper.getLevel().getEntitiesOfClass(HelpingAllayEntity.class,
                    allay.getBoundingBox().inflate(2.0D)).stream().findFirst().orElse(null);
            helper.assertTrue(helping != null, "the allay did not become a Helping Allay");
            helper.assertTrue(helping.isSupporting(helper.getLevel().getGameTime()), "the new Helping Allay is not bonded");
            helper.assertTrue(player.getMainHandItem().getCount() == 1, "one amethyst should be used");
            helper.assertTrue(count(player, ModItems.HELPING_SOUL.get()) == 1, "no Helping Soul given");
            helper.succeed();
        });
    }

    /**
     * Core replaces the allay with the Helping Allay, so a wild (unbound) Helping Allay must take the amethyst too.
     * Bonding the same allay again after its song ran out gives no second Helping Soul.
     */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void wildHelpingAllayBondsAndRewardsOnce(GameTestHelper helper) {
        floor(helper);
        ServerLevel level = helper.getLevel();
        ServerPlayer player = TestPlayers.survival(helper);
        HelpingAllayEntity allay = helper.spawn(ModEntities.HELPING_ALLAY.get(), new Vec3(3.5, 2.0, 3.5));
        helper.runAtTickTime(5, () -> {
            helper.assertFalse(allay.isSupporting(level.getGameTime()), "a wild Helping Allay should start unbound");
            ItemStack flare = new ItemStack(ModItems.GLOW_FLARE.get());
            helper.assertFalse(HelpingSoulHandler.feedHelpingAllay(level, allay, player, flare, false),
                    "a Glow Flare must not start a bond");
            ItemStack amethyst = new ItemStack(ModItems.HELPING_AMETHYST.get(), 2);
            helper.assertTrue(HelpingSoulHandler.feedHelpingAllay(level, allay, player, amethyst, true),
                    "the wild Helping Allay refused the amethyst");
            helper.assertTrue(allay.ownerId().filter(player.getUUID()::equals).isPresent(), "wrong owner");
            helper.assertTrue(count(player, ModItems.HELPING_SOUL.get()) == 1, "no Helping Soul on the first bond");
            // let the song run out, then bond again
            allay.extendSupport(player.getUUID(), level.getGameTime() - HelpingAllayEntity.MAX_SUPPORT_TICKS * 2, 1L);
            helper.assertFalse(allay.isSupporting(level.getGameTime()), "the song should have run out");
            helper.assertTrue(HelpingSoulHandler.feedHelpingAllay(level, allay, player, amethyst, true),
                    "an expired Helping Allay refused a new amethyst");
            helper.assertTrue(count(player, ModItems.HELPING_SOUL.get()) == 1, "the same allay gave a second Helping Soul");
            helper.succeed();
        });
    }

    /** One player's allay does not switch to another player while it still sings. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void boundAllayRefusesOtherPlayer(GameTestHelper helper) {
        floor(helper);
        ServerLevel level = helper.getLevel();
        ServerPlayer owner = TestPlayers.survival(helper);
        ServerPlayer other = TestPlayers.survival(helper);
        HelpingAllayEntity allay = bound(helper, owner, new Vec3(3.5, 2.0, 3.5));
        helper.runAtTickTime(5, () -> {
            ItemStack amethyst = new ItemStack(ModItems.HELPING_AMETHYST.get(), 1);
            helper.assertFalse(HelpingSoulHandler.feedHelpingAllay(level, allay, other, amethyst, true),
                    "a second player took the allay over");
            helper.assertTrue(amethyst.getCount() == 1, "the refused amethyst was used up");
            helper.assertTrue(allay.ownerId().filter(owner.getUUID()::equals).isPresent(), "the owner changed");
            helper.succeed();
        });
    }

    /** Glow Flares top the song up, but never past 20 minutes. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void flaresCapAtTwentyMinutes(GameTestHelper helper) {
        floor(helper);
        ServerLevel level = helper.getLevel();
        ServerPlayer owner = TestPlayers.survival(helper);
        HelpingAllayEntity allay = bound(helper, owner, new Vec3(3.5, 2.0, 3.5));
        helper.runAtTickTime(5, () -> {
            ItemStack flares = new ItemStack(ModItems.GLOW_FLARE.get(), 16);
            for (int i = 0; i < 6; i++) {
                HelpingSoulHandler.feedHelpingAllay(level, allay, owner, flares, false);
            }
            long now = level.getGameTime();
            helper.assertTrue(allay.remainingSupport(now) <= HelpingAllayEntity.MAX_SUPPORT_TICKS,
                    "the song is longer than the cap: " + allay.remainingSupport(now));
            helper.assertTrue(allay.remainingSupport(now) >= HelpingAllayEntity.MAX_SUPPORT_TICKS - 20L,
                    "the flares did not fill the song up");
            // 8 min + 3 flares (15 min) reach the cap; the rest are refused and kept
            helper.assertTrue(flares.getCount() == 13, "flares used: " + (16 - flares.getCount()));
            helper.succeed();
        });
    }

    /**
     * A monster hunting the owner glows and the owner gets one short Absorption shield, then a 30 s cooldown. No more
     * permanent Resistance or Weakness on every monster.
     */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 200)
    public static void shieldHasCooldownAndNoWeakness(GameTestHelper helper) {
        floor(helper);
        ServerLevel level = helper.getLevel();
        ServerPlayer owner = TestPlayers.survival(helper);
        HelpingAllayEntity allay = bound(helper, owner, new Vec3(2.5, 2.0, 2.5));
        allay.setNoAi(true);
        Zombie zombie = helper.spawn(EntityType.ZOMBIE, new Vec3(5.5, 1.0, 5.5));
        zombie.setNoAi(true);
        zombie.setTarget(owner);
        helper.onEachTick(() -> allay.supportTick(level, owner, level.getGameTime()));
        helper.runAtTickTime(100, () -> {
            helper.assertTrue(zombie.hasEffect(MobEffects.GLOWING), "the hunting zombie was not revealed");
            helper.assertFalse(zombie.hasEffect(MobEffects.WEAKNESS), "the allay still weakens monsters");
            helper.assertFalse(owner.hasEffect(MobEffects.DAMAGE_RESISTANCE), "the allay still gives Resistance");
            helper.assertTrue(owner.hasEffect(MobEffects.ABSORPTION), "no Absorption shield");
            helper.assertTrue(allay.shieldCooldown() > HelpingAllayEntity.SHIELD_COOLDOWN - 160,
                    "the shield has no cooldown: " + allay.shieldCooldown());
            helper.succeed();
        });
    }

    /** A hissing creeper next to the owner: the allay marks it and gives the owner a burst of speed. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 60)
    public static void allayWarnsAboutHissingCreeper(GameTestHelper helper) {
        floor(helper);
        ServerLevel level = helper.getLevel();
        ServerPlayer owner = TestPlayers.survival(helper);
        HelpingAllayEntity allay = bound(helper, owner, new Vec3(2.5, 2.0, 2.5));
        allay.setNoAi(true);
        Creeper creeper = helper.spawn(EntityType.CREEPER, new Vec3(4.5, 1.0, 4.5));
        creeper.setNoAi(true);
        creeper.setSwellDir(1);
        helper.onEachTick(() -> allay.supportTick(level, owner, level.getGameTime()));
        helper.succeedWhen(() -> {
            helper.assertTrue(owner.hasEffect(MobEffects.MOVEMENT_SPEED), "no speed burst for the owner");
            helper.assertTrue(creeper.hasEffect(MobEffects.GLOWING), "the hissing creeper was not marked");
        });
    }

    /** Two Helping Allays on one player: only the nearer one supports, so buffs and heals do not stack. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void secondAllayDoesNotStack(GameTestHelper helper) {
        floor(helper);
        ServerLevel level = helper.getLevel();
        ServerPlayer owner = TestPlayers.survival(helper);
        HelpingAllayEntity near = bound(helper, owner, new Vec3(2.0, 2.0, 1.5));
        HelpingAllayEntity far = bound(helper, owner, new Vec3(6.5, 2.0, 6.5));
        near.setNoAi(true);
        far.setNoAi(true);
        helper.runAtTickTime(5, () -> {
            helper.assertTrue(near.isLeadHelper(level, owner), "the nearer allay should lead");
            helper.assertFalse(far.isLeadHelper(level, owner), "the farther allay should stand back");
            helper.succeed();
        });
    }

    /** The Helping Soul makes every hostile in range glow and calls the user's Helping Allays back. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void helpingSoulRevealsAndCallsAllays(GameTestHelper helper) {
        floor(helper);
        ServerLevel level = helper.getLevel();
        ServerPlayer owner = TestPlayers.survival(helper);
        Zombie zombie = helper.spawn(EntityType.ZOMBIE, new Vec3(6.5, 1.0, 6.5));
        zombie.setNoAi(true);
        HelpingAllayEntity allay = bound(helper, owner, new Vec3(6.5, 3.0, 1.5));
        allay.setNoAi(true);
        helper.runAtTickTime(5, () -> {
            int revealed = HelpingSoulItem.soulSight(level, owner);
            helper.assertTrue(revealed >= 1, "nothing was revealed");
            helper.assertTrue(zombie.hasEffect(MobEffects.GLOWING), "the zombie does not glow");
            helper.assertTrue(allay.distanceToSqr(owner) < 4.0D, "the Helping Allay was not called back");
            helper.succeed();
        });
    }

    /** The three Helping Allay advancements load and hang in the vanilla Husbandry tab. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void advancementsLoadInHusbandry(GameTestHelper helper) {
        for (String id : new String[] {HelpingAllayAdvancements.CREEPER_WARNING, HelpingAllayAdvancements.SOUL_SIGHT,
                HelpingAllayAdvancements.LONG_SONG}) {
            net.minecraft.advancements.Advancement adv = helper.getLevel().getServer().getAdvancements()
                    .getAdvancement(net.minecraft.resources.ResourceLocation.tryBuild("usless_mobs", id));
            helper.assertTrue(adv != null, "advancement missing: " + id);
            helper.assertTrue(adv.getParent() != null
                    && "minecraft:husbandry/allay_deliver_item_to_player".equals(adv.getParent().getId().toString()),
                    "not in the Husbandry tab: " + id);
        }
        helper.succeed();
    }
}
