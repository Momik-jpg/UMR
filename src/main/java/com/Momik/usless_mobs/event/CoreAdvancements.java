package com.Momik.usless_mobs.event;

import com.Momik.usless_mobs.Usless_mobs;
import net.minecraft.advancements.Advancement;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.player.Player;

/**
 * UMR advancements that no vanilla trigger can see (the interaction events cancel before vanilla counts them),
 * granted from code (their criteria are "minecraft:impossible"). They hang in the vanilla tabs.
 */
public final class CoreAdvancements {
    public static final String RECRUIT_OCELOT = "wilds/recruit_ocelot";
    public static final String HELPING_ALLAY = "wilds/helping_allay";
    public static final String FEED_GLOW_SQUID = "wilds/feed_glow_squid";
    public static final String VOID_TELEPORT = "wilds/void_teleport";
    public static final String SHATTER_VOLLEY = "wilds/shatter_volley";
    public static final String ROOT_SOIL = "wilds/root_soil";
    public static final String PANDA_GIFT = "wilds/panda_gift";
    public static final String PANDA_PERSONALITY = "wilds/panda_personality";
    public static final String PANDA_ALL_GENES = "wilds/panda_all_genes";
    public static final String LAVA_RESCUE = "wilds/lava_rescue";
    public static final String COD_SCHOOL_CATCH = "wilds/cod_school_catch";
    public static final String SALMON_HATCH = "wilds/salmon_hatch";
    public static final String PUFFER_DART = "wilds/puffer_dart";
    public static final String REEF_GUIDE = "wilds/reef_guide";
    public static final String REEF_CLEANER = "wilds/reef_cleaner";
    public static final String STRIDER_RIDER_RESCUE = "wilds/strider_rider_rescue";
    public static final String LAVA_ANGLER = "wilds/lava_angler";
    public static final String LLAMA_RIDE = "living_llama/ride";
    public static final String LLAMA_PACK = "living_llama/pack";
    public static final String LLAMA_CARAVAN = "living_llama/caravan";

    public static final String FARM_TRUFFLE = "farm/truffle";
    public static final String FARM_LEAD_COW = "farm/lead_cow";
    public static final String FARM_WINTER_WOOL = "farm/winter_wool";
    public static final String FARM_ROOSTER = "farm/rooster_alarm";
    public static final String FARM_RABBIT_FRIEND = "farm/rabbit_friend";
    public static final String FARM_CARAVAN = "farm/caravan_regular";
    public static final String SNOW_GUARD_ICE = "wilds/snow_guard_ice";
    public static final String STORM_STEED_WATER = "wilds/storm_steed_water";
    public static final String MIRROR_MAGE_FOUND = "wilds/mirror_mage_found";
    public static final String MIRROR_MAGE_UNMASKED = "wilds/mirror_mage_unmasked";
    public static final String PACK_WOLF_ARMOR = "wilds/pack_wolf_armor";
    public static final String PACK_WOLF_FETCH = "wilds/pack_wolf_fetch";
    public static final String MYCELING_COW_REGROWN = "wilds/myceling_cow_regrown";
    public static final String LOOKOUT_PARROT_WARNING = "wilds/lookout_parrot_warning";
    public static final String GRAVE_STEED_TAMED = "wilds/grave_steed_tamed";
    public static final String HORSE_TRAINED = "wilds/horse_trained";
    public static final String MONUMENT_FREED = "wilds/monument_freed";

    private CoreAdvancements() {}

    /** Grants a UMR advancement by its path; unknown ids (not part of this edition) are ignored. */
    public static void grant(Player player, String path) {
        grant(player, new ResourceLocation(Usless_mobs.MODID, path));
    }

    public static void grant(Player player, ResourceLocation id) {
        if (!(player instanceof ServerPlayer serverPlayer) || serverPlayer.getServer() == null) {
            return;
        }
        Advancement advancement = serverPlayer.getServer().getAdvancements().getAdvancement(id);
        if (advancement == null) {
            return;
        }
        for (String criterion : serverPlayer.getAdvancements().getOrStartProgress(advancement).getRemainingCriteria()) {
            serverPlayer.getAdvancements().award(advancement, criterion);
        }
    }
}
