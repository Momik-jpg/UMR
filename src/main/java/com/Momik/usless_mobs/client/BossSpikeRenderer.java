package com.Momik.usless_mobs.client;

import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.entity.boss.BossSpike;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import java.util.EnumMap;
import java.util.Locale;
import java.util.Map;
import net.minecraft.client.model.geom.ModelLayerLocation;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.model.geom.PartPose;
import net.minecraft.client.model.geom.builders.CubeListBuilder;
import net.minecraft.client.model.geom.builders.LayerDefinition;
import net.minecraft.client.model.geom.builders.MeshDefinition;
import net.minecraft.client.model.geom.builders.PartDefinition;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.EntityRenderer;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;

/** Three stacked blocks and a side shoot that come up through the ground; textures from tools/item_art/build_boss_spikes.py. */
public final class BossSpikeRenderer extends EntityRenderer<BossSpike> {
    public static final ModelLayerLocation LAYER = new ModelLayerLocation(ResourceLocation.tryBuild(Usless_mobs.MODID, "boss_spike"), "main");
    /** Height of the model in blocks: how deep it hides below ground. */
    private static final float HEIGHT = 27.0F / 16.0F;

    private final ModelPart spike;
    private final Map<BossSpike.Kind, ResourceLocation> textures = new EnumMap<>(BossSpike.Kind.class);

    public BossSpikeRenderer(EntityRendererProvider.Context context) {
        super(context);
        this.spike = context.bakeLayer(LAYER);
        for (BossSpike.Kind kind : BossSpike.Kind.values()) {
            this.textures.put(kind, ResourceLocation.tryBuild(Usless_mobs.MODID,
                    "textures/entity/boss_spike_" + kind.name().toLowerCase(Locale.ROOT) + ".png"));
        }
    }

    public static LayerDefinition createLayer() {
        MeshDefinition mesh = new MeshDefinition();
        PartDefinition root = mesh.getRoot();
        root.addOrReplaceChild("base", CubeListBuilder.create().texOffs(0, 0).addBox(-5.0F, 0.0F, -5.0F, 10.0F, 10.0F, 10.0F), PartPose.ZERO);
        root.addOrReplaceChild("middle", CubeListBuilder.create().texOffs(0, 20).addBox(-3.0F, 0.0F, -3.0F, 6.0F, 9.0F, 6.0F),
                PartPose.offsetAndRotation(0.5F, 9.5F, 0.0F, 0.0F, 0.0F, -0.09F));
        root.addOrReplaceChild("tip", CubeListBuilder.create().texOffs(24, 20).addBox(-1.5F, 0.0F, -1.5F, 3.0F, 9.0F, 3.0F),
                PartPose.offsetAndRotation(1.0F, 18.0F, 0.0F, 0.0F, 0.0F, 0.12F));
        root.addOrReplaceChild("shoot", CubeListBuilder.create().texOffs(40, 0).addBox(-1.5F, 0.0F, -1.5F, 3.0F, 8.0F, 3.0F),
                PartPose.offsetAndRotation(-3.5F, 8.0F, 2.0F, 0.0F, 0.0F, 0.45F));
        return LayerDefinition.create(mesh, 64, 64);
    }

    @Override
    public void render(BossSpike spike, float yaw, float partialTick, PoseStack pose, MultiBufferSource buffers, int light) {
        float rise = spike.rise(partialTick);
        if (rise <= 0.0F) {
            return;
        }
        float size = spike.size();
        float tremble = spike.warning() ? Mth.sin((spike.tickCount + partialTick) * 2.4F) * 0.03F : 0.0F;
        pose.pushPose();
        pose.translate(tremble, (rise - 1.0F) * HEIGHT * size, 0.0F);
        pose.mulPose(Axis.YP.rotationDegrees(-spike.getYRot()));
        pose.scale(size, size, size);
        int glow = spike.kind() == BossSpike.Kind.CRYSTAL ? LightTexture.pack(12, LightTexture.sky(light)) : light;
        this.spike.render(pose, buffers.getBuffer(RenderType.entityCutoutNoCull(getTextureLocation(spike))), glow, OverlayTexture.NO_OVERLAY);
        pose.popPose();
        super.render(spike, yaw, partialTick, pose, buffers, light);
    }

    @Override
    public ResourceLocation getTextureLocation(BossSpike spike) {
        return this.textures.get(spike.kind());
    }
}
