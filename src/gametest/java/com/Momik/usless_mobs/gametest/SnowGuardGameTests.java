package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.entity.SnowGuardEntity;
import com.Momik.usless_mobs.registry.ModEntities;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.animal.SnowGolem;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraft.world.entity.npc.Villager;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;

/** The Snow Guard: freezing snowballs, packed ice, repairs, his post, and his place instead of the snow golem. */
@GameTestHolder("usless_mobs")
@PrefixGameTestTemplate(false)
public final class SnowGuardGameTests {
    private SnowGuardGameTests() {
    }

    private static SnowGuardEntity guard(GameTestHelper helper) {
        SnowGuardEntity guard = helper.spawn(ModEntities.SNOW_GUARD.get(), 2, 1, 2);
        guard.setNoAi(true);
        return guard;
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_snow_guard")
    public static void snowballsFreezeMonstersOnly(GameTestHelper helper) {
        SnowGuardEntity guard = guard(helper);
        Zombie zombie = helper.spawn(EntityType.ZOMBIE, 4, 1, 4);
        zombie.setNoAi(true);
        Villager villager = helper.spawn(EntityType.VILLAGER, 5, 1, 2);
        villager.setNoAi(true);
        var source = guard.damageSources().mobAttack(guard);
        helper.assertTrue(guard.freeze(zombie, source) && zombie.getHealth() < zombie.getMaxHealth() && zombie.getTicksFrozen() > 0, "the zombie freezes");
        helper.assertTrue(!guard.freeze(villager, source) && villager.getHealth() == villager.getMaxHealth() && villager.getTicksFrozen() == 0, "the villager is spared");
        helper.succeed();
    }

    /** The whole way: he sees the zombie, throws, and the snowball does the damage. */
    @GameTest(template = "umr_combat_empty", batch = "umr_snow_guard", timeoutTicks = 200)
    public static void guardFightsByHimself(GameTestHelper helper) {
        helper.spawn(ModEntities.SNOW_GUARD.get(), 2, 1, 2);
        Zombie zombie = helper.spawn(EntityType.ZOMBIE, 6, 1, 6);
        zombie.setNoAi(true);
        zombie.setItemSlot(EquipmentSlot.HEAD, new ItemStack(Items.IRON_HELMET)); // no sunburn; leather would keep the frost out
        helper.succeedWhen(() -> helper.assertTrue(zombie.getHealth() < zombie.getMaxHealth() && zombie.getTicksFrozen() > 0, "not hit yet"));
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_snow_guard")
    public static void packedIceStopsTheMelting(GameTestHelper helper) {
        SnowGuardEntity guard = guard(helper);
        ServerPlayer player = TestPlayers.survival(helper);
        helper.assertTrue(!guard.isSensitiveToWater(), "rain does not hurt him");
        helper.assertTrue(guard.hurt(guard.damageSources().onFire(), 1.0F), "soft snow melts in the desert");
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.PACKED_ICE, 2));
        helper.assertTrue(player.interactOn(guard, InteractionHand.MAIN_HAND).consumesAction() && guard.isIced() && player.getMainHandItem().getCount() == 1, "hardened");
        guard.invulnerableTime = 0;
        float health = guard.getHealth();
        helper.assertTrue(!guard.hurt(guard.damageSources().onFire(), 1.0F) && guard.getHealth() == health, "ice does not melt");
        helper.assertTrue(guard.getArmorValue() == (int) SnowGuardEntity.ICE_ARMOR, "armour " + guard.getArmorValue());
        CompoundTag tag = guard.saveWithoutId(new CompoundTag());
        SnowGuardEntity copy = ModEntities.SNOW_GUARD.get().create(helper.getLevel());
        copy.load(tag);
        helper.assertTrue(copy.isIced() && copy.getArmorValue() == guard.getArmorValue(), "stays hard after loading");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_snow_guard")
    public static void snowAndPumpkinMendHim(GameTestHelper helper) {
        SnowGuardEntity guard = guard(helper);
        ServerPlayer player = TestPlayers.survival(helper);
        guard.setHealth(2.0F);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.SNOW_BLOCK));
        player.interactOn(guard, InteractionHand.MAIN_HAND);
        helper.assertTrue(guard.getHealth() == 2.0F + SnowGuardEntity.SNOW_BLOCK_REPAIR && player.getMainHandItem().isEmpty(), "health " + guard.getHealth());
        guard.setPumpkin(false);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.CARVED_PUMPKIN));
        player.interactOn(guard, InteractionHand.MAIN_HAND);
        helper.assertTrue(guard.hasPumpkin() && player.getMainHandItem().isEmpty(), "the pumpkin is back on");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", batch = "umr_snow_guard", timeoutTicks = 60)
    public static void guardKeepsHisPost(GameTestHelper helper) {
        SnowGuardEntity guard = helper.spawn(ModEntities.SNOW_GUARD.get(), 2, 1, 2);
        helper.runAtTickTime(5, () -> {
            BlockPos post = guard.getRestrictCenter();
            helper.assertTrue(guard.hasRestriction() && post.closerThan(guard.blockPosition(), 3.0D), "post at " + post);
            CompoundTag tag = guard.saveWithoutId(new CompoundTag());
            SnowGuardEntity copy = ModEntities.SNOW_GUARD.get().create(helper.getLevel());
            copy.load(tag);
            helper.assertTrue(copy.getRestrictCenter().equals(post), "the post is saved");
            helper.succeed();
        });
    }

    /** Both editions: snow golems have no spawns of their own, so the ones players build become guards. */
    @GameTest(template = "umr_combat_empty", batch = "umr_snow_guard", timeoutTicks = 60)
    public static void snowGolemBecomesAGuard(GameTestHelper helper) {
        // not helper.spawn: it marks mobs as persistent, and those stay what they are
        SnowGolem golem = EntityType.SNOW_GOLEM.create(helper.getLevel());
        Vec3 at = helper.absoluteVec(new Vec3(2.5D, 1.0D, 2.5D));
        golem.moveTo(at.x, at.y, at.z, 0.0F, 0.0F);
        helper.getLevel().addFreshEntity(golem);
        helper.runAtTickTime(10, () -> {
            helper.assertEntityPresent(ModEntities.SNOW_GUARD.get());
            helper.assertEntityNotPresent(EntityType.SNOW_GOLEM);
            helper.succeed();
        });
    }
}
