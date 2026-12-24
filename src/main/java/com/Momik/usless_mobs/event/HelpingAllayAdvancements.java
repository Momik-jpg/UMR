package com.Momik.usless_mobs.event;

import net.minecraft.server.level.ServerPlayer;

/** Advancements of the Helping Allay that code grants (their only criterion is minecraft:impossible). */
public final class HelpingAllayAdvancements {
    public static final String CREEPER_WARNING = "helping_allay/creeper_warning";
    public static final String SOUL_SIGHT = "helping_allay/soul_sight";
    public static final String LONG_SONG = "helping_allay/long_song";

    private HelpingAllayAdvancements() {
    }

    public static void grant(ServerPlayer player, String id) {
        CoreAdvancements.grant(player, id);
    }
}
