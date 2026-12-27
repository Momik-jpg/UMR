package com.Momik.usless_mobs.client;

import com.Momik.usless_mobs.entity.BlueSlimeEntity;
import com.Momik.usless_mobs.Usless_mobs;
import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.entity.EntityRenderer;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.SlimeRenderer;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.monster.Slime;

public class BlueSlimeRenderer extends SlimeRenderer {

    private static final ResourceLocation BLUE_TEXTURE = ResourceLocation.tryBuild(Usless_mobs.MODID, "textures/entity/blauer_schleim.png");
    private static final ResourceLocation GOLD_TEXTURE = ResourceLocation.tryBuild(Usless_mobs.MODID, "textures/entity/goldener_schleim.png");
    private static final ResourceLocation STAR_TEXTURE = ResourceLocation.tryBuild(Usless_mobs.MODID, "textures/entity/star_schleim.png");
    private static final ResourceLocation STAR_EYES = ResourceLocation.tryBuild(Usless_mobs.MODID, "textures/entity/star_schleim_eyes.png");

    public BlueSlimeRenderer(EntityRendererProvider.Context context) {
        super(context);
        // First what the slime has swallowed, then the jelly over it (instead of the vanilla shell).
        this.layers.clear();
        this.addLayer(new SlimeEquipmentLayer(this, context.getModelSet()));
        this.addLayer(new SlimeJellyLayer(this, context.getModelSet()));
        this.addLayer(new UmrEyesLayer<>(this, slime -> slime instanceof BlueSlimeEntity blue && blue.isStar() ? STAR_EYES : null));
    }

    @Override
    public void render(Slime slime, float yaw, float partialTicks, PoseStack pose, MultiBufferSource buffers, int light) {
        // the solid core would hide what floats in the jelly; eyes and mouth stay
        this.model.root().getChild("cube").visible = !SlimeEquipmentLayer.hasSwallowed(slime);
        super.render(slime, yaw, partialTicks, pose, buffers, light);
        this.shadowRadius *= BlueSlimeEntity.growth(slime.getSize());
    }

    @Override
    protected void scale(Slime slime, PoseStack pose, float partialTicks) {
        super.scale(slime, pose, partialTicks);
        float growth = BlueSlimeEntity.growth(slime.getSize());
        pose.scale(growth, growth, growth);
    }

    @SuppressWarnings("unchecked")
    public static EntityRenderer<BlueSlimeEntity> createRenderer(EntityRendererProvider.Context context) {
        return (EntityRenderer<BlueSlimeEntity>) (EntityRenderer<?>) new BlueSlimeRenderer(context);
    }

    @Override
    public ResourceLocation getTextureLocation(Slime slime) {
        if (slime instanceof BlueSlimeEntity blueSlime && blueSlime.isStar()) {
            return STAR_TEXTURE;
        }
        if (slime instanceof BlueSlimeEntity blueSlime && blueSlime.isGolden()) {
            return GOLD_TEXTURE;
        }

        return BLUE_TEXTURE;
    }
}
