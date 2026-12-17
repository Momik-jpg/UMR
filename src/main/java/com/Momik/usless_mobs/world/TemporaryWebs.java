package com.Momik.usless_mobs.world;

import com.Momik.usless_mobs.Usless_mobs;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.Map;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.Tag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/**
 * Cobwebs spun by the Web Cave Spider are real blocks (they can be cut with a sword or shears and catch mobs as
 * well as players), but they dissolve again on their own. The positions are saved per dimension, so a web never
 * stays behind in a cave after a restart.
 */
@Mod.EventBusSubscriber(modid = Usless_mobs.MODID)
public final class TemporaryWebs extends SavedData {
    public static final String DATA_NAME = "usless_mobs_temporary_webs";
    private static final int CHECK_INTERVAL = 5;
    private final Map<BlockPos, Long> expiries = new LinkedHashMap<>();

    public static TemporaryWebs get(ServerLevel level) {
        return level.getDataStorage().computeIfAbsent(TemporaryWebs::load, TemporaryWebs::new, DATA_NAME);
    }

    /** Places a cobweb at pos if the space is free (air or replaceable plants, never fluids). */
    public static boolean place(ServerLevel level, BlockPos pos, int lifetimeTicks) {
        BlockState state = level.getBlockState(pos);
        if (!state.isAir() && !(state.canBeReplaced() && state.getFluidState().isEmpty())) {
            return false;
        }
        if (!level.setBlock(pos, Blocks.COBWEB.defaultBlockState(), 3)) {
            return false;
        }
        TemporaryWebs data = get(level);
        data.expiries.put(pos.immutable(), level.getGameTime() + lifetimeTicks);
        data.setDirty();
        return true;
    }

    public static boolean isTracked(ServerLevel level, BlockPos pos) {
        return get(level).expiries.containsKey(pos);
    }

    @SubscribeEvent
    public static void onLevelTick(TickEvent.LevelTickEvent event) {
        if (event.phase != TickEvent.Phase.END || !(event.level instanceof ServerLevel level)) {
            return;
        }
        if (level.getGameTime() % CHECK_INTERVAL != 0) {
            return;
        }
        TemporaryWebs data = level.getDataStorage().get(TemporaryWebs::load, DATA_NAME);
        if (data == null || data.expiries.isEmpty()) {
            return;
        }
        long now = level.getGameTime();
        boolean changed = false;
        for (Iterator<Map.Entry<BlockPos, Long>> it = data.expiries.entrySet().iterator(); it.hasNext(); ) {
            Map.Entry<BlockPos, Long> entry = it.next();
            if (entry.getValue() > now) {
                continue;
            }
            BlockPos pos = entry.getKey();
            if (!level.isLoaded(pos)) {
                continue; // dissolve once the chunk is loaded again
            }
            if (level.getBlockState(pos).is(Blocks.COBWEB)) {
                // no drop: the silk dissolves, it is not harvested
                level.setBlock(pos, Blocks.AIR.defaultBlockState(), 3);
            }
            it.remove();
            changed = true;
        }
        if (changed) {
            data.setDirty();
        }
    }

    public static TemporaryWebs load(CompoundTag tag) {
        TemporaryWebs data = new TemporaryWebs();
        ListTag list = tag.getList("Webs", Tag.TAG_COMPOUND);
        for (int i = 0; i < list.size(); i++) {
            CompoundTag web = list.getCompound(i);
            data.expiries.put(BlockPos.of(web.getLong("Pos")), web.getLong("Expires"));
        }
        return data;
    }

    @Override
    public CompoundTag save(CompoundTag tag) {
        ListTag list = new ListTag();
        for (Map.Entry<BlockPos, Long> entry : this.expiries.entrySet()) {
            CompoundTag web = new CompoundTag();
            web.putLong("Pos", entry.getKey().asLong());
            web.putLong("Expires", entry.getValue());
            list.add(web);
        }
        tag.put("Webs", list);
        return tag;
    }
}
