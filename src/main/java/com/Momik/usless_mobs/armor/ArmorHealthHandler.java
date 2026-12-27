package com.Momik.usless_mobs.armor;

import com.Momik.usless_mobs.UmrEdition;
import com.Momik.usless_mobs.Usless_mobs;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;
import net.minecraft.server.level.ServerPlayer;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.event.entity.player.PlayerEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/**
 * Keeps the health above 20 that armour gives. The game loads a player (and copies them out of the End) before the
 * armour counts, so it cuts their health down to 20 every time. Also ticks the landing of the leap abilities.
 */
@Mod.EventBusSubscriber(modid = Usless_mobs.MODID)
public final class ArmorHealthHandler {
    private static final String HEALTH_KEY = "UslessMobs_ArmorHealth";
    /** Health to give back as soon as the armour is worn again. */
    private static final Map<UUID, Float> PENDING = new HashMap<>();
    /** Armour counts after the first tick, Curios after a few more. */
    private static final int RESTORE_TICK = 5;

    private ArmorHealthHandler() {
    }

    @SubscribeEvent
    public static void onLogin(PlayerEvent.PlayerLoggedInEvent event) {
        if (UmrEdition.COMPLETE && event.getEntity().getPersistentData().contains(HEALTH_KEY)) {
            PENDING.put(event.getEntity().getUUID(), event.getEntity().getPersistentData().getFloat(HEALTH_KEY));
        }
    }

    @SubscribeEvent
    public static void onClone(PlayerEvent.Clone event) {
        if (UmrEdition.COMPLETE && !event.isWasDeath()) {
            PENDING.put(event.getEntity().getUUID(), event.getOriginal().getHealth());
        }
    }

    @SubscribeEvent
    public static void onLogout(PlayerEvent.PlayerLoggedOutEvent event) {
        PENDING.remove(event.getEntity().getUUID());
    }

    @SubscribeEvent
    public static void onTick(TickEvent.PlayerTickEvent event) {
        if (!UmrEdition.COMPLETE || event.phase != TickEvent.Phase.END || !(event.player instanceof ServerPlayer player)) {
            return;
        }
        if (ArmorAbilities.isLeaping(player)) {
            ArmorAbilities.tickLeap(player);
        }
        Float pending = PENDING.get(player.getUUID());
        if (pending != null) {
            if (player.tickCount < RESTORE_TICK) {
                return;
            }
            PENDING.remove(player.getUUID());
            if (player.isAlive() && pending > player.getHealth()) {
                player.setHealth(Math.min(pending, player.getMaxHealth()));
            }
            ArmorAbilities.restoreCooldownDisplay(player);
        }
        remember(player);
    }

    private static void remember(ServerPlayer player) {
        float health = player.getHealth();
        if (health > 20.0F) {
            player.getPersistentData().putFloat(HEALTH_KEY, health);
        } else {
            player.getPersistentData().remove(HEALTH_KEY);
        }
    }
}
