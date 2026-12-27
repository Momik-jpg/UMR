package com.Momik.usless_mobs.entity;

import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.DifficultyInstance;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.mysith.enchantment.SlipperyCurseEnchantment;
import net.mysith.registry.ModEnchantments;

/**
 * Base-UMR equipment distribution for naturally spawned blue and golden slimes.
 * Blue slimes carry chainmail and iron, the rare golden variant gold, diamond or
 * enchanted diamond; stronger progression gear belongs to the optional
 * Further Endgame layer. What a slime carries is what it has swallowed: a small one
 * only fits a weapon, from {@link BlueSlimeEntity#FULL_SET_SIZE} on it is a whole
 * adventurer with weapon and full armour of one material, or nothing.
 */
final class SlimeEquipmentRules {
    static final float BASE_WEAPON_CHANCE = 0.16F;
    static final float BASE_SET_CHANCE = 0.16F;
    static final float EQUIPMENT_DROP_CHANCE = 0.15F;
    /** Share of the armour sets of a blue slime that are chainmail; the others are iron. */
    static final float CHAINMAIL_SHARE = 0.45F;
    /** Share of a golden slime's finds that are diamond, and the part of all its finds that is enchanted diamond. */
    static final float DIAMOND_SHARE = 0.36F;
    static final float ENCHANTED_DIAMOND_SHARE = 0.16F;
    /** Chance that a weapon out of a slime is still smeared with jelly, see {@link SlipperyCurseEnchantment}. */
    static final float SLIPPERY_CHANCE = 0.35F;

    private SlimeEquipmentRules() {
    }

    static void equip(BlueSlimeEntity slime, RandomSource random, DifficultyInstance difficulty) {
        int size = slime.getSize();
        boolean golden = slime.isGoldenVariant();
        float localDifficulty = Mth.clamp(difficulty.getSpecialMultiplier(), 0.0F, 1.0F);
        float difficultyFactor = 0.65F + localDifficulty;

        boolean large = size >= BlueSlimeEntity.FULL_SET_SIZE;
        float chance = large
                ? BASE_SET_CHANCE * (1.0F + (size - BlueSlimeEntity.FULL_SET_SIZE) * 0.15F) * (golden ? 1.20F : 1.0F)
                : BASE_WEAPON_CHANCE;
        if (random.nextFloat() >= chance * difficultyFactor) {
            return;
        }
        // one roll for the material of everything it carries
        float roll = random.nextFloat();
        boolean diamond = golden && roll < DIAMOND_SHARE;
        boolean enchanted = golden && roll < ENCHANTED_DIAMOND_SHARE;
        equipSlot(slime, EquipmentSlot.MAINHAND, pickWeapon(random, golden, diamond), enchanted, random, difficulty);
        if (!large) {
            return;
        }
        for (EquipmentSlot slot : new EquipmentSlot[] {EquipmentSlot.HEAD, EquipmentSlot.CHEST, EquipmentSlot.LEGS, EquipmentSlot.FEET}) {
            equipSlot(slime, slot, golden ? goldenArmor(diamond, slot) : ordinaryArmor(roll, slot), enchanted, random, difficulty);
        }
    }

    /** Called when the slime dies, before its gear drops: the curse is a surprise, it does not show inside the slime. */
    static void smearWeapon(BlueSlimeEntity slime, RandomSource random) {
        ItemStack weapon = slime.getMainHandItem();
        if (ModEnchantments.SLIPPERY_CURSE.get().canEnchant(weapon) && !SlipperyCurseEnchantment.isOn(weapon)
                && random.nextFloat() < SLIPPERY_CHANCE) {
            weapon.enchant(ModEnchantments.SLIPPERY_CURSE.get(), 1);
        }
    }

    private static void equipSlot(BlueSlimeEntity slime, EquipmentSlot slot, ItemStack stack,
                                  boolean enchanted, RandomSource random, DifficultyInstance difficulty) {
        if (stack.isEmpty()) {
            return;
        }
        slime.setItemSlot(slot, enchantMaybe(stack, enchanted, random, difficulty));
        slime.setDropChance(slot, EQUIPMENT_DROP_CHANCE);
    }

    private static ItemStack enchantMaybe(ItemStack stack, boolean always, RandomSource random, DifficultyInstance difficulty) {
        int enchantability = stack.getEnchantmentValue();
        float chance = Mth.clamp(0.03F + enchantability / 100.0F
                + difficulty.getSpecialMultiplier() * 0.08F, 0.0F, 0.34F);
        if (enchantability <= 0 || !always && random.nextFloat() >= chance) {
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
        if (roll < CHAINMAIL_SHARE) {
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
