package com.Momik.usless_mobs.compat.curios;

import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;

/**
 * Where a crown from the Curios crown slot sits: on the brow of a bare head, and as a ring round the top of any helmet.
 * All helmets, vanilla and ours, are the head box blown up by about one pixel (10.1 px wide, top 9 px above the neck).
 * Over them the crown is a little wider and lower: its band closes round the helmet just above the visor and the
 * helmet shows inside the ring, so head, helmet and crown read as one piece and not as two stacked boxes. The helmets
 * of the path sets take off their own crest (comb, halo, leaf cap, scales) while a crown is worn, see
 * WornTruePathArmorModel.
 */
public final class CrownFit {
    /** Width over a helmet: the band is 11.2 px wide, half a pixel proud of the helmet on every side. */
    public static final float HELMET_SCALE = 1.12F;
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

    /**
     * Places a worn crown model for this wearer.
     *
     * @param groups the direct children of the model's head
     */
    public static void place(HumanoidModel<?> crown, LivingEntity entity, Iterable<ModelPart> groups) {
        boolean helmet = overHelmet(entity);
        float scale = helmet ? HELMET_SCALE : 1.0F;
        float scaleY = helmet ? HELMET_SCALE_Y : 1.0F;
        float lift = helmet ? CROWN_FOOT - HELMET_BROW / HELMET_SCALE_Y : 0.0F;
        for (ModelPart group : groups) {
            group.y = lift;
        }
        crown.head.xScale = scale;
        crown.head.yScale = scaleY;
        crown.head.zScale = scale;
    }
}
