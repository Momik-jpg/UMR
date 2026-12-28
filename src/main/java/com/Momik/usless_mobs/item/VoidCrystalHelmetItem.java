package com.Momik.usless_mobs.item;

import com.Momik.usless_mobs.armor.HeartTheme;
import com.Momik.usless_mobs.armor.HeartArmor;
import com.Momik.usless_mobs.armor.ArmorStats;
import com.Momik.usless_mobs.allegiance.AllegiancePath;
import com.Momik.usless_mobs.armor.ArmorGuards;
import com.google.common.collect.ImmutableMultimap;
import com.google.common.collect.Multimap;
import com.Momik.usless_mobs.effect.SlimePowerToggle;
import com.Momik.usless_mobs.Usless_mobs;
import java.util.List;
import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ArmorItem;
import net.minecraft.world.item.ArmorMaterials;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.Level;
import org.jetbrains.annotations.Nullable;

public class VoidCrystalHelmetItem extends ArmorItem implements HeartArmor {
    private static final String NEXT_VOID_GUARD_KEY = "UslessMobsVoidHelmetNextGuard";
    private static final Multimap<Attribute, AttributeModifier> ATTRIBUTES = createAttributes();

    public VoidCrystalHelmetItem(Properties properties) {
        super(ArmorMaterials.NETHERITE, Type.HELMET, properties.durability(ArmorStats.durability(Type.HELMET, ArmorStats.CRYSTAL)));
    }

    private static Multimap<Attribute, AttributeModifier> createAttributes() {
        ImmutableMultimap.Builder<Attribute, AttributeModifier> builder = ImmutableMultimap.builder();
        EquipmentSlot slot = EquipmentSlot.HEAD;
        builder.put(Attributes.ARMOR,                UmrAttributes.addition("void_crystal_helmet", slot, "armor",     "Void crystal helmet armor",     4.0D));
        builder.put(Attributes.ARMOR_TOUGHNESS,      UmrAttributes.addition("void_crystal_helmet", slot, "tough",     "Void crystal helmet toughness", 4.0D));
        builder.put(Attributes.KNOCKBACK_RESISTANCE, UmrAttributes.addition("void_crystal_helmet", slot, "knockback", "Void crystal helmet anchor",    0.18D));
        builder.put(Attributes.MAX_HEALTH,           UmrAttributes.addition("void_crystal_helmet", slot, "health",    "Void crystal helmet vitality",  6.0D));
        return builder.build();
    }

    @Override
    public HeartTheme heartTheme() {
        return HeartTheme.VOID;
    }

    @Override
    public Multimap<Attribute, AttributeModifier> getDefaultAttributeModifiers(EquipmentSlot slot) {
        return slot == EquipmentSlot.HEAD ? ATTRIBUTES : super.getDefaultAttributeModifiers(slot);
    }

    @Override
    public boolean isFoil(ItemStack stack) {
        // Glint only when really enchanted: a forced glint smeared purple over the painted armour.
        return super.isFoil(stack);
    }

    @Override
    public void inventoryTick(ItemStack stack, Level level, Entity entity, int slot, boolean selected) {
        super.inventoryTick(stack, level, entity, slot, selected);
        if (!(entity instanceof Player player) || player.getItemBySlot(getType().getSlot()) != stack) {
            return;
        }
        if (SlimePowerToggle.areEffectsDisabled(player)) {
            return;
        }
        if (level.getMaxLocalRawBrightness(player.blockPosition()) < 8) {
            SlimePowerToggle.applyFiltered(player, MobEffects.NIGHT_VISION, 260, 0);
        }
        if (ArmorGuards.trigger(player, NEXT_VOID_GUARD_KEY, 0.35F, 20 * 45, AllegiancePath.VOID)) {
            ArmorGuards.shadowForm(player, 80);
        }
    }

    @Override
    public @Nullable String getArmorTexture(ItemStack stack, Entity entity, EquipmentSlot slot, String type) {
        return Usless_mobs.MODID + ":textures/models/armor/void_crystal_layer_1.png";
    }

    @Override
    public void appendHoverText(ItemStack stack, @Nullable Level level, List<Component> tooltip, TooltipFlag flag) {
        tooltip.add(Component.translatable("item.usless_mobs.void_crystal_helmet.tooltip.stats").withStyle(ChatFormatting.DARK_PURPLE));
        tooltip.add(Component.translatable("item.usless_mobs.void_crystal_helmet.tooltip.guard").withStyle(ChatFormatting.GRAY));
    }
}
