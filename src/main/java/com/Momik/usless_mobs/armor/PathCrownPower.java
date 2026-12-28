package com.Momik.usless_mobs.armor;

import com.Momik.usless_mobs.allegiance.AllegiancePath;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.world.entity.player.Player;

/**
 * Whether a royal path crown is worn right now. The Curios crown marks its wearer every tick, so the armour does not
 * have to know Curios. The crown itself gives no potion effects: it makes the armour of its path recover faster.
 */
public final class PathCrownPower {
    private static final String LAST_TICK_KEY = "UslessMobs_PathCrown_";

    private PathCrownPower() {
    }

    public static void mark(Player player, AllegiancePath path) {
        player.getPersistentData().putInt(LAST_TICK_KEY + path.name(), player.tickCount);
    }

    public static boolean isWorn(Player player, AllegiancePath path) {
        CompoundTag data = player.getPersistentData();
        String key = LAST_TICK_KEY + path.name();
        if (path == AllegiancePath.NONE || !data.contains(key)) {
            return false;
        }
        int age = player.tickCount - data.getInt(key);
        return age >= 0 && age <= 1;
    }

    /** A cooldown, a quarter shorter while the crown of the path is worn. */
    public static int shorten(Player player, AllegiancePath path, int ticks) {
        return isWorn(player, path) ? ticks * 3 / 4 : ticks;
    }
}
