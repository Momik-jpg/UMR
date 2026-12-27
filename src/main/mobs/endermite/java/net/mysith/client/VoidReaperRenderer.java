package net.mysith.client;

import net.minecraft.client.renderer.entity.EntityRenderer;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.mysith.entity.VoidReaperEntity;
import software.bernie.geckolib.renderer.GeoEntityRenderer;
import com.Momik.usless_mobs.client.BakedLightRenderer;
import com.Momik.usless_mobs.client.UmrEyesGlowLayer;

public class VoidReaperRenderer extends GeoEntityRenderer<VoidReaperEntity>
        implements BakedLightRenderer<VoidReaperEntity> {
    public VoidReaperRenderer(EntityRendererProvider.Context context) {
        super(context, new VoidReaperModel());
        this.shadowRadius = 0.65F;
        this.addRenderLayer(new UmrEyesGlowLayer<>(this)); // eyes, clasp, gem and the blade's edge glow
    }

    public static EntityRenderer<VoidReaperEntity> createRenderer(EntityRendererProvider.Context context) {
        return new VoidReaperRenderer(context);
    }

    @Override
    protected float getDeathMaxRotation(VoidReaperEntity entity) {
        return 0; // The Blockbench death clip animates the fall; no vanilla side flop.
    }
}
