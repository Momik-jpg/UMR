package com.Momik.usless_mobs.event;

import com.Momik.usless_mobs.entity.FrostStrayEntity;
import com.Momik.usless_mobs.registry.EditionRegister;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModItems;
import com.Momik.usless_mobs.Usless_mobs;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.Tag;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.MinecraftServer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraftforge.event.entity.EntityJoinLevelEvent;
import net.minecraftforge.event.entity.living.LivingDeathEvent;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

@Mod.EventBusSubscriber(modid = Usless_mobs.MODID)
public class LivingRaidHandler {
    private static final String RAID_OWNER_KEY = "UslessMobsLivingRaidOwner";
    private static final long RAID_TIMEOUT_TICKS = 20L * 60L * 8L;
    private static final long RAID_CLEANUP_INTERVAL_TICKS = 40L;
    /** The player who started the raid; the reward falls back to it when the player list does not know the owner. */
    private static final Map<UUID, ServerPlayer> RAID_STARTERS = new HashMap<>();

    private LivingRaidHandler() {
    }

    public static boolean startRaid(ServerLevel level, ServerPlayer player, BlockPos center) {
        UUID owner = player.getUUID();
        RaidData raids = RaidData.get(level.getServer());
        if (raids.isActive(owner)) {
            return false;
        }

        int requestedCount = level.getDifficulty() == Difficulty.HARD ? 8 : 6;
        int spawnedCount = 0;
        for (int i = 0; i < requestedCount; i++) {
            FrostStrayEntity stray = ModEntities.FROST_STRAY.get().create(level);
            if (stray == null) {
                continue;
            }
            double angle = (i / (double) requestedCount) * Math.PI * 2.0D;
            double radius = 7.0D + level.random.nextDouble() * 4.0D;
            BlockPos spawnPos = center.offset((int) Math.round(Math.cos(angle) * radius), 0, (int) Math.round(Math.sin(angle) * radius));
            spawnPos = level.getHeightmapPos(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, spawnPos);
            stray.moveTo(spawnPos.getX() + 0.5D, spawnPos.getY(), spawnPos.getZ() + 0.5D, level.random.nextFloat() * 360.0F, 0.0F);
            stray.setTarget(player);
            stray.setPersistenceRequired();
            stray.getPersistentData().putUUID(RAID_OWNER_KEY, owner);
            stray.setCustomName(Component.translatable("entity.usless_mobs.frost_stray.raid"));
            stray.setCrystalBreaker(true); // ice-plated Kristallbrecher look
            if (level.addFreshEntity(stray)) {
                spawnedCount++;
            }
        }

        if (spawnedCount == 0) {
            return false;
        }

        raids.start(owner, spawnedCount, level.getGameTime() + RAID_TIMEOUT_TICKS);
        RAID_STARTERS.put(owner, player);
        player.displayClientMessage(Component.translatable("item.usless_mobs.living_crystal.raid_started")
                .withStyle(ChatFormatting.DARK_AQUA), false);
        level.playSound(null, center, SoundEvents.RAID_HORN.value(), SoundSource.HOSTILE, 1.2F, 1.25F);
        return true;
    }

    /** Strays still alive for this player's raid, or -1 when the player has no raid running. */
    public static int remainingRaiders(MinecraftServer server, UUID owner) {
        RaidData raids = RaidData.get(server);
        return raids.isActive(owner) ? raids.remaining(owner) : -1;
    }

    @SubscribeEvent
    public static void onServerTick(TickEvent.ServerTickEvent event) {
        if (event.phase != TickEvent.Phase.END) {
            return;
        }

        MinecraftServer server = event.getServer();
        long now = server.overworld().getGameTime();
        if (now % RAID_CLEANUP_INTERVAL_TICKS != 0) {
            return;
        }

        RaidData raids = RaidData.get(server);
        for (UUID owner : raids.expired(now)) {
            raids.stop(owner);
            RAID_STARTERS.remove(owner);
            discardRaidMobs(server, owner);

            ServerPlayer player = server.getPlayerList().getPlayer(owner);
            if (player != null) {
                player.displayClientMessage(Component.translatable("item.usless_mobs.living_crystal.raid_faded")
                        .withStyle(ChatFormatting.GRAY), false);
            }
        }
    }

    /** A raid stray that comes back from disk after its raid ended (faded, failed, won) leaves again. */
    @SubscribeEvent
    public static void onEntityJoin(EntityJoinLevelEvent event) {
        if (!event.loadedFromDisk() || !(event.getLevel() instanceof ServerLevel level)) {
            return;
        }
        CompoundTag data = event.getEntity().getPersistentData();
        if (data.hasUUID(RAID_OWNER_KEY) && !RaidData.get(level.getServer()).isActive(data.getUUID(RAID_OWNER_KEY))) {
            event.setCanceled(true);
        }
    }

    @SubscribeEvent
    public static void onLivingDeath(LivingDeathEvent event) {
        Entity dead = event.getEntity();
        if (!(dead.level() instanceof ServerLevel serverLevel)) {
            return;
        }
        MinecraftServer server = serverLevel.getServer();
        RaidData raids = RaidData.get(server);
        if (dead instanceof ServerPlayer player) {
            if (raids.stop(player.getUUID())) {
                RAID_STARTERS.remove(player.getUUID());
                discardRaidMobs(server, player.getUUID());
                player.displayClientMessage(Component.translatable("item.usless_mobs.living_crystal.raid_failed")
                        .withStyle(ChatFormatting.RED), false);
            }
            return;
        }

        CompoundTag data = dead.getPersistentData();
        if (!data.hasUUID(RAID_OWNER_KEY)) {
            return;
        }

        UUID owner = data.getUUID(RAID_OWNER_KEY);
        if (!raids.isActive(owner)) {
            return;
        }

        int newRemaining = raids.remaining(owner) - 1;
        if (newRemaining > 0) {
            raids.setRemaining(owner, newRemaining);
            return;
        }

        raids.stop(owner);
        ServerPlayer starter = RAID_STARTERS.remove(owner);
        ServerPlayer player = server.getPlayerList().getPlayer(owner);
        if (player == null && starter != null && !starter.isRemoved()) {
            player = starter;   // a player the list does not track (Forge FakePlayer); a logged-out player is removed
        }
        if (player == null) {
            return;
        }

        ItemStack reward = EditionRegister.stack(ModItems.AWAKENED_LIVING_CRYSTAL);
        if (!player.getInventory().add(reward)) {
            player.drop(reward, false);
        }
        player.displayClientMessage(Component.translatable("item.usless_mobs.living_crystal.raid_completed")
                .withStyle(ChatFormatting.GREEN), false);
        serverLevel.playSound(null, player.blockPosition(), SoundEvents.BEACON_ACTIVATE, SoundSource.PLAYERS, 1.0F, 1.25F);
    }

    private static void discardRaidMobs(MinecraftServer server, UUID owner) {
        for (ServerLevel level : server.getAllLevels()) {
            for (Entity entity : level.getAllEntities()) {
                CompoundTag data = entity.getPersistentData();
                if (data.hasUUID(RAID_OWNER_KEY) && owner.equals(data.getUUID(RAID_OWNER_KEY))) {
                    entity.discard();
                }
            }
        }
    }

    /**
     * Running raids per player, saved with the world: the counter of strays still alive and the fade-out time
     * survive saving and reloading, and a raid of one world never shows up in another.
     */
    public static final class RaidData extends SavedData {
        private static final String DATA_NAME = "usless_mobs_living_raids";
        private final Map<UUID, Raid> raids = new HashMap<>();

        private record Raid(int remaining, long timeout) {
        }

        public static RaidData get(MinecraftServer server) {
            return server.overworld().getDataStorage().computeIfAbsent(RaidData::load, RaidData::new, DATA_NAME);
        }

        public static RaidData load(CompoundTag tag) {
            RaidData data = new RaidData();
            ListTag list = tag.getList("Raids", Tag.TAG_COMPOUND);
            for (int i = 0; i < list.size(); i++) {
                CompoundTag saved = list.getCompound(i);
                if (saved.hasUUID("Owner") && saved.getInt("Remaining") > 0) {
                    data.raids.put(saved.getUUID("Owner"), new Raid(saved.getInt("Remaining"), saved.getLong("Timeout")));
                }
            }
            return data;
        }

        @Override
        public CompoundTag save(CompoundTag tag) {
            ListTag list = new ListTag();
            raids.forEach((owner, raid) -> {
                CompoundTag saved = new CompoundTag();
                saved.putUUID("Owner", owner);
                saved.putInt("Remaining", raid.remaining());
                saved.putLong("Timeout", raid.timeout());
                list.add(saved);
            });
            tag.put("Raids", list);
            return tag;
        }

        public boolean isActive(UUID owner) {
            return raids.containsKey(owner);
        }

        public int remaining(UUID owner) {
            Raid raid = raids.get(owner);
            return raid == null ? 0 : raid.remaining();
        }

        public void start(UUID owner, int remaining, long timeout) {
            raids.put(owner, new Raid(remaining, timeout));
            setDirty();
        }

        public void setRemaining(UUID owner, int remaining) {
            Raid raid = raids.get(owner);
            if (raid != null) {
                raids.put(owner, new Raid(remaining, raid.timeout()));
                setDirty();
            }
        }

        public boolean stop(UUID owner) {
            boolean removed = raids.remove(owner) != null;
            if (removed) {
                setDirty();
            }
            return removed;
        }

        public List<UUID> expired(long now) {
            return raids.entrySet().stream()
                    .filter(entry -> entry.getValue().timeout() <= now)
                    .map(Map.Entry::getKey)
                    .toList();
        }
    }
}
