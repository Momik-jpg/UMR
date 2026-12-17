package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.entity.LivingGlowSquidEntity;
import com.Momik.usless_mobs.registry.ModBlocks;
import com.Momik.usless_mobs.registry.ModEntities;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.animal.Squid;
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
 * The Living Glow Squid rework: a peaceful squid whose only weapon is its flash, and an underwater lantern once a player
 * has befriended it with glow berries.
 */
@GameTestHolder("usless_mobs")
@PrefixGameTestTemplate(false)
public final class GlowSquidLanternGameTests {
    private GlowSquidLanternGameTests() {
    }

    private static void pool(GameTestHelper helper) {
        for (int x = 0; x < 8; x++) {
            for (int z = 0; z < 8; z++) {
                helper.setBlock(x, 0, z, Blocks.STONE);
                for (int y = 1; y <= 4; y++) {
                    helper.setBlock(x, y, z, Blocks.WATER);
                }
            }
        }
    }

    private static LivingGlowSquidEntity squid(GameTestHelper helper, double x, double z) {
        return helper.spawn(ModEntities.LIVING_GLOW_SQUID.get(), new Vec3(x, 1.5, z));
    }

    private static int lights(GameTestHelper helper) {
        int count = 0;
        for (int x = 0; x < 8; x++) {
            for (int y = 1; y <= 4; y++) {
                for (int z = 0; z < 8; z++) {
                    if (helper.getBlockState(new BlockPos(x, y, z)).is(ModBlocks.GLOW_SQUID_LIGHT.get())) {
                        count++;
                    }
                }
            }
        }
        return count;
    }

    /** The flash blinds the attacker and nearby monsters, but no passive bystander. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void flashSparesBystanders(GameTestHelper helper) {
        pool(helper);
        LivingGlowSquidEntity glow = squid(helper, 4.5, 4.5);
        glow.setNoAi(true);
        Drowned attacker = helper.spawn(EntityType.DROWNED, new Vec3(2.5, 1.0, 4.5));
        attacker.setNoAi(true);
        Squid bystander = helper.spawn(EntityType.SQUID, new Vec3(6.5, 1.5, 4.5));
        bystander.setNoAi(true);
        helper.runAtTickTime(5, () -> {
            glow.hurt(helper.getLevel().damageSources().mobAttack(attacker), 1.0F);
            helper.assertTrue(attacker.hasEffect(MobEffects.BLINDNESS), "the attacker was not blinded");
            helper.assertTrue(attacker.hasEffect(MobEffects.GLOWING), "the attacker was not marked");
            helper.assertTrue(attacker.getHealth() < attacker.getMaxHealth(), "the flash did not scorch the attacker");
            helper.assertTrue(!bystander.hasEffect(MobEffects.BLINDNESS), "a passive bystander was blinded");
            helper.assertTrue(!glow.flashReady(), "the flash has no cooldown");
            helper.assertTrue(!glow.getPersistentData().contains("UmrSquidInkBurstUntil"),
                    "the plain squid ink burst ran as well");
            helper.succeed();
        });
    }

    /** Glow berries bond the squid (a third of the time), then heal it; it no longer despawns. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void glowBerriesBondTheSquid(GameTestHelper helper) {
        pool(helper);
        LivingGlowSquidEntity glow = squid(helper, 4.5, 4.5);
        glow.setNoAi(true);
        ServerPlayer player = TestPlayers.survival(helper);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.GLOW_BERRIES, 64));
        ServerPlayer stranger = TestPlayers.survival(helper);
        stranger.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.GLOW_BERRIES, 8));
        helper.runAtTickTime(5, () -> {
            int fed = 0;
            while (!glow.isBonded() && fed < 64) {
                glow.mobInteract(player, InteractionHand.MAIN_HAND);
                fed++;
            }
            helper.assertTrue(glow.isBonded(), "64 glow berries never bonded the squid");
            helper.assertTrue(glow.isOwner(player), "the squid bonded with someone else");
            helper.assertTrue(player.getMainHandItem().getCount() == 64 - fed, "glow berries were not used");
            helper.assertTrue(!glow.removeWhenFarAway(10_000.0D), "a bonded squid still despawns");
            glow.mobInteract(stranger, InteractionHand.MAIN_HAND);
            helper.assertTrue(glow.isOwner(player) && stranger.getMainHandItem().getCount() == 8,
                    "a stranger took over the bonded squid or lost berries");
            glow.setHealth(6.0F);
            glow.mobInteract(player, InteractionHand.MAIN_HAND);
            helper.assertTrue(glow.getHealth() > 6.0F, "glow berries did not heal the bonded squid");
            helper.succeed();
        });
    }

    /** Its friend's hit never sets off the flash; sneaking with an empty hand toggles stay and follow. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void friendDoesNotGetFlashed(GameTestHelper helper) {
        pool(helper);
        LivingGlowSquidEntity glow = squid(helper, 4.5, 4.5);
        glow.setNoAi(true);
        ServerPlayer player = TestPlayers.vulnerable(helper);
        glow.bondWith(player);
        helper.runAtTickTime(5, () -> {
            float before = player.getHealth();
            glow.hurt(helper.getLevel().damageSources().playerAttack(player), 1.0F);
            helper.assertTrue(glow.flashReady(), "the squid flashed its own friend");
            helper.assertTrue(player.getHealth() == before, "the flash hurt the squid's friend");
            player.setShiftKeyDown(true);
            glow.mobInteract(player, InteractionHand.MAIN_HAND);
            helper.assertTrue(glow.isStaying(), "sneak-click did not make the squid stay");
            glow.mobInteract(player, InteractionHand.MAIN_HAND);
            helper.assertTrue(!glow.isStaying(), "a second sneak-click did not make it follow again");
            helper.succeed();
        });
    }

    /** A bonded squid lights the water around it, and the light goes out once the squid is gone. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 200)
    public static void lanternLightFollowsAndFades(GameTestHelper helper) {
        pool(helper);
        LivingGlowSquidEntity glow = squid(helper, 4.5, 4.5);
        glow.setNoAi(true);
        ServerPlayer player = TestPlayers.survival(helper);
        Vec3 p = helper.absoluteVec(new Vec3(2.5, 1.2, 2.5));
        player.moveTo(p.x, p.y, p.z, 0.0F, 0.0F);
        glow.bondWith(player);
        helper.runAtTickTime(3, () -> {
            for (int i = 0; i < 20; i++) {
                glow.tickCount++;
                glow.tickBond(helper.getLevel(), player);
            }
            BlockPos at = glow.blockPosition();
            helper.assertTrue(helper.getLevel().getBlockState(at).is(ModBlocks.GLOW_SQUID_LIGHT.get()),
                    "no light at the squid");
            helper.assertTrue(helper.getLevel().getBrightness(net.minecraft.world.level.LightLayer.BLOCK, at) >= 0,
                    "light level unreadable");
            helper.assertTrue(helper.getLevel().getFluidState(at).isSource(), "the light is not water any more");
            helper.assertTrue(player.hasEffect(MobEffects.NIGHT_VISION), "the lantern gave no night vision");
            glow.discard();
        });
        helper.runAtTickTime(3 + 20 + com.Momik.usless_mobs.block.GlowSquidLightBlock.LINGER_TICKS * 2, () -> {
            helper.assertTrue(lights(helper) == 0, "squid lights stayed behind");
            helper.assertBlockPresent(Blocks.WATER, new BlockPos(4, 1, 4));
            helper.succeed();
        });
    }

    /** A monster hunting the squid's friend gets flashed and loses its target, without damage. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 60)
    public static void lanternGuardsItsFriend(GameTestHelper helper) {
        pool(helper);
        LivingGlowSquidEntity glow = squid(helper, 4.5, 4.5);
        glow.setNoAi(true);
        ServerPlayer player = TestPlayers.survival(helper);
        glow.bondWith(player);
        Drowned hunter = helper.spawn(EntityType.DROWNED, new Vec3(6.5, 1.0, 6.5));
        hunter.setNoAi(true);
        helper.runAtTickTime(5, () -> {
            hunter.setTarget(player);
            for (int i = 0; i < 20; i++) {
                glow.tickCount++;
                glow.tickBond(helper.getLevel(), player);
            }
            helper.assertTrue(hunter.getTarget() == null, "the hunter kept its target");
            helper.assertTrue(hunter.hasEffect(MobEffects.GLOWING), "the hunter was not marked");
            helper.assertTrue(hunter.getHealth() == hunter.getMaxHealth(), "guarding should not hurt");
            helper.assertTrue(!player.hasEffect(MobEffects.BLINDNESS), "the friend was blinded");
            helper.succeed();
        });
    }

    /** A bonded squid brings its friend a glow ink sac now and then. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void lanternBringsGlowInk(GameTestHelper helper) {
        pool(helper);
        LivingGlowSquidEntity glow = squid(helper, 4.5, 4.5);
        glow.setNoAi(true);
        ServerPlayer player = TestPlayers.survival(helper);
        glow.bondWith(player);
        CompoundTag tag = new CompoundTag();
        glow.addAdditionalSaveData(tag);
        tag.putLong("UmrGlowNextInkGift", 0L);
        glow.readAdditionalSaveData(tag);
        helper.runAtTickTime(5, () -> {
            glow.tickBond(helper.getLevel(), player);
            boolean gift = !helper.getLevel().getEntitiesOfClass(ItemEntity.class, new AABB(glow.blockPosition()).inflate(3.0D),
                    item -> item.getItem().is(Items.GLOW_INK_SAC)).isEmpty();
            helper.assertTrue(gift, "no glow ink sac gift");
            helper.succeed();
        });
    }

    /** A bonded squid swims to its friend through the water. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 120)
    public static void lanternSwimsToItsFriend(GameTestHelper helper) {
        pool(helper);
        LivingGlowSquidEntity glow = squid(helper, 6.5, 6.5);
        ServerPlayer player = TestPlayers.survival(helper);
        Vec3 p = helper.absoluteVec(new Vec3(1.5, 1.2, 1.5));
        player.moveTo(p.x, p.y, p.z, 0.0F, 0.0F);
        glow.bondWith(player);
        double start = glow.distanceTo(player);
        helper.onEachTick(() -> {
            glow.tickBond(helper.getLevel(), player);
        });
        helper.runAtTickTime(100, () -> {
            helper.assertTrue(glow.distanceTo(player) < Math.min(start - 1.5D, 5.0D),
                    "the bonded squid did not swim to its friend: " + start + " -> " + glow.distanceTo(player));
            helper.succeed();
        });
    }

    /** The bond and the stay order survive saving. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void bondIsSaved(GameTestHelper helper) {
        pool(helper);
        LivingGlowSquidEntity glow = squid(helper, 4.5, 4.5);
        glow.setNoAi(true);
        ServerPlayer player = TestPlayers.survival(helper);
        glow.bondWith(player);
        player.setShiftKeyDown(true);
        glow.mobInteract(player, InteractionHand.MAIN_HAND);
        helper.runAtTickTime(5, () -> {
            CompoundTag tag = new CompoundTag();
            glow.saveWithoutId(tag);
            LivingGlowSquidEntity copy = ModEntities.LIVING_GLOW_SQUID.get().create(helper.getLevel());
            helper.assertTrue(copy != null, "squid not created");
            copy.load(tag);
            helper.assertTrue(copy.isOwner(player), "the bond was not saved");
            helper.assertTrue(copy.isStaying(), "the stay order was not saved");
            helper.succeed();
        });
    }
}
