package net.mysith.endermite;

import com.Momik.usless_mobs.UmrEdition;
import com.Momik.usless_mobs.event.CoreMobReplacement;
import com.Momik.usless_mobs.item.PhasePearlItem;
import com.Momik.usless_mobs.registry.ModItems;
import com.mojang.authlib.GameProfile;
import java.util.List;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.monster.Endermite;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraft.world.entity.projectile.Arrow;
import net.minecraft.world.entity.projectile.ThrownEnderpearl;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.common.util.FakePlayer;
import net.minecraftforge.event.ForgeEventFactory;
import net.minecraftforge.event.entity.EntityTeleportEvent;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;
import net.mysith.entity.SoulEndermite;
import net.mysith.registry.ModEntities;

/** The Soul Endermite rework: overworld form, Elder brood, dodge cooldown, drops, phase pearl, core replacement. */
@GameTestHolder("usless_mobs")
@PrefixGameTestTemplate(false)
public final class SoulEndermiteReworkGameTests {
    private SoulEndermiteReworkGameTests() {}

    private static void floor(GameTestHelper helper) {
        for (int x = 0; x < 8; x++) for (int z = 0; z < 8; z++) helper.setBlock(x, 0, z, Blocks.STONE);
    }

    private static SoulEndermite create(ServerLevel level) {
        SoulEndermite mite = ModEntities.SOUL_ENDERMITE.get().create(level);
        if (mite == null) throw new IllegalStateException("soul endermite not created");
        return mite;
    }

    private static SoulEndermite elder(GameTestHelper helper, int x, int z) {
        SoulEndermite mite = create(helper.getLevel());
        Vec3 at = helper.absoluteVec(new Vec3(x + 0.5, 1, z + 0.5));
        mite.moveTo(at.x, at.y, at.z, 0.0F, 0.0F);
        CompoundTag tag = new CompoundTag();
        tag.putBoolean("Elder", true);
        mite.readAdditionalSaveData(tag);
        mite.setNoAi(true);
        helper.getLevel().addFreshEntity(mite);
        return mite;
    }

    @GameTest(template = "umr_combat_empty")
    public static void overworldMiteIsTheWeakFormAndNeverAnElder(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        for (int i = 0; i < 40; i++) {
            SoulEndermite mite = create(level);
            mite.moveTo(helper.absoluteVec(new Vec3(2, 1, 2)));
            mite.finalizeSpawn(level, level.getCurrentDifficultyAt(mite.blockPosition()), MobSpawnType.NATURAL, null, null);
            helper.assertFalse(mite.isElder(), "an Elder spawned in the overworld");
            helper.assertTrue(Math.abs(mite.getMaxHealth() - SoulEndermite.OVERWORLD_HEALTH) < 0.01F, "overworld health " + mite.getMaxHealth());
            helper.assertTrue(Math.abs(mite.getHealth() - SoulEndermite.OVERWORLD_HEALTH) < 0.01F, "starts at full health");
            helper.assertTrue(Math.abs(mite.getAttributeValue(Attributes.ATTACK_DAMAGE) - SoulEndermite.OVERWORLD_DAMAGE) < 0.01D, "overworld damage");
            helper.assertTrue(mite.getExperienceReward() == SoulEndermite.NORMAL_XP, "xp " + mite.getExperienceReward());
        }
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty")
    public static void endMiteKeepsItsStrengthAndElderIsWorthIt(GameTestHelper helper) {
        ServerLevel end = helper.getLevel().getServer().getLevel(Level.END);
        helper.assertTrue(end != null, "no End level");
        int elders = 0;
        for (int i = 0; i < 200; i++) {
            SoulEndermite mite = create(end);
            mite.moveTo(0.5, 64, 0.5);
            mite.finalizeSpawn(end, end.getCurrentDifficultyAt(mite.blockPosition()), MobSpawnType.MOB_SUMMONED, null, null);
            if (mite.isElder()) {
                elders++;
                helper.assertTrue(Math.abs(mite.getMaxHealth() - 80.0F) < 0.01F, "elder health");
                helper.assertTrue(mite.getExperienceReward() == SoulEndermite.ELDER_XP, "elder xp " + mite.getExperienceReward());
            } else {
                helper.assertTrue(Math.abs(mite.getMaxHealth() - 24.0F) < 0.01F, "end health " + mite.getMaxHealth());
                helper.assertTrue(Math.abs(mite.getAttributeValue(Attributes.ATTACK_DAMAGE) - 5.0D) < 0.01D, "end damage");
            }
        }
        // 10% of 200: far outside 3..45 only with a broken roll
        helper.assertTrue(elders >= 3 && elders <= 45, "elder share " + elders + "/200");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void elderCallsItsBroodOnceAndTheBroodDropsNothing(GameTestHelper helper) {
        floor(helper);
        SoulEndermite elder = elder(helper, 3, 3);
        helper.assertTrue(Math.abs(elder.getHealth() - 80.0F) < 0.01F, "elder health " + elder.getHealth());
        elder.hurt(helper.getLevel().damageSources().generic(), 30.0F);
        AABB area = new AABB(helper.absolutePos(BlockPos.ZERO)).inflate(10);
        helper.assertTrue(broods(helper, area).isEmpty(), "brood before half health");
        elder.invulnerableTime = 0;
        elder.hurt(helper.getLevel().damageSources().generic(), 15.0F);
        List<SoulEndermite> brood = broods(helper, area);
        helper.assertTrue(brood.size() == 2, "brood size " + brood.size());
        for (SoulEndermite mite : brood) {
            helper.assertTrue(Math.abs(mite.getMaxHealth() - SoulEndermite.BROOD_HEALTH) < 0.01F, "brood health");
            helper.assertTrue(mite.getExperienceReward() == 0, "brood gives xp");
        }
        elder.invulnerableTime = 0;
        elder.hurt(helper.getLevel().damageSources().generic(), 10.0F);
        helper.assertTrue(broods(helper, area).size() == 2, "the Elder called its brood twice");

        // a brood mite drops nothing
        SoulEndermite one = brood.get(0);
        Vec3 dropAt = one.position();
        one.die(helper.getLevel().damageSources().generic());
        helper.assertTrue(helper.getLevel().getEntitiesOfClass(ItemEntity.class, new AABB(dropAt, dropAt).inflate(1.5)).isEmpty(),
                "brood dropped loot");
        helper.getLevel().getEntitiesOfClass(SoulEndermite.class, area).forEach(SoulEndermite::discard);
        helper.succeed();
    }

    private static List<SoulEndermite> broods(GameTestHelper helper, AABB area) {
        return helper.getLevel().getEntitiesOfClass(SoulEndermite.class, area, SoulEndermite::isBrood);
    }

    @GameTest(template = "umr_combat_empty")
    public static void elderDropsChitinAndItsPearl(GameTestHelper helper) {
        floor(helper);
        SoulEndermite elder = elder(helper, 3, 3);
        elder.die(helper.getLevel().damageSources().generic());
        List<ItemEntity> drops = helper.getLevel().getEntitiesOfClass(ItemEntity.class, elder.getBoundingBox().inflate(2));
        int chitin = drops.stream().filter(d -> d.getItem().is(ModItems.MITE_CHITIN.get())).mapToInt(d -> d.getItem().getCount()).sum();
        int pearls = drops.stream().filter(d -> d.getItem().is(Items.ENDER_PEARL)).mapToInt(d -> d.getItem().getCount()).sum();
        drops.forEach(ItemEntity::discard);
        helper.assertTrue(chitin >= 1 && chitin <= 2, "elder chitin " + chitin);
        if (!UmrEdition.COMPLETE) {
            helper.assertTrue(pearls >= 1, "core elder drops no ender pearl");
        }
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty")
    public static void arrowDodgeIsAChanceWithACooldown(GameTestHelper helper) {
        floor(helper);
        Zombie shooter = helper.spawnWithNoFreeWill(EntityType.ZOMBIE, 1, 1, 1);
        SoulEndermite mite = create(helper.getLevel());
        Vec3 at = helper.absoluteVec(new Vec3(6.5, 1, 6.5));
        mite.moveTo(at.x, at.y, at.z, 0.0F, 0.0F);
        mite.setNoAi(true);
        helper.getLevel().addFreshEntity(mite);
        int dodged = 0;
        int hit = 0;
        for (int i = 0; i < 60 && dodged == 0; i++) {
            mite.invulnerableTime = 0;
            mite.setHealth(mite.getMaxHealth());
            Arrow arrow = new Arrow(helper.getLevel(), shooter);
            if (mite.hurt(helper.getLevel().damageSources().arrow(arrow, shooter), 1.0F)) hit++;
            else dodged++;
        }
        helper.assertTrue(dodged == 1, "never dodged in 60 arrows");
        helper.assertTrue(hit > 0 || dodged == 1, "unreachable");
        helper.assertTrue(mite.dodgeCooldown() == SoulEndermite.DODGE_COOLDOWN, "no cooldown after a dodge");
        helper.assertTrue(mite.distanceTo(shooter) < 3.5F, "dodge did not land near the shooter: " + mite.distanceTo(shooter));
        // right after a dodge, the next arrow hits
        mite.invulnerableTime = 0;
        float before = mite.getHealth();
        boolean landed = mite.hurt(helper.getLevel().damageSources().arrow(new Arrow(helper.getLevel(), shooter), shooter), 2.0F);
        helper.assertTrue(landed && mite.getHealth() < before, "the arrow after a dodge was dodged too");
        mite.discard();
        shooter.discard();
        helper.succeed();
    }

    /** The pearl event is what vanilla fires on landing; the 5% endermite and the 5 damage only follow if it goes through. */
    @GameTest(template = "umr_combat_empty")
    public static void phasePearlLandsWithoutDamage(GameTestHelper helper) {
        floor(helper);
        ServerPlayer player = new FakePlayer(helper.getLevel(), new GameProfile(UUID.randomUUID(), "umr_phase_pearl"));
        player.setGameMode(GameType.SURVIVAL);
        Vec3 start = helper.absoluteVec(new Vec3(1.5, 1, 1.5));
        player.moveTo(start.x, start.y, start.z, 0.0F, 0.0F);
        Vec3 target = helper.absoluteVec(new Vec3(6.5, 1, 6.5));

        ThrownEnderpearl plain = new ThrownEnderpearl(helper.getLevel(), player);
        EntityTeleportEvent.EnderPearl plainEvent = ForgeEventFactory.onEnderPearlLand(player, target.x, target.y, target.z, plain, 5.0F,
                new BlockHitResult(target, net.minecraft.core.Direction.UP, BlockPos.containing(target), false));
        helper.assertFalse(plainEvent.isCanceled(), "a plain pearl must stay vanilla");

        ItemStack stack = new ItemStack(ModItems.PHASE_PEARL.get());
        ThrownEnderpearl phase = new ThrownEnderpearl(helper.getLevel(), player);
        phase.setItem(stack);
        phase.getPersistentData().putBoolean(PhasePearlItem.PHASE_KEY, true);
        player.fallDistance = 10.0F;
        EntityTeleportEvent.EnderPearl event = ForgeEventFactory.onEnderPearlLand(player, target.x, target.y, target.z, phase, 5.0F,
                new BlockHitResult(target, net.minecraft.core.Direction.UP, BlockPos.containing(target), false));
        helper.assertTrue(event.isCanceled(), "phase pearl landing went through vanilla (damage + endermite roll)");
        // (FakePlayer's connection ignores teleports, so the position itself is checked in the client playtest)
        helper.assertTrue(player.fallDistance == 0.0F, "fall distance kept");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 30)
    public static void coreReplacesTheVanillaEndermite(GameTestHelper helper) {
        floor(helper);
        helper.assertTrue(CoreMobReplacement.replacementFor(EntityType.ENDERMITE) == ModEntities.SOUL_ENDERMITE.get(), "endermite mapping");
        AABB area = new AABB(helper.absolutePos(BlockPos.ZERO)).inflate(8);
        // the share is about two of three, so roll a handful and expect both outcomes in core
        for (int i = 0; i < 12; i++) {
            Endermite vanilla = EntityType.ENDERMITE.create(helper.getLevel());
            Vec3 at = helper.absoluteVec(new Vec3(1.5 + (i % 6), 1, 1.5 + (i / 6) * 3));
            vanilla.moveTo(at.x, at.y, at.z, 0.0F, 0.0F);
            vanilla.setNoAi(true);
            helper.getLevel().addFreshEntity(vanilla);
        }
        helper.runAtTickTime(5, () -> {
            List<SoulEndermite> soul = helper.getLevel().getEntitiesOfClass(SoulEndermite.class, area);
            long plain = helper.getLevel().getEntitiesOfClass(Endermite.class, area, e -> e.getType() == EntityType.ENDERMITE).size();
            soul.forEach(SoulEndermite::discard);
            helper.getLevel().getEntitiesOfClass(Endermite.class, area).forEach(Endermite::discard);
            if (UmrEdition.COMPLETE) {
                helper.assertTrue(soul.isEmpty() && plain == 12, "Complete keeps vanilla endermites: soul " + soul.size());
            } else {
                helper.assertTrue(soul.size() + plain == 12 && soul.size() >= 3, "core replaced " + soul.size() + " of 12");
                helper.assertTrue(soul.stream().noneMatch(SoulEndermite::isElder), "an overworld replacement became an Elder");
            }
            helper.succeed();
        });
    }
}
