package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.entity.LivingBatEntity;
import com.Momik.usless_mobs.registry.LivingBatBrewing;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModItems;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.alchemy.PotionUtils;
import net.minecraft.world.item.alchemy.Potions;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.common.brewing.BrewingRecipeRegistry;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;

/**
 * The Living Bat replaces every bat in UMR Core: it is neutral, defends its colony, can be tamed with glow berries,
 * reveals monsters with its echo ping, drops guano while roosting and its wing brews Night Vision.
 */
@GameTestHolder("usless_mobs")
@PrefixGameTestTemplate(false)
public final class LivingBatGameTests {
    private LivingBatGameTests() {
    }

    private static void floor(GameTestHelper helper) {
        for (int x = 0; x < 8; x++) {
            for (int z = 0; z < 8; z++) {
                helper.setBlock(x, 0, z, Blocks.STONE);
            }
        }
    }

    private static ServerPlayer sturdyPlayer(GameTestHelper helper, double x, double z) {
        ServerPlayer player = TestPlayers.vulnerable(helper);
        Vec3 p = helper.absoluteVec(new Vec3(x, 1, z));
        player.moveTo(p.x, p.y, p.z, 0.0F, 0.0F);
        player.getAttribute(Attributes.MAX_HEALTH).setBaseValue(200.0D);
        player.setHealth(200.0F);
        return player;
    }

    private static LivingBatEntity bat(GameTestHelper helper, double x, double y, double z) {
        return helper.spawn(ModEntities.LIVING_BAT.get(), new Vec3(x, y, z));
    }

    /** Balance: a little sturdier than the vanilla bat (6), weaker than the old Living Bat (12). */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void livingBatHasBalancedHealth(GameTestHelper helper) {
        floor(helper);
        LivingBatEntity bat = bat(helper, 3.5, 2.0, 3.5);
        helper.assertTrue(bat.getMaxHealth() == (float) LivingBatEntity.MAX_HEALTH, "max health " + bat.getMaxHealth());
        helper.succeed();
    }

    /** It replaces every bat, so it must never bite a player who leaves it alone. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 120)
    public static void livingBatDoesNotBiteUnprovoked(GameTestHelper helper) {
        floor(helper);
        ServerPlayer player = sturdyPlayer(helper, 3.5, 3.5);
        LivingBatEntity bat = bat(helper, 3.5, 1.6, 3.5);
        helper.runAtTickTime(100, () -> {
            helper.assertTrue(player.getHealth() == 200.0F, "the bat bit a player who left it alone");
            helper.assertFalse(bat.isAngry(), "the bat got angry without a reason");
            helper.succeed();
        });
    }

    /** Hit it and it swoops at the attacker and bites. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 200)
    public static void livingBatBitesItsAttacker(GameTestHelper helper) {
        floor(helper);
        ServerPlayer player = sturdyPlayer(helper, 2.5, 2.5);
        LivingBatEntity bat = bat(helper, 4.5, 2.0, 4.5);
        helper.runAtTickTime(3, () -> {
            bat.hurt(helper.getLevel().damageSources().playerAttack(player), 1.0F);
            helper.assertTrue(bat.isAngry() && bat.getAngerTarget() == player, "the bat did not turn on its attacker");
        });
        helper.succeedWhen(() -> helper.assertTrue(player.getHealth() < 200.0F,
                "the angry bat never bit, distance " + Math.sqrt(bat.distanceToSqr(player))));
    }

    /** Wild bats nearby defend their colony mate. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void livingBatColonyJoinsTheFight(GameTestHelper helper) {
        floor(helper);
        ServerPlayer player = sturdyPlayer(helper, 1.5, 1.5);
        LivingBatEntity hit = bat(helper, 3.5, 2.0, 3.5);
        LivingBatEntity mate = bat(helper, 6.5, 2.0, 6.5);
        helper.runAtTickTime(3, () -> {
            hit.hurt(helper.getLevel().damageSources().playerAttack(player), 1.0F);
            helper.assertTrue(mate.isAngry() && mate.getAngerTarget() == player, "the colony did not join in");
            helper.succeed();
        });
    }

    /** Glow berries tame it (1 in 3 per berry), a tame bat stays in the world and ignores its owner's slap. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void livingBatIsTamedWithGlowBerries(GameTestHelper helper) {
        floor(helper);
        ServerPlayer player = sturdyPlayer(helper, 2.5, 2.5);
        LivingBatEntity bat = bat(helper, 3.5, 2.0, 3.5);
        bat.setNoAi(true);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.GLOW_BERRIES, 64));
        helper.runAtTickTime(3, () -> {
            int used = 0;
            while (!bat.isTame() && used < 64) {
                bat.interact(player, InteractionHand.MAIN_HAND);
                used++;
            }
            helper.assertTrue(bat.isTame() && bat.isOwnedBy(player), "64 glow berries did not tame the bat");
            helper.assertTrue(player.getMainHandItem().getCount() == 64 - used, "taming did not use the berries");
            helper.assertFalse(bat.removeWhenFarAway(200.0D), "a tame bat would despawn");
            bat.hurt(helper.getLevel().damageSources().playerAttack(player), 1.0F);
            helper.assertFalse(bat.isAngry(), "a tame bat turned on its owner");
            helper.succeed();
        });
    }

    /** A player who is not the owner cannot feed or command someone else's bat. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void livingBatIgnoresStrangers(GameTestHelper helper) {
        floor(helper);
        ServerPlayer owner = sturdyPlayer(helper, 2.5, 2.5);
        ServerPlayer stranger = sturdyPlayer(helper, 4.5, 4.5);
        LivingBatEntity bat = bat(helper, 3.5, 2.0, 3.5);
        bat.setNoAi(true);
        bat.tameFor(owner);
        bat.setHealth(2.0F);
        stranger.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.GLOW_BERRIES, 4));
        helper.runAtTickTime(3, () -> {
            bat.interact(stranger, InteractionHand.MAIN_HAND);
            helper.assertTrue(stranger.getMainHandItem().getCount() == 4, "a stranger fed someone else's bat");
            helper.assertTrue(bat.isOwnedBy(owner), "the bat changed owner");
            owner.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.SWEET_BERRIES, 2));
            bat.interact(owner, InteractionHand.MAIN_HAND);
            helper.assertTrue(bat.getHealth() > 2.0F, "the owner could not heal the bat with berries");
            helper.succeed();
        });
    }

    /** The echo ping makes every monster around the owner glow, and leaves far ones and animals alone. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void livingBatEchoRevealsMonsters(GameTestHelper helper) {
        floor(helper);
        ServerPlayer owner = sturdyPlayer(helper, 1.5, 1.5);
        LivingBatEntity bat = bat(helper, 2.5, 2.5, 2.5);
        bat.setNoAi(true);
        bat.tameFor(owner);
        Zombie zombie = helper.spawn(EntityType.ZOMBIE, new Vec3(6.5, 1, 6.5));
        zombie.setNoAi(true);
        var cow = helper.spawn(EntityType.COW, new Vec3(5.5, 1, 1.5));
        cow.setNoAi(true);
        helper.runAtTickTime(3, () -> {
            int revealed = bat.echoPing(owner);
            helper.assertTrue(revealed >= 1, "the ping revealed nothing");
            helper.assertTrue(zombie.hasEffect(MobEffects.GLOWING), "the zombie does not glow");
            helper.assertFalse(cow.hasEffect(MobEffects.GLOWING), "the ping marked an animal");
            helper.succeed();
        });
    }

    /** When a monster hurts the owner, the tame bat goes for it. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void livingBatDefendsItsOwner(GameTestHelper helper) {
        floor(helper);
        ServerPlayer owner = sturdyPlayer(helper, 1.5, 1.5);
        LivingBatEntity bat = bat(helper, 2.5, 2.5, 2.5);
        bat.tameFor(owner);
        Zombie zombie = helper.spawn(EntityType.ZOMBIE, new Vec3(4.5, 1, 4.5));
        zombie.setNoAi(true);
        helper.runAtTickTime(3, () -> owner.hurt(helper.getLevel().damageSources().mobAttack(zombie), 1.0F));
        helper.succeedWhen(() -> helper.assertTrue(bat.isAngry() && bat.getAngerTarget() == zombie,
                "the tame bat did not defend its owner"));
    }

    /** The owner and the follow mode survive saving. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void livingBatOwnerIsSaved(GameTestHelper helper) {
        floor(helper);
        ServerPlayer owner = sturdyPlayer(helper, 1.5, 1.5);
        LivingBatEntity bat = bat(helper, 2.5, 2.5, 2.5);
        bat.setNoAi(true);
        bat.tameFor(owner);
        owner.setItemInHand(InteractionHand.MAIN_HAND, ItemStack.EMPTY);
        owner.setShiftKeyDown(true);
        bat.interact(owner, InteractionHand.MAIN_HAND);
        helper.assertFalse(bat.isFollowing(), "sneak + empty hand did not set the bat free");
        CompoundTag tag = bat.saveWithoutId(new CompoundTag());
        LivingBatEntity copy = bat(helper, 5.5, 2.5, 5.5);
        copy.load(tag);
        helper.assertTrue(owner.getUUID().equals(copy.getOwnerId()), "the owner was not saved");
        helper.assertFalse(copy.isFollowing(), "the follow mode was not saved");
        helper.assertFalse(copy.removeWhenFarAway(200.0D), "a loaded tame bat would despawn");
        helper.succeed();
    }

    /** A roosting bat drops guano (bone meal) or a seed. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void livingBatDropsGuano(GameTestHelper helper) {
        floor(helper);
        LivingBatEntity bat = bat(helper, 3.5, 2.5, 3.5);
        bat.setNoAi(true);
        helper.runAtTickTime(3, () -> {
            bat.dropGuano();
            ItemEntity drop = helper.getLevel().getEntitiesOfClass(ItemEntity.class, bat.getBoundingBox().inflate(2.0D))
                    .stream().findFirst().orElse(null);
            helper.assertTrue(drop != null, "no guano");
            ItemStack stack = drop.getItem();
            helper.assertTrue(stack.is(Items.BONE_MEAL) || stack.is(Items.WHEAT_SEEDS) || stack.is(Items.MELON_SEEDS)
                    || stack.is(Items.PUMPKIN_SEEDS) || stack.is(Items.GLOW_BERRIES), "unexpected guano " + stack);
            helper.succeed();
        });
    }

    /** A bat wing brews an Awkward Potion into Night Vision. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void batWingBrewsNightVision(GameTestHelper helper) {
        ItemStack out = BrewingRecipeRegistry.getOutput(LivingBatBrewing.potion(Potions.AWKWARD),
                new ItemStack(ModItems.BAT_WING.get()));
        helper.assertTrue(PotionUtils.getPotion(out) == Potions.NIGHT_VISION, "bat wing brews " + out);
        helper.succeed();
    }
}
