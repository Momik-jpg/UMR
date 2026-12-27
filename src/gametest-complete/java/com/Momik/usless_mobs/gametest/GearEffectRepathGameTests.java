package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.allegiance.AllegiancePath;
import com.Momik.usless_mobs.armor.PathCrownPower;
import com.Momik.usless_mobs.compat.curios.PathCrownCurio;
import com.Momik.usless_mobs.item.PathCrownItem;
import com.Momik.usless_mobs.registry.ModItems;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;
import top.theillusivec4.curios.api.SlotContext;

import java.util.UUID;

/**
 * Worn gear does what its tooltip says: the combat bonus of the three True Path full sets (void life steal, celestial
 * fall damage -60 %, living thorns; the last two on a player that really takes damage) without any potion effect, and
 * the path crowns, which only work on their own path.
 */
@GameTestHolder("usless_mobs")
@PrefixGameTestTemplate(false)
public final class GearEffectRepathGameTests {

    private static void floor(GameTestHelper helper) {
        for (int x = 0; x < 8; x++) for (int z = 0; z < 8; z++) helper.setBlock(x, 0, z, Blocks.STONE);
    }

    private static ServerPlayer wearing(GameTestHelper helper, Item helmet, Item chest, Item legs, Item boots) {
        floor(helper);
        ServerPlayer player = TestPlayers.survival(helper);
        player.setItemSlot(EquipmentSlot.HEAD, new ItemStack(helmet));
        player.setItemSlot(EquipmentSlot.CHEST, new ItemStack(chest));
        player.setItemSlot(EquipmentSlot.LEGS, new ItemStack(legs));
        player.setItemSlot(EquipmentSlot.FEET, new ItemStack(boots));
        ItemStack worn = player.getItemBySlot(EquipmentSlot.CHEST);
        worn.getItem().inventoryTick(worn, player.level(), player, 38, false);   // the armour's own tick
        return player;
    }

    private static ServerPlayer vulnerable(GameTestHelper helper, Item helmet, Item chest, Item legs, Item boots) {
        ServerPlayer player = TestPlayers.vulnerable(helper);
        player.setItemSlot(EquipmentSlot.HEAD, new ItemStack(helmet));
        player.setItemSlot(EquipmentSlot.CHEST, new ItemStack(chest));
        player.setItemSlot(EquipmentSlot.LEGS, new ItemStack(legs));
        player.setItemSlot(EquipmentSlot.FEET, new ItemStack(boots));
        return player;
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void trueVoidSetGivesLifeSteal(GameTestHelper helper) {
        ServerPlayer player = wearing(helper, ModItems.TRUE_VOID_HELMET.get(), ModItems.TRUE_VOID_CHESTPLATE.get(),
                ModItems.TRUE_VOID_LEGGINGS.get(), ModItems.TRUE_VOID_BOOTS.get());
        helper.assertTrue(player.getActiveEffects().isEmpty(), "the set gives no effect by itself");
        player.setHealth(10.0F);
        Zombie zombie = helper.spawn(EntityType.ZOMBIE, new Vec3(4.5, 1, 4.5));
        zombie.setNoAi(true);
        zombie.hurt(helper.getLevel().damageSources().playerAttack(player), 10.0F);
        helper.assertTrue(player.getHealth() > 10.0F, "10 % life steal must heal, health " + player.getHealth());
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void trueCelestialSetSoftensFalls(GameTestHelper helper) {
        ServerPlayer player = wearing(helper, ModItems.TRUE_CELESTIAL_HELMET.get(), ModItems.TRUE_CELESTIAL_CHESTPLATE.get(),
                ModItems.TRUE_CELESTIAL_LEGGINGS.get(), ModItems.TRUE_CELESTIAL_BOOTS.get());
        helper.assertTrue(player.getActiveEffects().isEmpty(), "the set gives no effect by itself");
        // a real fall on a player that takes damage: 10 damage must arrive as 4 (60 % less; fall ignores armour)
        ServerPlayer faller = vulnerable(helper, ModItems.TRUE_CELESTIAL_HELMET.get(), ModItems.TRUE_CELESTIAL_CHESTPLATE.get(),
                ModItems.TRUE_CELESTIAL_LEGGINGS.get(), ModItems.TRUE_CELESTIAL_BOOTS.get());
        float before = faller.getHealth();
        helper.assertTrue(faller.hurt(helper.getLevel().damageSources().fall(), 10.0F), "the fall must hurt at all");
        float lost = before - faller.getHealth();
        helper.assertTrue(Math.abs(lost - 4.0F) < 0.01F, "fall damage must drop by 60 %, lost " + lost);
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void trueLivingSetGivesThorns(GameTestHelper helper) {
        ServerPlayer player = wearing(helper, ModItems.TRUE_LIVING_HELMET.get(), ModItems.TRUE_LIVING_CHESTPLATE.get(),
                ModItems.TRUE_LIVING_LEGGINGS.get(), ModItems.TRUE_LIVING_BOOTS.get());
        helper.assertTrue(player.getActiveEffects().isEmpty(), "the set gives no effect by itself");
        // a real zombie hit on a player that takes damage: 12 % of it goes back to the zombie
        ServerPlayer target = vulnerable(helper, ModItems.TRUE_LIVING_HELMET.get(), ModItems.TRUE_LIVING_CHESTPLATE.get(),
                ModItems.TRUE_LIVING_LEGGINGS.get(), ModItems.TRUE_LIVING_BOOTS.get());
        Zombie zombie = helper.spawn(EntityType.ZOMBIE, new Vec3(4.5, 1, 4.5));
        zombie.setNoAi(true);
        float zombieBefore = zombie.getHealth();
        helper.assertTrue(target.hurt(helper.getLevel().damageSources().mobAttack(zombie), 10.0F),
                "the zombie hit must land (difficulty " + helper.getLevel().getDifficulty() + ")");
        helper.assertTrue(zombie.getHealth() < zombieBefore, "12 % thorns must hurt the attacker");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty", timeoutTicks = 20)
    public static void pathCrownsSpeedUpTheArmourOfTheirPathOnly(GameTestHelper helper) {
        floor(helper);
        Object[][] crowns = {
                {ModItems.ROYAL_VOID_CROWN.get(), PathCrownItem.Path.VOID, AllegiancePath.VOID, Attributes.ATTACK_DAMAGE},
                {ModItems.ROYAL_CELESTIAL_CROWN.get(), PathCrownItem.Path.CELESTIAL, AllegiancePath.CELESTIAL, Attributes.MOVEMENT_SPEED},
                {ModItems.ROYAL_LIVING_CROWN.get(), PathCrownItem.Path.LIVING, AllegiancePath.LIVING, null}};
        for (Object[] c : crowns) {
            PathCrownCurio curio = new PathCrownCurio(new ItemStack((Item) c[0]), (PathCrownItem.Path) c[1]);
            AllegiancePath path = (AllegiancePath) c[2];
            ServerPlayer stranger = TestPlayers.survival(helper);   // no path chosen
            SlotContext strangerSlot = new SlotContext("crown", stranger, 0, false, true);
            curio.curioTick(strangerSlot);
            helper.assertFalse(PathCrownPower.isWorn(stranger, path), c[0] + " must not work without its path");
            helper.assertTrue(curio.getAttributeModifiers(strangerSlot, UUID.randomUUID()).isEmpty(), c[0] + " gives a stranger nothing");

            ServerPlayer follower = TestPlayers.survival(helper);
            follower.getPersistentData().putString("UslessMobs_FinalAllegiance", path.name());
            helper.assertTrue(com.Momik.usless_mobs.allegiance.AllegianceUtil.hasPath(follower, path),
                    "allegiance key changed: update the test");
            SlotContext slot = new SlotContext("crown", follower, 0, false, true);
            curio.curioTick(slot);
            helper.assertTrue(follower.getActiveEffects().isEmpty(), c[0] + " must not give a potion effect");
            helper.assertTrue(PathCrownPower.shorten(follower, path, 400) == 300, c[0] + " shortens the cooldowns by a quarter");
            if (c[3] != null) {
                helper.assertTrue(curio.getAttributeModifiers(slot, UUID.randomUUID()).containsKey(c[3]), c[0] + " must give its attribute");
            }
        }
        helper.succeed();
    }
}
