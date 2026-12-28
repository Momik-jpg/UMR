package com.Momik.usless_mobs.armor;

import com.Momik.usless_mobs.allegiance.AllegiancePath;
import com.Momik.usless_mobs.effect.KingSlimeCrownEffects;
import com.Momik.usless_mobs.item.ArmorOfBalanceItem;
import com.Momik.usless_mobs.item.TruePathArmorItem;
import com.Momik.usless_mobs.registry.EditionRegister;
import com.Momik.usless_mobs.registry.ModItems;
import java.util.Locale;
import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.player.Player;
import org.jetbrains.annotations.Nullable;

/** A complete armour set with its own active ability ({@link ArmorAbilities}). */
public enum ArmorSet {
    VOID(ChatFormatting.DARK_PURPLE, AllegiancePath.VOID, 12),
    CELESTIAL(ChatFormatting.AQUA, AllegiancePath.CELESTIAL, 10),
    LIVING(ChatFormatting.GREEN, AllegiancePath.LIVING, 16),
    BALANCE(ChatFormatting.GOLD, AllegiancePath.NONE, 14),
    SLIME(ChatFormatting.BLUE, AllegiancePath.NONE, 12);

    public final ChatFormatting color;
    /** Path whose crown strengthens this set, NONE for the sets without a path. */
    public final AllegiancePath path;
    private final int cooldownSeconds;

    ArmorSet(ChatFormatting color, AllegiancePath path, int cooldownSeconds) {
        this.color = color;
        this.path = path;
        this.cooldownSeconds = cooldownSeconds;
    }

    public String key() {
        return name().toLowerCase(Locale.ROOT);
    }

    /** Ticks until the ability can be used again; the matching path crown shortens it by a quarter. */
    public int cooldownTicks(Player player) {
        return PathCrownPower.shorten(player, path, cooldownSeconds * 20);
    }

    public Component abilityName() {
        return Component.translatable("ability.usless_mobs." + key());
    }

    /** Tooltip line: key, name and effect of the ability. */
    public Component abilityTooltip() {
        return Component.translatable("ability.usless_mobs.tooltip", Component.keybind("key.usless_mobs.armor_ability"),
                abilityName(), Component.translatable("ability.usless_mobs." + key() + ".desc", cooldownSeconds)).withStyle(color);
    }

    /** The complete set the player wears, or null. */
    public static @Nullable ArmorSet worn(Player player) {
        TruePathArmorItem.Path truePath = TruePathArmorItem.getWornFullSetPath(player);
        if (truePath != null) {
            return switch (truePath) {
                case VOID -> VOID;
                case CELESTIAL -> CELESTIAL;
                case LIVING -> LIVING;
            };
        }
        if (ArmorOfBalanceItem.hasFullBalanceSet(player)) {
            return BALANCE;
        }
        if (EditionRegister.is(player.getItemBySlot(EquipmentSlot.CHEST), ModItems.SCHLEIMREAKTOR_BRUSTPANZER)
                && wearsKingCrown(player)) {
            return SLIME;
        }
        return null;
    }

    /** One of the two King crowns, in the helmet slot or in the Curios crown slot. */
    public static boolean wearsKingCrown(Player player) {
        var head = player.getItemBySlot(EquipmentSlot.HEAD);
        return EditionRegister.is(head, ModItems.KING_SLIME_KRONE)
                || EditionRegister.is(head, ModItems.NETHERITE_KINGS_KRONE)
                || KingSlimeCrownEffects.isCrownActive(player);
    }
}
