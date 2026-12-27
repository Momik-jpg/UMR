package com.Momik.usless_mobs.entity;

import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.DifficultyInstance;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.enchantment.EnchantmentHelper;

/**
 * Base-UMR equipment distribution for naturally spawned blue and golden slimes.
 * The pools deliberately stop at iron for ordinary slimes and diamond for the
 * rare golden variant; stronger progression gear belongs to the optional
 * Further Endgame layer. What a slime carries is what it has swallowed: a small one
 * only fits a weapon, from {@link BlueSlimeEntity#FULL_SET_SIZE} on it is a whole
 * adventurer with weapon and full armour of one material, or nothing.
 */
final class SlimeEquipmentRules {
    static final float BASE_WEAPON_CHANCE = 0.08F;
    static final float BASE_SET_CHANCE = 0.08F;
    static final float EQUIPMENT_DROP_CHANCE = 0.085F;

    private SlimeEquipmentRules() {
    }

    static void equip(BlueSlimeEntity slime, RandomSource random, DifficultyInstance difficulty) {
        int size = slime.getSize();
        boolean golden = slime.isGoldenVariant();
        float localDifficulty = Mth.clamp(difficulty.getSpecialMultiplier(), 0.0F, 1.0F);
        float difficultyFactor = 0.65F + localDifficulty;

        if (size < BlueSlimeEntity.FULL_SET_SIZE) {
            if (random.nextFloat() < BASE_WEAPON_CHANCE * difficultyFactor) {
                equipSlot(slime, EquipmentSlot.MAINHAND, pickWeapon(random, golden, golden && random.nextFloat() < 0.22F), random, difficulty);
            }
            return;
        }

        float sizeFactor = 1.0F + (size - BlueSlimeEntity.FULL_SET_SIZE) * 0.15F;
        if (random.nextFloat() >= BASE_SET_CHANCE * sizeFactor * difficultyFactor * (golden ? 1.20F : 1.0F)) {
            return;
        }
        // one roll for the material of the whole set
        float roll = random.nextFloat();
        boolean diamond = golden && roll < (size >= 5 ? 0.32F : 0.22F);
        equipSlot(slime, EquipmentSlot.MAINHAND, pickWeapon(random, golden, diamond), random, difficulty);
        for (EquipmentSlot slot : new EquipmentSlot[] {EquipmentSlot.HEAD, EquipmentSlot.CHEST, EquipmentSlot.LEGS, EquipmentSlot.FEET}) {
            equipSlot(slime, slot, golden ? goldenArmor(diamond, slot) : ordinaryArmor(roll, slot), random, difficulty);
        }
    }

    private static void equipSlot(BlueSlimeEntity slime, EquipmentSlot slot, ItemStack stack,
                                  RandomSource random, DifficultyInstance difficulty) {
        if (stack.isEmpty()) {
            return;
        }
        slime.setItemSlot(slot, enchantMaybe(stack, random, difficulty));
        slime.setDropChance(slot, EQUIPMENT_DROP_CHANCE);
    }

    private static ItemStack enchantMaybe(ItemStack stack, RandomSource random, DifficultyInstance difficulty) {
        int enchantability = stack.getEnchantmentValue();
        float chance = Mth.clamp(0.03F + enchantability / 100.0F
                + difficulty.getSpecialMultiplier() * 0.08F, 0.0F, 0.34F);
        if (enchantability <= 0 || random.nextFloat() >= chance) {
            return stack;
        }

        int level = 3 + Math.round(enchantability * 0.55F
                + difficulty.getSpecialMultiplier() * 8.0F);
        return EnchantmentHelper.enchantItem(random, stack, level, false);
    }

    private static ItemStack pickWeapon(RandomSource random, boolean golden, boolean diamond) {
        int weaponType = random.nextInt(3);
        if (golden) {
            if (weaponType == 0) return new ItemStack(diamond ? Items.DIAMOND_SWORD : Items.GOLDEN_SWORD);
            if (weaponType == 1) return new ItemStack(diamond ? Items.DIAMOND_AXE : Items.GOLDEN_AXE);
            return new ItemStack(diamond ? Items.DIAMOND_HOE : Items.GOLDEN_HOE);
        }

        if (weaponType == 0) return new ItemStack(Items.IRON_SWORD);
        if (weaponType == 1) return new ItemStack(Items.IRON_AXE);
        return new ItemStack(Items.IRON_HOE);
    }

    private static ItemStack ordinaryArmor(float roll, EquipmentSlot slot) {
        if (roll < 0.20F) {
            return armorPiece(slot, Items.LEATHER_HELMET, Items.LEATHER_CHESTPLATE,
                    Items.LEATHER_LEGGINGS, Items.LEATHER_BOOTS);
        }
        if (roll < 0.55F) {
            return armorPiece(slot, Items.CHAINMAIL_HELMET, Items.CHAINMAIL_CHESTPLATE,
                    Items.CHAINMAIL_LEGGINGS, Items.CHAINMAIL_BOOTS);
        }
        return armorPiece(slot, Items.IRON_HELMET, Items.IRON_CHESTPLATE,
                Items.IRON_LEGGINGS, Items.IRON_BOOTS);
    }

    private static ItemStack goldenArmor(boolean diamond, EquipmentSlot slot) {
        if (diamond) {
            return armorPiece(slot, Items.DIAMOND_HELMET, Items.DIAMOND_CHESTPLATE,
                    Items.DIAMOND_LEGGINGS, Items.DIAMOND_BOOTS);
        }
        return armorPiece(slot, Items.GOLDEN_HELMET, Items.GOLDEN_CHESTPLATE,
                Items.GOLDEN_LEGGINGS, Items.GOLDEN_BOOTS);
    }

    private static ItemStack armorPiece(EquipmentSlot slot, Item head,
                                        Item chest, Item legs,
                                        Item feet) {
        return switch (slot) {
            case HEAD -> new ItemStack(head);
            case CHEST -> new ItemStack(chest);
            case LEGS -> new ItemStack(legs);
            case FEET -> new ItemStack(feet);
            default -> ItemStack.EMPTY;
        };
    }
}
