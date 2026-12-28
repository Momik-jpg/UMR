package com.Momik.usless_mobs.client;

import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.armor.ArmorSet;
import com.mojang.blaze3d.systems.RenderSystem;
import net.minecraft.client.AttackIndicatorStatus;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.player.Player;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.RenderGuiOverlayEvent;
import net.minecraftforge.client.gui.overlay.VanillaGuiOverlay;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/** Small icon beside the hotbar for the ability of the worn armour set: its key, and a shade while it recovers. */
@Mod.EventBusSubscriber(modid = Usless_mobs.MODID, value = Dist.CLIENT)
public final class ArmorAbilityHud {
    private static final ResourceLocation ICONS = ResourceLocation.tryBuild(Usless_mobs.MODID, "textures/gui/armor_abilities.png");
    private static final int SIZE = 20;
    private static final int SHEET_WIDTH = SIZE * ArmorSet.values().length;

    private ArmorAbilityHud() {
    }

    @SubscribeEvent
    public static void onRenderHotbar(RenderGuiOverlayEvent.Post event) {
        Minecraft mc = Minecraft.getInstance();
        Player player = mc.player;
        if (event.getOverlay() != VanillaGuiOverlay.HOTBAR.type() || player == null || mc.options.hideGui
                || player.isSpectator()) {
            return;
        }
        ArmorSet set = ArmorSet.worn(player);
        if (set == null) {
            return;
        }
        // right of the hotbar, past the attack indicator and a left-handed player's offhand slot
        int x = event.getWindow().getGuiScaledWidth() / 2 + 91 + 5;
        if (mc.options.attackIndicator().get() == AttackIndicatorStatus.HOTBAR && player.getMainArm() == HumanoidArm.RIGHT) {
            x += 22;
        }
        if (player.getMainArm() == HumanoidArm.LEFT && !player.getOffhandItem().isEmpty()) {
            x += 29;
        }
        int y = event.getWindow().getGuiScaledHeight() - SIZE - 1;
        float left = player.getCooldowns().getCooldownPercent(player.getItemBySlot(EquipmentSlot.CHEST).getItem(), event.getPartialTick());

        GuiGraphics gfx = event.getGuiGraphics();
        RenderSystem.enableBlend();
        gfx.blit(ICONS, x, y, set.ordinal() * SIZE, 0, SIZE, SIZE, SHEET_WIDTH, SIZE);
        if (left > 0.0F) {
            int shade = Mth.ceil((SIZE - 2) * left);
            gfx.fill(x + 1, y + SIZE - 1 - shade, x + SIZE - 1, y + SIZE - 1, 0xA0101018);
        }
        Component key = ModKeyMappings.ARMOR_ABILITY.getTranslatedKeyMessage();
        if (mc.font.width(key) <= SIZE) {
            gfx.drawString(mc.font, key, x + SIZE - mc.font.width(key), y - 6, left > 0.0F ? 0x9A9AA6 : 0xFFFFFF, true);
        }
        RenderSystem.disableBlend();
    }
}
