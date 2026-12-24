package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.entity.BlueSlimeEntity;
import com.Momik.usless_mobs.entity.CelestialSlimeEntity;
import com.Momik.usless_mobs.entity.KingSlimeEntity;
import com.Momik.usless_mobs.entity.LivingBossEntity;
import com.Momik.usless_mobs.entity.WitchBossEntity;
import com.Momik.usless_mobs.registry.ModEntities;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.animal.Pig;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;
import net.mysith.entity.VoidReaperEntity;
import net.mysith.silverfish.CorruptedSilverfishQueenEntity;

/**
 * The rules every boss fight of UMR Complete keeps: a warned attack hits whoever stays and spares whoever steps out
 * of its mark, a change of phase cannot be skipped, /kill always works, and a fight nobody continues begins again.
 * The prey is a pig that does not move: a boss attacks its current target, whatever it is.
 */
@GameTestHolder("usless_mobs")
@PrefixGameTestTemplate(false)
public final class BossFightGameTests {
    private static final String ARENA = "umr_combat_empty";
    private static final String BATCH = "umr_boss_fights";
    private static final float PREY_HEALTH = 400.0F;

    private static <T extends Mob> T boss(GameTestHelper helper, EntityType<T> type, double x, double z) {
        for (int bx = 0; bx < 8; bx++) for (int bz = 0; bz < 8; bz++) helper.setBlock(bx, 0, bz, Blocks.STONE);
        return helper.spawn(type, new Vec3(x, 1, z));
    }

    private static Pig prey(GameTestHelper helper, Mob boss, double x, double z) {
        Pig pig = helper.spawn(EntityType.PIG, new Vec3(x, 1, z));
        pig.setNoAi(true);
        pig.getAttribute(Attributes.MAX_HEALTH).setBaseValue(PREY_HEALTH);
        pig.setHealth(PREY_HEALTH);
        boss.setTarget(pig);
        return pig;
    }

    private static boolean unhurt(LivingEntity prey) {
        return prey.getHealth() >= PREY_HEALTH;
    }

    // ---------------------------------------------------------------- Void Reaper
    @GameTest(template = ARENA, batch = BATCH, timeoutTicks = 60)
    public static void reaperCleaveHitsWhoStaysInFront(GameTestHelper helper) {
        VoidReaperEntity reaper = boss(helper, net.mysith.registry.ModEntities.VOID_REAPER.get(), 3.5, 2.0);
        Pig pig = prey(helper, reaper, 3.5, 5.0);
        reaper.startAttack(VoidReaperEntity.Attack.CLEAVE);
        helper.runAfterDelay(VoidReaperEntity.CLEAVE_HIT_TICK - 4, () -> helper.assertTrue(unhurt(pig), "the cleave hits before its warning is over"));
        helper.runAfterDelay(VoidReaperEntity.CLEAVE_HIT_TICK + 2, () -> {
            helper.assertFalse(unhurt(pig), "the cleave must hit prey three blocks in front");
            helper.succeed();
        });
    }

    @GameTest(template = ARENA, batch = BATCH, timeoutTicks = 60)
    public static void reaperCleaveMissesWhoStepsBehind(GameTestHelper helper) {
        VoidReaperEntity reaper = boss(helper, net.mysith.registry.ModEntities.VOID_REAPER.get(), 3.5, 3.5);
        Pig pig = prey(helper, reaper, 3.5, 6.0);
        reaper.startAttack(VoidReaperEntity.Attack.CLEAVE);
        helper.runAfterDelay(VoidReaperEntity.CLEAVE_HIT_TICK - 3, () -> {
            Vec3 behind = helper.absoluteVec(new Vec3(3.5, 1, 1.0));
            pig.teleportTo(behind.x, behind.y, behind.z);
        });
        helper.runAfterDelay(VoidReaperEntity.CLEAVE_HIT_TICK + 2, () -> {
            helper.assertTrue(unhurt(pig), "whoever steps behind the reaper is out of the cleave");
            helper.succeed();
        });
    }

    @GameTest(template = ARENA, batch = BATCH, timeoutTicks = 80)
    public static void reaperChangeOfPhaseCannotBeSkipped(GameTestHelper helper) {
        VoidReaperEntity reaper = boss(helper, net.mysith.registry.ModEntities.VOID_REAPER.get(), 3.5, 3.5);
        reaper.setHealth(reaper.getMaxHealth() * 0.3F);
        helper.runAfterDelay(4, () -> {
            helper.assertTrue(reaper.currentAttack() == VoidReaperEntity.Attack.PHASE, "phase 2 comes first, running " + reaper.currentAttack());
            float before = reaper.getHealth();
            reaper.hurt(reaper.damageSources().generic(), 500.0F);
            helper.assertTrue(reaper.isAlive() && reaper.getHealth() == before, "no damage during the change of phase");
            helper.assertTrue(reaper.phase() == 2, "one phase at a time, got " + reaper.phase());
            reaper.kill();
            helper.assertFalse(reaper.isAlive(), "/kill works at any time");
            helper.succeed();
        });
    }

    @GameTest(template = ARENA, batch = BATCH, timeoutTicks = 320)
    public static void abandonedWitchStartsOver(GameTestHelper helper) {
        WitchBossEntity witch = boss(helper, ModEntities.WITCH_BOSS.get(), 3.5, 3.5);
        CompoundTag tag = new CompoundTag();
        witch.addAdditionalSaveData(tag);
        tag.putInt("UmrWitchPhase", 3);
        tag.putFloat("Health", witch.getMaxHealth() * 0.95F);
        witch.readAdditionalSaveData(tag);
        helper.assertTrue(witch.phase() == 3, "the phase is saved, got " + witch.phase());
        helper.succeedWhen(() -> {
            helper.assertTrue(witch.getHealth() == witch.getMaxHealth(), "she heals while nobody fights her");
            helper.assertTrue(witch.phase() == 1, "and begins again, phase " + witch.phase());
        });
    }

    /** Its dodge used to end on whatever ground lies below, two hundred blocks down from a tower. */
    @GameTest(template = ARENA, batch = BATCH, timeoutTicks = 20)
    public static void celestialSlimeNeverBlinksOffItsTower(GameTestHelper helper) {
        for (int x = 2; x < 6; x++) {
            for (int z = 2; z < 6; z++) {
                helper.setBlock(x, 24, z, Blocks.STONE);
            }
        }
        CelestialSlimeEntity slime = boss(helper, ModEntities.CELESTIAL_SLIME.get(), 3.5, 3.5);
        Vec3 top = helper.absoluteVec(new Vec3(3.5, 25, 3.5));
        slime.teleportTo(top.x, top.y, top.z);
        for (int i = 0; i < 60; i++) {
            slime.setHealth(slime.getMaxHealth());
            slime.invulnerableTime = 0;
            slime.hurt(helper.getLevel().damageSources().generic(), 1.0F);
            helper.assertTrue(slime.getY() >= top.y - 0.01, "it blinked " + (top.y - slime.getY()) + " blocks down");
        }
        slime.discard();
        helper.succeed();
    }

    @GameTest(template = ARENA, batch = BATCH, timeoutTicks = 320)
    public static void abandonedReaperStartsOver(GameTestHelper helper) {
        VoidReaperEntity reaper = boss(helper, net.mysith.registry.ModEntities.VOID_REAPER.get(), 3.5, 3.5);
        CompoundTag tag = new CompoundTag();
        reaper.addAdditionalSaveData(tag);
        tag.putInt("ReaperPhase", 3);
        tag.putFloat("Health", reaper.getMaxHealth() * 0.95F);
        reaper.readAdditionalSaveData(tag);
        helper.assertTrue(reaper.phase() == 3, "the phase is saved, got " + reaper.phase());
        helper.succeedWhen(() -> {
            helper.assertTrue(reaper.getHealth() == reaper.getMaxHealth(), "it heals while nobody fights it");
            helper.assertTrue(reaper.phase() == 1, "and begins again, phase " + reaper.phase());
        });
    }

    // ---------------------------------------------------------------- Living Boss
    @GameTest(template = ARENA, batch = BATCH, timeoutTicks = 80)
    public static void rootWaveSparesTheGreenCorridor(GameTestHelper helper) {
        LivingBossEntity warden = boss(helper, ModEntities.LIVING_BOSS.get(), 3.5, 3.5);
        Pig pig = prey(helper, warden, 3.5, 6.5);
        warden.startAttack(LivingBossEntity.Attack.ROOT_WAVE);
        stand(pig, warden.position(), warden.safeCorridorAngle());
        helper.runAfterDelay(LivingBossEntity.ROOT_WAVE_WARMUP_TICKS + 2, () -> {
            helper.assertTrue(unhurt(pig), "the green corridor is safe");
            helper.succeed();
        });
    }

    @GameTest(template = ARENA, batch = BATCH, timeoutTicks = 80)
    public static void rootWaveHitsOutsideTheCorridor(GameTestHelper helper) {
        LivingBossEntity warden = boss(helper, ModEntities.LIVING_BOSS.get(), 3.5, 3.5);
        Pig pig = prey(helper, warden, 3.5, 6.5);
        warden.startAttack(LivingBossEntity.Attack.ROOT_WAVE);
        stand(pig, warden.position(), warden.safeCorridorAngle() + Math.PI);
        helper.runAfterDelay(LivingBossEntity.ROOT_WAVE_WARMUP_TICKS + 2, () -> {
            helper.assertFalse(unhurt(pig), "the roots hit everybody outside the corridor");
            helper.succeed();
        });
    }

    private static void stand(Pig pig, Vec3 centre, double angle) {
        pig.setNoGravity(true);
        pig.teleportTo(centre.x + Math.cos(angle) * 3.2D, centre.y, centre.z + Math.sin(angle) * 3.2D);
    }

    @GameTest(template = ARENA, batch = BATCH, timeoutTicks = 100)
    public static void chargeIntoAWallStunsTheWarden(GameTestHelper helper) {
        LivingBossEntity warden = boss(helper, ModEntities.LIVING_BOSS.get(), 3.5, 1.5);
        for (int x = 0; x < 8; x++) for (int y = 1; y < 5; y++) helper.setBlock(x, y, 7, Blocks.OBSIDIAN);
        Pig pig = prey(helper, warden, 3.5, 5.5);
        warden.startAttack(LivingBossEntity.Attack.CHARGE);
        helper.runAfterDelay(LivingBossEntity.CHARGE_WARMUP_TICKS - 2, () -> helper.assertTrue(unhurt(pig), "the lane is marked before the charge"));
        helper.succeedWhen(() -> {
            helper.assertFalse(unhurt(pig), "whoever stays in the lane is rammed");
            helper.assertTrue(warden.currentAttack() == LivingBossEntity.Attack.STAGGER, "the wall stuns it, running " + warden.currentAttack());
        });
    }

    // ---------------------------------------------------------------- Silberfisch-Königin
    @GameTest(template = ARENA, batch = BATCH, timeoutTicks = 100)
    public static void burrowedQueenIsOutOfReachAndBreaksOutUnderHerPrey(GameTestHelper helper) {
        CorruptedSilverfishQueenEntity queen = boss(helper, ModEntities.CORRUPTED_SILVERFISH_QUEEN.get(), 2.0, 2.0);
        Pig pig = prey(helper, queen, 5.5, 5.5);
        queen.startAttack(CorruptedSilverfishQueenEntity.Attack.BURROW);
        helper.runAfterDelay(CorruptedSilverfishQueenEntity.BURROW_HIDDEN_TICK + 4, () ->
                helper.assertFalse(queen.hurt(queen.damageSources().generic(), 5.0F), "nothing reaches her below ground"));
        helper.runAfterDelay(CorruptedSilverfishQueenEntity.BURROW_HIT_TICK - 3, () -> helper.assertTrue(unhurt(pig), "the ring warns first"));
        helper.runAfterDelay(CorruptedSilverfishQueenEntity.BURROW_HIT_TICK + 3, () -> {
            helper.assertFalse(unhurt(pig), "she breaks out under prey that stays in the ring");
            helper.succeed();
        });
    }

    @GameTest(template = ARENA, batch = BATCH, timeoutTicks = 100)
    public static void queenThatMissesLiesDazed(GameTestHelper helper) {
        CorruptedSilverfishQueenEntity queen = boss(helper, ModEntities.CORRUPTED_SILVERFISH_QUEEN.get(), 2.0, 2.0);
        Pig pig = prey(helper, queen, 5.5, 5.5);
        queen.startAttack(CorruptedSilverfishQueenEntity.Attack.BURROW);
        helper.runAfterDelay(CorruptedSilverfishQueenEntity.BURROW_LOCK_TICK + 4, () -> {
            Vec3 away = helper.absoluteVec(new Vec3(1.0, 1, 1.0));
            pig.teleportTo(away.x, away.y, away.z);
        });
        helper.succeedWhen(() -> {
            helper.assertTrue(queen.currentAttack() == CorruptedSilverfishQueenEntity.Attack.STAGGER, "running " + queen.currentAttack());
            helper.assertTrue(unhurt(pig), "whoever leaves the ring is not hit");
        });
    }

    @GameTest(template = ARENA, batch = BATCH, timeoutTicks = 80)
    public static void queenLosesHerShellAtHalfHealth(GameTestHelper helper) {
        CorruptedSilverfishQueenEntity queen = boss(helper, ModEntities.CORRUPTED_SILVERFISH_QUEEN.get(), 3.5, 3.5);
        helper.assertTrue(queen.getArmorValue() > 0, "she starts with a shell");
        queen.setHealth(queen.getMaxHealth() * 0.45F);
        helper.succeedWhen(() -> {
            helper.assertTrue(queen.isEnraged(), "the shell bursts at half health");
            helper.assertTrue(queen.getArmorValue() == 0, "no armour is left, got " + queen.getArmorValue());
        });
    }

    // ---------------------------------------------------------------- King Slime
    @GameTest(template = ARENA, batch = BATCH, timeoutTicks = 120)
    public static void kingSplitEndsWhenItsGoldenSlimesAreDead(GameTestHelper helper) {
        KingSlimeEntity king = boss(helper, ModEntities.KING_SCHLEIM.get(), 3.5, 3.5);
        king.setHealth(king.getMaxHealth() * 0.2F);
        float[] split = {0.0F};
        helper.runAfterDelay(5, () -> {
            split[0] = king.getHealth();
            helper.assertFalse(king.hurt(king.damageSources().generic(), 20.0F), "the split king cannot be hurt");
            for (BlueSlimeEntity golden : helper.getLevel().getEntitiesOfClass(BlueSlimeEntity.class, king.getBoundingBox().inflate(16.0D))) {
                golden.discard();
            }
        });
        helper.runAfterDelay(30, () -> {
            helper.assertTrue(king.getHealth() < split[0], "every golden slime that died costs him health");
            helper.assertTrue(king.hurt(king.damageSources().generic(), 1.0F), "he can be fought again at once");
            king.discard();
            helper.succeed();
        });
    }

    @GameTest(template = ARENA, batch = BATCH, timeoutTicks = 20)
    public static void aCriticalHitOnTheKingIsNeverWeakerThanANormalOne(GameTestHelper helper) {
        KingSlimeEntity king = boss(helper, ModEntities.KING_SCHLEIM.get(), 3.5, 3.5);
        ServerPlayer player = TestPlayers.survival(helper);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.IRON_SWORD));
        float full = king.getHealth();
        king.hurt(king.damageSources().playerAttack(player), 6.0F);
        float normal = full - king.getHealth();
        king.setHealth(full);
        king.invulnerableTime = 0;
        player.setOnGround(false);
        player.fallDistance = 1.0F;
        king.hurt(king.damageSources().playerAttack(player), 9.0F);
        helper.assertTrue(full - king.getHealth() > normal, "normal " + normal + ", critical " + (full - king.getHealth()));
        king.discard();
        helper.succeed();
    }

    @GameTest(template = ARENA, batch = BATCH, timeoutTicks = 40)
    public static void killWorksOnTheSplitKing(GameTestHelper helper) {
        KingSlimeEntity king = boss(helper, ModEntities.KING_SCHLEIM.get(), 3.5, 3.5);
        king.setHealth(king.getMaxHealth() * 0.2F);
        helper.runAfterDelay(5, () -> {
            king.kill();
            helper.assertFalse(king.isAlive(), "/kill works at any time");
            helper.succeed();
        });
    }
}
