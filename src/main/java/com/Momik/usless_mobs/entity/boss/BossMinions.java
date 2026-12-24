package com.Momik.usless_mobs.entity.boss;

import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.NbtUtils;
import net.minecraft.nbt.Tag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;

import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Set;
import java.util.UUID;

/** The helpers a boss called itself: counted for its cap, saved with it and gone when it dies. */
public final class BossMinions {
    private static final String KEY = "UmrMinions";
    /** Mobs with this tag are never swapped for another UMR mob. */
    public static final String NO_REPLACE_TAG = "usless_mobs.no_replace";

    private final Set<UUID> ids = new LinkedHashSet<>();

    /** Puts a minion into the world and remembers it. */
    public boolean spawn(ServerLevel level, Entity minion) {
        minion.addTag(NO_REPLACE_TAG);
        if (!level.addFreshEntity(minion)) {
            return false;
        }
        this.ids.add(minion.getUUID());
        return true;
    }

    /** The living, loaded minions; dead ones are forgotten. */
    public List<Entity> alive(ServerLevel level) {
        List<Entity> alive = new ArrayList<>();
        this.ids.removeIf(id -> {
            Entity entity = level.getEntity(id);
            if (entity == null) {
                return false; // perhaps in an unloaded chunk
            }
            if (!entity.isAlive()) {
                return true;
            }
            alive.add(entity);
            return false;
        });
        return alive;
    }

    /** Every minion fades with its master; no drops, no experience. */
    public void dismiss(ServerLevel level) {
        for (Entity minion : alive(level)) {
            level.sendParticles(ParticleTypes.POOF, minion.getX(), minion.getY(0.5D), minion.getZ(),
                    10, 0.25D, 0.25D, 0.25D, 0.02D);
            minion.discard();
        }
        this.ids.clear();
    }

    public void save(CompoundTag tag) {
        ListTag list = new ListTag();
        for (UUID id : this.ids) {
            list.add(NbtUtils.createUUID(id));
        }
        tag.put(KEY, list);
    }

    public void load(CompoundTag tag) {
        this.ids.clear();
        for (Tag id : tag.getList(KEY, Tag.TAG_INT_ARRAY)) {
            this.ids.add(NbtUtils.loadUUID(id));
        }
    }
}
