package com.Momik.usless_mobs.item;

import com.Momik.usless_mobs.armor.HeartTheme;
import com.Momik.usless_mobs.armor.HeartArmor;
import com.Momik.usless_mobs.armor.ArmorStats;
import com.Momik.usless_mobs.allegiance.AllegiancePath;
import com.Momik.usless_mobs.armor.ArmorGuards;
import com.google.common.collect.ImmutableMultimap;
import com.google.common.collect.Multimap;
import com.Momik.usless_mobs.effect.SlimePowerToggle;
import com.Momik.usless_mobs.registry.EditionRegister;
import com.Momik.usless_mobs.registry.ModItems;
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

public class LivingCrystalHelmetItem extends ArmorItem implements HeartArmor {
    private static final String NEXT_GUARD_KEY = "UslessMobsLivingHelmetNextGuard";
    private static final int GUARD_COOLDOWN_TICKS = 20 * 45;
    private static final Multimap<Attribute, AttributeModifier> ATTRIBUTES = createAttributes();

    public LivingCrystalHelmetItem(Properties properties) {
        super(ArmorMaterials.NETHERITE, Type.HELMET, properties.durability(ArmorStats.durability(Type.HELMET, ArmorStats.CRYSTAL)));
    }

    private static Multimap<Attribute, AttributeModifier> createAttributes() {
        ImmutableMultimap.Builder<Attribute, AttributeModifier> builder = ImmutableMultimap.builder();
        EquipmentSlot slot = EquipmentSlot.HEAD;
        builder.put(Attributes.ARMOR,                UmrAttributes.addition("living_crystal_helmet", slot, "armor",     "Living crystal helmet armor",     4.0D));
        builder.put(Attributes.ARMOR_TOUGHNESS,      UmrAttributes.addition("living_crystal_helmet", slot, "tough",     "Living crystal helmet toughness", 4.0D));
        builder.put(Attributes.KNOCKBACK_RESISTANCE, UmrAttributes.addition("living_crystal_helmet", slot, "knockback", "Living crystal helmet roots",     0.12D));
        builder.put(Attributes.MAX_HEALTH,           UmrAttributes.addition("living_crystal_helmet", slot, "health",    "Living crystal helmet vitality",  6.0D));
        return builder.build();
    }

    @Override
    public HeartTheme heartTheme() {
        return HeartTheme.LIVING;
    }

    @Override
    public Multimap<Attribute, AttributeModifier> getDefaultAttributeModifiers(EquipmentSlot slot) {
        return slot == EquipmentSlot.HEAD ? ATTRIBUTES : super.getDefaultAttributeModifiers(slot);
    }

    @Override
    public boolean isFoil(ItemStack stack) {
        // Glint only when really enchanted: a forced glint smeared purple over the painted 3D model.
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
        if (ArmorGuards.trigger(player, NEXT_GUARD_KEY, 0.40F, GUARD_COOLDOWN_TICKS, AllegiancePath.LIVING)) {
            SlimePowerToggle.applyFiltered(player, MobEffects.REGENERATION, 100, 0);
            if (isWearingLivingBoots(player)) {
                ArmorGuards.barkSkin(player, 80);
            }
        }
    }

    private static boolean isWearingLivingBoots(Player player) {
        return EditionRegister.is(player.getItemBySlot(EquipmentSlot.FEET), ModItems.LIVING_ROOT_BOOTS);
    }

    @Override
    public @Nullable String getArmorTexture(ItemStack stack, Entity entity, EquipmentSlot slot, String type) {
        return Usless_mobs.MODID + ":textures/models/armor/living_crystal_layer_1.png";
    }

    @Override
    public void appendHoverText(ItemStack stack, @Nullable Level level, List<Component> tooltip, TooltipFlag flag) {
        tooltip.add(Component.translatable("item.usless_mobs.living_crystal_helmet.tooltip.stats").withStyle(ChatFormatting.GREEN));
        tooltip.add(Component.translatable("item.usless_mobs.living_crystal_helmet.tooltip.guard").withStyle(ChatFormatting.GOLD));
        tooltip.add(Component.translatable("item.usless_mobs.living_crystal_helmet.tooltip.set_bonus").withStyle(ChatFormatting.DARK_GREEN));
    }
}
