package com.Momik.usless_mobs.item;

import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attribute;
import com.google.common.collect.Multimap;
import com.google.common.collect.ImmutableMultimap;
import com.Momik.usless_mobs.allegiance.AllegiancePath;
import com.Momik.usless_mobs.armor.HeartTheme;
import com.Momik.usless_mobs.armor.HeartArmor;
import com.Momik.usless_mobs.armor.ArmorStats;
import com.Momik.usless_mobs.armor.ArmorSet;
import com.Momik.usless_mobs.armor.ArmorGuards;
import com.Momik.usless_mobs.client.WornTruePathArmorModel;
import com.Momik.usless_mobs.effect.SlimePowerToggle;
import com.Momik.usless_mobs.Usless_mobs;
import java.util.List;
import java.util.function.Consumer;
import net.minecraft.ChatFormatting;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.network.chat.Component;
import net.minecraft.world.effect.MobEffects;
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

public class TrueCrownItem extends ArmorItem implements HeartArmor {
    private static final String NEXT_GUARD_KEY = "UslessMobs_TrueCrown_NextGuard";
    private final Path path;
    private final CrownForm form;
    private static final Multimap<Attribute, AttributeModifier> ATTRIBUTES = createAttributes();

    public enum Path {
        BALANCED("item.usless_mobs.true_crown.tooltip.path", "item.usless_mobs.true_crown.tooltip.guard", ChatFormatting.LIGHT_PURPLE);

        private final String pathTooltipKey;
        private final String guardTooltipKey;
        private final ChatFormatting color;

        Path(String pathTooltipKey, String guardTooltipKey, ChatFormatting color) {
            this.pathTooltipKey = pathTooltipKey;
            this.guardTooltipKey = guardTooltipKey;
            this.color = color;
        }
    }

    public TrueCrownItem(Properties properties) {
        this(Path.BALANCED, properties);
    }

    public TrueCrownItem(Path path, Properties properties) {
        this(path, CrownForm.COMBAT, properties);
    }

    public TrueCrownItem(Path path, CrownForm form, Properties properties) {
        super(ArmorMaterials.NETHERITE, Type.HELMET, properties.durability(ArmorStats.durability(Type.HELMET, ArmorStats.CRYSTAL)));
        this.path = path;
        this.form = form;
    }

    /** The crown replaces the balanced helmet: same protection, two more hearts of health. */
    private static Multimap<Attribute, AttributeModifier> createAttributes() {
        ImmutableMultimap.Builder<Attribute, AttributeModifier> builder = ImmutableMultimap.builder();
        EquipmentSlot slot = EquipmentSlot.HEAD;
        builder.put(Attributes.ARMOR,                UmrAttributes.addition("true_crown", slot, "armor",     "Balanced crown armor",     ArmorOfBalanceItem.armorValue(Type.HELMET)));
        builder.put(Attributes.ARMOR_TOUGHNESS,      UmrAttributes.addition("true_crown", slot, "tough",     "Balanced crown toughness", ArmorOfBalanceItem.toughnessValue(Type.HELMET)));
        builder.put(Attributes.KNOCKBACK_RESISTANCE, UmrAttributes.addition("true_crown", slot, "knockback", "Balanced crown poise",     ArmorOfBalanceItem.knockbackValue(Type.HELMET)));
        builder.put(Attributes.MAX_HEALTH,           UmrAttributes.addition("true_crown", slot, "health",    "Balanced crown vitality",  6.0D));
        return builder.build();
    }

    @Override
    public Multimap<Attribute, AttributeModifier> getDefaultAttributeModifiers(EquipmentSlot slot) {
        return slot == EquipmentSlot.HEAD ? ATTRIBUTES : super.getDefaultAttributeModifiers(slot);
    }

    @Override
    public HeartTheme heartTheme() {
        return HeartTheme.BALANCE;
    }

    public CrownForm getForm() {
        return form;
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

        if (level.isClientSide) {
            return;
        }
        if (player.tickCount % 60 == 0) {
            player.removeEffect(MobEffects.DARKNESS);
            player.removeEffect(MobEffects.WITHER);
        }
        // Emergency recovery: the scales swing back, once a minute.
        if (ArmorGuards.trigger(player, NEXT_GUARD_KEY + "_" + path.name(), 0.35F, 1200, AllegiancePath.NONE)) {
            player.heal(6.0F);
            SlimePowerToggle.applyFiltered(player, MobEffects.REGENERATION, 140, 1);
        }
    }

    @Override
    public @Nullable String getArmorTexture(ItemStack stack, Entity entity, EquipmentSlot slot, String type) {
        return Usless_mobs.MODID + ":textures/models/armor/true_balance_layer_1.png";
    }

    @Override
    public void initializeClient(Consumer<IClientItemExtensions> consumer) {
        consumer.accept(new IClientItemExtensions() {
            private HumanoidModel<?> model;

            @Override
            @SuppressWarnings({"rawtypes", "unchecked"})
            public HumanoidModel<?> getHumanoidArmorModel(LivingEntity entity, ItemStack stack, EquipmentSlot slot, HumanoidModel<?> original) {
                if (slot != EquipmentSlot.HEAD) {
                    return original;
                }
                if (model == null) {
                    model = WornTruePathArmorModel.createBalancedCrown();
                }
                ((HumanoidModel) original).copyPropertiesTo((HumanoidModel) model);
                WornTruePathArmorModel.showCrown(model);
                return model;
            }
        });
    }

    @Override
    public void appendHoverText(ItemStack stack, @Nullable Level level, List<Component> tooltip, TooltipFlag flag) {
        tooltip.add(Component.translatable(path.pathTooltipKey).withStyle(path.color));
        tooltip.add(Component.translatable(path.guardTooltipKey).withStyle(ChatFormatting.GOLD));
        tooltip.add(ArmorSet.BALANCE.abilityTooltip());
        tooltip.add(Component.translatable("item.usless_mobs.true_crown.tooltip.unique").withStyle(ChatFormatting.DARK_RED));
    }
}
