package com.Momik.usless_mobs.client;

import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.entity.LivingPolarBearEntity;
import com.Momik.usless_mobs.registry.ModEntities;
import com.mojang.logging.LogUtils;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.loading.FMLEnvironment;
import org.slf4j.Logger;

/**
 * Development-only check of riding the befriended Living Polar Bear in a real client with real key input
 * (-PumrQaPlaytest=bear): the client steers the bear (forward key), it steps up a full block, swims at the surface
 * with its rider, and the held-and-released jump key starts the ridden charge that hits a zombie in front.
 * Results are logged as BRQA_* lines; screenshots go to screenshots/.
 */
@Mod.EventBusSubscriber(modid = Usless_mobs.MODID, value = Dist.CLIENT, bus = Mod.EventBusSubscriber.Bus.FORGE)
public final class BearRideQa {
    private static final Logger LOGGER = LogUtils.getLogger();
    private static final boolean ENABLED = !FMLEnvironment.production
            && "bear".equals(System.getProperty("umr.qa.playtest", ""));
    private static final int Y = 200;

    private static boolean opened;
    private static int ticks;
    private static BlockPos base;
    private static LivingPolarBearEntity bear;
    private static Zombie zombie;
    private static double startZ;
    private static boolean stepped;
    private static net.minecraft.world.entity.decoration.ArmorStand sideCam;
    private static final List<String> failures = new ArrayList<>();

    private BearRideQa() {}

    private static void check(boolean ok, String what) {
        LOGGER.info("BRQA_CHECK {} {}", ok ? "PASS" : "FAIL", what);
        if (!ok) failures.add(what);
    }

    private static void onServer(Runnable task) {
        MinecraftServer server = Minecraft.getInstance().getSingleplayerServer();
        if (server != null) server.execute(task);
    }

    private static void shot(String name) {
        Minecraft mc = Minecraft.getInstance();
        Screenshot.grab(mc.gameDirectory, "brqa_" + name + ".png", mc.getMainRenderTarget(),
                message -> LOGGER.info("BRQA_SHOT {} {}", name, message.getString()));
    }

    @SubscribeEvent
    public static void onClientTick(TickEvent.ClientTickEvent event) {
        if (!ENABLED || event.phase != TickEvent.Phase.END) return;
        Minecraft mc = Minecraft.getInstance();
        if (!opened) {
            if (!(mc.screen instanceof TitleScreen) || mc.level != null) return;
            opened = true;
            String name = "umr-brqa-" + (System.currentTimeMillis() / 1000L);
            LevelSettings settings = new LevelSettings(name, GameType.SURVIVAL, false, Difficulty.NORMAL, true,
                    new GameRules(), WorldDataConfiguration.DEFAULT);
            mc.createWorldOpenFlows().createFreshLevel(name, settings, new WorldOptions(20261211L, false, false),
                    WorldPresets::createNormalWorldDimensions);
            return;
        }
        if (mc.player == null || mc.level == null || mc.screen != null && ticks < 100) return;
        ticks++;
        try {
            step(mc);
        } catch (Exception exception) {
            LOGGER.error("BRQA_FAILED tick={}", ticks, exception);
            failures.add("crash at " + ticks + ": " + exception);
            finish(mc);
        }
    }

    private static void step(Minecraft mc) {
        switch (ticks) {
            case 100 -> onServer(BearRideQa::buildArena);
            case 140 -> {
                mc.player.setYRot(0.0F); // facing +Z
                mc.player.setXRot(10.0F);
                onServer(() -> {
                    ServerPlayer player = player();
                    player.setYRot(0.0F);
                    check(player.startRiding(bear), "owner mounts the befriended bear");
                });
            }
            case 160 -> {
                check(mc.player.getVehicle() instanceof LivingPolarBearEntity, "client sees the rider on the bear");
                LivingPolarBearEntity clientBear = (LivingPolarBearEntity) mc.player.getVehicle();
                check(clientBear != null && clientBear.isBefriended(), "owner is synced to the client");
                check(clientBear != null && clientBear.getControllingPassenger() == mc.player, "client steers the bear");
                startZ = mc.player.getZ();
                mc.options.setCameraType(CameraType.THIRD_PERSON_BACK);
            }
            case 170 -> shot("mounted_back");
            case 175 -> mc.options.setCameraType(CameraType.THIRD_PERSON_FRONT);
            case 180 -> shot("mounted_front");
            case 185 -> {
                mc.options.setCameraType(CameraType.THIRD_PERSON_BACK);
                mc.options.keyJump.setDown(true); // hold the jump key: ridden charge
            }
            case 197 -> mc.options.keyJump.setDown(false);
            case 200 -> onServer(() -> check(bear.isRideCharging(), "jump key started the ridden charge"));
            case 230 -> onServer(() -> {
                check(zombie.getHealth() < zombie.getMaxHealth(), "charge hit the zombie (health " + zombie.getHealth() + ")");
                check(bear.position().z - (base.getZ() + 0.5D) > 3.0D, "charge carried the bear forward (z offset "
                        + (bear.position().z - base.getZ()) + ")");
            });
            case 250 -> mc.options.keyUp.setDown(true); // ride on: step block at +30, water from +45
            case 290 -> shot("riding");
            default -> {
            }
        }
        if (ticks > 250 && ticks <= 520) {
            onServer(() -> {
                double dz = bear.getZ() - base.getZ();
                if (dz > 33 && dz < 42 && bear.onGround()) stepped |= bear.getY() >= Y + 1.99D;
            });
        }
        if (ticks == 300) onServer(() -> {
            sideCam = EntityType.ARMOR_STAND.create(player().serverLevel());
            sideCam.setInvisible(true);
            sideCam.setNoGravity(true);
            sideCam.moveTo(bear.getX() + 4.5D, Y + 1.0D, bear.getZ() + 1.0D, 90.0F, 5.0F);
            player().serverLevel().addFreshEntity(sideCam);
        });
        if (ticks == 270) mc.options.keyUp.setDown(false);
        if (ticks == 305 && sideCam != null) {
            net.minecraft.world.entity.Entity cam = mc.level.getEntity(sideCam.getId());
            if (cam != null) mc.setCameraEntity(cam);
        }
        if (ticks == 312) shot("side");
        if (ticks == 315) {
            mc.setCameraEntity(mc.player);
            mc.options.keyUp.setDown(true);
        }
        if (ticks > 250 && ticks <= 520 && ticks % 20 == 0) {
            LOGGER.info("BRQA_POS tick={} pos={} onGround={} inWater={}", ticks, mc.player.getVehicle() == null ? null
                    : mc.player.getVehicle().position(), mc.player.getVehicle() != null && mc.player.getVehicle().onGround(),
                    mc.player.getVehicle() != null && mc.player.getVehicle().isInWater());
        }
        if (ticks == 330) {
            double dz = mc.player.getZ() - startZ;
            check(dz > 8.0D, "forward key moves the bear (dz " + dz + ")");
        }
        if (ticks == 400) {
            onServer(() -> {
                check(stepped, "ridden bear stepped up the full snow block");
            });
        }
        if (ticks == 440) shot("swimming");
        if (ticks == 470) {
            onServer(() -> {
                check(bear.isInWater(), "bear reached the water (z " + (bear.getZ() - base.getZ()) + ")");
                check(bear.getY() > Y + 0.3D, "bear swims at the surface with its rider (y " + (bear.getY() - Y) + ")");
                check(bear.getZ() > base.getZ() + 48, "bear swims forward (z " + (bear.getZ() - base.getZ()) + ")");
                check(player().getVehicle() == bear, "rider still mounted in water");
            });
        }
        if (ticks == 520) {
            mc.options.keyUp.setDown(false);
            finish(mc);
        }
    }

    private static ServerPlayer player() {
        return Minecraft.getInstance().getSingleplayerServer().getPlayerList().getPlayers().get(0);
    }

    private static void buildArena() {
        ServerPlayer player = player();
        ServerLevel level = player.serverLevel();
        level.getGameRules().getRule(GameRules.RULE_DOMOBSPAWNING).set(false, level.getServer());
        level.getGameRules().getRule(GameRules.RULE_DAYLIGHT).set(false, level.getServer());
        level.setDayTime(6000L);
        base = new BlockPos(player.getBlockX(), Y, player.getBlockZ());
        for (int x = -8; x <= 8; x++) {
            for (int z = -6; z <= 120; z++) {
                BlockPos column = base.offset(x, 0, z);
                for (int y = -4; y <= 0; y++) level.setBlockAndUpdate(column.offset(0, y, 0), Blocks.STONE.defaultBlockState());
                for (int y = 1; y <= 8; y++) level.setBlockAndUpdate(column.offset(0, y, 0), Blocks.AIR.defaultBlockState());
                if (z >= 30) level.setBlockAndUpdate(column.offset(0, 1, 0), Blocks.SNOW_BLOCK.defaultBlockState()); // one full step
                if (z >= 45) {
                    for (int y = -3; y <= 1; y++) level.setBlockAndUpdate(column.offset(0, y, 0), Blocks.WATER.defaultBlockState());
                }
            }
        }
        player.teleportTo(level, base.getX() + 0.5D, Y + 1, base.getZ() + 0.5D, 0.0F, 10.0F);
        bear = ModEntities.LIVING_POLAR_BEAR.get().create(level);
        bear.moveTo(base.getX() + 0.5D, Y + 1, base.getZ() + 1.5D, 0.0F, 0.0F);
        level.addFreshEntity(bear);
        bear.befriend(player);
        zombie = EntityType.ZOMBIE.create(level);
        zombie.moveTo(base.getX() + 0.5D, Y + 1, base.getZ() + 5.5D, 180.0F, 0.0F);
        zombie.setNoAi(true);
        zombie.setPersistenceRequired();
        level.addFreshEntity(zombie);
        LOGGER.info("BRQA_ARENA base={}", base);
    }

    private static void finish(Minecraft mc) {
        LOGGER.info("BRQA_FAILURES count={} {}", failures.size(), failures);
        LOGGER.info("BRQA_DONE");
        ticks = 100000;
        mc.execute(mc::stop);
    }
}
