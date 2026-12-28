package com.Momik.usless_mobs.client;

import com.Momik.usless_mobs.Usless_mobs;
import com.mojang.logging.LogUtils;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.RenderGuiOverlayEvent;
import net.minecraftforge.client.event.RenderHandEvent;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.ModList;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.loading.FMLEnvironment;
import net.minecraftforge.registries.ForgeRegistries;
import org.slf4j.Logger;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * Development-only client QA for worn and held items, the companion of {@link BlockbenchMobQa}
 * (same runner script, same disposable QA world). Active only outside production and when
 * {@code -Dumr.qa.bbmob} is {@code armor_stand} or {@code player}.
 *
 * <p>Cases come from {@code -Dumr.qa.bbcasesfile} (relative to the game directory), one per line:
 * {@code <case>=<token>,<token>,...}. Tokens: {@code <ns>:<item>} (slot from the item: armour
 * slot, otherwise main hand), {@code <slot>:<ns>:<item>} with an equipment slot
 * ({@code head, chest, legs, feet, mainhand, offhand}) or a Curios slot id (player only), and the
 * flags {@code block} (hold use: shield raised), {@code charge} (hold use about 3 s: scythe charge), {@code hit}
 * (hit a still husk in front: impact flash) and {@code walk} (walking pose, player only).
 * {@code look=<yaw>/<pitch>} turns the player's head against the body, to find parts that cut into each other.
 * {@code health=<n>} plays the case in survival with the HUD on and n health and takes one shot of the screen
 * ({@code --hud}); {@code effect=<ns>:<id>} adds an effect to it, {@code ability} presses the armour ability key first.
 *
 * <p>{@code armor_stand}: a stand with arms wears the case; the camera orbits it.
 * {@code player}: the local QA player (creative) wears/holds the case; first-person shots use the
 * player's own camera, third-person shots a client-only invisible camera stand. Captures go to
 * {@code run/screenshots/umr-bbqa-<mob>-<case>--<view>.png}.
 */
@Mod.EventBusSubscriber(modid = Usless_mobs.MODID, value = Dist.CLIENT, bus = Mod.EventBusSubscriber.Bus.FORGE)
public final class BlockbenchItemQa {
    private static final Logger LOGGER = LogUtils.getLogger();
    private static final String MODE = System.getProperty("umr.qa.bbmob", "");
    private static final boolean EXIT = Boolean.getBoolean("umr.qa.exit");
    private static final String FLOOR = System.getProperty("umr.qa.bbfloor", "minecraft:smooth_stone");
    /** "dark": midnight inside a closed stone room (sky and block light 0), to check what glows by itself. */
    private static final String STAGE = System.getProperty("umr.qa.bbstage", "open");
    private static final int CAMERA_ID = -4_240_027;

    /** Orbit views: name, degrees (0 = front, 90 = subject's left, -90 = right), distance, camera height, aim height. */
    private record View(String name, float degrees, double distance, double cameraHeight, double aimHeight) {
    }

    private static final List<View> BODY_VIEWS = List.of(
            new View("front", 0, 2.4, 1.2, 0.95),
            new View("front34", -45, 2.4, 1.2, 0.95),
            new View("side_r", -90, 2.4, 1.2, 0.95),
            new View("side_l", 90, 2.4, 1.2, 0.95),
            new View("back34", -135, 2.4, 1.2, 0.95),
            new View("back", 180, 2.4, 1.2, 0.95),
            new View("head_front", 0, 1.3, 1.9, 1.74),
            new View("head_34", -45, 1.3, 1.9, 1.74),
            new View("head_side", -90, 1.3, 1.9, 1.74),
            new View("head_back", 180, 1.3, 1.9, 1.74));
    private static final List<View> HAND_VIEWS = List.of(
            new View("tp_front", 0, 2.6, 1.3, 1.0),
            new View("tp_front34", -45, 2.6, 1.3, 1.0),
            new View("tp_side_r", -90, 2.6, 1.3, 1.0),
            new View("tp_side_l", 90, 2.6, 1.3, 1.0),
            new View("tp_back", 180, 2.6, 1.3, 1.0),
            new View("tp_item_close", -60, 1.4, 1.25, 0.9));

    /** Player mode with {@code -Dumr.qa.bbslimes=true}: every slime size beside the player, one shot from the front. */
    private static final boolean SLIMES = Boolean.getBoolean("umr.qa.bbslimes");
    private static final List<View> ROW_VIEWS = List.of(new View("row", 0, 9.4, 2.4, 1.6));

    private record Case(String name, List<String> items, boolean block, boolean walk, boolean charge, boolean hit, Hud hud) {
    }

    /** HUD case: health to show (0 = no HUD case), effects to add, use the armour ability first. */
    private record Hud(float health, List<String> effects, boolean ability) {
    }

    private static int ticks;
    private static int setupTick = -1;
    private static int setupStart;
    private static Vec3 stage;
    private static LivingEntity serverSubject;
    private static ArmorStand camera;
    private static Vec3 cameraEye;
    private static float cameraYaw;
    private static float cameraPitch;
    private static boolean holdPlayer;
    private static boolean walking;
    private static boolean blocking;
    /** A HUD case is on: the overlays draw. */
    private static boolean hudVisible;
    private static final Map<Integer, List<Runnable>> schedule = new HashMap<>();
    private static final List<String> captures = new ArrayList<>();
    private static final List<String> failures = new ArrayList<>();

    private BlockbenchItemQa() {
    }

    /** True for the subject ids this class films; {@link BlockbenchMobQa} stays idle for them. */
    public static boolean handles(String mob) {
        return "armor_stand".equals(mob) || "player".equals(mob);
    }

    private static boolean enabled() {
        return !FMLEnvironment.production && handles(MODE);
    }

    private static boolean playerMode() {
        return "player".equals(MODE);
    }

    @SubscribeEvent
    public static void onClientTick(TickEvent.ClientTickEvent event) {
        if (!enabled() || event.phase != TickEvent.Phase.END) return;
        Minecraft minecraft = Minecraft.getInstance();
        MinecraftServer server = minecraft.getSingleplayerServer();
        if (minecraft.player == null || minecraft.level == null || server == null) return;
        minecraft.options.pauseOnLostFocus = false;
        // the window often starts unfocused: a pause menu would freeze the integrated server and fill every capture
        if (minecraft.screen instanceof net.minecraft.client.gui.screens.PauseScreen) minecraft.setScreen(null);
        minecraft.getToasts().clear();   // tutorial and advancement toasts would sit in every capture
        ticks++;
        if (ticks == 40) {
            minecraft.options.hideGui = true;
            minecraft.options.pauseOnLostFocus = false;
            minecraft.options.setCameraType(CameraType.FIRST_PERSON);
            // the dev profile plays at FOV 110; captures use the vanilla default (runtime only, not saved)
            minecraft.options.fov().set(70);
            server.execute(() -> setupServer(server));
            setupTick = ticks;
            setupStart = ticks;
            return;
        }
        if (setupTick < 0) return;
        int t = ticks - setupTick;
        // The integrated server builds the stage on its own thread; when the window starts paused or busy it can
        // finish after the 20 ticks. Wait for it (up to 30 s) instead of failing the whole QA run.
        if (t == 20 && (stage == null || serverSubject == null) && ticks - setupStart < 600) {
            setupTick++;
            return;
        }
        if (t == 20) buildSchedule(minecraft, server);
        holdClientState(minecraft);
        List<Runnable> due = schedule.remove(t);
        if (due != null) due.forEach(Runnable::run);
    }

    /** Keeps the camera stand and (player mode) the player's rotation and walk pose fixed every tick. */
    private static void holdClientState(Minecraft minecraft) {
        if (frozenSwing >= 0F && minecraft.player != null) {
            // swingTime 1 (not 0): the weapon trail starts only on a real swing
            minecraft.player.swinging = true;
            minecraft.player.swingingArm = InteractionHand.MAIN_HAND;
            minecraft.player.swingTime = 1;
            minecraft.player.attackAnim = frozenSwing;
            minecraft.player.oAttackAnim = frozenSwing;
        }
        if (camera != null && cameraEye != null) {
            double y = cameraEye.y - camera.getEyeHeight();
            camera.setPos(cameraEye.x, y, cameraEye.z);
            camera.xo = camera.xOld = cameraEye.x;
            camera.yo = camera.yOld = y;
            camera.zo = camera.zOld = cameraEye.z;
            camera.setYRot(cameraYaw);
            camera.yRotO = cameraYaw;
            camera.setXRot(cameraPitch);
            camera.xRotO = cameraPitch;
            camera.setYHeadRot(cameraYaw);
            camera.setDeltaMovement(Vec3.ZERO);
        }
        if (holdPlayer && minecraft.player != null) {
            var player = minecraft.player;
            player.setYRot(180F);
            player.yRotO = 180F;
            player.setXRot(headTurn[1]);
            player.xRotO = headTurn[1];
            player.setYHeadRot(180F + headTurn[0]);
            player.yHeadRotO = 180F + headTurn[0];
            player.yBodyRot = 180F;
            player.yBodyRotO = 180F;
            if (flying) {
                player.startFallFlying();
                player.setDeltaMovement(Vec3.ZERO);
                player.setPos(stage.x, stage.y + 1.0D, stage.z);
            } else if (player.isFallFlying()) {
                player.stopFallFlying();
            }
            if (walking) {
                player.walkAnimation.setSpeed(0.9F);
                player.walkAnimation.update(0.9F, 1.0F);
            }
        }
    }

    @SubscribeEvent
    public static void onRenderTick(TickEvent.RenderTickEvent event) {
        if (!enabled() || event.phase != TickEvent.Phase.END || captures.isEmpty()) return;
        String name = captures.remove(0);
        Minecraft minecraft = Minecraft.getInstance();
        String file = "umr-bbqa-" + MODE + "-" + name + ".png";
        Screenshot.grab(minecraft.gameDirectory, file, minecraft.getMainRenderTarget(),
                message -> LOGGER.info("BBQA_CAPTURE mob={} file=screenshots/{}", MODE, file));
    }

    /** First-person shots draw the hand (needs hideGui off); the HUD itself stays hidden. */
    @SubscribeEvent
    public static void onRenderGuiOverlay(RenderGuiOverlayEvent.Pre event) {
        if (enabled() && setupTick >= 0 && !hudVisible) event.setCanceled(true);
    }

    /** Third-person shots look through the camera stand; the player's first-person hand must not draw there. */
    @SubscribeEvent
    public static void onRenderHand(RenderHandEvent event) {
        if (enabled() && Minecraft.getInstance().getCameraEntity() != Minecraft.getInstance().player) event.setCanceled(true);
    }

    private static void setupServer(MinecraftServer server) {
        try {
            ServerPlayer player = server.getPlayerList().getPlayers().get(0);
            ServerLevel level = player.serverLevel();
            boolean dark = "dark".equals(STAGE);
            level.setDayTime(dark ? 18000 : 6000);
            level.setWeatherParameters(6000, 0, false, false);
            level.getGameRules().getRule(net.minecraft.world.level.GameRules.RULE_DAYLIGHT).set(false, server);
            BlockPos base = BlockPos.containing(player.getX(), 200, player.getZ());
            var floor = ForgeRegistries.BLOCKS.getValue(ResourceLocation.tryParse(FLOOR)).defaultBlockState();
            for (int x = -8; x <= 8; x++) {
                for (int z = -8; z <= 8; z++) {
                    level.setBlockAndUpdate(base.offset(x, -1, z), floor);
                    for (int y = 0; y < 5; y++) level.setBlockAndUpdate(base.offset(x, y, z), Blocks.AIR.defaultBlockState());
                    if (dark) level.setBlockAndUpdate(base.offset(x, 5, z), Blocks.STONE.defaultBlockState());   // roof
                }
            }
            if (dark) {   // walls round the room: no sky light reaches the subject
                for (int i = -8; i <= 8; i++) {
                    for (int y = 0; y < 5; y++) {
                        level.setBlockAndUpdate(base.offset(i, y, -9), Blocks.STONE.defaultBlockState());
                        level.setBlockAndUpdate(base.offset(i, y, 9), Blocks.STONE.defaultBlockState());
                        level.setBlockAndUpdate(base.offset(-9, y, i), Blocks.STONE.defaultBlockState());
                        level.setBlockAndUpdate(base.offset(9, y, i), Blocks.STONE.defaultBlockState());
                    }
                }
            }
            stage = Vec3.atBottomCenterOf(base);
            if (playerMode()) {
                player.setGameMode(GameType.CREATIVE);
                player.getAbilities().flying = false;
                player.onUpdateAbilities();
                player.connection.teleport(stage.x, stage.y, stage.z, 180F, 0F);
                serverSubject = player;
                if (SLIMES) lineUpSlimes(level);
            } else {
                player.setGameMode(GameType.SPECTATOR);
                player.connection.teleport(stage.x, stage.y + 6, stage.z + 4, 180F, 40F);
                ArmorStand stand = new ArmorStand(level, stage.x, stage.y, stage.z);
                stand.moveTo(stage.x, stage.y, stage.z, 180F, 0F);
                stand.setYBodyRot(180F);
                stand.setYHeadRot(180F);
                stand.setShowArms(true);
                stand.setNoGravity(true);
                level.addFreshEntity(stand);
                serverSubject = stand;
            }
            LOGGER.info("BBQA_SETUP mob={} at={}", MODE, base);
        } catch (RuntimeException exception) {
            LOGGER.error("BBQA_FAILED mob={} stage=setup", MODE, exception);
            if (EXIT) Minecraft.getInstance().stop();
        }
    }

    private static void lineUpSlimes(ServerLevel level) {
        level.getServer().setDifficulty(net.minecraft.world.Difficulty.NORMAL, true); // peaceful would remove them
        double[] places = {1.2, 2.8, 5.0, -2.2, 8.2, -6.0}; // size 1 to 6
        for (int size = 1; size <= places.length; size++) {
            var slime = com.Momik.usless_mobs.registry.ModEntities.BLAUER_SCHLEIM.get().create(level);
            if (size == 2 || size == 4) {
                var tag = slime.saveWithoutId(new net.minecraft.nbt.CompoundTag());
                tag.putBoolean("Golden", true);
                slime.load(tag);
            }
            slime.setSize(size, true);
            slime.setNoAi(true);
            slime.moveTo(stage.x + places[size - 1], stage.y, stage.z, 180F, 0F);
            slime.setYBodyRot(180F);
            slime.setYHeadRot(180F);
            slime.setUUID(new java.util.UUID(0L, size == 5 ? 7L : size)); // even: the bones, odd: scattered gear
            slime.setItemSlot(EquipmentSlot.MAINHAND, new ItemStack(size == 2 ? net.minecraft.world.item.Items.IRON_AXE : net.minecraft.world.item.Items.IRON_SWORD));
            if (size >= 4) {
                slime.setItemSlot(EquipmentSlot.HEAD, new ItemStack(net.minecraft.world.item.Items.IRON_HELMET));
                slime.setItemSlot(EquipmentSlot.CHEST, new ItemStack(net.minecraft.world.item.Items.IRON_CHESTPLATE));
                slime.setItemSlot(EquipmentSlot.LEGS, new ItemStack(net.minecraft.world.item.Items.IRON_LEGGINGS));
                slime.setItemSlot(EquipmentSlot.FEET, new ItemStack(net.minecraft.world.item.Items.IRON_BOOTS));
            }
            level.addFreshEntity(slime);
        }
    }

    /** Cases whose scythe gets an awake eye (flag {@code eyeopen}: kill counter already full). */
    private static final java.util.Set<String> EYE_OPEN_CASES = new java.util.HashSet<>();

    private static final float[] STRAIGHT = {0F, 0F};
    /** Head yaw against the body and pitch per case (token {@code look=}), and the one held right now. */
    private static final Map<String, float[]> HEAD_TURNS = new HashMap<>();
    private static float[] headTurn = STRAIGHT;
    /** Token {@code fly}: the player lies in the air as when really gliding (client side only). */
    private static final java.util.Set<String> FLY_CASES = new java.util.HashSet<>();
    private static boolean flying;
    /** Token {@code glide}: armour wings spread as in flight, while the player stands still for the pictures. */
    private static final java.util.Set<String> GLIDE_CASES = new java.util.HashSet<>();

    private static List<Case> readCases() {
        String fileName = System.getProperty("umr.qa.bbcasesfile", "umr-bbqa-cases.txt");
        Path file = Minecraft.getInstance().gameDirectory.toPath().resolve(fileName);
        List<Case> cases = new ArrayList<>();
        try {
            for (String raw : Files.readAllLines(file)) {
                String line = raw.replace("﻿", "").trim();
                if (line.isEmpty() || line.startsWith("#") || !line.contains("=")) continue;
                String name = line.substring(0, line.indexOf('=')).trim();
                List<String> items = new ArrayList<>();
                boolean block = false;
                boolean walk = false;
                boolean charge = false;
                boolean hit = false;
                float health = 0F;
                List<String> effects = new ArrayList<>();
                boolean ability = false;
                for (String token : line.substring(line.indexOf('=') + 1).split(",")) {
                    token = token.trim();
                    if (token.isEmpty()) continue;
                    if ("block".equals(token)) block = true;
                    else if ("walk".equals(token)) walk = true;
                    else if ("charge".equals(token)) charge = true;
                    else if ("hit".equals(token)) hit = true;
                    else if (token.startsWith("look=")) {
                        String[] turn = token.substring(5).split("/");
                        HEAD_TURNS.put(name, new float[] {Float.parseFloat(turn[0]), Float.parseFloat(turn[1])});
                    } else if (token.startsWith("health=")) health = Float.parseFloat(token.substring(7));
                    else if (token.startsWith("effect=")) effects.add(token.substring(7));
                    else if ("ability".equals(token)) ability = true;
                    else if ("glide".equals(token)) GLIDE_CASES.add(name);
                    else if ("fly".equals(token)) FLY_CASES.add(name);
                    else if ("eyeopen".equals(token)) EYE_OPEN_CASES.add(name);
                    else items.add(token);
                }
                cases.add(new Case(name, items, block, walk, charge, hit, new Hud(health, effects, ability)));
            }
        } catch (IOException exception) {
            LOGGER.error("BBQA_FAILED mob={} cases={}", MODE, file, exception);
        }
        return cases;
    }

    private static void at(int tick, Runnable action) {
        schedule.computeIfAbsent(tick, k -> new ArrayList<>()).add(action);
    }

    private static void buildSchedule(Minecraft minecraft, MinecraftServer server) {
        if (stage == null || serverSubject == null) {
            LOGGER.error("BBQA_FAILED mob={} stage=schedule (setup did not finish)", MODE);
            if (EXIT) minecraft.stop();
            return;
        }
        camera = new ArmorStand(EntityType.ARMOR_STAND, minecraft.level);
        camera.setInvisible(true);
        camera.setNoGravity(true);
        camera.noPhysics = true;
        minecraft.level.putNonPlayerEntity(CAMERA_ID, camera);
        holdPlayer = playerMode();
        List<Case> cases = readCases();
        LOGGER.info("BBQA_CASES mob={} count={}", MODE, cases.size());
        int t = 21;
        for (Case c : cases) {
            final int start = t;
            at(start, () -> {
                blocking = false;
                walking = false;
                headTurn = HEAD_TURNS.getOrDefault(c.name(), STRAIGHT);
                flying = FLY_CASES.contains(c.name());
                WornWings.forceOpen = GLIDE_CASES.contains(c.name());
                minecraft.options.keyUse.setDown(false);
                server.execute(() -> equip(c));
            });
            t = start + 10;
            boolean hand = playerMode() && c.items().stream().anyMatch(BlockbenchItemQa::isHandToken);
            if (playerMode() && c.hud().health() > 0F) t = scheduleHudCase(minecraft, server, c, t);
            else if (hand) t = scheduleHandCase(minecraft, c, t);
            else t = scheduleBodyCase(minecraft, c, t);
            t += 4;
        }
        final int end = t;
        at(end, () -> {
            minecraft.options.keyUse.setDown(false);
            LOGGER.info("BBQA_DONE mob={} cases={} failures={}", MODE, cases.size(), failures);
        });
        at(end + 20, () -> {
            if (EXIT) minecraft.stop();
        });
    }

    private static boolean isHandToken(String token) {
        if (token.startsWith("mainhand:") || token.startsWith("offhand:")) return true;
        String[] parts = token.split(":");
        if (parts.length != 2) return false;
        var item = ForgeRegistries.ITEMS.getValue(ResourceLocation.tryParse(token));
        return item != null && LivingEntity.getEquipmentSlotForItem(new ItemStack(item)).getType() == EquipmentSlot.Type.HAND;
    }

    /** Survival player with the HUD on: health and effects are set once the armour counts, then one shot. */
    private static int scheduleHudCase(Minecraft minecraft, MinecraftServer server, Case c, int t) {
        ServerPlayer player = (ServerPlayer) serverSubject;
        at(t, () -> {
            usePlayerCamera(minecraft);
            server.execute(() -> {
                player.setGameMode(GameType.SURVIVAL);
                player.getPersistentData().remove("UslessMobs_FinalAllegiance");   // the cases wear sets of every path
                player.removeAllEffects();
                player.getFoodData().setFoodLevel(17);   // below 18: no natural regeneration while the shot is taken
                for (String id : c.hud().effects()) {
                    var effect = ForgeRegistries.MOB_EFFECTS.getValue(ResourceLocation.tryParse(id));
                    if (effect != null) player.addEffect(new net.minecraft.world.effect.MobEffectInstance(effect, 400, 0));
                    else failures.add(c.name() + ":missing_effect:" + id);
                }
            });
        });
        if (c.hud().ability()) {   // the real way: the key, its packet, the server's answer
            at(t + 24, () -> {
                LOGGER.info("BBQA_ABILITY case={} before={}", c.name(), minecraft.player.position());
                net.minecraft.client.KeyMapping.click(ModKeyMappings.ARMOR_ABILITY.getKey());
            });
            at(t + 34, () -> LOGGER.info("BBQA_ABILITY case={} after={} cooldown={}", c.name(), minecraft.player.position(),
                    minecraft.player.getCooldowns().getCooldownPercent(minecraft.player.getItemBySlot(EquipmentSlot.CHEST).getItem(), 0F)));
        }
        at(t + 30, () -> server.execute(() -> player.setHealth(c.hud().health())));
        at(t + 33, () -> hudVisible = true);
        at(t + 60, () -> {   // after the blink of the lost health
            LOGGER.info("BBQA_HUD case={} health={} max={}", c.name(), minecraft.player.getHealth(), minecraft.player.getMaxHealth());
            capture(c.name() + "--hud");
        });
        at(t + 63, () -> {
            hudVisible = false;
            server.execute(() -> {
                player.removeAllEffects();
                player.setGameMode(GameType.CREATIVE);
                player.connection.teleport(stage.x, stage.y, stage.z, 180F, 0F);
            });
        });
        return t + 70;
    }

    private static int scheduleBodyCase(Minecraft minecraft, Case c, int t) {
        at(t, () -> useThirdPerson(minecraft));
        t += 6;
        for (View view : SLIMES ? ROW_VIEWS : BODY_VIEWS) {
            at(t, () -> look(view));
            t += 5;
            at(t, () -> capture(c.name() + "--" + view.name()));
            t += 1;
        }
        if (c.walk() && playerMode()) t = scheduleWalk(c, t, "walk_");
        return t;
    }

    private static int scheduleHandCase(Minecraft minecraft, Case c, int t) {
        // first person through the player's own camera
        at(t, () -> usePlayerCamera(minecraft));
        t += 14;
        at(t, () -> capture(c.name() + "--fp_idle"));
        t += 2;
        at(t, () -> minecraft.player.swing(InteractionHand.MAIN_HAND));
        t += 2;
        at(t, () -> capture(c.name() + "--fp_swing_mid"));
        t += 10;
        // the swing trail: a real swing, captured 2 and 4 ticks in
        for (int k = 2; k <= 4; k += 2) {
            final int frame = k;
            at(t, () -> minecraft.player.swing(InteractionHand.MAIN_HAND));
            t += frame;
            at(t, () -> capture(c.name() + "--fp_trail_" + frame));
            t += 12;
        }
        // the swing pose frozen at fixed phases (wind-up, cut, follow-through, recover)
        t = scheduleFrozenSwing(c, t, "fp_pose_");
        if (c.hit()) {
            // a still husk in front of the camera, hit once: the weapon's impact flash
            MinecraftServer srv = minecraft.getSingleplayerServer();
            at(t, () -> srv.execute(() -> spawnDummy(srv)));
            t += 12;
            at(t, () -> {
                net.minecraft.world.entity.Entity dummy = minecraft.level.getEntitiesOfClass(net.minecraft.world.entity.monster.Husk.class,
                        minecraft.player.getBoundingBox().inflate(6)).stream().findFirst().orElse(null);
                if (dummy != null) {
                    minecraft.gameMode.attack(minecraft.player, dummy);
                    minecraft.player.swing(InteractionHand.MAIN_HAND);
                }
                LOGGER.info("BBQA_HIT mob={} case={} target={}", MODE, c.name(), dummy);
            });
            t += 2;
            at(t, () -> capture(c.name() + "--fp_hit_2"));
            t += 2;
            at(t, () -> capture(c.name() + "--fp_hit_4"));
            t += 6;
            at(t, () -> srv.execute(() -> srv.overworld().getEntities(net.minecraft.world.entity.EntityType.HUSK, e -> true)
                    .forEach(net.minecraft.world.entity.Entity::discard)));
            t += 4;
        }
        if (c.charge()) {
            // hold "use" (scythe charge): drawn back, then fully charged; released without a target
            at(t, () -> minecraft.options.keyUse.setDown(true));
            t += 12;
            at(t, () -> capture(c.name() + "--fp_charge_draw"));
            t += 52;
            at(t, () -> capture(c.name() + "--fp_charge_full"));
            t += 1;
            at(t, () -> useThirdPerson(minecraft));
            t += 4;
            View chargeView = HAND_VIEWS.get(1);
            at(t, () -> look(chargeView));
            t += 4;
            at(t, () -> capture(c.name() + "--tp_charge_full"));
            t += 1;
            at(t, () -> minecraft.options.keyUse.setDown(false));
            t += 30;
            at(t, () -> usePlayerCamera(minecraft));
            t += 10;
        }
        if (c.block()) {
            // hold "use" from first person (the ray hits nothing); it stays held while the camera moves
            at(t, () -> {
                blocking = true;
                minecraft.options.keyUse.setDown(true);
            });
            t += 10;
            at(t, () -> {
                capture(c.name() + "--fp_block");
                LOGGER.info("BBQA_BLOCK mob={} case={} using={} item={}", MODE, c.name(),
                        minecraft.player.isUsingItem(), minecraft.player.getUseItem());
            });
            t += 2;
            at(t, () -> useThirdPerson(minecraft));
            t += 6;
            for (View view : HAND_VIEWS) {
                at(t, () -> look(view));
                t += 4;
                at(t, () -> capture(c.name() + "--block_" + view.name()));
                t += 1;
            }
            at(t, () -> {
                blocking = false;
                minecraft.options.keyUse.setDown(false);
            });
            t += 6;
        }
        at(t, () -> useThirdPerson(minecraft));
        t += 6;
        for (View view : HAND_VIEWS) {
            at(t, () -> look(view));
            t += 4;
            at(t, () -> capture(c.name() + "--" + view.name()));
            t += 1;
        }
        View swingView = HAND_VIEWS.get(1);
        at(t, () -> look(swingView));
        t += 3;
        at(t, () -> minecraft.player.swing(InteractionHand.MAIN_HAND));
        t += 2;
        at(t, () -> capture(c.name() + "--tp_swing_mid"));
        t += 8;
        at(t, () -> minecraft.player.swing(InteractionHand.MAIN_HAND));
        t += 3;
        at(t, () -> capture(c.name() + "--tp_trail_3"));
        t += 10;
        for (View v : List.of(HAND_VIEWS.get(0), HAND_VIEWS.get(2))) {
            at(t, () -> look(v));
            t += 3;
            t = scheduleFrozenSwing(c, t, v.name() + "_pose_");
        }
        return scheduleWalk(c, t, "tp_walk_");
    }

    /** Phases of the frozen swing captures (fraction of the swing). */
    private static final float[] SWING_PHASES = {0.15F, 0.3F, 0.45F, 0.6F, 0.8F};
    /** While >= 0 the local player's swing is held at this phase (see holdClientState). */
    private static float frozenSwing = -1F;

    private static int scheduleFrozenSwing(Case c, int t, String prefix) {
        for (float phase : SWING_PHASES) {
            at(t, () -> frozenSwing = phase);
            t += 3;
            at(t, () -> capture(c.name() + "--" + prefix + Math.round(phase * 100)));
            t += 1;
        }
        at(t, () -> frozenSwing = -1F);
        return t + 4;
    }

    private static int scheduleWalk(Case c, int t, String prefix) {
        at(t, () -> walking = true);
        t += 1;
        View side = new View("side_r", -90, 2.6, 1.3, 1.0);
        View front34 = new View("front34", -45, 2.6, 1.3, 1.0);
        at(t, () -> look(side));
        t += 6;
        at(t, () -> capture(c.name() + "--" + prefix + "side_r"));
        t += 1;
        at(t, () -> look(front34));
        t += 5;
        at(t, () -> capture(c.name() + "--" + prefix + "front34"));
        t += 1;
        at(t, () -> walking = false);
        return t + 2;
    }

    /** Server thread: a still, silent husk 2.2 blocks in front of the QA player (target of the hit capture). */
    private static void spawnDummy(MinecraftServer server) {
        ServerPlayer player = server.getPlayerList().getPlayers().get(0);
        // a peaceful world removes monsters at once
        server.setDifficulty(net.minecraft.world.Difficulty.EASY, true);
        Vec3 look = player.getViewVector(1F);
        Vec3 flat = new Vec3(look.x, 0, look.z).normalize().scale(2.2D);
        net.minecraft.world.entity.monster.Husk husk = EntityType.HUSK.create(player.serverLevel());
        if (husk == null) return;
        husk.moveTo(player.getX() + flat.x, player.getY(), player.getZ() + flat.z, player.getYRot() + 180F, 0F);
        husk.setNoAi(true);
        husk.setSilent(true);
        husk.setInvulnerable(false);
        husk.setPersistenceRequired();
        boolean added = player.serverLevel().addFreshEntity(husk);
        LOGGER.info("BBQA_DUMMY mob={} added={} at={}", MODE, added, husk.position());
    }

    private static void usePlayerCamera(Minecraft minecraft) {
        minecraft.options.hideGui = false; // the first-person hand only draws with the GUI on (HUD is cancelled)
        minecraft.setCameraEntity(minecraft.player);
        // park the camera stand out of reach so the use ray cannot hit it
        cameraEye = stage.add(0, 30, 0);
    }

    private static void useThirdPerson(Minecraft minecraft) {
        minecraft.options.hideGui = true;
        minecraft.setCameraEntity(camera);
    }

    private static void look(View view) {
        double a = Math.toRadians(view.degrees());
        Vec3 eye = stage.add(-view.distance() * Math.sin(a), view.cameraHeight(), -view.distance() * Math.cos(a));
        Vec3 look = stage.add(0, view.aimHeight(), 0).subtract(eye);
        cameraYaw = (float) Math.toDegrees(Math.atan2(-look.x, look.z));
        cameraPitch = (float) Math.toDegrees(-Math.atan2(look.y, Math.hypot(look.x, look.z)));
        cameraEye = eye;
    }

    private static void capture(String name) {
        captures.add(name);
        Minecraft minecraft = Minecraft.getInstance();
        LOGGER.info("BBQA_POSE mob={} name={} camera={} cameraEntity={} blocking={} walking={}", MODE, name,
                minecraft.gameRenderer.getMainCamera().getPosition(),
                minecraft.getCameraEntity() == minecraft.player ? "player" : "stand", blocking, walking);
    }

    /** Server thread: clear the subject, then dress it for the case. */
    private static void equip(Case c) {
        LivingEntity subject = serverSubject;
        if (subject == null) return;
        for (EquipmentSlot slot : EquipmentSlot.values()) subject.setItemSlot(slot, ItemStack.EMPTY);
        if (subject instanceof Player player && ModList.get().isLoaded("curios")) CuriosHook.clear(player);
        for (String token : c.items()) {
            String[] parts = token.split(":");
            String slotName = parts.length == 3 ? parts[0] : null;
            String id = parts.length == 3 ? parts[1] + ":" + parts[2] : token;
            ResourceLocation key = ResourceLocation.tryParse(id);
            if (key == null || !ForgeRegistries.ITEMS.containsKey(key)) {
                failures.add(c.name() + ":missing_item:" + id);
                LOGGER.error("BBQA_FAILED mob={} case={} missing_item={}", MODE, c.name(), id);
                continue;
            }
            ItemStack stack = new ItemStack(ForgeRegistries.ITEMS.getValue(key));
            if (EYE_OPEN_CASES.contains(c.name())) {
                stack.getOrCreateTag().putInt("MysithEyeKills", 30);
                stack.getOrCreateTag().putLong("MysithEyeOpenAt", -1000L);
            }
            EquipmentSlot slot = slotName == null ? LivingEntity.getEquipmentSlotForItem(stack) : equipmentSlot(slotName);
            if (slot != null) {
                subject.setItemSlot(slot, stack);
                LOGGER.info("BBQA_EQUIP mob={} case={} slot={} item={}", MODE, c.name(), slot.getName(), key);
            } else if (subject instanceof Player player && ModList.get().isLoaded("curios")) {
                boolean ok = CuriosHook.set(player, slotName, stack);
                if (!ok) failures.add(c.name() + ":curio_slot:" + slotName);
                LOGGER.info("BBQA_EQUIP mob={} case={} curio_slot={} item={} ok={}", MODE, c.name(), slotName, key, ok);
            } else {
                failures.add(c.name() + ":no_curios_on:" + MODE);
                LOGGER.error("BBQA_FAILED mob={} case={} curio_slot={} (Curios slots exist on the player only)", MODE, c.name(), slotName);
            }
        }
    }

    private static EquipmentSlot equipmentSlot(String name) {
        for (EquipmentSlot slot : EquipmentSlot.values()) {
            if (slot.getName().equals(name)) return slot;
        }
        return null;
    }

    /** Curios calls kept in their own class so nothing loads Curios types when the mod is absent. */
    private static final class CuriosHook {
        private static final String[] SLOTS = {"crown", "bearclaw_necklace"};

        static void clear(Player player) {
            top.theillusivec4.curios.api.CuriosApi.getCuriosInventory(player).ifPresent(handler -> {
                for (String slot : SLOTS) {
                    if (handler.getStacksHandler(slot).isPresent()) handler.setEquippedCurio(slot, 0, ItemStack.EMPTY);
                }
            });
        }

        static boolean set(Player player, String slot, ItemStack stack) {
            return top.theillusivec4.curios.api.CuriosApi.getCuriosInventory(player).map(handler -> {
                if (handler.getStacksHandler(slot).isEmpty()) return false;
                handler.setEquippedCurio(slot, 0, stack);
                return true;
            }).orElse(false);
        }
    }
}
