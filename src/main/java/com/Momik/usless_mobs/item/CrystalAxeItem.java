package com.Momik.usless_mobs.item;

import com.Momik.usless_mobs.client.weapon.WeaponClientExtensions;
import com.Momik.usless_mobs.item.weapon.UmrWeapon;
import com.Momik.usless_mobs.item.weapon.WeaponFx;
import com.Momik.usless_mobs.item.weapon.WeaponKind;
import java.util.function.Consumer;
import java.util.List;
import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.AxeItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Tier;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.Level;
import net.minecraftforge.client.extensions.common.IClientItemExtensions;
import org.jetbrains.annotations.Nullable;

/** Crystal path axe (void, celestial, living, balance): a tool and a one-handed weapon with the UMR chop and trail. */
public class CrystalAxeItem extends AxeItem implements UmrWeapon {
    private final WeaponFx fx;
    private final String tooltipKey;
    private final ChatFormatting color;

    public CrystalAxeItem(Tier tier, float attackDamage, float attackSpeed, Properties properties,
                          WeaponFx fx, String tooltipKey, ChatFormatting color) {
        super(tier, attackDamage, attackSpeed, properties);
        this.fx = fx;
        this.tooltipKey = tooltipKey;
        this.color = color;
    }

    @Override
    public boolean isFoil(ItemStack stack) {
        return true;
    }

    @Override
    public void appendHoverText(ItemStack stack, @Nullable Level level, List<Component> tooltip, TooltipFlag flag) {
        tooltip.add(Component.translatable(tooltipKey).withStyle(color));
    }

    @Override
    public WeaponKind weaponKind() {
        return WeaponKind.AXE;
    }

    @Override
    public WeaponFx weaponFx() {
        return fx;
    }

    @Override
    public void initializeClient(Consumer<IClientItemExtensions> consumer) {
        consumer.accept(WeaponClientExtensions.of(this));
    }
}
