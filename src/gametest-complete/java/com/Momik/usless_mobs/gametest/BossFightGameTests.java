package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.entity.BlueSlimeEntity;
import com.Momik.usless_mobs.entity.CelestialSlimeEntity;
import com.Momik.usless_mobs.entity.KingSlimeEntity;
import com.Momik.usless_mobs.entity.LivingBossEntity;
import com.Momik.usless_mobs.entity.WitchBossEntity;
import com.Momik.usless_mobs.entity.boss.BossDeath;
import com.Momik.usless_mobs.entity.boss.BossDifficultyProfile;
import com.Momik.usless_mobs.entity.boss.BossMoves;
import com.Momik.usless_mobs.entity.boss.BossShot;
import com.Momik.usless_mobs.entity.boss.BossStage;
import com.Momik.usless_mobs.registry.ModEntities;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerBossEvent;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.RandomSource;
import net.minecraft.world.BossEvent;
import net.minecraft.world.Difficulty;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.animal.Pig;
import net.minecraft.world.entity.animal.Rabbit;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.enchantment.Enchantments;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;
import net.mysith.entity.VoidReaperEntity;
import net.mysith.silverfish.CorruptedSilverfishQueenEntity;

import java.util.List;
import java.util.Map;

/**
 * The rules every boss fight of UMR Complete keeps: a warned attack hits whoever stays and spares whoever steps out
 * of its way, a change of phase cannot be skipped, /kill always works, and a fight nobody continues begins again.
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
    public static void thrownScytheHitsOnTheWayOutAndBack(GameTestHelper helper) {
        VoidReaperEntity reaper = boss(helper, net.mysith.registry.ModEntities.VOID_REAPER.get(), 3.5, 1.5);
        Pig pig = prey(helper, reaper, 3.5, 6.5);
        reaper.startAttack(VoidReaperEntity.Attack.SCYTHE_THROW);
        float[] outward = {0.0F};
        helper.runAfterDelay(VoidReaperEntity.THROW_TICK - 3, () -> helper.assertTrue(unhurt(pig), "the lane warns before the throw"));
        helper.runAfterDelay(VoidReaperEntity.THROW_BACK_TICK - 1, () -> {
            helper.assertFalse(unhurt(pig), "the scythe hits whoever stays in the lane");
            outward[0] = pig.getHealth();
            Vec3 lane = helper.absoluteVec(new Vec3(3.5, 1, 6.5));
            pig.teleportTo(lane.x, lane.y, lane.z);
        });
        helper.runAfterDelay(VoidReaperEntity.THROW_BACK_TICK + 14, () -> {
            helper.assertTrue(pig.getHealth() < outward[0], "and once more when it comes back");
            helper.succeed();
        });
    }

    @GameTest(template = ARENA, batch = BATCH, timeoutTicks = 80)
    public static void thrownScytheMissesBesideTheLane(GameTestHelper helper) {
        VoidReaperEntity reaper = boss(helper, net.mysith.registry.ModEntities.VOID_REAPER.get(), 3.5, 1.5);
        Pig pig = prey(helper, reaper, 3.5, 6.5);
        reaper.startAttack(VoidReaperEntity.Attack.SCYTHE_THROW);
        helper.runAfterDelay(VoidReaperEntity.THROW_TICK - 3, () -> {
            Vec3 beside = helper.absoluteVec(new Vec3(6.8, 1, 6.5));
            pig.teleportTo(beside.x, beside.y, beside.z);
        });
        helper.runAfterDelay(VoidReaperEntity.THROW_BACK_TICK + 16, () -> {
            helper.assertTrue(unhurt(pig), "three blocks beside the lane is safe both ways");
            helper.succeed();
        });
    }

    /** The last stand of the reaper cannot be skipped, but enough damage breaks it and leaves it open. */
    @GameTest(template = ARENA, batch = BATCH, timeoutTicks = 60)
    public static void damageBreaksTheEclipse(GameTestHelper helper) {
        VoidReaperEntity reaper = boss(helper, net.mysith.registry.ModEntities.VOID_REAPER.get(), 3.5, 3.5);
        prey(helper, reaper, 3.5, 6.5);
        reaper.startAttack(VoidReaperEntity.Attack.ECLIPSE);
        helper.runAfterDelay(10, () -> reaper.hurt(reaper.damageSources().generic(), reaper.getMaxHealth() * 0.2F));
        helper.runAfterDelay(14, () -> {
            helper.assertTrue(reaper.currentAttack() == VoidReaperEntity.Attack.STAGGER, "running " + reaper.currentAttack());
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

    @GameTest(template = ARENA, batch = BATCH, timeoutTicks = 60)
    public static void reaperSkullsHitWhoStandsStill(GameTestHelper helper) {
        VoidReaperEntity reaper = boss(helper, net.mysith.registry.ModEntities.VOID_REAPER.get(), 3.5, 0.5);
        Pig pig = prey(helper, reaper, 3.5, 7.5);
        reaper.startAttack(VoidReaperEntity.Attack.RIFT);
        helper.runAfterDelay(10, () -> helper.assertTrue(unhurt(pig), "the hand points first"));
        helper.runAfterDelay(VoidReaperEntity.RIFT_HIT_TICK + 14, () -> {
            helper.assertFalse(unhurt(pig), "the skulls fly at the target");
            helper.assertBlockPresent(Blocks.STONE, 3, 0, 7);
            helper.succeed();
        });
    }

    // ---------------------------------------------------------------- every boss dies its own death
    /** Only the slime from the sky goes up in light, the others end where they fell; all of them take four seconds. */
    private static void diesInFourSeconds(GameTestHelper helper, EntityType<? extends Mob> type, boolean rises) {
        Mob boss = boss(helper, type, 3.5, 3.5);
        double floor = boss.getY();
        boss.kill();
        helper.runAfterDelay(BossDeath.TICKS - 5, () -> {
            helper.assertFalse(boss.isRemoved(), "it does not vanish at once");
            double height = boss.getY() - floor;
            helper.assertTrue(rises ? height > 1.0D : height < 0.1D, "height above the ground " + height);
        });
        helper.runAfterDelay(BossDeath.TICKS + 5, () -> {
            helper.assertTrue(boss.isRemoved(), "and is gone at the end");
            helper.succeed();
        });
    }

    @GameTest(template = ARENA, batch = BATCH, timeoutTicks = 120)
    public static void beatenCelestialSlimeRisesInLight(GameTestHelper helper) {
        diesInFourSeconds(helper, ModEntities.CELESTIAL_SLIME.get(), true);
    }

    @GameTest(template = ARENA, batch = BATCH, timeoutTicks = 120)
    public static void beatenReaperStaysAndIsSwallowed(GameTestHelper helper) {
        diesInFourSeconds(helper, net.mysith.registry.ModEntities.VOID_REAPER.get(), false);
    }

    @GameTest(template = ARENA, batch = BATCH, timeoutTicks = 120)
    public static void beatenWardenSinksIntoTheForest(GameTestHelper helper) {
        diesInFourSeconds(helper, ModEntities.LIVING_BOSS.get(), false);
    }

    @GameTest(template = ARENA, batch = BATCH, timeoutTicks = 120)
    public static void beatenQueenFallsOnHerBack(GameTestHelper helper) {
        diesInFourSeconds(helper, ModEntities.CORRUPTED_SILVERFISH_QUEEN.get(), false);
    }

    @GameTest(template = ARENA, batch = BATCH, timeoutTicks = 120)
    public static void beatenKingMelts(GameTestHelper helper) {
        diesInFourSeconds(helper, ModEntities.KING_SCHLEIM.get(), false);
    }

    @GameTest(template = ARENA, batch = BATCH, timeoutTicks = 60)
    public static void aKingBeatenWhileChargingNeverLeaps(GameTestHelper helper) {
        KingSlimeEntity king = boss(helper, ModEntities.KING_SCHLEIM.get(), 3.5, 3.5);
        prey(helper, king, 3.5, 6.5);
        double floor = king.getY();
        king.startSlam();
        king.kill();
        helper.onEachTick(() -> helper.assertTrue(king.getY() < floor + 0.1D, "he leaps although he is melting"));
        helper.runAfterDelay(45, () -> {
            king.discard();
            helper.succeed();
        });
    }

    @GameTest(template = ARENA, batch = BATCH, timeoutTicks = 120)
    public static void beatenWitchBecomesABlackRabbit(GameTestHelper helper) {
        WitchBossEntity witch = boss(helper, ModEntities.WITCH_BOSS.get(), 3.5, 3.5);
        witch.kill();
        helper.runAfterDelay(BossDeath.TICKS - 5, () -> helper.assertTrue(rabbits(helper, witch).isEmpty(), "she is still shrinking"));
        helper.runAfterDelay(BossDeath.TICKS + 5, () -> {
            List<Rabbit> rabbits = rabbits(helper, witch);
            helper.assertTrue(witch.isRemoved(), "the witch is gone");
            helper.assertTrue(rabbits.size() == 1 && rabbits.get(0).getVariant() == Rabbit.Variant.BLACK, "rabbits " + rabbits.size());
            rabbits.forEach(Entity::discard);
            helper.succeed();
        });
    }

    private static List<Rabbit> rabbits(GameTestHelper helper, Entity where) {
        return helper.getLevel().getEntitiesOfClass(Rabbit.class, where.getBoundingBox().inflate(4.0D));
    }

    // ---------------------------------------------------------------- Living Boss
    @GameTest(template = ARENA, batch = BATCH, timeoutTicks = 80)
    public static void rootWaveMissesWhoStepsBetweenItsRows(GameTestHelper helper) {
        LivingBossEntity warden = boss(helper, ModEntities.LIVING_BOSS.get(), 3.5, 3.5);
        Pig pig = prey(helper, warden, 3.5, 6.5);
        warden.startAttack(LivingBossEntity.Attack.ROOT_WAVE);
        stepAside(pig, warden.position(), 180.0D / LivingBossEntity.ROOT_ROWS);
        helper.runAfterDelay(LivingBossEntity.ROOT_WAVE_WARMUP_TICKS + 12, () -> {
            helper.assertTrue(unhurt(pig), "there is room between two rows of roots");
            helper.succeed();
        });
    }

    @GameTest(template = ARENA, batch = BATCH, timeoutTicks = 80)
    public static void rootWaveHitsWhoStaysInFront(GameTestHelper helper) {
        LivingBossEntity warden = boss(helper, ModEntities.LIVING_BOSS.get(), 3.5, 3.5);
        Pig pig = prey(helper, warden, 3.5, 6.5);
        warden.startAttack(LivingBossEntity.Attack.ROOT_WAVE);
        helper.runAfterDelay(LivingBossEntity.ROOT_WAVE_WARMUP_TICKS - 2, () -> helper.assertTrue(unhurt(pig), "the tips show first"));
        helper.runAfterDelay(LivingBossEntity.ROOT_WAVE_WARMUP_TICKS + 12, () -> {
            helper.assertFalse(unhurt(pig), "one row runs at the target");
            helper.succeed();
        });
    }

    /** Walks round the boss by this many degrees, near the edge of the arena where the gaps are wide. */
    private static void stepAside(Pig pig, Vec3 centre, double degrees) {
        Vec3 now = pig.position().subtract(centre);
        double angle = Math.atan2(now.z, now.x) + Math.toRadians(degrees);
        pig.setNoGravity(true);
        pig.teleportTo(centre.x + Math.cos(angle) * 4.0D, centre.y, centre.z + Math.sin(angle) * 4.0D);
    }

    @GameTest(template = ARENA, batch = BATCH, timeoutTicks = 60)
    public static void antlersSweepTheFrontAndSpareTheBack(GameTestHelper helper) {
        LivingBossEntity warden = boss(helper, ModEntities.LIVING_BOSS.get(), 3.5, 3.5);
        Pig pig = prey(helper, warden, 3.5, 6.5);
        warden.startAttack(LivingBossEntity.Attack.SWEEP);
        helper.runAfterDelay(LivingBossEntity.SWEEP_WARMUP_TICKS - 3, () -> helper.assertTrue(unhurt(pig), "the arc warns first"));
        float[] first = {0.0F};
        helper.runAfterDelay(LivingBossEntity.SWEEP_WARMUP_TICKS + 2, () -> {
            helper.assertFalse(unhurt(pig), "the antlers hit whoever stays in front");
            first[0] = pig.getHealth();
            Vec3 behind = helper.absoluteVec(new Vec3(3.5, 1, 0.5));
            pig.teleportTo(behind.x, behind.y, behind.z);
        });
        helper.runAfterDelay(LivingBossEntity.SWEEP_RETURN_TICK + 3, () -> {
            helper.assertTrue(pig.getHealth() == first[0], "the way back misses whoever got behind it");
            helper.succeed();
        });
    }

    @GameTest(template = ARENA, batch = BATCH, timeoutTicks = 110)
    public static void trampleWavesPassBelowWhoeverJumps(GameTestHelper helper) {
        LivingBossEntity warden = boss(helper, ModEntities.LIVING_BOSS.get(), 3.5, 1.5);
        Pig pig = prey(helper, warden, 3.5, 6.5);
        Vec3 air = helper.absoluteVec(new Vec3(3.5, 2.2, 6.5));
        pig.setNoGravity(true);
        pig.teleportTo(air.x, air.y, air.z);
        warden.startAttack(LivingBossEntity.Attack.TRAMPLE);
        helper.runAfterDelay(LivingBossEntity.TRAMPLE_WARMUP_TICKS + 3 * LivingBossEntity.TRAMPLE_INTERVAL + 14, () -> {
            helper.assertTrue(unhurt(pig), "the waves run through the ground");
            helper.succeed();
        });
    }

    @GameTest(template = ARENA, batch = BATCH, timeoutTicks = 110)
    public static void trampleWavesHitWhoeverStands(GameTestHelper helper) {
        LivingBossEntity warden = boss(helper, ModEntities.LIVING_BOSS.get(), 3.5, 1.5);
        Pig pig = prey(helper, warden, 3.5, 6.5);
        warden.startAttack(LivingBossEntity.Attack.TRAMPLE);
        helper.runAfterDelay(LivingBossEntity.TRAMPLE_WARMUP_TICKS - 2, () -> helper.assertTrue(unhurt(pig), "no wave before the first stomp"));
        helper.runAfterDelay(LivingBossEntity.TRAMPLE_WARMUP_TICKS + 3 * LivingBossEntity.TRAMPLE_INTERVAL + 14, () -> {
            helper.assertFalse(unhurt(pig), "whoever stands on the ground is hit");
            helper.succeed();
        });
    }

    @GameTest(template = ARENA, batch = BATCH, timeoutTicks = 200)
    public static void wrathMissesWhoStepsAsideEveryTime(GameTestHelper helper) {
        LivingBossEntity warden = boss(helper, ModEntities.LIVING_BOSS.get(), 3.5, 3.5);
        Pig pig = prey(helper, warden, 3.5, 6.5);
        warden.startAttack(LivingBossEntity.Attack.WRATH);
        for (int eruption = 0; eruption < LivingBossEntity.WRATH_ERUPTIONS; eruption++) { // the tips show, then one step aside
            helper.runAfterDelay(LivingBossEntity.WRATH_FIRST_TICK + eruption * LivingBossEntity.WRATH_WARMUP_TICKS + 4,
                    () -> stepAside(pig, warden.position(), 180.0D / LivingBossEntity.WRATH_ROWS));
        }
        helper.runAfterDelay(LivingBossEntity.Attack.WRATH.length() - 4, () -> {
            helper.assertTrue(unhurt(pig), "one step after each row of tips is enough in all five eruptions");
            helper.succeed();
        });
    }

    @GameTest(template = ARENA, batch = BATCH, timeoutTicks = 60)
    public static void damageBreaksTheWrath(GameTestHelper helper) {
        LivingBossEntity warden = boss(helper, ModEntities.LIVING_BOSS.get(), 3.5, 3.5);
        prey(helper, warden, 3.5, 6.5);
        warden.startAttack(LivingBossEntity.Attack.WRATH);
        helper.runAfterDelay(10, () -> warden.hurt(warden.damageSources().generic(), warden.getMaxHealth() * 0.2F));
        helper.runAfterDelay(14, () -> {
            helper.assertTrue(warden.currentAttack() == LivingBossEntity.Attack.STAGGER, "running " + warden.currentAttack());
            helper.succeed();
        });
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

    /** A player beyond the reach of her crystals used to be left alone and could shoot her for free. */
    @GameTest(template = ARENA, batch = BATCH, timeoutTicks = 300)
    public static void queenDigsHerWayToFarPrey(GameTestHelper helper) {
        CorruptedSilverfishQueenEntity queen = boss(helper, ModEntities.CORRUPTED_SILVERFISH_QUEEN.get(), 3.5, 3.5);
        Pig pig = prey(helper, queen, 3.5, 6.5);
        Vec3 far = queen.position().add(0.0D, 0.0D, 30.0D);
        pig.setNoGravity(true);
        pig.teleportTo(far.x, far.y, far.z);
        helper.succeedWhen(() -> {
            queen.setTarget(pig);
            helper.assertTrue(queen.currentAttack() == CorruptedSilverfishQueenEntity.Attack.BURROW, "running " + queen.currentAttack());
            pig.discard();
            queen.discard();
        });
    }

    @GameTest(template = ARENA, batch = BATCH, timeoutTicks = 90)
    public static void crystalRainHitsWhoStandsStill(GameTestHelper helper) {
        CorruptedSilverfishQueenEntity queen = boss(helper, ModEntities.CORRUPTED_SILVERFISH_QUEEN.get(), 1.5, 1.5);
        Pig pig = prey(helper, queen, 5.5, 5.5);
        queen.startAttack(CorruptedSilverfishQueenEntity.Attack.RAIN);
        int landing = CorruptedSilverfishQueenEntity.RAIN_FIRST_TICK + CorruptedSilverfishQueenEntity.RAIN_WARMUP_TICKS;
        helper.runAfterDelay(landing - 3, () -> helper.assertTrue(unhurt(pig), "every crystal flies in a high arc first"));
        helper.runAfterDelay(landing + 3, () -> {
            helper.assertFalse(unhurt(pig), "the first crystal lands on whoever does not move");
            helper.succeed();
        });
    }

    @GameTest(template = ARENA, batch = BATCH, timeoutTicks = 80)
    public static void queensShardsHangInTheAirBeforeTheyStrike(GameTestHelper helper) {
        CorruptedSilverfishQueenEntity queen = boss(helper, ModEntities.CORRUPTED_SILVERFISH_QUEEN.get(), 1.5, 1.5);
        Pig pig = prey(helper, queen, 6.0, 6.0);
        queen.startAttack(CorruptedSilverfishQueenEntity.Attack.VOLLEY);
        helper.runAfterDelay(CorruptedSilverfishQueenEntity.VOLLEY_HIT_TICK - 2, () -> {
            int shards = helper.getLevel().getEntitiesOfClass(BossShot.class, queen.getBoundingBox().inflate(4.0D)).size();
            helper.assertTrue(shards == 4, "four shards hang above her, got " + shards);
            helper.assertTrue(unhurt(pig), "none of them has struck yet");
        });
        helper.runAfterDelay(CorruptedSilverfishQueenEntity.VOLLEY_HIT_TICK + 14, () -> {
            helper.assertFalse(unhurt(pig), "they dart at whoever stands still");
            helper.succeed();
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

    @GameTest(template = ARENA, batch = BATCH, timeoutTicks = 20)
    public static void aFollowUpDoesNotHideTheLastAttack(GameTestHelper helper) {
        BossMoves<VoidReaperEntity.Attack> moves = new BossMoves<>(VoidReaperEntity.Attack.class);
        moves.start(VoidReaperEntity.Attack.CLEAVE, BossDifficultyProfile.forDifficulty(Difficulty.NORMAL));
        moves.start(VoidReaperEntity.Attack.REAP, BossDifficultyProfile.forDifficulty(Difficulty.NORMAL));
        moves.end(0);
        for (int i = 0; i < 200; i++) {
            moves.tick(); // the cooldown of the cleave runs out
        }
        Map<VoidReaperEntity.Attack, Integer> offers =
                Map.of(VoidReaperEntity.Attack.CLEAVE, 6, VoidReaperEntity.Attack.RIFT, 6);
        RandomSource random = RandomSource.create(7L);
        int cleaves = 0;
        for (int i = 0; i < 1000; i++) {
            if (moves.choose(offers, random) == VoidReaperEntity.Attack.CLEAVE) {
                cleaves++;
            }
        }
        helper.assertTrue(cleaves > 150 && cleaves < 350, "a third of its weight after cleave and reap: " + cleaves + " of 1000");
        helper.succeed();
    }

    /** The scythe cuts through armour, its enchantments and resistance; every other hit does not. */
    @GameTest(template = ARENA, batch = BATCH, timeoutTicks = 20)
    public static void armourDoesNotHelpAgainstTheReaper(GameTestHelper helper) {
        VoidReaperEntity reaper = boss(helper, net.mysith.registry.ModEntities.VOID_REAPER.get(), 3.5, 3.5);
        float bare = lossTo(helper, reaper, false);
        float armoured = lossTo(helper, reaper, true);
        helper.assertTrue(bare > 0.0F && Math.abs(bare - armoured) < 0.01F, "bare " + bare + ", in netherite " + armoured);
        LivingBossEntity warden = boss(helper, ModEntities.LIVING_BOSS.get(), 3.5, 3.5);
        helper.assertTrue(lossTo(helper, warden, true) < lossTo(helper, warden, false), "armour still helps against the others");
        reaper.discard();
        warden.discard();
        helper.succeed();
    }

    /** Harder world, harder boss: more damage and more health on every step. */
    @GameTest(template = ARENA, batch = BATCH, timeoutTicks = 20)
    public static void bossesGrowWithTheDifficulty(GameTestHelper helper) {
        MinecraftServer server = helper.getLevel().getServer();
        Difficulty before = helper.getLevel().getDifficulty();
        try {
            for (EntityType<? extends Mob> type : List.of(net.mysith.registry.ModEntities.VOID_REAPER.get(), ModEntities.LIVING_BOSS.get())) {
                float lastLoss = 0.0F;
                float lastHealth = 0.0F;
                for (Difficulty difficulty : List.of(Difficulty.EASY, Difficulty.NORMAL, Difficulty.HARD)) {
                    server.setDifficulty(difficulty, true);
                    Mob boss = boss(helper, type, 3.5, 3.5);
                    float base = boss.getMaxHealth();
                    float loss = lossTo(helper, boss, false);
                    ServerPlayer player = TestPlayers.vulnerable(helper);
                    boss.setTarget(player);
                    BossStage stage = new BossStage(boss, new ServerBossEvent(Component.empty(),
                            BossEvent.BossBarColor.RED, BossEvent.BossBarOverlay.PROGRESS), "test");
                    helper.assertTrue(stage.tick(), "the fight begins when the player is in sight");
                    float health = boss.getMaxHealth();
                    helper.assertTrue(boss.getHealth() == health, "starts at full health");
                    helper.assertTrue(loss > lastLoss * 1.2F && health > lastHealth * 1.2F,
                            type + " on " + difficulty + ": hit " + lastLoss + " -> " + loss + ", health " + lastHealth + " -> " + health);
                    stage.reset();
                    helper.assertTrue(boss.getMaxHealth() == base, "a fight nobody continues begins again from scratch");
                    lastLoss = loss;
                    lastHealth = health;
                    boss.discard();
                }
            }
        } finally {
            server.setDifficulty(before, true);
        }
        helper.succeed();
    }

    /** Health a fresh player loses to one plain hit of the boss, without or with enchanted netherite and resistance. */
    private static float lossTo(GameTestHelper helper, Mob boss, boolean armoured) {
        ServerPlayer player = TestPlayers.vulnerable(helper);
        player.getAttribute(Attributes.MAX_HEALTH).setBaseValue(PREY_HEALTH);
        player.setHealth(PREY_HEALTH);
        if (armoured) {
            for (Item item : List.of(Items.NETHERITE_HELMET, Items.NETHERITE_CHESTPLATE, Items.NETHERITE_LEGGINGS, Items.NETHERITE_BOOTS)) {
                ItemStack stack = new ItemStack(item);
                stack.enchant(Enchantments.ALL_DAMAGE_PROTECTION, 4);
                player.setItemSlot(Mob.getEquipmentSlotForItem(stack), stack);
            }
            for (EquipmentSlot slot : EquipmentSlot.values()) { // a fake player does not tick, so it never puts its armour on
                player.getAttributes().addTransientAttributeModifiers(player.getItemBySlot(slot).getAttributeModifiers(slot));
            }
            player.addEffect(new MobEffectInstance(MobEffects.DAMAGE_RESISTANCE, 100, 1));
        }
        boss.doHurtTarget(player);
        return PREY_HEALTH - player.getHealth();
    }
}
