package com.Momik.usless_mobs.compat.curios;

import com.Momik.usless_mobs.item.ArmorOfBalanceItem;
import com.Momik.usless_mobs.item.TruePathArmorItem;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ArmorItem;
import net.minecraft.world.item.ItemStack;

/**
 * How a Curios crown sits on whatever the wearer has in the helmet slot.
 *
 * <p>The path helmets carry their own crest above the helm shell (void brow spike, celestial halo and flame,
 * living trunk and leaf canopy, balance scale on a post). A crown over them is drawn as an open ring a little
 * wider than the helm (inner edge just outside the 10 px leaf canopy), without the velvet cap and top orb that
 * would fill the crest, so the crest stands up inside the crown. Over the balance helm the two side points are
 * left out, because the scale beam runs right above them.
 */
public final class CrownFit {
    public enum Helm { NONE, OTHER, VOID, CELESTIAL, LIVING, BALANCE }

    /** Ring scale over a path helm: band inner edge 4 px * 1.26 = 5.04 px, just outside the 5 px canopy. */
    public static final float PATH_SCALE = 1.26F;
    /** Over any other helmet (vanilla shell, 1 px out): the old 1.2. */
    public static final float OTHER_SCALE = 1.2F;

    private CrownFit() {
    }

    public static Helm of(LivingEntity entity) {
        ItemStack head = entity.getItemBySlot(EquipmentSlot.HEAD);
        if (head.isEmpty()) return Helm.NONE;
        if (head.getItem() instanceof TruePathArmorItem armor && armor.getType() == ArmorItem.Type.HELMET) {
            return switch (armor.getPath()) {
                case VOID -> Helm.VOID;
                case CELESTIAL -> Helm.CELESTIAL;
                case LIVING -> Helm.LIVING;
            };
        }
        if (head.getItem() instanceof ArmorOfBalanceItem armor && armor.getType() == ArmorItem.Type.HELMET) {
            return Helm.BALANCE;
        }
        return Helm.OTHER;
    }

    public static boolean isPathHelm(Helm helm) {
        return helm != Helm.NONE && helm != Helm.OTHER;
    }
}
