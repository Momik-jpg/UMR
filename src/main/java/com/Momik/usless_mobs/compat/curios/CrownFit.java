package com.Momik.usless_mobs.compat.curios;

import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;

/**
 * Where a crown from the Curios crown slot sits: on the brow of a bare head, on top of any helmet. All helmets, vanilla
 * and ours, are the head box blown up by about one pixel, so their top lies 9 px above the neck. The crown is drawn a
 * little narrower than that and stands on it like on a cushion; it never comes down over the visor. The helmets of the
 * path sets take off their own crest (halo, leaf canopy, scales) while a crown is worn, see WornTruePathArmorModel.
 */
public final class CrownFit {
    /** Crown width over a helmet: the 11 px lip becomes 10.1 px, the width of the helmet. */
    public static final float HELMET_SCALE = 0.92F;
    /** Lower edge of the crown model, and where it stands on a helmet (sunk in slightly, so no gap shows). */
    private static final float CROWN_FOOT = 5.0F;
    private static final float HELMET_TOP = 8.8F;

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
        float lift = helmet ? CROWN_FOOT - HELMET_TOP / HELMET_SCALE : 0.0F;
        for (ModelPart group : groups) {
            group.y = lift;
        }
        crown.head.xScale = scale;
        crown.head.yScale = scale;
        crown.head.zScale = scale;
    }
}
