package com.Momik.usless_mobs.client;

import com.Momik.usless_mobs.entity.LivingParrotEntity;
import com.Momik.usless_mobs.event.ParrotCompanion;
import com.Momik.usless_mobs.registry.ModEntities;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import java.util.Map;
import java.util.WeakHashMap;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.PlayerModel;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.world.entity.animal.Parrot;
import net.minecraft.world.entity.player.Player;

/** Draws the Lookout Parrot on a player's shoulder; vanilla's layer only knows its own parrot. */
public class LookoutParrotShoulderLayer<T extends Player> extends RenderLayer<T, PlayerModel<T>> {
    /** One stand-in per player and shoulder, so that each bird keeps its own animation. */
    private final Map<Player, LivingParrotEntity[]> birds = new WeakHashMap<>();

    public LookoutParrotShoulderLayer(RenderLayerParent<T, PlayerModel<T>> parent) {
        super(parent);
    }

    @Override
    public void render(PoseStack pose, MultiBufferSource buffers, int light, T player, float limbSwing, float limbSwingAmount, float partialTick,
                       float age, float headYaw, float headPitch) {
        this.renderBird(pose, buffers, light, player, partialTick, 0, player.getShoulderEntityLeft());
        this.renderBird(pose, buffers, light, player, partialTick, 1, player.getShoulderEntityRight());
    }

    private void renderBird(PoseStack pose, MultiBufferSource buffers, int light, T player, float partialTick, int side, CompoundTag tag) {
        if (player.isInvisible() || !ParrotCompanion.isLookout(tag)) {
            return;
        }
        LivingParrotEntity[] pair = this.birds.computeIfAbsent(player, p -> new LivingParrotEntity[2]);
        LivingParrotEntity bird = pair[side];
        if (bird == null || bird.level() != player.level()) {
            bird = ModEntities.LIVING_PARROT.get().create(player.level());
            if (bird == null) {
                return;
            }
            bird.setPerched(true);
            bird.setOnGround(true);
            pair[side] = bird;
        }
        bird.setVariant(Parrot.Variant.byId(tag.getInt("Variant")));
        bird.tickCount = player.tickCount + side * 37;
        pose.pushPose();
        // the layer draws in model space (y down); back to world space, feet on the shoulder, looking ahead
        pose.translate(side == 0 ? 0.4F : -0.4F, player.isCrouching() ? 0.2F : 0.0F, 0.0F);
        pose.scale(-1.0F, -1.0F, 1.0F);
        pose.mulPose(Axis.YP.rotationDegrees(180.0F));
        Minecraft.getInstance().getEntityRenderDispatcher().getRenderer(bird).render(bird, 0.0F, partialTick, pose, buffers, light);
        pose.popPose();
    }
}
