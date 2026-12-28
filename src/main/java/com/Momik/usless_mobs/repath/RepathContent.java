package com.Momik.usless_mobs.repath;

import com.Momik.usless_mobs.Usless_mobs;
import net.minecraft.resources.ResourceLocation;

import java.util.List;
import java.util.Set;

/**
 * Which registered content belongs to UMR Repath ("Die drei Wege": paths, bosses, special drops)
 * rather than to the UMR core (reworked list mobs, Deep Ocean). See docs/UMR_V2_PLAN.md.
 * One place, so tabs, loot, spawns and recipes all agree.
 */
public final class RepathContent {
    private RepathContent() {}

    /** Bosses and path-only creatures. */
    public static final Set<String> ENTITIES = Set.of(
            "king_schleim", "celestial_slime", "void_reaper", "living_boss", "witch_boss", "corrupted_silverfish_queen");

    private static final List<String> PREFIXES = List.of(
            "celestial_", "balance_", "true_", "voidbound_", "royal_", "armor_of_balance_", "awakened_",
            "sith_", "soul_crystal", "soul_codex", "soul_container", "soul_compass", "soul_fragment",
            "dark_crystal", "void_core", "void_crystal", "void_summoner", "void_talisman", "void_vitality_template",
            "void_slime_core_sword", "void_altar", "void_fragment", "living_crystal", "living_core", "living_axe",
            "living_pickaxe", "living_shovel", "living_hoe", "living_shield", "living_talisman", "living_root_boots",
            "living_altar", "living_scythe", "king_slime_", "schleimkern", "netherite_schleimkern",
            "netherite_slime_core_sword", "schleimreaktor_");

    private static final Set<String> EXACT = Set.of(
            "corrupted_shard", "corrupted_crystal", "corrupted_crystal_leggings", "king_schleim_spawn_egg",
            "corrupted_lure", "corrupted_silverfish_queen_spawn_egg",
            "netherite_kings_krone", "god_king", "living_king", "void_reaper_king", "lore_tome", "nature_crystal",
            "living_boss_spawn_egg", "witch_boss_spawn_egg", "void_reaper_spawn_egg", "true_crown");

    /**
     * Not Repath, but left out of UMR Core as well: Core only keeps improved replacements of vanilla mobs, so the
     * slimes (and everything only they give: slimeballs, slime blocks, slime compasses, the slime cave) are Complete-only,
     * and so is what only bosses throw or raise.
     */
    private static final List<String> CORE_EXCLUDED_PREFIXES = List.of(
            "blauer_schleim", "goldener_schleim", "ender_schleim", "void_schleim", "slime_kompass", "site_compass",
            "slime_spike", "slime_cave", "slippery_curse", "boss_shot", "boss_spike");

    /** Registered and shipped only in UMR Complete: Repath content and the content Core leaves out. */
    public static boolean isCompleteOnly(ResourceLocation id) {
        return isRepath(id) || (Usless_mobs.MODID.equals(id.getNamespace())
                && CORE_EXCLUDED_PREFIXES.stream().anyMatch(id.getPath()::startsWith));
    }

    public static boolean isRepath(ResourceLocation id) {
        if (!Usless_mobs.MODID.equals(id.getNamespace())) {
            return false;
        }
        String path = id.getPath();
        return EXACT.contains(path) || ENTITIES.contains(path) || PREFIXES.stream().anyMatch(path::startsWith);
    }
}
