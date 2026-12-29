package com.Momik.usless_mobs.client;

import com.Momik.usless_mobs.entity.MirrorDecoyEntity;
import com.mojang.blaze3d.vertex.PoseStack;
import java.util.UUID;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.HumanoidArmorModel;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.PlayerModel;
import net.minecraft.client.model.geom.ModelLayers;
import net.minecraft.client.multiplayer.ClientPacketListener;
import net.minecraft.client.multiplayer.PlayerInfo;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.MobRenderer;
import net.minecraft.client.renderer.entity.layers.HumanoidArmorLayer;
import net.minecraft.client.renderer.entity.layers.ItemInHandLayer;
import net.minecraft.client.resources.DefaultPlayerSkin;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.InteractionHand;

/** Draws the decoy like the player it mirrors: his skin, his arms, his gear. */
public class MirrorDecoyRenderer extends MobRenderer<MirrorDecoyEntity, PlayerModel<MirrorDecoyEntity>> {
    private final PlayerModel<MirrorDecoyEntity> wide;
    private final PlayerModel<MirrorDecoyEntity> slim;

    public MirrorDecoyRenderer(EntityRendererProvider.Context context) {
        super(context, new PlayerModel<>(context.bakeLayer(ModelLayers.PLAYER), false), 0.0F); // like the mage's images: no shadow
        this.wide = this.model;
        this.slim = new PlayerModel<>(context.bakeLayer(ModelLayers.PLAYER_SLIM), true);
        this.addLayer(new HumanoidArmorLayer<>(this, new HumanoidArmorModel<>(context.bakeLayer(ModelLayers.PLAYER_INNER_ARMOR)),
                new HumanoidArmorModel<>(context.bakeLayer(ModelLayers.PLAYER_OUTER_ARMOR)), context.getModelManager()));
        this.addLayer(new ItemInHandLayer<>(this, context.getItemInHandRenderer()));
    }

    private static PlayerInfo info(MirrorDecoyEntity decoy) {
        ClientPacketListener connection = Minecraft.getInstance().getConnection();
        UUID owner = decoy.getOwnerId();
        return connection == null || owner == null ? null : connection.getPlayerInfo(owner);
    }

    @Override
    public void render(MirrorDecoyEntity decoy, float yaw, float partialTick, PoseStack pose, MultiBufferSource buffers, int light) {
        PlayerInfo info = info(decoy);
        this.model = info != null && "slim".equals(info.getModelName()) ? this.slim : this.wide;
        this.model.rightArmPose = decoy.getItemInHand(InteractionHand.MAIN_HAND).isEmpty() ? HumanoidModel.ArmPose.EMPTY : HumanoidModel.ArmPose.ITEM;
        this.model.leftArmPose = decoy.getItemInHand(InteractionHand.OFF_HAND).isEmpty() ? HumanoidModel.ArmPose.EMPTY : HumanoidModel.ArmPose.ITEM;
        super.render(decoy, yaw, partialTick, pose, buffers, light);
    }

    @Override
    protected void scale(MirrorDecoyEntity decoy, PoseStack pose, float partialTick) {
        pose.scale(0.9375F, 0.9375F, 0.9375F); // vanilla's player size
    }

    @Override
    public ResourceLocation getTextureLocation(MirrorDecoyEntity decoy) {
        PlayerInfo info = info(decoy);
        return info == null ? DefaultPlayerSkin.getDefaultSkin() : info.getSkinLocation();
    }
}
