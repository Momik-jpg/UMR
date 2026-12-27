package com.Momik.usless_mobs.client;

import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.VertexConsumer;
import org.joml.Matrix4f;
import org.joml.Vector3f;
import software.bernie.geckolib.cache.object.GeoQuad;
import software.bernie.geckolib.core.animatable.GeoAnimatable;
import software.bernie.geckolib.renderer.GeoRenderer;

/**
 * For models whose texture already carries the shading of the rounded body (tools/blockbench/mobs/_form.py,
 * {@code round_light}). The game lights an entity face by its direction only: top 1.0, front 0.74, side 0.5.
 * On bodies made of many small steps that draws every step as a bright line, and the lines jump when the mob
 * turns. Here every face reports "up", so it gets full light and the smooth shading comes from the texture.
 * Block light, night, hurt flash and tints work as usual.
 */
public interface BakedLightRenderer<T extends GeoAnimatable> extends GeoRenderer<T> {
    /** False for models that were painted for the game's own direction light. */
    default boolean usesBakedLight() {
        return true;
    }

    @Override
    default void createVerticesOfQuad(GeoQuad quad, Matrix4f poseState, Vector3f normal, VertexConsumer buffer,
                                      int packedLight, int packedOverlay, float red, float green, float blue, float alpha) {
        if (this.usesBakedLight()) {
            // world "up" in view space, the space of the light directions
            normal.set(0.0F, 1.0F, 0.0F).mulTranspose(RenderSystem.getInverseViewRotationMatrix());
        }
        GeoRenderer.super.createVerticesOfQuad(quad, poseState, normal, buffer, packedLight, packedOverlay, red, green, blue, alpha);
    }
}
