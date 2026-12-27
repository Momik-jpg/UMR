package net.mysith.client;

import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.mysith.entity.SoulEndermite;
import software.bernie.geckolib.renderer.GeoEntityRenderer;
import com.Momik.usless_mobs.client.BakedLightRenderer;
import com.Momik.usless_mobs.client.UmrEyesGlowLayer;

public class SoulEndermiteRenderer extends GeoEntityRenderer<SoulEndermite>
        implements BakedLightRenderer<SoulEndermite> {
    public SoulEndermiteRenderer(EntityRendererProvider.Context context) {
        super(context, new SoulEndermiteModel());
        this.addRenderLayer(new UmrEyesGlowLayer<>(this)); // eyes, soul spots and plate rims glow
    }

    @Override
    protected float getDeathMaxRotation(SoulEndermite entity) {
        return 0; // The Blockbench death clip animates the fall; no vanilla side flop.
    }
}
