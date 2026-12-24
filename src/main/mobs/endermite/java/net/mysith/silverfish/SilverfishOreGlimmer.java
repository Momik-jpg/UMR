package net.mysith.silverfish;

import com.Momik.usless_mobs.Usless_mobs;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.Iterator;
import java.util.List;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.FloatTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.NbtUtils;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraftforge.common.Tags;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.event.entity.EntityJoinLevelEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/**
 * "Erzschimmer": a corrupted silverfish lives inside the rock, so when a player kills one the
 * ores it was burrowing towards light up for a few seconds. Glowing block displays show their
 * outline through stone; they are short-lived and never survive a restart.
 */
@Mod.EventBusSubscriber(modid = Usless_mobs.MODID)
public final class SilverfishOreGlimmer {
    public static final String TAG = "usless_mobs.ore_glimmer";
    public static final int RADIUS = 5;
    public static final int MAX_ORES = 4;
    public static final int DURATION_TICKS = 120;

    private static final Set<UUID> ACTIVE = ConcurrentHashMap.newKeySet();
    private static final List<Glimmer> GLIMMERS = new ArrayList<>();

    /** Ore positions already glowing, so a quick series of kills never stacks displays. */
    private static final Set<String> LIT = ConcurrentHashMap.newKeySet();

    private record Glimmer(ServerLevel level, UUID display, long expiresAt, String key) {}

    private static String key(ServerLevel level, BlockPos pos) {
        return level.dimension().location() + "@" + pos.asLong();
    }

    private SilverfishOreGlimmer() {}

    /** Reveals up to {@link #MAX_ORES} nearest ores around {@code center}; returns how many lit up. */
    public static int reveal(ServerLevel level, BlockPos center) {
        List<BlockPos> ores = new ArrayList<>();
        for (BlockPos pos : BlockPos.betweenClosed(center.offset(-RADIUS, -RADIUS, -RADIUS),
                center.offset(RADIUS, RADIUS, RADIUS))) {
            if (pos.distSqr(center) <= RADIUS * RADIUS && level.getBlockState(pos).is(Tags.Blocks.ORES)) {
                ores.add(pos.immutable());
            }
        }
        ores.sort(Comparator.comparingDouble(pos -> pos.distSqr(center)));
        int shown = 0;
        long expiresAt = level.getGameTime() + DURATION_TICKS;
        for (BlockPos pos : ores) {
            if (shown >= MAX_ORES) break;
            String key = key(level, pos);
            if (LIT.contains(key)) {
                shown++;
                continue;
            }
            Entity display = createDisplay(level, pos, level.getBlockState(pos));
            if (display == null) continue;
            ACTIVE.add(display.getUUID());
            if (!level.addFreshEntity(display)) {
                ACTIVE.remove(display.getUUID());
                continue;
            }
            LIT.add(key);
            synchronized (GLIMMERS) {
                GLIMMERS.add(new Glimmer(level, display.getUUID(), expiresAt, key));
            }
            shown++;
        }
        if (shown > 0) {
            level.playSound(null, center, SoundEvents.AMETHYST_BLOCK_RESONATE, SoundSource.NEUTRAL, 0.9F, 1.4F);
        }
        return shown;
    }

    private static Entity createDisplay(ServerLevel level, BlockPos pos, BlockState state) {
        Entity display = EntityType.BLOCK_DISPLAY.create(level);
        if (display == null) return null;
        CompoundTag tag = new CompoundTag();
        tag.put("block_state", NbtUtils.writeBlockState(state));
        // Slightly larger than the ore so the outline is not hidden inside the real block.
        CompoundTag transformation = new CompoundTag();
        transformation.put("translation", floats(-0.01F, -0.01F, -0.01F));
        transformation.put("scale", floats(1.02F, 1.02F, 1.02F));
        transformation.put("left_rotation", floats(0F, 0F, 0F, 1F));
        transformation.put("right_rotation", floats(0F, 0F, 0F, 1F));
        tag.put("transformation", transformation);
        tag.putInt("glow_color_override", 0xB58CFF);
        display.load(mergeBase(display, tag));
        display.setPos(pos.getX(), pos.getY(), pos.getZ());
        display.setGlowingTag(true);
        display.addTag(TAG);
        return display;
    }

    private static CompoundTag mergeBase(Entity display, CompoundTag extra) {
        CompoundTag base = display.saveWithoutId(new CompoundTag());
        return base.merge(extra);
    }

    private static ListTag floats(float... values) {
        ListTag list = new ListTag();
        for (float value : values) list.add(FloatTag.valueOf(value));
        return list;
    }

    @SubscribeEvent
    public static void onServerTick(TickEvent.ServerTickEvent event) {
        if (event.phase != TickEvent.Phase.END) return;
        synchronized (GLIMMERS) {
            Iterator<Glimmer> iterator = GLIMMERS.iterator();
            while (iterator.hasNext()) {
                Glimmer glimmer = iterator.next();
                if (glimmer.level().getGameTime() < glimmer.expiresAt()) continue;
                Entity display = glimmer.level().getEntity(glimmer.display());
                if (display != null) display.discard();
                ACTIVE.remove(glimmer.display());
                LIT.remove(glimmer.key());
                iterator.remove();
            }
        }
    }

    /** A glimmer saved by a stop or crash is stale: it must never come back as a permanent block. */
    @SubscribeEvent
    public static void onJoin(EntityJoinLevelEvent event) {
        if (!event.getLevel().isClientSide() && event.getEntity().getTags().contains(TAG)
                && !ACTIVE.contains(event.getEntity().getUUID())) {
            event.setCanceled(true);
        }
    }

    public static final ResourceLocation ADVANCEMENT =
            ResourceLocation.tryBuild(Usless_mobs.MODID, "silverfish/ore_glimmer");

    static void award(ServerPlayer player) {
        var advancement = player.server.getAdvancements().getAdvancement(ADVANCEMENT);
        if (advancement != null) player.getAdvancements().award(advancement, "glimmer");
    }

    static int activeCount() {
        return ACTIVE.size();
    }
}
