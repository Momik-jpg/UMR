package com.Momik.usless_mobs.client;

import com.Momik.usless_mobs.network.ArmorAbilityPacket;
import com.Momik.usless_mobs.network.ModNetwork;
import com.Momik.usless_mobs.network.ToggleSlimeEffectsPacket;
import com.Momik.usless_mobs.Usless_mobs;
import net.minecraft.client.Minecraft;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

@Mod.EventBusSubscriber(modid = Usless_mobs.MODID, value = Dist.CLIENT)
public final class ClientForgeEvents {
    private ClientForgeEvents() {}

    /** Every tick, so keys that a player binds to a mouse button answer at once as well. */
    @SubscribeEvent
    public static void onClientTick(TickEvent.ClientTickEvent event) {
        if (event.phase != TickEvent.Phase.END || Minecraft.getInstance().player == null) {
            return;
        }
        while (ModKeyMappings.TOGGLE_SLIME_EFFECTS.consumeClick()) {
            ModNetwork.CHANNEL.sendToServer(new ToggleSlimeEffectsPacket());
        }
        while (ModKeyMappings.ARMOR_ABILITY.consumeClick()) {
            ModNetwork.CHANNEL.sendToServer(new ArmorAbilityPacket());
        }
    }
}
