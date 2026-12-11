package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.entity.LivingGlowSquidEntity;
import com.Momik.usless_mobs.entity.LivingOcelotEntity;
import com.Momik.usless_mobs.entity.OctopusEntity;
import com.Momik.usless_mobs.event.LivingRaidHandler;
import com.Momik.usless_mobs.registry.EditionRegister;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModItems;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.entity.living.LivingDropsEvent;
import net.minecraftforge.event.entity.player.PlayerInteractEvent;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;
import net.mysith.entity.SoulEndermite;

/**
 * The findings of the playtest guide and the combat audit: the octopus and the Living Glow Squid fight back, a
 * recruited ocelot keeps its owner, one Living Glow Squid kill rolls one glow flare, the Elder Soul Endermite has its
 * stats from NBT too and drops more, and the Living Raid counter is saved with the world.
 */
@GameTestHolder("usless_mobs")
@PrefixGameTestTemplate(false)
public final class PlaytestFindingsGameTests {
    private PlaytestFindingsGameTests() {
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

    /** Hit once, the octopus swims to its attacker and bites instead of fleeing like a squid. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 260)
    public static void octopusHuntsItsAttacker(GameTestHelper helper) {
        pool(helper);
        ServerPlayer player = TestPlayers.vulnerable(helper);
        Vec3 p = helper.absoluteVec(new Vec3(1.5, 1.2, 1.5));
        player.moveTo(p.x, p.y, p.z, 0.0F, 0.0F);
        player.getAttribute(Attributes.MAX_HEALTH).setBaseValue(200.0D);
        player.setHealth(200.0F);
        OctopusEntity octopus = helper.spawn(ModEntities.OCTOPUS.get(), new Vec3(6.5, 1.5, 6.5));
        helper.runAtTickTime(5, () -> octopus.hurt(helper.getLevel().damageSources().playerAttack(player), 1.0F));
        helper.succeedWhen(() -> helper.assertTrue(player.getHealth() < 200.0F,
                "octopus never bit its attacker, distance " + Math.sqrt(octopus.distanceToSqr(player))));
    }

    /** The Living Glow Squid's flash hurts the player who hit it. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void livingGlowSquidFlashHurtsAttacker(GameTestHelper helper) {
        pool(helper);
        ServerPlayer player = TestPlayers.vulnerable(helper);
        Vec3 p = helper.absoluteVec(new Vec3(2.5, 1.2, 2.5));
        player.moveTo(p.x, p.y, p.z, 0.0F, 0.0F);
        LivingGlowSquidEntity squid = helper.spawn(ModEntities.LIVING_GLOW_SQUID.get(), new Vec3(4.5, 1.5, 4.5));
        helper.runAtTickTime(5, () -> {
            float before = player.getHealth();
            squid.hurt(helper.getLevel().damageSources().playerAttack(player), 1.0F);
            helper.assertTrue(player.getHealth() < before, "the glow flash did not hurt the attacker");
            // the flash's blindness goes to the entities around the squid; a FakePlayer is not in the level's entity list
            helper.succeed();
        });
    }

    /** A second player cannot take over a recruited ocelot, and keeps the fish. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void recruitedOcelotKeepsItsOwner(GameTestHelper helper) {
        for (int x = 0; x < 8; x++) {
            for (int z = 0; z < 8; z++) {
                helper.setBlock(x, 0, z, Blocks.STONE);
            }
        }
        LivingOcelotEntity ocelot = helper.spawn(ModEntities.LIVING_OCELOT.get(), new Vec3(3.5, 1, 3.5));
        ocelot.setNoAi(true);
        ServerPlayer owner = TestPlayers.survival(helper);
        ServerPlayer other = TestPlayers.survival(helper);
        owner.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.COD, 4));
        other.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.SALMON, 4));
        helper.runAtTickTime(5, () -> {
            for (int i = 0; i < 3; i++) {
                MinecraftForge.EVENT_BUS.post(new PlayerInteractEvent.EntityInteract(owner, InteractionHand.MAIN_HAND, ocelot));
            }
            helper.assertTrue(owner.getUUID().equals(ownerOf(ocelot)), "the first player did not recruit the ocelot");
            PlayerInteractEvent.EntityInteract takeover =
                    new PlayerInteractEvent.EntityInteract(other, InteractionHand.MAIN_HAND, ocelot);
            MinecraftForge.EVENT_BUS.post(takeover);
            helper.assertTrue(owner.getUUID().equals(ownerOf(ocelot)), "a second player took the ocelot over");
            helper.assertTrue(takeover.isCanceled(), "the vanilla taming still ran for the second player");
            helper.assertTrue(other.getMainHandItem().getCount() == 4, "the second player's fish was eaten");
            helper.succeed();
        });
    }

    /** A wild jungle ocelot can be recruited with three fish and turns into the Living Ocelot. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void wildOcelotCanBeRecruited(GameTestHelper helper) {
        for (int x = 0; x < 8; x++) {
            for (int z = 0; z < 8; z++) {
                helper.setBlock(x, 0, z, Blocks.STONE);
            }
        }
        var wild = helper.spawn(net.minecraft.world.entity.EntityType.OCELOT, new Vec3(3.5, 1, 3.5));
        wild.setNoAi(true);
        ServerPlayer player = TestPlayers.survival(helper);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.COD, 4));
        helper.runAtTickTime(5, () -> {
            for (int i = 0; i < 2; i++) {
                MinecraftForge.EVENT_BUS.post(new PlayerInteractEvent.EntityInteract(player, InteractionHand.MAIN_HAND, wild));
            }
            helper.assertTrue(wild.isAlive() && wild.getType() == net.minecraft.world.entity.EntityType.OCELOT,
                    "two fish already recruited the wild ocelot");
            MinecraftForge.EVENT_BUS.post(new PlayerInteractEvent.EntityInteract(player, InteractionHand.MAIN_HAND, wild));
            LivingOcelotEntity living = helper.getLevel().getEntitiesOfClass(LivingOcelotEntity.class,
                    wild.getBoundingBox().inflate(2.0D)).stream().findFirst().orElse(null);
            helper.assertTrue(living != null, "the wild ocelot did not become a Living Ocelot");
            helper.assertTrue(player.getUUID().equals(ownerOf(living)), "the recruited ocelot has no owner");
            helper.assertTrue(player.getMainHandItem().getCount() == 1, "three fish should be used");
            helper.succeed();
        });
    }

    private static UUID ownerOf(LivingOcelotEntity ocelot) {
        CompoundTag data = ocelot.getPersistentData();
        return data.hasUUID("UmrOcelotOwner") ? data.getUUID("UmrOcelotOwner") : null;
    }

    /** One kill of a Living Glow Squid never gets the general glow squid flare on top of its own. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void livingGlowSquidGetsNoSecondFlareRoll(GameTestHelper helper) {
        pool(helper);
        ServerPlayer player = TestPlayers.survival(helper);
        LivingGlowSquidEntity squid = helper.spawn(ModEntities.LIVING_GLOW_SQUID.get(), new Vec3(4.5, 1.5, 4.5));
        squid.setNoAi(true);
        helper.runAtTickTime(5, () -> {
            for (int i = 0; i < 300; i++) {
                List<ItemEntity> drops = new ArrayList<>();
                MinecraftForge.EVENT_BUS.post(new LivingDropsEvent(squid,
                        helper.getLevel().damageSources().playerAttack(player), drops, 3, true));
                for (ItemEntity drop : drops) {
                    helper.assertTrue(!drop.getItem().is(ModItems.GLOW_FLARE.get()),
                            "the drop handler added a second glow flare roll");
                }
            }
            helper.succeed();
        });
    }

    /** /summon ... {Elder:1b} gives the Elder its health and damage, and an Elder always drops a soul shard. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 60)
    public static void elderSoulEndermiteFromNbt(GameTestHelper helper) {
        for (int x = 0; x < 8; x++) {
            for (int z = 0; z < 8; z++) {
                helper.setBlock(x, 0, z, Blocks.STONE);
            }
        }
        SoulEndermite mite = net.mysith.registry.ModEntities.SOUL_ENDERMITE.get().create(helper.getLevel());
        helper.assertTrue(mite != null, "soul endermite not created");
        CompoundTag tag = new CompoundTag();
        mite.saveWithoutId(tag);
        tag.remove("Health");
        tag.remove("Attributes");
        tag.putBoolean("Elder", true);
        mite.load(tag);
        Vec3 at = helper.absoluteVec(new Vec3(3.5, 1, 3.5));
        mite.moveTo(at.x, at.y, at.z, 0.0F, 0.0F);
        mite.setNoAi(true);
        helper.getLevel().addFreshEntity(mite);
        helper.assertTrue(mite.isElder(), "Elder flag not read");
        helper.assertTrue(Math.abs(mite.getMaxHealth() - 80.0F) < 0.01F, "Elder max health " + mite.getMaxHealth());
        helper.assertTrue(Math.abs(mite.getHealth() - 80.0F) < 0.01F, "Elder health " + mite.getHealth());
        helper.assertTrue(Math.abs(mite.getAttributeValue(Attributes.ATTACK_DAMAGE) - 11.0D) < 0.01D, "Elder damage");
        ServerPlayer player = TestPlayers.survival(helper);
        helper.runAtTickTime(5, () -> {
            mite.setHealth(1.0F);
            mite.hurt(helper.getLevel().damageSources().playerAttack(player), 50.0F);
        });
        helper.runAtTickTime(15, () -> {
            if (EditionRegister.has(net.mysith.registry.ModItems.SOUL_FRAGMENT)) {
                int shards = helper.getLevel().getEntitiesOfClass(ItemEntity.class, mite.getBoundingBox().inflate(4.0D),
                                item -> item.getItem().is(net.mysith.registry.ModItems.SOUL_FRAGMENT.get()))
                        .stream().mapToInt(item -> item.getItem().getCount()).sum();
                helper.assertTrue(shards >= 1, "the Elder dropped no soul shard");
            } else {
                int pearls = helper.getLevel().getEntitiesOfClass(ItemEntity.class, mite.getBoundingBox().inflate(4.0D),
                                item -> item.getItem().is(Items.ENDER_PEARL))
                        .stream().mapToInt(item -> item.getItem().getCount()).sum();
                helper.assertTrue(pearls >= 1, "the Elder dropped no ender pearl in the core edition");
            }
            helper.succeed();
        });
    }

    /** The raid counter and fade-out time go through a save and load of the world data. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void livingRaidCounterIsSaved(GameTestHelper helper) {
        UUID owner = UUID.randomUUID();
        LivingRaidHandler.RaidData data = new LivingRaidHandler.RaidData();
        data.start(owner, 6, 12345L);
        data.setRemaining(owner, 4);
        LivingRaidHandler.RaidData loaded = LivingRaidHandler.RaidData.load(data.save(new CompoundTag()));
        helper.assertTrue(loaded.isActive(owner), "raid lost on reload");
        helper.assertTrue(loaded.remaining(owner) == 4, "raid counter " + loaded.remaining(owner) + " after reload");
        helper.assertTrue(loaded.expired(12344L).isEmpty() && loaded.expired(12345L).contains(owner), "fade-out time lost");
        helper.assertTrue(loaded.stop(owner) && !loaded.isActive(owner), "raid did not stop");
        helper.succeed();
    }
}
