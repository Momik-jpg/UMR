package com.Momik.usless_mobs.client;

import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.repath.RepathContent;
import com.Momik.usless_mobs.repath.RepathPack;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientPacketListener;
import net.minecraft.client.server.IntegratedServer;
import net.minecraft.resources.ResourceLocation;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.RecipesUpdatedEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import net.mysith.mixin.CreativeModeTabsAccessor;

/**
 * Client view of "does this world have UMR Repath": the integrated server's pack selection in
 * singleplayer, otherwise whether the server sent the Repath recipes (they only exist inside the pack).
 * Used to hide Repath items from the creative tabs of worlds without Repath.
 */
@Mod.EventBusSubscriber(modid = Usless_mobs.MODID, value = Dist.CLIENT, bus = Mod.EventBusSubscriber.Bus.FORGE)
public final class ClientRepathState {
    private ClientRepathState() {}

    @SubscribeEvent
    public static void onRecipesUpdated(RecipesUpdatedEvent event) {
        // Vanilla does not include the enabled datapacks in its creative tab cache key.
        CreativeModeTabsAccessor.umr$setCachedParameters(null);
    }

    public static boolean isEnabled() {
        Minecraft minecraft = Minecraft.getInstance();
        IntegratedServer server = minecraft.getSingleplayerServer();
        if (server != null) {
            return RepathPack.isEnabled(server);
        }
        ClientPacketListener connection = minecraft.getConnection();
        if (connection == null) {
            return false;
        }
        return connection.getRecipeManager().getRecipeIds().anyMatch(ClientRepathState::isRepathRecipe);
    }

    private static boolean isRepathRecipe(ResourceLocation id) {
        if (!Usless_mobs.MODID.equals(id.getNamespace())) {
            return false;
        }
        String path = id.getPath();
        String name = path.substring(path.lastIndexOf('/') + 1);
        return RepathContent.isRepath(ResourceLocation.tryBuild(Usless_mobs.MODID, name));
    }
}
