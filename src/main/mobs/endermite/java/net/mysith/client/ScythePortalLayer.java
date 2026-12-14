package net.mysith.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.client.renderer.texture.TextureAtlas;
import net.minecraft.client.renderer.texture.TextureAtlasSprite;
import net.minecraft.resources.ResourceLocation;
import net.mysith.item.ScytheItem;
import software.bernie.geckolib.cache.object.BakedGeoModel;
import software.bernie.geckolib.renderer.layer.GeoRenderLayer;

/**
 * Voidbound scythe only (bones written by tools/item_art/build_reaper_scythes.py): the eye in the socket (bone
 * "endportal") is drawn with the vanilla end portal shader; the blade body (bone "portal") with the nether portal sprite from the block atlas, so
 * the blade swirls exactly like a nether portal (the atlas animates the sprite). The generator cuts the portal cubes
 * so that no face crosses a 16-texel tile of the item texture; every face is mapped onto its own tile of the sprite.
 * The obsidian spine, the magenta edge, the staff and the socket ring stay normal textured geometry around it.
 */
public class ScythePortalLayer extends GeoRenderLayer<ScytheItem> {
    private static final ResourceLocation NETHER_PORTAL = new ResourceLocation("minecraft", "block/nether_portal");
    private static final int FULL_BRIGHT = 0xF000F0;

    public ScythePortalLayer(ScytheRenderer renderer) {
        super(renderer);
    }

    @Override
    public void render(PoseStack poseStack, ScytheItem animatable, BakedGeoModel bakedModel, RenderType renderType,
                       MultiBufferSource bufferSource, VertexConsumer buffer, float partialTick, int packedLight,
                       int packedOverlay) {
        if (!(getRenderer() instanceof ScytheRenderer renderer)) {
            return;
        }
        if (bakedModel.getBone("portal").isPresent()) {
            TextureAtlasSprite sprite = Minecraft.getInstance().getTextureAtlas(TextureAtlas.LOCATION_BLOCKS)
                    .apply(NETHER_PORTAL);
            RenderType nether = RenderType.entityTranslucentCull(TextureAtlas.LOCATION_BLOCKS);
            VertexConsumer tiled = new TileRemap(bufferSource.getBuffer(nether), sprite,
                    (float) bakedModel.properties().textureWidth(), (float) bakedModel.properties().textureHeight());
            pass(renderer, "portal", bakedModel, poseStack, bufferSource, animatable, nether, tiled, partialTick,
                    FULL_BRIGHT, OverlayTexture.NO_OVERLAY);
        }
        if (bakedModel.getBone("endportal").isPresent()) {
            RenderType end = RenderType.endPortal();
            pass(renderer, "endportal", bakedModel, poseStack, bufferSource, animatable, end,
                    bufferSource.getBuffer(end), partialTick, packedLight, packedOverlay);
        }
    }

    private void pass(ScytheRenderer renderer, String bone, BakedGeoModel bakedModel, PoseStack poseStack,
                      MultiBufferSource bufferSource, ScytheItem animatable, RenderType type, VertexConsumer buffer,
                      float partialTick, int light, int overlay) {
        renderer.portalPass = bone;
        try {
            getRenderer().reRender(bakedModel, poseStack, bufferSource, animatable, type, buffer, partialTick,
                    light, overlay, 1.0F, 1.0F, 1.0F, 1.0F);
        } finally {
            renderer.portalPass = null;
        }
    }

    /**
     * Collects the four vertices of each quad, finds the 16 x 16 texel tile of the item texture the quad lies in and
     * re-maps its UVs onto the nether portal sprite in the block atlas.
     */
    static final class TileRemap implements VertexConsumer {
        private static final int TILE = 16;
        private final VertexConsumer out;
        private final TextureAtlasSprite sprite;
        private final float texW;
        private final float texH;
        private final float[][] v = new float[4][12];
        private final int[] overlay = new int[4];
        private final int[] light = new int[4];
        private int n;
        // vertex being assembled through the chained calls
        private final float[] cur = new float[12];
        private int curOverlay = OverlayTexture.NO_OVERLAY;
        private int curLight = FULL_BRIGHT;

        TileRemap(VertexConsumer out, TextureAtlasSprite sprite, float texW, float texH) {
            this.out = out;
            this.sprite = sprite;
            this.texW = texW;
            this.texH = texH;
            cur[6] = cur[7] = cur[8] = cur[9] = 1.0F;
        }

        @Override
        public void vertex(float x, float y, float z, float r, float g, float b, float a, float u, float vv,
                           int ov, int li, float nx, float ny, float nz) {
            float[] d = v[n];
            d[0] = x; d[1] = y; d[2] = z; d[3] = nx; d[4] = ny; d[5] = nz;
            d[6] = r; d[7] = g; d[8] = b; d[9] = a; d[10] = u; d[11] = vv;
            overlay[n] = ov;
            light[n] = li;
            if (++n == 4) {
                flush();
            }
        }

        private void flush() {
            n = 0;
            float minU = Float.MAX_VALUE;
            float minV = Float.MAX_VALUE;
            for (float[] d : v) {
                minU = Math.min(minU, d[10] * texW);
                minV = Math.min(minV, d[11] * texH);
            }
            float baseU = (float) Math.floor((minU + 0.01F) / TILE) * TILE;
            float baseV = (float) Math.floor((minV + 0.01F) / TILE) * TILE;
            for (int i = 0; i < 4; i++) {
                float[] d = v[i];
                float lu = Math.max(0.0F, Math.min(16.0F, d[10] * texW - baseU));
                float lv = Math.max(0.0F, Math.min(16.0F, d[11] * texH - baseV));
                out.vertex(d[0], d[1], d[2], d[6], d[7], d[8], d[9] * 0.85F, sprite.getU(lu), sprite.getV(lv),
                        overlay[i], light[i], d[3], d[4], d[5]);
            }
        }

        @Override
        public VertexConsumer vertex(double x, double y, double z) {
            cur[0] = (float) x; cur[1] = (float) y; cur[2] = (float) z;
            return this;
        }

        @Override
        public VertexConsumer color(int r, int g, int b, int a) {
            cur[6] = r / 255.0F; cur[7] = g / 255.0F; cur[8] = b / 255.0F; cur[9] = a / 255.0F;
            return this;
        }

        @Override
        public VertexConsumer uv(float u, float vv) {
            cur[10] = u; cur[11] = vv;
            return this;
        }

        @Override
        public VertexConsumer overlayCoords(int u, int vv) {
            curOverlay = u | vv << 16;
            return this;
        }

        @Override
        public VertexConsumer uv2(int u, int vv) {
            curLight = u | vv << 16;
            return this;
        }

        @Override
        public VertexConsumer normal(float x, float y, float z) {
            cur[3] = x; cur[4] = y; cur[5] = z;
            return this;
        }

        @Override
        public void endVertex() {
            vertex(cur[0], cur[1], cur[2], cur[6], cur[7], cur[8], cur[9], cur[10], cur[11], curOverlay, curLight,
                    cur[3], cur[4], cur[5]);
        }

        @Override
        public void defaultColor(int r, int g, int b, int a) {
            out.defaultColor(r, g, b, a);
        }

        @Override
        public void unsetDefaultColor() {
            out.unsetDefaultColor();
        }
    }
}
