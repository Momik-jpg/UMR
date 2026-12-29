package com.Momik.usless_mobs.client;

import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.entity.MirrorMageEntity;
import com.Momik.usless_mobs.event.CoreMobReplacement;
import com.Momik.usless_mobs.registry.ModEntities;
import com.mojang.logging.LogUtils;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.minecraft.world.phys.AABB;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.loading.FMLEnvironment;
import net.minecraftforge.registries.ForgeRegistries;
import org.slf4j.Logger;

/**
 * Development-only: every mob that replaces a vanilla one stands next to its original on a meadow
 * (-PumrQaPlaytest=lineup), to judge whether it looks like a part of Minecraft. Screenshots: screenshots/lineup_*.png.
 */
@Mod.EventBusSubscriber(modid = Usless_mobs.MODID, value = Dist.CLIENT, bus = Mod.EventBusSubscriber.Bus.FORGE)
public final class LineupQa {
    private static final Logger LOGGER = LogUtils.getLogger();
    private static final boolean ENABLED = !FMLEnvironment.production && "lineup".equals(System.getProperty("umr.qa.playtest", ""));
    private static final int SETTLE = 24;

    /** Two mobs side by side; {@code action} is a QA action the right one plays, or empty. */
    private record Scene(String name, EntityType<?> left, EntityType<?> right, String action) {}

    private static final List<Scene> SCENES = new ArrayList<>();
    private static boolean opened;
    private static int ticks;

    private LineupQa() {}

    @SubscribeEvent
    public static void onClientTick(TickEvent.ClientTickEvent event) {
        if (!ENABLED || event.phase != TickEvent.Phase.END) return;
        Minecraft mc = Minecraft.getInstance();
        if (!opened) {
            if (!(mc.screen instanceof TitleScreen) || mc.level != null) return;
            opened = true;
            for (EntityType<?> type : ForgeRegistries.ENTITY_TYPES) {
                EntityType<?> ours = CoreMobReplacement.replacementFor(type);
                if (ours != null) SCENES.add(new Scene(EntityType.getKey(type).getPath(), type, ours, ""));
            }
            SCENES.add(new Scene("wandering_trader", EntityType.WANDERING_TRADER, ModEntities.CARAVAN_TRADER.get(), ""));
            SCENES.add(new Scene("illusioner", EntityType.ILLUSIONER, ModEntities.MIRROR_MAGE.get(), ""));
            SCENES.add(new Scene("false_trader", ModEntities.CARAVAN_TRADER.get(), ModEntities.MIRROR_MAGE.get(), "disguise"));
            SCENES.add(new Scene("false_trader_revealed", ModEntities.CARAVAN_TRADER.get(), ModEntities.MIRROR_MAGE.get(), "reveal"));
            String name = "umr-lineup-" + (System.currentTimeMillis() / 1000L);
            GameRules rules = new GameRules();
            rules.getRule(GameRules.RULE_DOMOBSPAWNING).set(false, null);
            rules.getRule(GameRules.RULE_DAYLIGHT).set(false, null);
            LevelSettings settings = new LevelSettings(name, GameType.SPECTATOR, false, Difficulty.NORMAL, true, rules, WorldDataConfiguration.DEFAULT);
            mc.createWorldOpenFlows().createFreshLevel(name, settings, new WorldOptions(20261229L, false, false),
                    registries -> registries.registryOrThrow(Registries.WORLD_PRESET).getHolderOrThrow(WorldPresets.FLAT).value().createWorldDimensions());
            return;
        }
        if (mc.player == null || mc.level == null) return;
        ticks++;
        int index = ticks / SETTLE - 4;
        if (index < 0) return;
        if (index >= SCENES.size()) {
            LOGGER.info("LINEUP_DONE {}", SCENES.size());
            mc.stop();
            return;
        }
        mc.options.hideGui = true;
        Scene scene = SCENES.get(index);
        if (ticks % SETTLE == 0) {
            MinecraftServer server = mc.getSingleplayerServer();
            if (server != null) server.execute(() -> show(server, scene));
        } else if (ticks % SETTLE == SETTLE - 2) {
            Screenshot.grab(mc.gameDirectory, "lineup_" + scene.name() + ".png", mc.getMainRenderTarget(), message -> LOGGER.info("LINEUP_SHOT {}", scene.name()));
        }
    }

    private static void show(MinecraftServer server, Scene scene) {
        ServerPlayer player = server.getPlayerList().getPlayers().get(0);
        ServerLevel level = player.serverLevel();
        level.setDayTime(3000L);
        level.getEntitiesOfClass(Mob.class, new AABB(BlockPos.ZERO).inflate(64.0D, 400.0D, 64.0D)).forEach(Entity::discard);
        // no snow left behind by the golems, and a roof high above, out of the picture, so that the undead do not burn
        for (BlockPos pos : BlockPos.betweenClosed(-8, level.getMinBuildHeight() + 4, -8, 8, level.getMinBuildHeight() + 5, 8)) {
            level.setBlock(pos, Blocks.AIR.defaultBlockState(), 2);
        }
        for (BlockPos pos : BlockPos.betweenClosed(-4, level.getMinBuildHeight() + 24, -1, 3, level.getMinBuildHeight() + 24, 0)) {
            level.setBlock(pos, Blocks.STONE.defaultBlockState(), 2);
        }
        EntityType<?> vanilla = scene.left();
        float size = Math.max(0.55F, Math.max(vanilla.getHeight(), vanilla.getWidth())) * (scene.action().isEmpty() ? 1.0F : 1.6F);
        double y = level.getMinBuildHeight() + 4.0D;
        if (!scene.action().equals("reveal")) place(level, vanilla, -size * 0.8D, y);
        Mob ours = place(level, scene.right(), size * 0.8D, y);
        if (ours instanceof MirrorMageEntity mage && !scene.action().isEmpty()) {
            mage.disguise();
            if (scene.action().equals("reveal")) {
                mage.reveal(null, false);
                mage.images().forEach(image -> image.setNoAi(true));
            }
        }
        player.teleportTo(level, 0.0D, y + size * 0.95D - 1.2D, size * 2.4D, 180.0F, 14.0F);
    }

    private static Mob place(ServerLevel level, EntityType<?> type, double x, double y) {
        if (!(type.create(level) instanceof Mob mob)) return null;
        mob.addTag(CoreMobReplacement.NO_REPLACE_TAG);
        mob.moveTo(x, y, 0.0D, 35.0F, 0.0F);
        mob.finalizeSpawn(level, level.getCurrentDifficultyAt(mob.blockPosition()), MobSpawnType.COMMAND, null, null);
        mob.setYBodyRot(35.0F);
        mob.setYHeadRot(35.0F);
        mob.setBaby(false);
        mob.setNoAi(true);
        mob.setPersistenceRequired();
        mob.setInvulnerable(true);
        level.addFreshEntity(mob);
        return mob;
    }
}
