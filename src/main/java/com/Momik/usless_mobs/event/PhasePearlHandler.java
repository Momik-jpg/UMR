package com.Momik.usless_mobs.event;

import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.item.PhasePearlItem;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraftforge.event.entity.EntityTeleportEvent;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/**
 * A phase pearl lands like an ender pearl without the price: vanilla only rolls the 5% endermite and deals the
 * 5 fall damage when the pearl event goes through, so the handler cancels it and moves the player itself.
 */
@Mod.EventBusSubscriber(modid = Usless_mobs.MODID)
public final class PhasePearlHandler {
    private PhasePearlHandler() {}

    @SubscribeEvent(priority = EventPriority.HIGH)
    public static void onPearlLand(EntityTeleportEvent.EnderPearl event) {
        if (!PhasePearlItem.isPhasePearl(event.getPearlEntity())) {
            return;
        }
        ServerPlayer player = event.getPlayer();
        event.setCanceled(true);
        double x = event.getTargetX(), y = event.getTargetY(), z = event.getTargetZ();
        if (player.isPassenger()) {
            player.dismountTo(x, y, z);
        } else {
            player.teleportTo(x, y, z);
        }
        player.resetFallDistance();
        if (player.level() instanceof ServerLevel level) {
            level.sendParticles(ParticleTypes.REVERSE_PORTAL, x, y + 0.5D, z, 24, 0.3D, 0.6D, 0.3D, 0.02D);
            level.playSound(null, x, y, z, SoundEvents.CHORUS_FRUIT_TELEPORT, SoundSource.PLAYERS, 0.6F, 1.4F);
        }
    }
}
