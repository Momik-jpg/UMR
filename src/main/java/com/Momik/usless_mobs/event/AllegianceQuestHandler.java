package com.Momik.usless_mobs.event;

import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.allegiance.AllegiancePath;
import com.Momik.usless_mobs.allegiance.AllegianceStage;
import com.Momik.usless_mobs.allegiance.AllegianceUtil;
import com.Momik.usless_mobs.entity.CelestialSlimeEntity;
import com.Momik.usless_mobs.entity.EnderSlimeEntity;
import com.Momik.usless_mobs.entity.KingSlimeEntity;
import com.Momik.usless_mobs.entity.LivingBossEntity;
import com.Momik.usless_mobs.item.PathTalismanItem;
import com.Momik.usless_mobs.item.TruePathArmorItem;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModItems;
import java.util.List;
import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.registries.RegistryObject;
import net.minecraftforge.event.entity.living.LivingDeathEvent;
import net.minecraftforge.event.entity.living.LivingEquipmentChangeEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

@Mod.EventBusSubscriber(modid = Usless_mobs.MODID)
public final class AllegianceQuestHandler {

    public static final int MASTERY_KILLS          = 30;

    private static final int HINT_INTERVAL_TICKS   = 1200;

    private AllegianceQuestHandler() {}

    @SubscribeEvent
    public static void onKill(LivingDeathEvent event) {
        if (!(event.getSource().getEntity() instanceof ServerPlayer player)) return;
        if (!com.Momik.usless_mobs.repath.RepathPack.isEnabled(player.server)) return;
        AllegianceStage stage = AllegianceUtil.getStage(player);

        // Stage NONE → INITIATED: Kill King Slime for the first time
        if (stage == AllegianceStage.NONE && event.getEntity() instanceof KingSlimeEntity) {
            AllegianceUtil.setStage(player, AllegianceStage.INITIATED);
            KingSlimeAdvancements.grant(player, "allegiance/initiated");
            player.displayClientMessage(Component.translatable("quest.usless_mobs.initiated")
                    .withStyle(ChatFormatting.GOLD), false);
        }

        // Stage PATH_CHOSEN → PATH_TRIAL: Kill path-specific boss N times
        if (stage == AllegianceStage.PATH_CHOSEN) {
            AllegiancePath path = AllegianceUtil.getPath(player);
            int required = trialKills(path);
            boolean isTarget = switch (path) {
                case VOID      -> event.getEntity() instanceof EnderSlimeEntity;
                case CELESTIAL -> event.getEntity() instanceof CelestialSlimeEntity;
                case LIVING    -> event.getEntity() instanceof LivingBossEntity;
                default -> false;
            };
            if (isTarget && required > 0) {
                int count = AllegianceUtil.incrementPathKills(player);
                player.displayClientMessage(
                        Component.translatable("quest.usless_mobs.trial_progress", count, required)
                                .withStyle(ChatFormatting.DARK_AQUA), true);
                if (count >= required) {
                    AllegianceUtil.setStage(player, AllegianceStage.PATH_TRIAL);
                    AllegianceUtil.resetPathKills(player);
                    KingSlimeAdvancements.grant(player, "allegiance/" + path.name().toLowerCase() + "_trial");
                    player.displayClientMessage(Component.translatable("quest.usless_mobs.trial_complete")
                            .withStyle(ChatFormatting.LIGHT_PURPLE), false);
                }
            }
        }

        // Stage ASCENDED → MASTERED: Kill 30 enemies while wearing full True Path set
        if (stage == AllegianceStage.ASCENDED) {
            TruePathArmorItem.Path armorPath = TruePathArmorItem.getWornFullSetPath(player);
            if (armorPath != null) {
                int count = AllegianceUtil.incrementSetKills(player);
                if (count >= MASTERY_KILLS) {
                    AllegianceUtil.setStage(player, AllegianceStage.MASTERED);
                    KingSlimeAdvancements.grant(player, "allegiance/mastered");
                    if (player.getServer() != null) {
                        player.getServer().getPlayerList().broadcastSystemMessage(
                                Component.translatable("quest.usless_mobs.mastered_broadcast",
                                        player.getDisplayName()).withStyle(ChatFormatting.GOLD), false);
                    }
                    spawnRitualGuardians(player);
                }
            }
        }
    }

    /** Kills the trial of a path asks for. */
    public static int trialKills(AllegiancePath path) {
        return switch (path) {
            case VOID, CELESTIAL -> 5;
            case LIVING -> 3;
            default -> 0;
        };
    }

    private static void spawnRitualGuardians(ServerPlayer player) {
        if (!(player.level() instanceof ServerLevel serverLevel)) return;
        AllegiancePath path = AllegianceUtil.getPath(player);
        Component guardianName = Component.translatable("quest.usless_mobs.guardian_name").withStyle(ChatFormatting.GOLD);

        for (int i = 0; i < 2; i++) {
            double angle = i * Math.PI;
            double x = player.getX() + Math.cos(angle) * 5;
            double z = player.getZ() + Math.sin(angle) * 5;

            Mob guardian = switch (path) {
                case VOID      -> new EnderSlimeEntity(ModEntities.ENDER_SCHLEIM.get(), serverLevel);
                case CELESTIAL -> new CelestialSlimeEntity(ModEntities.CELESTIAL_SLIME.get(), serverLevel);
                case LIVING    -> new LivingBossEntity(ModEntities.LIVING_BOSS.get(), serverLevel);
                default        -> new KingSlimeEntity(ModEntities.KING_SCHLEIM.get(), serverLevel);
            };
            guardian.setCustomName(guardianName);
            guardian.setCustomNameVisible(true);
            guardian.moveTo(x, player.getY(), z, 0, 0);
            serverLevel.addFreshEntity(guardian);
        }

        player.displayClientMessage(
                Component.translatable("quest.usless_mobs.guardians_awake")
                        .withStyle(ChatFormatting.GOLD), false);
    }

    @SubscribeEvent
    public static void onEquipmentChange(LivingEquipmentChangeEvent event) {
        if (!(event.getEntity() instanceof ServerPlayer player)) return;
        if (!com.Momik.usless_mobs.repath.RepathPack.isEnabled(player.server)) return;
        if (AllegianceUtil.getStage(player) != AllegianceStage.PATH_TRIAL) return;

        TruePathArmorItem.Path armorPath = TruePathArmorItem.getWornFullSetPath(player);
        if (armorPath == null) return;

        AllegiancePath allegiance = AllegianceUtil.getPath(player);
        boolean matches = switch (allegiance) {
            case VOID      -> armorPath == TruePathArmorItem.Path.VOID;
            case CELESTIAL -> armorPath == TruePathArmorItem.Path.CELESTIAL;
            case LIVING    -> armorPath == TruePathArmorItem.Path.LIVING;
            default -> false;
        };
        if (!matches) return;

        AllegianceUtil.setStage(player, AllegianceStage.ASCENDED);
        KingSlimeAdvancements.grant(player, "allegiance/ascended");
        if (player.getServer() != null) {
            player.getServer().getPlayerList().broadcastSystemMessage(
                    Component.translatable("quest.usless_mobs.ascended_broadcast",
                            player.getDisplayName()).withStyle(ChatFormatting.GOLD), false);
        }
    }

    /** Talisman passive: each talisman only works for players of its own path, so carrying the others does no harm. */
    public static void applyTalismans(Player player) {
        for (RegistryObject<Item> talisman : List.of(ModItems.VOID_TALISMAN, ModItems.CELESTIAL_TALISMAN, ModItems.LIVING_TALISMAN)) {
            if (talisman.get() instanceof PathTalismanItem item
                    && player.getInventory().hasAnyMatching(stack -> stack.is(item))) {
                item.applyPassive(player);
            }
        }
    }

    @SubscribeEvent
    public static void onPlayerTick(TickEvent.PlayerTickEvent event) {
        if (event.phase != TickEvent.Phase.END) return;
        if (!(event.player instanceof ServerPlayer player)) return;
        if (!com.Momik.usless_mobs.repath.RepathPack.isEnabled(player.server)) return;
        if (player.tickCount % 100 != 0) return;

        AllegianceStage stage = AllegianceUtil.getStage(player);

        applyTalismans(player);

        if (stage == AllegianceStage.NONE || stage == AllegianceStage.MASTERED || player.tickCount % HINT_INTERVAL_TICKS != 0) return;

        // The HUD shows the stage all the time; the action bar only repeats now and then what to do next.
        AllegiancePath path = AllegianceUtil.getPath(player);
        String hintKey = switch (stage) {
            case NONE      -> "quest.usless_mobs.hint.none";
            case INITIATED -> "quest.usless_mobs.hint.initiated";
            case PATH_CHOSEN -> "quest.usless_mobs.hint.path_chosen." + path.name().toLowerCase();
            case PATH_TRIAL  -> "quest.usless_mobs.hint.path_trial";
            case ASCENDED    -> "quest.usless_mobs.hint.ascended";
            default          -> null;
        };
        if (hintKey != null) {
            player.displayClientMessage(
                    Component.translatable(hintKey).withStyle(ChatFormatting.DARK_GRAY), true);
        }
    }
}
