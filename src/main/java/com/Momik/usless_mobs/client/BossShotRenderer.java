package com.Momik.usless_mobs.client;

import com.Momik.usless_mobs.entity.boss.BossShot;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.entity.EntityRenderer;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.ItemRenderer;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.inventory.InventoryMenu;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.phys.Vec3;

/** Blocks and skulls fly nose first like a wither skull, flat items face the camera like a snowball. */
public final class BossShotRenderer extends EntityRenderer<BossShot> {
    private static final float BLOCK_SCALE = 1.5F;
    private static final float ITEM_SCALE = 1.6F;
    private final ItemRenderer items;

    public BossShotRenderer(EntityRendererProvider.Context context) {
        super(context);
        this.items = context.getItemRenderer();
    }

    @Override
    public void render(BossShot shot, float yaw, float partialTick, PoseStack pose, MultiBufferSource buffers, int light) {
        boolean solid = shot.getItem().getItem() instanceof BlockItem;
        pose.pushPose();
        pose.translate(0.0F, shot.getBbHeight() * 0.5F, 0.0F);
        if (solid) {
            Vec3 way = shot.getDeltaMovement();
            pose.mulPose(Axis.YP.rotation((float) Mth.atan2(way.x, way.z)));
            pose.mulPose(Axis.XP.rotation((float) -Mth.atan2(way.y, way.horizontalDistance())));
            pose.scale(BLOCK_SCALE, BLOCK_SCALE, BLOCK_SCALE);
        } else {
            pose.mulPose(this.entityRenderDispatcher.cameraOrientation());
            pose.mulPose(Axis.YP.rotationDegrees(180.0F));
            pose.scale(ITEM_SCALE, ITEM_SCALE, ITEM_SCALE);
        }
        this.items.renderStatic(shot.getItem(), solid ? ItemDisplayContext.FIXED : ItemDisplayContext.GROUND, LightTexture.FULL_BRIGHT,
                OverlayTexture.NO_OVERLAY, pose, buffers, shot.level(), shot.getId());
        pose.popPose();
        super.render(shot, yaw, partialTick, pose, buffers, light);
    }

    @Override
    public ResourceLocation getTextureLocation(BossShot shot) {
        return InventoryMenu.BLOCK_ATLAS;
    }
}
