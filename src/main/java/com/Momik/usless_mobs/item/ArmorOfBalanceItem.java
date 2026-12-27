package com.Momik.usless_mobs.item;

import com.Momik.usless_mobs.allegiance.AllegiancePath;
import com.Momik.usless_mobs.armor.HeartTheme;
import com.Momik.usless_mobs.armor.HeartArmor;
import com.Momik.usless_mobs.armor.ArmorStats;
import com.Momik.usless_mobs.armor.ArmorSet;
import com.Momik.usless_mobs.armor.ArmorGuards;
import com.google.common.collect.ImmutableMultimap;
import com.google.common.collect.Multimap;
import com.Momik.usless_mobs.client.WornTruePathArmorModel;
import com.Momik.usless_mobs.effect.SlimePowerToggle;
import com.Momik.usless_mobs.registry.EditionRegister;
import com.Momik.usless_mobs.registry.ModItems;
import com.Momik.usless_mobs.Usless_mobs;
import java.util.function.Consumer;
import java.util.List;
import net.minecraft.ChatFormatting;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.network.chat.Component;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.ai.attributes.Attribute;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ArmorItem;
import net.minecraft.world.item.ArmorMaterials;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.Level;
import net.minecraftforge.client.extensions.common.IClientItemExtensions;
import org.jetbrains.annotations.Nullable;

public class ArmorOfBalanceItem extends ArmorItem implements HeartArmor {
    private static final String NEXT_GUARD_KEY = "UslessMobs_ArmorOfBalance_NextGuard";
    private final Multimap<Attribute, AttributeModifier> attributes;

    public ArmorOfBalanceItem(Type type, Properties properties) {
        super(ArmorMaterials.NETHERITE, type, properties.durability(ArmorStats.durability(type, ArmorStats.CRYSTAL)));
        this.attributes = createAttributes(type);
    }

    @Override
    public HeartTheme heartTheme() {
        return HeartTheme.BALANCE;
    }

    private static Multimap<Attribute, AttributeModifier> createAttributes(Type type) {
        ImmutableMultimap.Builder<Attribute, AttributeModifier> builder = ImmutableMultimap.builder();
        EquipmentSlot slot = type.getSlot();
        builder.put(Attributes.ARMOR,                UmrAttributes.addition("balance", slot, "armor",     "Armor of Balance armor",     armorValue(type)));
        builder.put(Attributes.ARMOR_TOUGHNESS,      UmrAttributes.addition("balance", slot, "tough",     "Armor of Balance toughness", toughnessValue(type)));
        builder.put(Attributes.KNOCKBACK_RESISTANCE, UmrAttributes.addition("balance", slot, "knockback", "Armor of Balance poise",     knockbackValue(type)));
        // +12 health for the full set: six special hearts
        builder.put(Attributes.MAX_HEALTH, UmrAttributes.addition("balance", slot, "health", "Armor of Balance vitality", healthValue(type)));
        if (type == Type.BOOTS) {
            builder.put(Attributes.MOVEMENT_SPEED, UmrAttributes.multiplyTotal("balance", slot, "speed", "Armor of Balance stride", 0.05D));
        }
        return builder.build();
    }

    static double healthValue(Type type) {
        return switch (type) {
            case HELMET, BOOTS -> 2.0D;
            case CHESTPLATE, LEGGINGS -> 4.0D;
        };
    }

    static double armorValue(Type type) {
        return switch (type) {
            case HELMET, BOOTS -> 4.0D;
            case CHESTPLATE -> 9.0D;
            case LEGGINGS -> 7.0D;
        };
    }

    static double toughnessValue(Type type) {
        return 4.0D;
    }

    static double knockbackValue(Type type) {
        return type == Type.CHESTPLATE ? 0.22D : 0.16D;
    }

    @Override
    public Multimap<Attribute, AttributeModifier> getDefaultAttributeModifiers(EquipmentSlot slot) {
        return slot == getType().getSlot() ? attributes : super.getDefaultAttributeModifiers(slot);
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
        // counted once, by the chestplate
        if (level.isClientSide || getType() != Type.CHESTPLATE || !hasFullBalanceSet(player)) {
            return;
        }
        if (player.tickCount % 120 == 0 && player.getHealth() < player.getMaxHealth()) {
            player.heal(1.0F);
        }
        if (ArmorGuards.trigger(player, NEXT_GUARD_KEY, 0.35F, 1200, AllegiancePath.NONE)) {
            SlimePowerToggle.applyFiltered(player, MobEffects.REGENERATION, 120, 1);
        }
    }

    /** All four pieces; the balanced crown counts as the helmet. */
    public static boolean hasFullBalanceSet(Player player) {
        return (EditionRegister.is(player.getItemBySlot(EquipmentSlot.HEAD), ModItems.ARMOR_OF_BALANCE_HELMET)
                || player.getItemBySlot(EquipmentSlot.HEAD).getItem() instanceof TrueCrownItem)
                && EditionRegister.is(player.getItemBySlot(EquipmentSlot.CHEST), ModItems.ARMOR_OF_BALANCE_CHESTPLATE)
                && EditionRegister.is(player.getItemBySlot(EquipmentSlot.LEGS), ModItems.ARMOR_OF_BALANCE_LEGGINGS)
                && EditionRegister.is(player.getItemBySlot(EquipmentSlot.FEET), ModItems.ARMOR_OF_BALANCE_BOOTS);
    }

    @Override
    public @Nullable String getArmorTexture(ItemStack stack, Entity entity, EquipmentSlot slot, String type) {
        String layer = getType() == Type.LEGGINGS ? "_layer_2.png" : "_layer_1.png";
        return Usless_mobs.MODID + ":textures/models/armor/true_balance" + layer;
    }

    @Override
    public void initializeClient(Consumer<IClientItemExtensions> consumer) {
        consumer.accept(new IClientItemExtensions() {
            private HumanoidModel<?> model;

            @Override
            @SuppressWarnings({"rawtypes", "unchecked"})
            public HumanoidModel<?> getHumanoidArmorModel(LivingEntity entity, ItemStack stack, EquipmentSlot slot, HumanoidModel<?> original) {
                if (slot != getType().getSlot()) {
                    return original;
                }
                if (model == null) {
                    model = WornTruePathArmorModel.createBalanced(getType());
                }
                ((HumanoidModel) original).copyPropertiesTo((HumanoidModel) model);
                WornTruePathArmorModel.showForType(model, getType());
                WornTruePathArmorModel.showCrest(model, getType(), entity);
                return model;
            }
        });
    }

    @Override
    public void appendHoverText(ItemStack stack, @Nullable Level level, List<Component> tooltip, TooltipFlag flag) {
        tooltip.add(Component.translatable("item.usless_mobs.armor_of_balance.tooltip.stats").withStyle(ChatFormatting.GOLD));
        tooltip.add(Component.translatable("item.usless_mobs.armor_of_balance.tooltip.set_bonus").withStyle(ChatFormatting.AQUA));
        tooltip.add(ArmorSet.BALANCE.abilityTooltip());
    }
}
