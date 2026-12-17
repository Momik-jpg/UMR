package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.entity.LivingOcelotEntity;
import com.Momik.usless_mobs.event.OcelotCompanion;
import com.Momik.usless_mobs.registry.ModEntities;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ExperienceOrb;
import net.minecraft.world.entity.animal.Ocelot;
import net.minecraft.world.entity.monster.Creeper;
import net.minecraft.world.entity.monster.EnderMan;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.entity.player.PlayerInteractEvent;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;

/** The recruited Living Ocelot as Core companion: trust, stay, healing, prey choice, creeper scout, kill credit. */
@GameTestHolder("usless_mobs")
@PrefixGameTestTemplate(false)
public final class OcelotCompanionGameTests {
    private OcelotCompanionGameTests() {
    }

    private static void floor(GameTestHelper helper) {
        for (int x = 0; x < 8; x++) {
            for (int z = 0; z < 8; z++) {
                helper.setBlock(x, 0, z, Blocks.STONE);
            }
        }
    }

    private static void feed(ServerPlayer player, net.minecraft.world.entity.Entity target, int times) {
        for (int i = 0; i < times; i++) {
            MinecraftForge.EVENT_BUS.post(new PlayerInteractEvent.EntityInteract(player, InteractionHand.MAIN_HAND, target));
        }
    }

    private static LivingOcelotEntity recruited(GameTestHelper helper, ServerPlayer owner, Vec3 at) {
        LivingOcelotEntity ocelot = helper.spawn(ModEntities.LIVING_OCELOT.get(), at);
        owner.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.COD, 3));
        feed(owner, ocelot, OcelotCompanion.FISH_TO_RECRUIT);
        return ocelot;
    }

    /** Recruited, it stops running from its owner and gets the companion health; a wild one still flees. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void recruitedOcelotTrustsItsOwner(GameTestHelper helper) {
        floor(helper);
        ServerPlayer owner = TestPlayers.survival(helper);
        LivingOcelotEntity wild = helper.spawn(ModEntities.LIVING_OCELOT.get(), new Vec3(6.5, 1, 6.5));
        LivingOcelotEntity ocelot = recruited(helper, owner, new Vec3(3.5, 1, 3.5));
        helper.runAtTickTime(10, () -> {
            helper.assertTrue(ocelot.isRecruited(), "three fish did not recruit the ocelot");
            helper.assertTrue(!ocelot.fleesFromPlayers(), "the recruited ocelot still flees from its owner");
            helper.assertTrue(wild.fleesFromPlayers(), "a wild ocelot no longer shies away from players");
            helper.assertTrue(Math.abs(ocelot.getMaxHealth() - LivingOcelotEntity.RECRUITED_MAX_HEALTH) < 0.01F,
                    "wrong companion health " + ocelot.getMaxHealth());
            helper.assertTrue(Math.abs(wild.getMaxHealth() - 20.0F) < 0.01F, "wrong wild health " + wild.getMaxHealth());
            helper.assertTrue(owner.getMainHandItem().isEmpty(), "recruiting should take three fish");
            helper.succeed();
        });
    }

    /** Fish heals a hurt companion; sneaking with an empty hand toggles stay / follow. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void ownerHealsAndOrdersTheOcelot(GameTestHelper helper) {
        floor(helper);
        ServerPlayer owner = TestPlayers.survival(helper);
        LivingOcelotEntity ocelot = recruited(helper, owner, new Vec3(3.5, 1, 3.5));
        ocelot.setNoAi(true);
        helper.runAtTickTime(5, () -> {
            ocelot.setHealth(10.0F);
            owner.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.SALMON, 2));
            feed(owner, ocelot, 1);
            helper.assertTrue(Math.abs(ocelot.getHealth() - 16.0F) < 0.01F, "salmon should heal 6, got " + ocelot.getHealth());
            helper.assertTrue(owner.getMainHandItem().getCount() == 1, "healing should use one salmon");

            owner.setItemInHand(InteractionHand.MAIN_HAND, ItemStack.EMPTY);
            owner.setShiftKeyDown(true);
            feed(owner, ocelot, 1);
            helper.assertTrue(ocelot.getPersistentData().getBoolean(OcelotCompanion.STAY_KEY), "sneak-click did not order stay");
            feed(owner, ocelot, 1);
            helper.assertTrue(!ocelot.getPersistentData().getBoolean(OcelotCompanion.STAY_KEY), "second sneak-click did not order follow");
            helper.succeed();
        });
    }

    /** It hunts zombies, leaves calm endermen and creepers alone, and hunts an enderman that goes for its owner. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void ocelotChoosesItsPreyCarefully(GameTestHelper helper) {
        floor(helper);
        ServerPlayer owner = TestPlayers.survival(helper);
        LivingOcelotEntity ocelot = recruited(helper, owner, new Vec3(3.5, 1, 3.5));
        Zombie zombie = helper.spawn(EntityType.ZOMBIE, new Vec3(5.5, 1, 1.5));
        EnderMan enderman = helper.spawn(EntityType.ENDERMAN, new Vec3(1.5, 1, 5.5));
        Creeper creeper = helper.spawn(EntityType.CREEPER, new Vec3(6.5, 1, 6.5));
        for (var mob : new net.minecraft.world.entity.Mob[] {ocelot, zombie, enderman, creeper}) {
            mob.setNoAi(true);
        }
        helper.runAtTickTime(5, () -> {
            helper.assertTrue(OcelotCompanion.isValidPrey(zombie, owner, ocelot), "a zombie near the owner is no prey");
            helper.assertTrue(!OcelotCompanion.isValidPrey(enderman, owner, ocelot), "a calm enderman was chosen as prey");
            helper.assertTrue(!OcelotCompanion.isValidPrey(creeper, owner, ocelot), "the ocelot would attack a creeper");
            enderman.setTarget(owner);
            helper.assertTrue(OcelotCompanion.isValidPrey(enderman, owner, ocelot), "an enderman attacking the owner is ignored");
            helper.succeed();
        });
    }

    /** A creeper near the owner glows; the warning has a cooldown. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void ocelotWarnsOfCreepers(GameTestHelper helper) {
        floor(helper);
        ServerPlayer owner = TestPlayers.survival(helper);
        LivingOcelotEntity ocelot = recruited(helper, owner, new Vec3(3.5, 1, 3.5));
        Creeper creeper = helper.spawn(EntityType.CREEPER, new Vec3(6.5, 1, 6.5));
        creeper.setNoAi(true);
        ocelot.setNoAi(true);
        helper.runAtTickTime(5, () -> {
            long now = helper.getLevel().getGameTime();
            helper.assertTrue(OcelotCompanion.warnOfCreepers(ocelot, owner, helper.getLevel(), now), "no creeper warning");
            helper.assertTrue(creeper.hasEffect(MobEffects.GLOWING), "the creeper does not glow");
            helper.assertTrue(!OcelotCompanion.warnOfCreepers(ocelot, owner, helper.getLevel(), now + 1), "the warning has no cooldown");
            helper.succeed();
        });
    }

    /** The owner's own hits pass the companion; a sneaking owner can still hit it on purpose. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void ownerCannotHurtTheOcelotByAccident(GameTestHelper helper) {
        floor(helper);
        ServerPlayer owner = TestPlayers.survival(helper);
        LivingOcelotEntity ocelot = recruited(helper, owner, new Vec3(3.5, 1, 3.5));
        ocelot.setNoAi(true);
        helper.runAtTickTime(5, () -> {
            float before = ocelot.getHealth();
            ocelot.hurt(helper.getLevel().damageSources().playerAttack(owner), 5.0F);
            helper.assertTrue(ocelot.getHealth() == before, "the owner's sweep hurt the companion");
            owner.setShiftKeyDown(true);
            ocelot.invulnerableTime = 0;
            ocelot.hurt(helper.getLevel().damageSources().playerAttack(owner), 5.0F);
            helper.assertTrue(ocelot.getHealth() < before, "a deliberate (sneaking) hit was blocked");
            helper.succeed();
        });
    }

    /** Prey killed by the companion drops experience as if the owner killed it; without the credit it drops none. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void companionKillsGiveExperience(GameTestHelper helper) {
        floor(helper);
        ServerPlayer owner = TestPlayers.survival(helper);
        LivingOcelotEntity ocelot = recruited(helper, owner, new Vec3(3.5, 1, 3.5));
        ocelot.setNoAi(true);
        Zombie zombie = helper.spawn(EntityType.ZOMBIE, new Vec3(4.5, 1, 4.5));
        zombie.setNoAi(true);
        // FakePlayers are not in the level's player list, so the owner lookup is done here and the credit applied
        helper.runAtTickTime(5, () -> {
            OcelotCompanion.creditOwner(zombie, owner);
            zombie.hurt(helper.getLevel().damageSources().mobAttack(ocelot), 100.0F);
        });
        helper.runAtTickTime(30, () -> {
            boolean orbs = !helper.getLevel().getEntitiesOfClass(ExperienceOrb.class,
                    zombie.getBoundingBox().inflate(4.0D)).isEmpty();
            helper.assertTrue(!zombie.isAlive(), "the zombie survived");
            helper.assertTrue(orbs, "a companion kill dropped no experience");
            helper.succeed();
        });
    }

    /** Kittens of two Living Ocelots are Living Ocelots. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void livingOcelotKittensStayLiving(GameTestHelper helper) {
        floor(helper);
        LivingOcelotEntity a = helper.spawn(ModEntities.LIVING_OCELOT.get(), new Vec3(2.5, 1, 2.5));
        LivingOcelotEntity b = helper.spawn(ModEntities.LIVING_OCELOT.get(), new Vec3(4.5, 1, 4.5));
        helper.runAtTickTime(2, () -> {
            Ocelot kitten = a.getBreedOffspring(helper.getLevel(), b);
            helper.assertTrue(kitten instanceof LivingOcelotEntity, "the kitten is a plain vanilla ocelot");
            helper.succeed();
        });
    }
}
