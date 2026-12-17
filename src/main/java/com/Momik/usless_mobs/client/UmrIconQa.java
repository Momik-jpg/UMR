package com.Momik.usless_mobs.client;

import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.repath.RepathPack;
import com.mojang.logging.LogUtils;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Difficulty;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.SpawnEggItem;
import net.minecraft.world.level.DataPackConfig;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.flag.FeatureFlags;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.loading.FMLEnvironment;
import net.minecraftforge.registries.ForgeRegistries;
import org.slf4j.Logger;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.List;
import java.util.Queue;

/**
 * Development-only icon and block QA ({@code -Dumr.qa.icons=true}, Gradle {@code -PumrQaIcons=true}).
 * Creates a fresh superflat creative world and captures, into {@code run/screenshots/}:
 * <ul>
 *   <li>{@code umr-iconqa-inventory-<page>.png}: every UMR item (spawn eggs left out) drawn by the real
 *   item renderer in inventory slots, in registry order; the item ids per page go to
 *   {@code run/screenshots/umr-iconqa-inventory.txt} (one line per slot, page/column/row/id);</li>
 *   <li>{@code umr-iconqa-blocks-<day|night>-<view>.png}: all UMR blocks placed in a row;</li>
 *   <li>{@code umr-iconqa-hand-<item>.png}: first-person views holding each block and a few items.</li>
 * </ul>
 */
@Mod.EventBusSubscriber(modid = Usless_mobs.MODID, value = Dist.CLIENT, bus = Mod.EventBusSubscriber.Bus.FORGE)
public final class UmrIconQa {
    private static final Logger LOGGER = LogUtils.getLogger();
    private static final boolean ENABLED = !FMLEnvironment.production && Boolean.getBoolean("umr.qa.icons");
    private static final boolean EXIT = Boolean.getBoolean("umr.qa.exit");
    /** Inventory grid: cell size in GUI units, columns and rows per page. */
    private static final int CELL = 18, COLS = 12, ROWS = 6;
    private static final List<String> HAND_ITEMS = List.of(
            "blauer_schleimball", "goldener_schleimball", "schleimkern", "living_crystal", "void_crystal",
            "celestial_crystal", "frost_core", "potion_of_life", "kraken_call", "lore_tome", "slime_kompass",
            "glowbait_fishing_rod", "ice_arrow", "giant_squid_trophy", "bearclaw_necklace", "soul_codex");

    private static final Queue<String> captures = new ArrayDeque<>();
    private static final List<Runnable> steps = new ArrayList<>();
    private static boolean created;
    private static int ticks;
    private static int stepIndex;
    private static int wait;
    private static List<Item> items = List.of();
    private static List<Block> blocks = List.of();
    private static BlockPos origin = BlockPos.ZERO;

    private UmrIconQa() {}

    @SubscribeEvent
    public static void onClientTick(TickEvent.ClientTickEvent event) {
        if (!ENABLED || event.phase != TickEvent.Phase.END) return;
        Minecraft mc = Minecraft.getInstance();
        if (!created) {
            if (mc.screen instanceof TitleScreen && mc.level == null) {
                created = true;
                createWorld(mc);
            }
            return;
        }
        MinecraftServer server = mc.getSingleplayerServer();
        if (mc.player == null || server == null) return;
        ticks++;
        if (ticks == 20) plan(mc, server);
        if (ticks < 60 || !captures.isEmpty()) return;
        if (wait > 0) {
            wait--;
            return;
        }
        if (stepIndex < steps.size()) {
            steps.get(stepIndex++).run();
        }
    }

    private static void createWorld(Minecraft mc) {
        String name = "umr-iconqa-" + (System.currentTimeMillis() / 1000L);
        GameRules rules = new GameRules();
        rules.getRule(GameRules.RULE_DAYLIGHT).set(false, null);
        rules.getRule(GameRules.RULE_WEATHER_CYCLE).set(false, null);
        rules.getRule(GameRules.RULE_DOMOBSPAWNING).set(false, null);
        LevelSettings settings = new LevelSettings(name, GameType.CREATIVE, false, Difficulty.PEACEFUL, true, rules,
                new WorldDataConfiguration(new DataPackConfig(List.of("vanilla", RepathPack.PACK_ID), List.of()),
                        FeatureFlags.DEFAULT_FLAGS));
        LOGGER.info("ICONQA_CREATE world={}", name);
        mc.createWorldOpenFlows().createFreshLevel(name, settings, new WorldOptions(1L, false, false),
                access -> access.registryOrThrow(Registries.WORLD_PRESET).getHolderOrThrow(WorldPresets.FLAT)
                        .value().createWorldDimensions());
    }

    private static void plan(Minecraft mc, MinecraftServer server) {
        mc.options.pauseOnLostFocus = false;
        mc.options.hideGui = true;
        items = ForgeRegistries.ITEMS.getEntries().stream()
                .filter(e -> e.getKey().location().getNamespace().equals(Usless_mobs.MODID))
                .map(java.util.Map.Entry::getValue)
                .filter(item -> !(item instanceof SpawnEggItem))
                .toList();
        blocks = ForgeRegistries.BLOCKS.getEntries().stream()
                .filter(e -> e.getKey().location().getNamespace().equals(Usless_mobs.MODID))
                .map(java.util.Map.Entry::getValue)
                .toList();
        writeIndex(mc);

        // Inventory pages
        int perPage = COLS * ROWS;
        for (int page = 0; page * perPage < items.size(); page++) {
            final int p = page;
            steps.add(() -> {
                mc.options.hideGui = false;
                mc.setScreen(new IconScreen(p));
                wait = 6;
            });
            steps.add(() -> capture("inventory-" + p));
        }
        steps.add(() -> {
            mc.setScreen(null);
            mc.options.hideGui = true;
            server.execute(() -> placeBlocks(server));
            wait = 40;
        });
        // Two halves of the row, close enough to see the textures; day and night (light levels, glow).
        int half = (blocks.size() + 1) / 2;
        for (String time : List.of("day", "night")) {
            steps.add(() -> server.execute(() -> server.overworld().setDayTime("day".equals(time) ? 6000L : 18000L)));
            for (int part = 0; part < 2; part++) {
                final int from = part * half, to = Math.min(blocks.size(), from + half);
                final String tag = time + "-" + (part + 1);
                steps.add(() -> {
                    double cx = origin.getX() + (from + to - 1) + 0.5;  // blocks sit every 2 blocks
                    look(server, cx, origin.getY() + 1.7, origin.getZ() + 4.2, 180F, 22F);
                    wait = 30;
                });
                steps.add(() -> capture("blocks-" + tag));
            }
            if ("day".equals(time) || "night".equals(time)) {
                for (int i = 0; i < blocks.size(); i++) {
                    final int bi = i;
                    final String id = ForgeRegistries.BLOCKS.getKey(blocks.get(i)).getPath();
                    steps.add(() -> {
                        // 3/4 view from the front right, about 2 blocks away, looking slightly down
                        look(server, origin.getX() + bi * 2 + 1.75, origin.getY() - 0.45, origin.getZ() + 2.05, 141F, 20F);  // eye about 1.2 above the floor
                        wait = 12;
                    });
                    steps.add(() -> capture("block-" + time + "-" + id));
                }
            }
            steps.add(() -> {
                look(server, origin.getX() - 2.5, origin.getY() + 2.2, origin.getZ() + 4.5, 230F, 20F);
                wait = 20;
            });
            steps.add(() -> capture("blocks-" + time + "-side"));
        }
        steps.add(() -> {
            server.execute(() -> server.overworld().setDayTime(6000L));
            look(server, origin.getX() + 0.5, origin.getY() + 1.0, origin.getZ() + 6.5, 180F, 10F);
            mc.options.hideGui = false;
            wait = 20;
        });
        // First-person hand views: every UMR block item plus a few items.
        List<Item> hand = new ArrayList<>();
        for (Block block : blocks) {
            Item item = block.asItem();
            if (item != null && item != net.minecraft.world.item.Items.AIR) hand.add(item);
        }
        for (String id : HAND_ITEMS) {
            Item item = ForgeRegistries.ITEMS.getValue(net.minecraft.resources.ResourceLocation.tryBuild(Usless_mobs.MODID, id));
            if (item != null && item != net.minecraft.world.item.Items.AIR) hand.add(item);
        }
        for (Item item : hand) {
            String id = ForgeRegistries.ITEMS.getKey(item).getPath();
            steps.add(() -> {
                mc.options.setCameraType(CameraType.FIRST_PERSON);
                mc.getToasts().clear();
                mc.gui.getChat().clearMessages(false);
                server.execute(() -> {
                    ServerPlayer player = server.getPlayerList().getPlayers().get(0);
                    player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(item));
                });
                wait = 30;  // the first-person hand finishes its re-equip animation
            });
            steps.add(() -> capture("hand-" + id));
        }
        steps.add(() -> {
            mc.options.setCameraType(CameraType.THIRD_PERSON_FRONT);
            server.execute(() -> server.getPlayerList().getPlayers().get(0)
                    .setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(hand.get(0))));
            wait = 20;
        });
        steps.add(() -> capture("third-person-" + ForgeRegistries.ITEMS.getKey(hand.get(0)).getPath()));
        steps.add(() -> {
            LOGGER.info("ICONQA_DONE items={} blocks={}", items.size(), blocks.size());
            if (EXIT) mc.stop();
        });
    }

    private static void placeBlocks(MinecraftServer server) {
        ServerLevel level = server.overworld();
        ServerPlayer player = server.getPlayerList().getPlayers().get(0);
        BlockPos feet = player.blockPosition();
        origin = new BlockPos(feet.getX() - blocks.size(), feet.getY(), feet.getZ() - 4);
        for (int x = -4; x < blocks.size() * 2 + 4; x++) {
            for (int z = -6; z < 10; z++) {
                level.setBlockAndUpdate(origin.offset(x, -1, z), Blocks.GRASS_BLOCK.defaultBlockState());
                for (int y = 0; y < 4; y++) level.setBlockAndUpdate(origin.offset(x, y, z), Blocks.AIR.defaultBlockState());
            }
        }
        for (int i = 0; i < blocks.size(); i++) {
            level.setBlockAndUpdate(origin.offset(i * 2, 0, 0), blocks.get(i).defaultBlockState());
        }
        LOGGER.info("ICONQA_BLOCKS {}", blocks.stream().map(b -> ForgeRegistries.BLOCKS.getKey(b).getPath()).toList());
    }

    private static void look(MinecraftServer server, double x, double y, double z, float yaw, float pitch) {
        server.execute(() -> {
            ServerPlayer player = server.getPlayerList().getPlayers().get(0);
            player.getAbilities().flying = true;
            player.onUpdateAbilities();
            player.connection.teleport(x, y, z, yaw, pitch);
        });
    }

    private static void capture(String name) {
        captures.add(name);
    }

    private static void writeIndex(Minecraft mc) {
        List<String> lines = new ArrayList<>();
        int perPage = COLS * ROWS;
        for (int i = 0; i < items.size(); i++) {
            int page = i / perPage, slot = i % perPage;
            lines.add(page + " " + (slot % COLS) + " " + (slot / COLS) + " " + ForgeRegistries.ITEMS.getKey(items.get(i)).getPath()
                    + (items.get(i) instanceof BlockItem ? " block" : ""));
        }
        try {
            Path dir = mc.gameDirectory.toPath().resolve("screenshots");
            Files.createDirectories(dir);
            Files.write(dir.resolve("umr-iconqa-inventory.txt"), lines);
        } catch (IOException exception) {
            LOGGER.error("ICONQA_FAILED index", exception);
        }
    }

    @SubscribeEvent
    public static void onRenderTick(TickEvent.RenderTickEvent event) {
        if (!ENABLED || event.phase != TickEvent.Phase.END) return;
        String name = captures.poll();
        if (name == null) return;
        Minecraft mc = Minecraft.getInstance();
        String file = "umr-iconqa-" + name + ".png";
        Screenshot.grab(mc.gameDirectory, file, mc.getMainRenderTarget(),
                message -> LOGGER.info("ICONQA_CAPTURE file=screenshots/{}", file));
    }

    /** Inventory-style grid, drawn with the vanilla item renderer (same path as any container screen). */
    private static final class IconScreen extends Screen {
        private final int page;

        IconScreen(int page) {
            super(Component.literal("UMR icon QA"));
            this.page = page;
        }

        @Override
        public boolean isPauseScreen() {
            return false;
        }

        @Override
        public void render(GuiGraphics graphics, int mouseX, int mouseY, float partialTick) {
            graphics.fill(0, 0, width, height, 0xFF2B2B2B);
            // 1.5x on top of the GUI scale: each item texel becomes 3 screen pixels at GUI scale 2
            float k = 1.5F;
            graphics.pose().pushPose();
            graphics.pose().scale(k, k, 1.0F);
            int sw = (int) (width / k), sh = (int) (height / k);
            int x0 = (sw - COLS * CELL) / 2, y0 = (sh - ROWS * CELL) / 2;
            graphics.fill(x0 - 7, y0 - 7, x0 + COLS * CELL + 7, y0 + ROWS * CELL + 7, 0xFFC6C6C6);
            int perPage = COLS * ROWS;
            for (int slot = 0; slot < perPage; slot++) {
                int x = x0 + (slot % COLS) * CELL, y = y0 + (slot / COLS) * CELL;
                graphics.fill(x, y, x + 18, y + 18, 0xFF8B8B8B);
                graphics.fill(x, y, x + 17, y + 1, 0xFF373737);
                graphics.fill(x, y, x + 1, y + 17, 0xFF373737);
                graphics.fill(x + 1, y + 17, x + 18, y + 18, 0xFFFFFFFF);
                graphics.fill(x + 17, y + 1, x + 18, y + 18, 0xFFFFFFFF);
                int index = page * perPage + slot;
                if (index < items.size()) {
                    graphics.renderItem(new ItemStack(items.get(index)), x + 1, y + 1);
                }
            }
            graphics.pose().popPose();
        }
    }
}
