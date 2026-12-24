package com.Momik.usless_mobs.client;

import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.allegiance.AllegiancePath;
import com.Momik.usless_mobs.allegiance.AllegianceStage;
import com.Momik.usless_mobs.allegiance.AllegianceUtil;
import com.Momik.usless_mobs.event.AllegianceQuestHandler;
import java.util.Locale;
import net.minecraft.ChatFormatting;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.world.entity.player.Player;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.RenderGuiOverlayEvent;
import net.minecraftforge.client.gui.overlay.VanillaGuiOverlay;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

@Mod.EventBusSubscriber(modid = Usless_mobs.MODID, value = Dist.CLIENT)
public final class AllegianceHudOverlay {
    private static final int LEFT = 6;
    private static final int TOP = 6;

    private AllegianceHudOverlay() {}

    @SubscribeEvent
    public static void onRenderGuiOverlay(RenderGuiOverlayEvent.Post event) {
        if (event.getOverlay() != VanillaGuiOverlay.HOTBAR.type()) return;

        Minecraft mc = Minecraft.getInstance();
        Player player = mc.player;
        if (player == null || mc.options.hideGui || mc.options.renderDebug) return;

        AllegiancePath path = AllegianceUtil.getPath(player);
        AllegianceStage stage = AllegianceUtil.getStage(player);
        if (path == AllegiancePath.NONE && stage == AllegianceStage.NONE) return;

        GuiGraphics gfx = event.getGuiGraphics();
        ChatFormatting pathColor = switch (path) {
            case VOID      -> ChatFormatting.DARK_PURPLE;
            case CELESTIAL -> ChatFormatting.AQUA;
            case LIVING    -> ChatFormatting.GREEN;
            default        -> ChatFormatting.GRAY;
        };
        MutableComponent title = Component.translatable("hud.usless_mobs.stage." + stage.name().toLowerCase(Locale.ROOT));
        if (path != AllegiancePath.NONE) {
            title = Component.translatable("hud.usless_mobs.path." + path.name().toLowerCase(Locale.ROOT)).append(" · ").append(title);
        }
        // Top left: the top right corner belongs to the vanilla effect icons.
        gfx.drawString(mc.font, title.withStyle(pathColor), LEFT, TOP, 0xFFFFFF, true);

        Component progress = switch (stage) {
            case PATH_CHOSEN -> Component.translatable("hud.usless_mobs.trial",
                    AllegianceUtil.getPathKills(player), AllegianceQuestHandler.trialKills(path)).withStyle(ChatFormatting.YELLOW);
            case ASCENDED -> Component.translatable("hud.usless_mobs.mastery",
                    AllegianceUtil.getSetKills(player), AllegianceQuestHandler.MASTERY_KILLS).withStyle(ChatFormatting.GOLD);
            default -> null;
        };
        if (progress != null) {
            gfx.drawString(mc.font, progress, LEFT, TOP + 10, 0xFFFFFF, true);
        }
    }
}
