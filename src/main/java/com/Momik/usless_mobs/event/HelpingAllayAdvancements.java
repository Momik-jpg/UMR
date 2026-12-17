package com.Momik.usless_mobs.event;

import com.Momik.usless_mobs.Usless_mobs;
import net.minecraft.advancements.Advancement;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;

/** Advancements of the Helping Allay that code grants (their only criterion is minecraft:impossible). */
public final class HelpingAllayAdvancements {
    public static final String CREEPER_WARNING = "helping_allay/creeper_warning";
    public static final String SOUL_SIGHT = "helping_allay/soul_sight";
    public static final String LONG_SONG = "helping_allay/long_song";

    private HelpingAllayAdvancements() {
    }

    public static void grant(ServerPlayer player, String id) {
        if (player.server == null) {
            return;
        }
        Advancement advancement = player.server.getAdvancements().getAdvancement(ResourceLocation.tryBuild(Usless_mobs.MODID, id));
        if (advancement == null) {
            return;
        }
        for (String criterion : advancement.getCriteria().keySet()) {
            player.getAdvancements().award(advancement, criterion);
        }
    }
}
