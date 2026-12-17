package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.entity.LivingSquidEntity;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModItems;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.monster.Drowned;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;

/**
 * The Living Squid as a diving companion: raw fish befriends it and comes back as ink, it never hurts a player on
 * its own, it blinds a monster hunting its friend, hides a badly hurt friend, and its pressurized ink jets you
 * forward under water.
 */
@GameTestHolder("usless_mobs")
@PrefixGameTestTemplate(false)
public final class LivingSquidGameTests {
    private LivingSquidGameTests() {
    }

    private static void pool(GameTestHelper helper) {
        for (int x = 0; x < 8; x++) {
            for (int z = 0; z < 8; z++) {
                helper.setBlock(x, 0, z, Blocks.STONE);
                for (int y = 1; y <= 3; y++) {
                    helper.setBlock(x, y, z, Blocks.WATER);
                }
            }
        }
    }

    private static ServerPlayer diver(GameTestHelper helper, boolean vulnerable, double x, double z) {
        ServerPlayer player = vulnerable ? TestPlayers.vulnerable(helper) : TestPlayers.survival(helper);
        Vec3 p = helper.absoluteVec(new Vec3(x, 1.2, z));
        player.moveTo(p.x, p.y, p.z, 0.0F, 0.0F);
        player.baseTick(); // a FakePlayer is never ticked: this sets its in-water state
        return player;
    }

    /** Raw cod befriends a wild squid, makes it persistent and is eaten; a second player cannot take it over. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void codBefriendsAndKeepsOwner(GameTestHelper helper) {
        pool(helper);
        LivingSquidEntity squid = helper.spawn(ModEntities.LIVING_SQUID.get(), new Vec3(4.5, 1.5, 4.5));
        ServerPlayer owner = diver(helper, false, 2.5, 2.5);
        ServerPlayer other = diver(helper, false, 6.5, 6.5);
        owner.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.COD, 3));
        other.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.SALMON, 3));
        helper.runAtTickTime(3, () -> {
            helper.assertTrue(!squid.isBefriended(), "a fresh squid already has a friend");
            InteractionResult result = squid.mobInteract(owner, InteractionHand.MAIN_HAND);
            helper.assertTrue(result.consumesAction(), "feeding cod was not accepted");
            helper.assertTrue(squid.isOwnedBy(owner), "the squid did not bond with the feeder");
            helper.assertTrue(squid.isPersistenceRequired(), "a befriended squid can still despawn");
            helper.assertTrue(owner.getMainHandItem().getCount() == 2, "one cod should be eaten");
            helper.assertTrue(squid.isDigesting(), "the cod is not being digested");

            squid.mobInteract(other, InteractionHand.MAIN_HAND);
            helper.assertTrue(squid.isOwnedBy(owner), "a second player took the squid over");
            helper.assertTrue(other.getMainHandItem().getCount() == 3, "the second player's fish was eaten");

            squid.mobInteract(owner, InteractionHand.MAIN_HAND);
            helper.assertTrue(owner.getMainHandItem().getCount() == 2, "a full squid ate another fish");
            helper.succeed();
        });
    }

    /** A fed fish comes back as ink after the digestion time. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = LivingSquidEntity.DIGEST_TICKS + 80)
    public static void fedFishBecomesInk(GameTestHelper helper) {
        pool(helper);
        LivingSquidEntity squid = helper.spawn(ModEntities.LIVING_SQUID.get(), new Vec3(4.5, 1.5, 4.5));
        ServerPlayer owner = diver(helper, false, 2.5, 2.5);
        owner.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.COD, 1));
        helper.runAtTickTime(3, () -> squid.mobInteract(owner, InteractionHand.MAIN_HAND));
        helper.runAtTickTime(LivingSquidEntity.DIGEST_TICKS - 40, () -> helper.assertTrue(squid.isDigesting(),
                "the cod was digested too early"));
        helper.succeedWhen(() -> {
            AABB area = squid.getBoundingBox().inflate(12.0D);
            boolean ink = !helper.getLevel().getEntitiesOfClass(ItemEntity.class, area,
                    item -> item.getItem().is(Items.INK_SAC)).isEmpty();
            helper.assertTrue(ink && !squid.isDigesting(), "no ink sac came back from the cod");
        });
    }

    /** Unlike the old rework, a Living Squid never hurts or blinds a player who just swims next to it. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 140)
    public static void neverHurtsANearbySwimmer(GameTestHelper helper) {
        pool(helper);
        ServerPlayer player = diver(helper, true, 3.5, 3.5);
        LivingSquidEntity squid = helper.spawn(ModEntities.LIVING_SQUID.get(), new Vec3(4.0, 1.5, 4.0));
        squid.setNoAi(true);
        helper.runAtTickTime(120, () -> {
            helper.assertTrue(player.getHealth() == player.getMaxHealth(), "the squid hurt a swimmer");
            helper.assertTrue(!player.hasEffect(MobEffects.BLINDNESS), "the squid blinded a swimmer");
            helper.succeed();
        });
    }

    /** A drowned hunting the squid's friend under water is blinded, slowed and loses its target. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void inkGuardBlindsAHunter(GameTestHelper helper) {
        pool(helper);
        ServerPlayer owner = diver(helper, false, 2.5, 2.5);
        owner.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.COD, 1));
        LivingSquidEntity squid = helper.spawn(ModEntities.LIVING_SQUID.get(), new Vec3(3.5, 1.5, 3.5));
        Drowned drowned = helper.spawn(EntityType.DROWNED, new Vec3(6.5, 1.0, 6.5));
        helper.runAtTickTime(3, () -> {
            squid.mobInteract(owner, InteractionHand.MAIN_HAND);
            drowned.setTarget(owner);
            squid.tickCompanion(owner, true);
            helper.assertTrue(drowned.hasEffect(MobEffects.BLINDNESS), "the hunter was not blinded");
            helper.assertTrue(drowned.hasEffect(MobEffects.MOVEMENT_SLOWDOWN), "the hunter was not slowed");
            helper.assertTrue(drowned.getTarget() != owner, "the hunter kept its target");

            // the guard has a cooldown
            Drowned second = helper.spawn(EntityType.DROWNED, new Vec3(1.5, 1.0, 6.5));
            second.setTarget(owner);
            squid.tickCompanion(owner, true);
            helper.assertTrue(!second.hasEffect(MobEffects.BLINDNESS), "the ink guard has no cooldown");
            helper.succeed();
        });
    }

    /** A wild squid (no friend) does not guard anybody. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void wildSquidDoesNotGuard(GameTestHelper helper) {
        pool(helper);
        ServerPlayer player = diver(helper, false, 2.5, 2.5);
        LivingSquidEntity squid = helper.spawn(ModEntities.LIVING_SQUID.get(), new Vec3(3.5, 1.5, 3.5));
        Drowned drowned = helper.spawn(EntityType.DROWNED, new Vec3(6.5, 1.0, 6.5));
        helper.runAtTickTime(3, () -> {
            drowned.setTarget(player);
            squid.tickCompanion(player, true);
            helper.assertTrue(!drowned.hasEffect(MobEffects.BLINDNESS), "a wild squid guarded a stranger");
            helper.succeed();
        });
    }

    /** A hit that leaves the friend at low health hides them: invisibility, dolphin's grace, attacker blinded. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void rescueCloudHidesAHurtFriend(GameTestHelper helper) {
        pool(helper);
        ServerPlayer owner = diver(helper, true, 2.5, 2.5);
        owner.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.COD, 1));
        LivingSquidEntity squid = helper.spawn(ModEntities.LIVING_SQUID.get(), new Vec3(3.5, 1.5, 3.5));
        Drowned drowned = helper.spawn(EntityType.DROWNED, new Vec3(5.5, 1.0, 5.5));
        helper.runAtTickTime(3, () -> {
            squid.mobInteract(owner, InteractionHand.MAIN_HAND);
            squid.tickCompanion(owner, false);
            helper.assertTrue(!owner.hasEffect(MobEffects.INVISIBILITY), "rescued a friend who was not hurt");

            owner.setHealth(7.0F); // a 3-damage hit leaves at most 4.5 on every difficulty above peaceful
            drowned.setTarget(owner);
            owner.hurt(helper.getLevel().damageSources().mobAttack(drowned), 3.0F);
            squid.tickCompanion(owner, false);
            helper.assertTrue(owner.hasEffect(MobEffects.INVISIBILITY), "the low friend was not hidden");
            helper.assertTrue(owner.hasEffect(MobEffects.DOLPHINS_GRACE), "the low friend got no swim boost");
            helper.assertTrue(drowned.hasEffect(MobEffects.BLINDNESS), "the attacker was not blinded");
            helper.succeed();
        });
    }

    /** Hitting the squid blinds the attacker, but not its own friend. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = LivingSquidEntity.INK_BURST_COOLDOWN + 40)
    public static void inkBurstSparesTheFriend(GameTestHelper helper) {
        pool(helper);
        ServerPlayer owner = diver(helper, true, 2.5, 2.5);
        ServerPlayer stranger = diver(helper, true, 5.5, 5.5);
        owner.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.COD, 1));
        LivingSquidEntity squid = helper.spawn(ModEntities.LIVING_SQUID.get(), new Vec3(3.5, 1.5, 3.5));
        squid.getAttribute(Attributes.MAX_HEALTH).setBaseValue(100.0D);
        squid.setHealth(100.0F);
        helper.runAtTickTime(3, () -> {
            squid.mobInteract(owner, InteractionHand.MAIN_HAND);
            squid.hurt(helper.getLevel().damageSources().playerAttack(owner), 1.0F);
            helper.assertTrue(!owner.hasEffect(MobEffects.BLINDNESS), "the squid inked its own friend");
        });
        helper.runAtTickTime(3 + LivingSquidEntity.INK_BURST_COOLDOWN + 2, () -> {
            squid.invulnerableTime = 0;
            squid.hurt(helper.getLevel().damageSources().playerAttack(stranger), 1.0F);
            helper.assertTrue(stranger.hasEffect(MobEffects.BLINDNESS), "the attacker was not blinded");
            helper.succeed();
        });
    }

    /** Pressurized ink used under water dashes the player forward and gives dolphin's grace. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void pressurizedInkJetsUnderWater(GameTestHelper helper) {
        pool(helper);
        ServerPlayer player = diver(helper, false, 2.5, 2.5);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(ModItems.PRESSURIZED_INK_SAC.get(), 2));
        helper.runAtTickTime(3, () -> {
            helper.assertTrue(player.isInWaterOrBubble(), "test setup: the player is not in water");
            player.setDeltaMovement(Vec3.ZERO);
            player.getMainHandItem().use(helper.getLevel(), player, InteractionHand.MAIN_HAND);
            helper.assertTrue(player.getDeltaMovement().length() > 1.0D, "no jet under water");
            helper.assertTrue(player.hasEffect(MobEffects.DOLPHINS_GRACE), "no dolphin's grace from the jet");
            helper.assertTrue(player.getMainHandItem().getCount() == 1, "one sac should be used");
            helper.succeed();
        });
    }
}
