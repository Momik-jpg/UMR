package com.Momik.usless_mobs.client;

import com.Momik.usless_mobs.entity.MirrorMageEntity;
import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.entity.EntityRendererProvider;

/** Draws the Mirror Mage, or the Caravan Trader he pretends to be. */
public final class MirrorMageRenderer extends BlockbenchMobRenderer<MirrorMageEntity> {
    private final BlockbenchMobRenderer<MirrorMageEntity> trader;

    public MirrorMageRenderer(EntityRendererProvider.Context context) {
        super(context, "mirror_mage", 0.94F, 0.5F);
        this.trader = new BlockbenchMobRenderer<>(context, "caravan_trader", 0.94F, 0.5F);
    }

    @Override
    public void render(MirrorMageEntity mage, float yaw, float partialTick, PoseStack pose, MultiBufferSource buffers, int light) {
        if (mage.isDisguised()) {
            this.trader.render(mage, yaw, partialTick, pose, buffers, light);
            this.shadowRadius = 0.0F;
        } else {
            super.render(mage, yaw, partialTick, pose, buffers, light);
        }
    }
}
