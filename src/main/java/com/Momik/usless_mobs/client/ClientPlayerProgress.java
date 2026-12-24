package com.Momik.usless_mobs.client;

import com.Momik.usless_mobs.event.PlayerProgressHandler;
import net.minecraft.client.Minecraft;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.world.entity.player.Player;

/** Puts the progress the server sent into the client player's data, where the HUD reads it. */
public final class ClientPlayerProgress {
    private ClientPlayerProgress() {
    }

    public static void accept(CompoundTag progress) {
        Player player = Minecraft.getInstance().player;
        if (player != null) {
            PlayerProgressHandler.SHOWN_ON_HUD.forEach(player.getPersistentData()::remove);
            player.getPersistentData().merge(progress);
        }
    }
}
