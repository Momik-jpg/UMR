package com.Momik.usless_mobs.armor;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.item.ItemStack;

/** The special hearts of the worn armour, one entry per heart in the order helmet, chestplate, leggings, boots. */
public final class SpecialHearts {
    private static final EquipmentSlot[] SLOTS = {EquipmentSlot.HEAD, EquipmentSlot.CHEST, EquipmentSlot.LEGS, EquipmentSlot.FEET};

    private SpecialHearts() {
    }

    public static List<HeartTheme> of(LivingEntity wearer) {
        List<HeartTheme> hearts = new ArrayList<>();
        for (EquipmentSlot slot : SLOTS) {
            ItemStack stack = wearer.getItemBySlot(slot);
            if (stack.getItem() instanceof HeartArmor armor) {
                for (int i = 0; i < Math.round(bonusHealth(stack, slot) / HeartLayout.NORMAL_HEALTH); i++) {
                    hearts.add(armor.heartTheme());
                }
            }
        }
        return hearts;
    }

    public static double bonusHealth(ItemStack stack, EquipmentSlot slot) {
        return stack.getAttributeModifiers(slot).get(Attributes.MAX_HEALTH).stream()
                .filter(modifier -> modifier.getOperation() == AttributeModifier.Operation.ADDITION)
                .mapToDouble(AttributeModifier::getAmount).sum();
    }
}
