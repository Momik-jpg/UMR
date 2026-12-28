package net.mysith.client;

import com.Momik.usless_mobs.client.BossDeathRays;
import net.minecraft.client.renderer.MultiBufferSource;
import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.renderer.entity.EntityRenderer;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.mysith.entity.VoidReaperEntity;
import software.bernie.geckolib.renderer.GeoEntityRenderer;
import com.Momik.usless_mobs.client.UmrEyesGlowLayer;

public class VoidReaperRenderer extends GeoEntityRenderer<VoidReaperEntity> {
    public VoidReaperRenderer(EntityRendererProvider.Context context) {
        super(context, new VoidReaperModel());
        this.shadowRadius = 0.65F;
        this.addRenderLayer(new UmrEyesGlowLayer<>(this)); // eyes, clasp, gem and the blade's edge glow
    }

    public static EntityRenderer<VoidReaperEntity> createRenderer(EntityRendererProvider.Context context) {
        return new VoidReaperRenderer(context);
    }

    @Override
    public void render(VoidReaperEntity boss, float yaw, float partialTick, PoseStack pose, MultiBufferSource buffers, int light) {
        super.render(boss, yaw, partialTick, pose, buffers, light);
        BossDeathRays.render(boss, partialTick, pose, buffers);
    }

    @Override
    public int getPackedOverlay(VoidReaperEntity boss, float whiten, float partialTick) {
        int usual = super.getPackedOverlay(boss, whiten, partialTick);
        return BossDeathRays.overlay(boss, partialTick, usual);
    }

    @Override
    protected float getDeathMaxRotation(VoidReaperEntity entity) {
        return 0; // The Blockbench death clip animates the fall; no vanilla side flop.
    }
}
