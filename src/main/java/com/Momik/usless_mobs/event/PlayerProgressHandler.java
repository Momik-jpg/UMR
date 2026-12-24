package com.Momik.usless_mobs.event;

import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.allegiance.AllegianceUtil;
import com.Momik.usless_mobs.effect.SlimePowerToggle;
import com.Momik.usless_mobs.network.ModNetwork;
import com.Momik.usless_mobs.network.PlayerProgressPacket;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.stream.Stream;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.Tag;
import net.minecraft.server.level.ServerPlayer;
import net.minecraftforge.event.entity.player.PlayerEvent;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.network.PacketDistributor;

/**
 * Keeps the long-term progress of a player (path, trial, kill counts, switched-off effects) through death and the way
 * back from the End, where Minecraft builds a new player, and shows the HUD part of it to that player's client.
 */
@Mod.EventBusSubscriber(modid = Usless_mobs.MODID)
public final class PlayerProgressHandler {
    private static final int SYNC_INTERVAL_TICKS = 10;
    /** Everything the HUD reads. */
    public static final List<String> SHOWN_ON_HUD =
            Stream.concat(AllegianceUtil.PROGRESS_KEYS.stream(), Stream.of("MysithSoulStacks", "MysithLastKill")).toList();
    /** Everything that outlives a death; soul stacks and cooldowns end with it. */
    private static final List<String> KEPT_ON_DEATH = Stream.concat(AllegianceUtil.PROGRESS_KEYS.stream(), Stream.of(
            SlimePowerToggle.EFFECTS_DISABLED_KEY, SlimePowerToggle.DISABLED_EFFECT_IDS_KEY,
            "UslessMobs_SlimeKills", "UslessMobs_LastKingRollDay",
            "MysithReaperKills", "MysithVoidCrystalBloodKills")).toList();

    /** What each client knows. The client builds a new player after login, respawn and portals and then needs it again. */
    private static final Map<UUID, CompoundTag> SENT = new HashMap<>();

    private PlayerProgressHandler() {
    }

    @SubscribeEvent
    public static void onClone(PlayerEvent.Clone event) {
        CompoundTag old = event.getOriginal().getPersistentData();
        CompoundTag kept = event.isWasDeath() ? pick(old, KEPT_ON_DEATH) : old;
        event.getEntity().getPersistentData().merge(kept);
    }

    @SubscribeEvent
    public static void onPlayerTick(TickEvent.PlayerTickEvent event) {
        if (event.phase != TickEvent.Phase.END || !(event.player instanceof ServerPlayer player)
                || player.tickCount % SYNC_INTERVAL_TICKS != 0 || player.connection == null) {
            return;
        }
        CompoundTag progress = pick(player.getPersistentData(), SHOWN_ON_HUD);
        if (!progress.equals(SENT.put(player.getUUID(), progress))) {
            ModNetwork.CHANNEL.send(PacketDistributor.PLAYER.with(() -> player), new PlayerProgressPacket(progress));
        }
    }

    @SubscribeEvent
    public static void onLogin(PlayerEvent.PlayerLoggedInEvent event) {
        SENT.remove(event.getEntity().getUUID());
    }

    @SubscribeEvent
    public static void onLogout(PlayerEvent.PlayerLoggedOutEvent event) {
        SENT.remove(event.getEntity().getUUID());
    }

    @SubscribeEvent
    public static void onRespawn(PlayerEvent.PlayerRespawnEvent event) {
        SENT.remove(event.getEntity().getUUID());
    }

    @SubscribeEvent
    public static void onDimensionChange(PlayerEvent.PlayerChangedDimensionEvent event) {
        SENT.remove(event.getEntity().getUUID());
    }

    private static CompoundTag pick(CompoundTag data, List<String> keys) {
        CompoundTag picked = new CompoundTag();
        for (String key : keys) {
            Tag value = data.get(key);
            if (value != null) {
                picked.put(key, value.copy());
            }
        }
        return picked;
    }
}
