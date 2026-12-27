package com.Momik.usless_mobs.client;

import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.armor.HeartLayout;
import com.Momik.usless_mobs.armor.HeartTheme;
import com.Momik.usless_mobs.armor.SpecialHearts;
import com.mojang.blaze3d.systems.RenderSystem;
import java.util.List;
import net.minecraft.Util;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.RenderGuiOverlayEvent;
import net.minecraftforge.client.gui.overlay.ForgeGui;
import net.minecraftforge.client.gui.overlay.VanillaGuiOverlay;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/**
 * The health bar while armour with special hearts is worn ({@link HeartLayout}): the same row as always, but the
 * hearts the armour upgrades hold 4 health instead of 2 and wear its colours. Normal hearts, absorption, blinking,
 * the regeneration wave and the shaking at low health behave as in the game's own bar, which stays in charge
 * whenever no such armour is worn. Texture: tools/item_art/build_armor_gui.py.
 */
@Mod.EventBusSubscriber(modid = Usless_mobs.MODID, value = Dist.CLIENT)
public final class ArmorHeartsOverlay {
    private static final ResourceLocation HEARTS = ResourceLocation.tryBuild(Usless_mobs.MODID, "textures/gui/armor_hearts.png");
    private static final ResourceLocation ICONS = ResourceLocation.withDefaultNamespace("textures/gui/icons.png");
    /** A special heart is as wide as a normal one and 2 px taller (its ornament). */
    private static final int WIDTH = 9;
    private static final int HEIGHT = 11;
    private static final int ORNAMENT = 2;
    private static final int SHEET_WIDTH = 72;
    private static final int SHEET_HEIGHT = 55;
    /** Sheet columns; the fill for 1 to 4 health is in the columns 2 to 5. */
    private static final int FRAME = 0;
    private static final int FRAME_BLINK = 1;
    private static final int SHINE = 6;
    /** Ticks between two gleams that run along the special hearts. */
    private static final int SHINE_PAUSE = 100;

    private static final RandomSource RANDOM = RandomSource.create();
    private static int lastHealth;
    private static int displayHealth;
    private static long lastHealthTime;
    private static long blinkUntil;

    private ArmorHeartsOverlay() {
    }

    @SubscribeEvent(priority = EventPriority.LOW)
    public static void onRenderHealth(RenderGuiOverlayEvent.Pre event) {
        Minecraft mc = Minecraft.getInstance();
        if (event.getOverlay() != VanillaGuiOverlay.PLAYER_HEALTH.type() || !(mc.gui instanceof ForgeGui gui)
                || mc.options.hideGui || !gui.shouldDrawSurvivalElements() || !(mc.getCameraEntity() instanceof Player player)) {
            return;
        }
        List<HeartTheme> themes = SpecialHearts.of(player);
        float maxHealth = (float) player.getAttributeValue(Attributes.MAX_HEALTH);
        HeartLayout layout = HeartLayout.of(maxHealth, themes.size() * HeartLayout.NORMAL_HEALTH);
        if (layout.special() == 0) {
            return;
        }
        event.setCanceled(true);
        draw(event.getGuiGraphics(), gui, player, themes, layout,
                event.getWindow().getGuiScaledWidth(), event.getWindow().getGuiScaledHeight());
    }

    private static void draw(GuiGraphics gfx, ForgeGui gui, Player player, List<HeartTheme> themes, HeartLayout layout,
                             int width, int height) {
        int ticks = gui.getGuiTicks();
        int health = Mth.ceil(player.getHealth());
        boolean blink = blinkUntil > ticks && (blinkUntil - ticks) / 3L % 2L == 1L;
        long now = Util.getMillis();
        if (health < lastHealth && player.invulnerableTime > 0) {
            lastHealthTime = now;
            blinkUntil = ticks + 20;
        } else if (health > lastHealth && player.invulnerableTime > 0) {
            lastHealthTime = now;
            blinkUntil = ticks + 10;
        }
        if (now - lastHealthTime > 1000L) {
            displayHealth = health;
            lastHealthTime = now;
        }
        lastHealth = health;

        int absorption = Mth.ceil(player.getAbsorptionAmount());
        int hearts = layout.total() + Mth.ceil(absorption / 2.0F);
        int rows = Mth.ceil(hearts / 10.0F);
        int rowHeight = Math.max(10 - (rows - 2), 3);
        int left = width / 2 - 91;
        int top = height - gui.leftHeight;
        gui.leftHeight += rows * rowHeight;
        if (rowHeight != 10) {
            gui.leftHeight += 10 - rowHeight;
        }

        RANDOM.setSeed(ticks * 312871L);
        int wave = player.hasEffect(MobEffects.REGENERATION) ? ticks % (hearts * 2 + 5) : -1;
        boolean shaking = health + absorption <= 4;
        int shine = ticks % SHINE_PAUSE / 2;
        RenderSystem.enableBlend();
        for (int i = hearts - 1; i >= 0; i--) {
            int x = left + i % 10 * 8;
            int y = top - i / 10 * rowHeight;
            if (shaking) {
                y += RANDOM.nextInt(2);
            }
            if (i == wave) {
                y -= 2;
            }
            if (i < layout.special()) {
                special(gfx, player, themes.get(i).ordinal(), x, y, layout.filled(i, health),
                        blink ? layout.filled(i, displayHealth) : 0, blink, shine == i);
            } else if (i < layout.total()) {
                normal(gfx, player, x, y, layout.filled(i, health), blink ? layout.filled(i, displayHealth) : 0, blink);
            } else {
                int left2 = absorption - (i - layout.total()) * 2;
                gfx.blit(ICONS, x, y, blink ? 25 : 16, hardcore(player), 9, 9);
                gfx.blit(ICONS, x, y, left2 == 1 ? 169 : 160, hardcore(player), 9, 9);
            }
        }
        RenderSystem.disableBlend();
    }

    private static void special(GuiGraphics gfx, Player player, int row, int x, int y, int filled, int before,
                                boolean blink, boolean shine) {
        part(gfx, blink ? FRAME_BLINK : FRAME, row, x, y);
        if (before > filled) {   // what the last hit took flashes pale
            gfx.setColor(1.0F, 0.75F, 0.75F, 0.8F);
            part(gfx, FRAME_BLINK + before, row, x, y);
            gfx.setColor(1.0F, 1.0F, 1.0F, 1.0F);
        }
        if (filled > 0) {
            if (player.hasEffect(MobEffects.POISON)) {
                gfx.setColor(0.62F, 0.72F, 0.22F, 1.0F);
            } else if (player.hasEffect(MobEffects.WITHER)) {
                gfx.setColor(0.32F, 0.30F, 0.32F, 1.0F);
            } else if (player.isFullyFrozen()) {
                gfx.setColor(0.60F, 0.88F, 1.0F, 1.0F);
            }
            part(gfx, FRAME_BLINK + filled, row, x, y);
            gfx.setColor(1.0F, 1.0F, 1.0F, 1.0F);
        }
        if (shine && filled == HeartLayout.SPECIAL_HEALTH) {
            part(gfx, SHINE, row, x, y);
        }
    }

    private static void part(GuiGraphics gfx, int column, int row, int x, int y) {
        gfx.blit(HEARTS, x, y - ORNAMENT, column * WIDTH, row * HEIGHT, WIDTH, HEIGHT, SHEET_WIDTH, SHEET_HEIGHT);
    }

    /** One heart of the game's own bar. */
    private static void normal(GuiGraphics gfx, Player player, int x, int y, int filled, int before, boolean blink) {
        int u = 16 + (player.hasEffect(MobEffects.POISON) ? 72 : player.hasEffect(MobEffects.WITHER) ? 108
                : player.isFullyFrozen() ? 162 : 36);
        int v = hardcore(player);
        gfx.blit(ICONS, x, y, blink ? 25 : 16, v, 9, 9);
        if (before > 0) {
            gfx.blit(ICONS, x, y, u + (before == 1 ? 27 : 18), v, 9, 9);
        }
        if (filled > 0) {
            gfx.blit(ICONS, x, y, u + (filled == 1 ? 9 : 0), v, 9, 9);
        }
    }

    private static int hardcore(Player player) {
        return player.level().getLevelData().isHardcore() ? 45 : 0;
    }
}
