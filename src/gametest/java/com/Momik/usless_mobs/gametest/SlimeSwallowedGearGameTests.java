package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.entity.BlueSlimeEntity;
import com.Momik.usless_mobs.registry.ModEntities;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.item.ItemStack;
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
            slime.finalizeSpawn(level, level.getCurrentDifficultyAt(helper.absolutePos(net.minecraft.core.BlockPos.ZERO)), MobSpawnType.NATURAL, null, null);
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
        helper.assertTrue(weapons > 20 && weapons < 400, "small slimes with a weapon: " + weapons + " of about 1500");
        helper.assertTrue(sets > 20 && sets < 450, "large slimes with a full set: " + sets + " of about 1500");
        helper.succeed();
    }
}
