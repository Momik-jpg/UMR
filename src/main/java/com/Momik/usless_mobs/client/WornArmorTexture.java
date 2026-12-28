package com.Momik.usless_mobs.client;

import com.Momik.usless_mobs.Usless_mobs;
import com.mojang.blaze3d.platform.GlStateManager;
import com.mojang.blaze3d.platform.NativeImage;
import com.mojang.blaze3d.platform.TextureUtil;
import java.io.IOException;
import java.io.InputStream;
import java.util.HashSet;
import java.util.Set;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.texture.AbstractTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.resources.ResourceManager;
import net.minecraft.world.item.ArmorItem;
import org.lwjgl.opengl.GL11;

/**
 * Atlas of the worn path armour with smaller mip levels for the distance. Minecraft reads entity textures at full size
 * only, so a few blocks away the fine lines of these atlases would break up into flickering dots. Up close every drawn
 * pixel stays sharp.
 */
public final class WornArmorTexture extends AbstractTexture {
    /** build_true_path_worn.py keeps the faces a quarter of a unit apart, four texels: enough for two halvings. */
    private static final int LEVELS = 2;
    private static final Set<ResourceLocation> REGISTERED = new HashSet<>();
    private final ResourceLocation location;
    private final boolean glow;

    private WornArmorTexture(ResourceLocation location, boolean glow) {
        this.location = location;
        this.glow = glow;
    }

    /** Announces the atlas of one armour piece and its glow layer. Call on the render thread before the first draw. */
    static void register(String set, ArmorItem.Type type) {
        String layer = type == ArmorItem.Type.LEGGINGS ? "_layer_2" : "_layer_1";
        String file = set.equals("true_void") && type == ArmorItem.Type.CHESTPLATE ? "true_void_chestplate_layer_1" : set + layer;
        register(file, false);
        register(file + "_glow", true);
    }

    /** {@code file} names a picture in textures/models/armor without its ending. */
    static void register(String file, boolean glow) {
        register(ResourceLocation.fromNamespaceAndPath(Usless_mobs.MODID, "textures/models/armor/" + file + ".png"), glow);
    }

    /** Any other picture that is drawn on an entity, such as the crown of the King Slime. */
    static void register(ResourceLocation location, boolean glow) {
        Minecraft minecraft = Minecraft.getInstance();
        if (REGISTERED.contains(location) || minecraft.getResourceManager().getResource(location).isEmpty()) {
            return;
        }
        REGISTERED.add(location);
        minecraft.getTextureManager().register(location, new WornArmorTexture(location, glow));
    }

    @Override
    public void load(ResourceManager resources) throws IOException {
        NativeImage image;
        try (InputStream stream = resources.open(location)) {
            image = NativeImage.read(stream);
        }
        TextureUtil.prepareImage(getId(), LEVELS, image.getWidth(), image.getHeight());
        for (int level = 0; level <= LEVELS; level++) {
            NativeImage smaller = level < LEVELS ? halve(image) : null;
            image.upload(level, 0, 0, 0, 0, image.getWidth(), image.getHeight(), true, true, true, true);
            image = smaller;
        }
    }

    /**
     * Half the size, the mean of four texels each. Empty texels do not count towards the colour, or every edge would get a
     * dark seam; where all four are empty the colour painted under them is kept for the smoothing. One full texel keeps
     * armour closed at its joints. A glow mask is light on black, so there all four count.
     */
    private NativeImage halve(NativeImage image) {
        NativeImage out = new NativeImage(image.getWidth() / 2, image.getHeight() / 2, true);
        for (int y = 0; y < out.getHeight(); y++) {
            for (int x = 0; x < out.getWidth(); x++) {
                int[] four = {image.getPixelRGBA(x * 2, y * 2), image.getPixelRGBA(x * 2 + 1, y * 2),
                        image.getPixelRGBA(x * 2, y * 2 + 1), image.getPixelRGBA(x * 2 + 1, y * 2 + 1)};
                boolean painted = ((four[0] | four[1] | four[2] | four[3]) >>> 24) != 0;
                int counted = 0;
                float red = 0.0F;
                float green = 0.0F;
                float blue = 0.0F;
                for (int texel : four) {
                    if (glow || (painted ? texel >>> 24 != 0 : texel != 0)) {
                        counted++;
                        red += linear(texel);
                        green += linear(texel >> 8);
                        blue += linear(texel >> 16);
                    }
                }
                if (counted > 0) {
                    out.setPixelRGBA(x, y, (painted ? 0xFF000000 : 0) | encoded(blue / counted) << 16
                            | encoded(green / counted) << 8 | encoded(red / counted));
                }
            }
        }
        return out;
    }

    private static float linear(int channel) {
        float value = (channel & 255) / 255.0F;
        return value * value;
    }

    private static int encoded(float value) {
        return Math.round((float) Math.sqrt(value) * 255.0F);
    }

    /** Up close every drawn pixel stays sharp; from afar the smaller levels are blended. */
    @Override
    public void setFilter(boolean blur, boolean mipmap) {
        super.setFilter(true, true);
        GlStateManager._texParameter(GL11.GL_TEXTURE_2D, GL11.GL_TEXTURE_MAG_FILTER, GL11.GL_NEAREST);
    }
}
