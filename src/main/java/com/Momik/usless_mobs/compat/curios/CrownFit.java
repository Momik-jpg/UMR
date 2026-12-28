package com.Momik.usless_mobs.compat.curios;

import com.Momik.usless_mobs.item.ArmorOfBalanceItem;
import com.Momik.usless_mobs.item.TruePathArmorItem;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.Item;

/**
 * Where a crown from the Curios crown slot sits: on the brow of a bare head, and as a ring round the top of any helmet.
 * Helmets are the head box blown up by about one pixel (vanilla 10 px wide, the path sets a little less).
 * Over them the crown is a little wider and lower: its band closes round the helmet just above the visor and the
 * helmet shows inside the ring, so head, helmet and crown read as one piece and not as two stacked boxes. The helmets
 * of the path sets take off their own crest (comb, halo, leaf cap, scales) while a crown is worn, see
 * WornTruePathArmorModel.
 */
public final class CrownFit {
    /** Width over a helmet: the band is 11.2 px wide, half a pixel proud of the helmet on every side. */
    public static final float HELMET_SCALE = 1.12F;
    /** The helmets of the path sets lie closer to the head (9.4 px), so the crown does too. */
    private static final float PATH_HELMET_SCALE = 1.05F;
    /** Height over a helmet, kept flat so the head does not grow into a tower. */
    private static final float HELMET_SCALE_Y = 0.95F;
    /** Lower edge of the crown model, and where it closes round a helmet (just above the brow ridge). */
    private static final float CROWN_FOOT = 5.0F;
    private static final float HELMET_BROW = 6.5F;

    private CrownFit() {
    }

    public static boolean overHelmet(LivingEntity entity) {
        return !entity.getItemBySlot(EquipmentSlot.HEAD).isEmpty();
    }

    private static float helmetScale(Item helmet) {
        return helmet instanceof TruePathArmorItem || helmet instanceof ArmorOfBalanceItem ? PATH_HELMET_SCALE : HELMET_SCALE;
    }

    /**
     * Places a worn crown model for this wearer.
     *
     * @param groups the direct children of the model's head
     * @return how far the crown was moved on the head, y down
     */
    public static float place(HumanoidModel<?> crown, LivingEntity entity, Iterable<ModelPart> groups) {
        boolean helmet = overHelmet(entity);
        float scale = helmet ? helmetScale(entity.getItemBySlot(EquipmentSlot.HEAD).getItem()) : 1.0F;
        float scaleY = helmet ? HELMET_SCALE_Y : 1.0F;
        float lift = helmet ? CROWN_FOOT - HELMET_BROW / HELMET_SCALE_Y : 0.0F;
        for (ModelPart group : groups) {
            group.y = lift;
        }
        crown.head.xScale = scale;
        crown.head.yScale = scaleY;
        crown.head.zScale = scale;
        return lift;
    }
}
