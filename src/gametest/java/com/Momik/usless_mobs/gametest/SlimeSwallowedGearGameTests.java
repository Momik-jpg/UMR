package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.entity.BlueSlimeEntity;
import com.Momik.usless_mobs.registry.ModEntities;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;

/** What spawned slimes have swallowed: small ones a weapon at most, large ones a full set or nothing. */
@GameTestHolder("usless_mobs")
@PrefixGameTestTemplate(false)
public final class SlimeSwallowedGearGameTests {

    @GameTest(template = "umr_combat_empty", timeoutTicks = 40)
    public static void smallSlimesOnlySwallowWeaponsLargeOnesFullSets(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        int weapons = 0;
        int sets = 0;
        for (int i = 0; i < 3000; i++) {
            BlueSlimeEntity slime = ModEntities.BLAUER_SCHLEIM.get().create(level);
            slime.finalizeSpawn(level, level.getCurrentDifficultyAt(helper.absolutePos(BlockPos.ZERO)), MobSpawnType.NATURAL, null, null);
            int armor = 0;
            for (ItemStack stack : slime.getArmorSlots()) {
                armor += stack.isEmpty() ? 0 : 1;
            }
            boolean weapon = !slime.getItemBySlot(EquipmentSlot.MAINHAND).isEmpty();
            if (slime.getSize() < BlueSlimeEntity.FULL_SET_SIZE) {
                helper.assertTrue(armor == 0, "a slime of size " + slime.getSize() + " wears armour");
                weapons += weapon ? 1 : 0;
            } else {
                helper.assertTrue(armor == (weapon ? 4 : 0), "a large slime has only part of a set: " + armor + " pieces, weapon " + weapon);
                sets += weapon ? 1 : 0;
            }
        }
        helper.assertTrue(weapons > 20 && weapons < 700, "small slimes with a weapon: " + weapons + " of about 1500");
        helper.assertTrue(sets > 20 && sets < 800, "large slimes with a full set: " + sets + " of about 1500");
        helper.succeed();
    }

    /** Regression: the slime's own loot used to replace the equipment drops, so its gear never fell. */
    @GameTest(template = "umr_combat_empty", timeoutTicks = 60)
    public static void killedSlimeDropsWhatItSwallowed(GameTestHelper helper) {
        BlueSlimeEntity slime = helper.spawn(ModEntities.BLAUER_SCHLEIM.get(), new BlockPos(4, 2, 4));
        slime.setSize(4, true);
        slime.setItemSlot(EquipmentSlot.MAINHAND, new ItemStack(Items.IRON_SWORD));
        slime.setItemSlot(EquipmentSlot.CHEST, new ItemStack(Items.IRON_CHESTPLATE));
        slime.setDropChance(EquipmentSlot.MAINHAND, 2.0F);
        slime.setDropChance(EquipmentSlot.CHEST, 2.0F);
        slime.hurt(helper.getLevel().damageSources().genericKill(), 1000.0F);
        helper.succeedWhen(() -> {
            helper.assertItemEntityPresent(Items.IRON_SWORD, new BlockPos(4, 2, 4), 6.0D);
            helper.assertItemEntityPresent(Items.IRON_CHESTPLATE, new BlockPos(4, 2, 4), 6.0D);
        });
    }
}
