package com.Momik.usless_mobs.item;

import com.Momik.usless_mobs.armor.HeartTheme;
import com.Momik.usless_mobs.armor.HeartArmor;
import com.Momik.usless_mobs.armor.ArmorStats;
import com.Momik.usless_mobs.allegiance.AllegiancePath;
import com.Momik.usless_mobs.armor.ArmorSet;
import com.Momik.usless_mobs.armor.ArmorGuards;
import com.google.common.collect.ImmutableMultimap;
import com.google.common.collect.Multimap;
import com.Momik.usless_mobs.effect.SlimePowerToggle;
import com.Momik.usless_mobs.registry.ModEffects;
import com.Momik.usless_mobs.Usless_mobs;
import java.util.List;
import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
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
import net.minecraft.world.phys.Vec3;
import org.jetbrains.annotations.Nullable;

public class SlimeReactorChestplateItem extends ArmorItem implements HeartArmor {
    private static final String NEXT_GUARD_KEY = "UslessMobs_SlimeReactor_NextGuard";
    private static final double REACTOR_ARMOR = 9.0D;
    private static final double REACTOR_TOUGHNESS = 4.0D;
    private static final double REACTOR_KNOCKBACK_RESISTANCE = 0.25D;
    private static final Multimap<Attribute, AttributeModifier> REACTOR_ATTRIBUTES = createReactorAttributes();

    public SlimeReactorChestplateItem(Properties properties) {
        super(ArmorMaterials.NETHERITE, Type.CHESTPLATE, properties.durability(ArmorStats.durability(Type.CHESTPLATE, ArmorStats.CRYSTAL)));
    }

    private static Multimap<Attribute, AttributeModifier> createReactorAttributes() {
        ImmutableMultimap.Builder<Attribute, AttributeModifier> builder = ImmutableMultimap.builder();
        EquipmentSlot slot = EquipmentSlot.CHEST;
        builder.put(Attributes.ARMOR,                UmrAttributes.addition("slime_reactor", slot, "armor",     "Slime reactor armor",               REACTOR_ARMOR));
        builder.put(Attributes.ARMOR_TOUGHNESS,      UmrAttributes.addition("slime_reactor", slot, "tough",     "Slime reactor toughness",           REACTOR_TOUGHNESS));
        builder.put(Attributes.KNOCKBACK_RESISTANCE, UmrAttributes.addition("slime_reactor", slot, "knockback", "Slime reactor knockback resistance", REACTOR_KNOCKBACK_RESISTANCE));
        builder.put(Attributes.MAX_HEALTH,           UmrAttributes.addition("slime_reactor", slot, "health",    "Slime reactor vitality",            6.0D));
        return builder.build();
    }

    @Override
    public boolean isFoil(ItemStack stack) {
        // Glint only when really enchanted: a forced glint smeared purple over the painted armour.
        return super.isFoil(stack);
    }

    @Override
    public HeartTheme heartTheme() {
        return HeartTheme.SLIME;
    }

    @Override
    public Multimap<Attribute, AttributeModifier> getDefaultAttributeModifiers(EquipmentSlot slot) {
        return slot == EquipmentSlot.CHEST ? REACTOR_ATTRIBUTES : super.getDefaultAttributeModifiers(slot);
    }

    @Override
    public @Nullable String getArmorTexture(ItemStack stack, Entity entity, EquipmentSlot slot, String type) {
        return Usless_mobs.MODID + ":textures/models/armor/schleimreaktor_layer_1.png";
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

        player.fallDistance = Math.min(player.fallDistance, 1.0F);
        SlimePowerToggle.applyFiltered(player, ModEffects.ELASTICITY.get(), 60, 0);
        SlimePowerToggle.applyFiltered(player, ModEffects.GOLDEN_FLOW.get(), 60, 0);   // also puts out fire

        // Below 40 % the reactor runs hot: Golden Flow II for eight seconds.
        if (ArmorGuards.trigger(player, NEXT_GUARD_KEY, 0.40F, 900, AllegiancePath.NONE)) {
            SlimePowerToggle.applyFiltered(player, ModEffects.GOLDEN_FLOW.get(), 160, 1);
        }

        if (!player.onGround() && player.isShiftKeyDown() && player.getDeltaMovement().y < 0.0D) {
            Vec3 movement = player.getDeltaMovement();
            player.setDeltaMovement(movement.x, Math.max(movement.y, -0.12D), movement.z);
            player.fallDistance = 0.0F;
        }

        if (player.onGround() && player.isSprinting() && player.tickCount % 14 == 0) {
            Vec3 lookDirection = player.getLookAngle();
            player.push(lookDirection.x * 0.10D, 0.035D, lookDirection.z * 0.10D);
            player.hasImpulse = true;
        }
    }

    @Override
    public void appendHoverText(ItemStack stack, @Nullable Level level, List<Component> tooltip, TooltipFlag flag) {
        tooltip.add(Component.translatable("item.usless_mobs.schleimreaktor_brustpanzer.tooltip.stats").withStyle(ChatFormatting.AQUA));
        tooltip.add(Component.translatable("item.usless_mobs.schleimreaktor_brustpanzer.tooltip.mobility").withStyle(ChatFormatting.BLUE));
        tooltip.add(Component.translatable("item.usless_mobs.schleimreaktor_brustpanzer.tooltip.guard").withStyle(ChatFormatting.GOLD));
        tooltip.add(Component.translatable("item.usless_mobs.schleimreaktor_brustpanzer.tooltip.set_bonus").withStyle(ChatFormatting.LIGHT_PURPLE));
        tooltip.add(ArmorSet.SLIME.abilityTooltip());
    }
}
