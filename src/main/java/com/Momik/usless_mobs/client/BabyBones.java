package com.Momik.usless_mobs.client;

import com.Momik.usless_mobs.entity.BabyShape;
import com.mojang.blaze3d.vertex.PoseStack;
import software.bernie.geckolib.cache.object.GeoBone;

/**
 * Gives young mobs their own proportions ({@link BabyShape}). Works on the pose around a bone, not on the bone itself:
 * models are shared by all mobs of a kind, and bone scales belong to the animation clips.
 */
final class BabyBones {
    private BabyBones() {
    }

    /** Call inside a pushed pose, before the bone (and with it its children) is drawn. */
    static void shape(PoseStack pose, GeoBone bone, BabyShape shape) {
        // the parts right below the root sink, so a dying cub that rolls over still lies on the ground
        if (bone.getParent() != null && bone.getParent().getParent() == null) {
            pose.translate(0.0F, -shape.drop() / 16.0F, 0.0F);
        }
        float[] scale = shape.scaleOf(bone.getName());
        if (scale != null) {
            float x = bone.getPivotX() / 16.0F;
            float y = bone.getPivotY() / 16.0F;
            float z = bone.getPivotZ() / 16.0F;
            float lift = bone.getName().equals("head") ? shape.lift() / 16.0F : 0.0F;
            pose.translate(x, y + lift, z + lift);
            pose.scale(scale[0], scale[1], scale[2]);
            pose.translate(-x, -y, -z);
        }
    }
}
