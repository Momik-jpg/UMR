package net.mysith.silverfish;

import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModItems;
import com.Momik.usless_mobs.registry.ModPotions;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.core.BlockPos;
import net.minecraft.world.Difficulty;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Display;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.RandomStrollGoal;
import net.minecraft.world.entity.animal.Cow;
import net.minecraft.world.entity.monster.Silverfish;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.alchemy.Potion;
import net.minecraft.world.item.alchemy.PotionUtils;
import net.minecraft.world.item.alchemy.Potions;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.common.brewing.BrewingRecipeRegistry;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;

/** Core usefulness and balance of the corrupted silverfish, on the real server paths. */
@GameTestHolder("usless_mobs")
@PrefixGameTestTemplate(false)
public final class SilverfishCoreUseGameTests {
    private static CorruptedSilverfishEntity spawn(GameTestHelper helper, double x, double z) {
        helper.getLevel().getServer().setDifficulty(Difficulty.NORMAL, true);
        for (int bx = 0; bx < 8; bx++) for (int bz = 0; bz < 8; bz++) helper.setBlock(bx, 0, bz, Blocks.STONE);
        var mob = ModEntities.CORRUPTED_SILVERFISH.get().create(helper.getLevel());
        mob.setPos(helper.absoluteVec(new Vec3(x, 1, z)));
        mob.setNoAi(true);
        helper.assertTrue(helper.getLevel().addFreshEntity(mob), "Fixture spawn failed");
        return mob;
    }

    private static Cow cow(GameTestHelper helper, double x, double z) {
        Cow cow = helper.spawn(EntityType.COW, new Vec3(x, 1, z));
        cow.setNoAi(true);
        cow.getAttribute(Attributes.MAX_HEALTH).setBaseValue(100);
        cow.setHealth(100);
        return cow;
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void hasteShieldsFromDiggingParalysis(GameTestHelper helper) {
        var mob = spawn(helper, 3.5, 3.5);
        Cow plain = cow(helper, 4.5, 3.5);
        Cow hasted = cow(helper, 2.5, 3.5);
        hasted.addEffect(new MobEffectInstance(MobEffects.DIG_SPEED, 200));
        helper.runAtTickTime(1, () -> {
            helper.assertTrue(mob.doHurtTarget(plain), "Bite on plain target failed");
            helper.assertTrue(mob.doHurtTarget(hasted), "Bite on hasted target failed");
            helper.assertTrue(plain.hasEffect(MobEffects.DIG_SLOWDOWN), "Bite no longer slows digging");
            helper.assertTrue(!hasted.hasEffect(MobEffects.DIG_SLOWDOWN), "Haste did not shield the miner");
            helper.succeed();
        });
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void swarmCallIsCappedAndHelpersAreNotReplaced(GameTestHelper helper) {
        var mob = spawn(helper, 3.5, 3.5);
        Cow attacker = cow(helper, 1.5, 1.5);
        helper.runAtTickTime(1, () -> {
            mob.invulnerableTime = 0;
            // Cooldown starts at 80 ticks after spawn; force it ready.
            for (int i = 0; i < 90; i++) mob.aiStep();
            helper.assertTrue(mob.hurt(mob.damageSources().mobAttack(attacker), 1), "Hit rejected");
            var all = helper.getLevel().getEntitiesOfClass(Silverfish.class, new AABB(mob.blockPosition()).inflate(12));
            long helpers = all.stream().filter(s -> s != mob).count();
            helper.assertTrue(helpers >= 1 && helpers <= 2, "Expected 1-2 swarm helpers, got " + helpers);
            helper.assertTrue(all.stream().filter(s -> s != mob)
                    .allMatch(s -> s.getTags().contains(CorruptedSilverfishEntity.NO_REPLACE_TAG)), "Helper not marked");
            // Fill up to the cap: no further helpers may appear.
            for (int i = all.size(); i < CorruptedSilverfishEntity.SWARM_CAP; i++) {
                Silverfish extra = EntityType.SILVERFISH.create(helper.getLevel());
                extra.setNoAi(true);
                extra.moveTo(mob.getX() + 1, mob.getY(), mob.getZ());
                helper.getLevel().addFreshEntity(extra);
            }
            for (int i = 0; i < 260; i++) mob.aiStep();
            mob.invulnerableTime = 0;
            mob.hurt(mob.damageSources().mobAttack(attacker), 1);
            int after = helper.getLevel().getEntitiesOfClass(Silverfish.class, new AABB(mob.blockPosition()).inflate(12)).size();
            helper.assertTrue(after == CorruptedSilverfishEntity.SWARM_CAP, "Swarm grew past the cap: " + after);
            helper.succeed();
        });
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void naturalSpawnsDespawnButHostHuntersStay(GameTestHelper helper) {
        var mob = spawn(helper, 3.5, 3.5);
        helper.runAtTickTime(1, () -> {
            mob.finalizeSpawn(helper.getLevel(), helper.getLevel().getCurrentDifficultyAt(mob.blockPosition()),
                    MobSpawnType.NATURAL, null, null);
            helper.assertTrue(!mob.isPersistenceRequired(), "Natural corrupted silverfish never despawn");
            BlockPos host = helper.absolutePos(new BlockPos(5, 1, 5));
            var hunter = CorruptedSilverfishTracker.spawnFromHost(helper.getLevel(), host, null);
            helper.assertTrue(hunter != null && hunter.isPersistenceRequired(), "Host-born hunter not kept");
            helper.succeed();
        });
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void corruptedSilverfishDoNotVanishIntoStone(GameTestHelper helper) {
        var mob = spawn(helper, 3.5, 3.5);
        helper.runAtTickTime(1, () -> {
            boolean merge = mob.goalSelector.getAvailableGoals().stream()
                    .anyMatch(w -> w.getGoal().getClass().getEnclosingClass() == Silverfish.class
                            && w.getGoal() instanceof RandomStrollGoal);
            boolean roam = mob.goalSelector.getAvailableGoals().stream()
                    .anyMatch(w -> w.getGoal().getClass() == RandomStrollGoal.class);
            helper.assertTrue(!merge, "Vanilla merge-with-stone goal still active");
            helper.assertTrue(roam, "No roaming goal");
            helper.succeed();
        });
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = SilverfishOreGlimmer.DURATION_TICKS + 40)
    public static void killRevealsNearbyOresBriefly(GameTestHelper helper) {
        var mob = spawn(helper, 3.5, 3.5);
        helper.setBlock(3, 0, 5, Blocks.IRON_ORE);
        helper.setBlock(6, 0, 6, Blocks.DEEPSLATE_DIAMOND_ORE);
        AABB area = new AABB(helper.absolutePos(BlockPos.ZERO)).inflate(12);
        helper.runAtTickTime(1, () -> {
            int shown = SilverfishOreGlimmer.reveal(helper.getLevel(), mob.blockPosition());
            helper.assertTrue(shown == 2, "Expected both ores to glimmer, got " + shown);
            var displays = helper.getLevel().getEntitiesOfClass(Display.BlockDisplay.class, area,
                    d -> d.getTags().contains(SilverfishOreGlimmer.TAG));
            helper.assertTrue(displays.size() == 2 && displays.stream().allMatch(d -> d.isCurrentlyGlowing()),
                    "Glimmer displays missing or not glowing");
            SilverfishOreGlimmer.reveal(helper.getLevel(), mob.blockPosition());
            int again = helper.getLevel().getEntitiesOfClass(Display.BlockDisplay.class, area,
                    d -> d.getTags().contains(SilverfishOreGlimmer.TAG)).size();
            helper.assertTrue(again == 2, "Repeated kills stacked glimmers: " + again);
        });
        helper.runAtTickTime(SilverfishOreGlimmer.DURATION_TICKS + 5, () -> {
            var left = helper.getLevel().getEntitiesOfClass(Display.BlockDisplay.class, area,
                    d -> d.getTags().contains(SilverfishOreGlimmer.TAG));
            helper.assertTrue(left.isEmpty(), "Glimmer did not fade: " + left.size());
            helper.succeed();
        });
    }

    private static ItemStack potion(Potion potion) {
        return PotionUtils.setPotion(new ItemStack(Items.POTION), potion);
    }

    private static void assertBrew(GameTestHelper helper, ItemStack input, ItemStack ingredient, Potion expected) {
        ItemStack out = BrewingRecipeRegistry.getOutput(input, ingredient);
        Potion got = out.isEmpty() ? null : PotionUtils.getPotion(out);
        helper.assertTrue(expected == null ? out.isEmpty() || got == PotionUtils.getPotion(input)
                        : got == expected,
                "Brewing " + PotionUtils.getPotion(input).getName("") + " + " + ingredient + " gave " + out);
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 10)
    public static void dropsBrewUsefulPotions(GameTestHelper helper) {
        ItemStack dust = new ItemStack(ModItems.SILVER_DUST.get());
        ItemStack chitin = new ItemStack(ModItems.CORRUPTED_CHITIN.get());
        assertBrew(helper, potion(Potions.AWKWARD), dust, SilverfishBrewing.HASTE.get());
        assertBrew(helper, potion(SilverfishBrewing.HASTE.get()), new ItemStack(Items.REDSTONE), SilverfishBrewing.LONG_HASTE.get());
        assertBrew(helper, potion(SilverfishBrewing.HASTE.get()), new ItemStack(Items.GLOWSTONE_DUST), SilverfishBrewing.STRONG_HASTE.get());
        assertBrew(helper, potion(Potions.AWKWARD), chitin, SilverfishBrewing.CHITIN_GUARD.get());
        assertBrew(helper, potion(SilverfishBrewing.CHITIN_GUARD.get()), new ItemStack(Items.REDSTONE), SilverfishBrewing.LONG_CHITIN_GUARD.get());
        assertBrew(helper, PotionUtils.setPotion(new ItemStack(Items.SPLASH_POTION), Potions.AWKWARD), dust, SilverfishBrewing.HASTE.get());
        // Strict inputs: no shortcut from a water bottle, and no cross-talk with other mod potions.
        assertBrew(helper, potion(Potions.WATER), dust, null);
        // the slimeball and its potions exist only in UMR Complete
        if (com.Momik.usless_mobs.registry.EditionRegister.has(ModItems.BLAUER_SCHLEIMBALL)) {
            assertBrew(helper, potion(SilverfishBrewing.HASTE.get()), new ItemStack(ModItems.BLAUER_SCHLEIMBALL.get()), null);
            assertBrew(helper, potion(ModPotions.ELASTICITY_POTION.get()), new ItemStack(Items.REDSTONE), ModPotions.LONG_ELASTICITY_POTION.get());
        }
        helper.assertTrue(SilverfishBrewing.HASTE.get().getEffects().get(0).getEffect() == MobEffects.DIG_SPEED, "Haste effect");
        helper.succeed();
    }
}
