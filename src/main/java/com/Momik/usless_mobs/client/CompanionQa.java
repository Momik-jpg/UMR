package com.Momik.usless_mobs.client;

import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.entity.GraveSteedEntity;
import com.Momik.usless_mobs.entity.LivingWolfEntity;
import com.Momik.usless_mobs.event.GraveSteedEvents;
import com.Momik.usless_mobs.event.ParrotCompanion;
import com.Momik.usless_mobs.registry.ModEntities;
import com.mojang.logging.LogUtils;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Difficulty;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.animal.horse.Horse;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraft.world.entity.projectile.AbstractArrow;
import net.minecraft.world.entity.projectile.Arrow;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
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
 * Development-only check of the companions in a real client with real keys (-PumrQaPlaytest=companions): the parrot on
 * the shoulder through a jump and a blow, a ridden horse in first person and swimming, the Grave Steed, and the Pack
 * Wolf fetching an arrow. Results are logged as CQA_* lines; screenshots go to screenshots/.
 */
@Mod.EventBusSubscriber(modid = Usless_mobs.MODID, value = Dist.CLIENT, bus = Mod.EventBusSubscriber.Bus.FORGE)
public final class CompanionQa {
    private static final Logger LOGGER = LogUtils.getLogger();
    private static final boolean ENABLED = !FMLEnvironment.production && "companions".equals(System.getProperty("umr.qa.playtest", ""));
    private static final int Y = 200;
    private static final int WATER = 14;

    private static boolean opened;
    private static int ticks;
    private static BlockPos base;
    private static Horse horse;
    private static GraveSteedEntity steed;
    private static LivingWolfEntity wolf;
    private static Zombie zombie;
    private static final List<String> failures = new ArrayList<>();

    private CompanionQa() {}

    private static void check(boolean ok, String what) {
        LOGGER.info("CQA_CHECK {} {}", ok ? "PASS" : "FAIL", what);
        if (!ok) failures.add(what);
    }

    private static void onServer(Runnable task) {
        MinecraftServer server = Minecraft.getInstance().getSingleplayerServer();
        if (server != null) server.execute(task);
    }

    private static void shot(String name) {
        Minecraft mc = Minecraft.getInstance();
        Screenshot.grab(mc.gameDirectory, "cqa_" + name + ".png", mc.getMainRenderTarget(), message -> LOGGER.info("CQA_SHOT {}", name));
    }

    @SubscribeEvent
    public static void onClientTick(TickEvent.ClientTickEvent event) {
        if (!ENABLED || event.phase != TickEvent.Phase.END) return;
        Minecraft mc = Minecraft.getInstance();
        if (!opened) {
            if (!(mc.screen instanceof TitleScreen) || mc.level != null) return;
            opened = true;
            String name = "umr-cqa-" + (System.currentTimeMillis() / 1000L);
            LevelSettings settings = new LevelSettings(name, GameType.SURVIVAL, false, Difficulty.NORMAL, true, new GameRules(), WorldDataConfiguration.DEFAULT);
            mc.createWorldOpenFlows().createFreshLevel(name, settings, new WorldOptions(20261228L, false, false), WorldPresets::createNormalWorldDimensions);
            return;
        }
        if (mc.player == null || mc.level == null || mc.screen != null && ticks < 100) return;
        ticks++;
        try {
            step(mc);
        } catch (Exception exception) {
            LOGGER.error("CQA_FAILED tick={}", ticks, exception);
            failures.add("crash at " + ticks + ": " + exception);
            finish(mc);
        }
    }

    private static void step(Minecraft mc) {
        switch (ticks) {
            case 100 -> onServer(CompanionQa::buildArena);
            // ---- parrot
            case 150 -> onServer(() -> {
                CompoundTag bird = new CompoundTag();
                bird.putString("id", ModEntities.LIVING_PARROT.getId().toString());
                bird.putInt("Variant", 0);
                check(player().setEntityOnShoulder(bird), "the parrot sits down on the shoulder");
            });
            case 165 -> mc.options.setCameraType(CameraType.THIRD_PERSON_BACK);
            case 175 -> shot("parrot_back");
            case 176 -> mc.options.setCameraType(CameraType.THIRD_PERSON_FRONT);
            case 185 -> shot("parrot_front");
            case 190 -> mc.options.keyJump.setDown(true);
            case 230 -> {
                mc.options.keyJump.setDown(false);
                onServer(() -> {
                    player().hurt(player().damageSources().generic(), 1.0F);
                    zombie = EntityType.ZOMBIE.create(player().serverLevel());
                    zombie.moveTo(base.getX() + 0.5D, Y + 1, base.getZ() - 5.5D, 0.0F, 0.0F);
                    zombie.setNoAi(true);
                    zombie.setItemSlot(net.minecraft.world.entity.EquipmentSlot.HEAD, new ItemStack(Items.IRON_HELMET));
                    player().serverLevel().addFreshEntity(zombie);
                    zombie.setTarget(player());
                });
            }
            case 260 -> {
                check(ParrotCompanion.carriesLookout(mc.player), "after jumps and a blow the client still sees the parrot");
                onServer(() -> {
                    check(ParrotCompanion.carriesLookout(player()), "and the server too");
                    check(zombie.hasEffect(MobEffects.GLOWING), "he has marked the zombie behind his owner");
                });
                shot("parrot_warning");
            }
            // ---- horse
            case 270 -> {
                mc.options.setCameraType(CameraType.FIRST_PERSON);
                onServer(() -> {
                    zombie.discard();
                    check(player().startRiding(horse), "the player mounts the horse");
                });
            }
            case 300 -> shot("horse_first_person");
            case 305 -> mc.options.setCameraType(CameraType.THIRD_PERSON_BACK);
            case 315 -> shot("horse_third_person");
            case 316 -> mc.options.keyUp.setDown(true);
            case 356 -> mc.options.keyUp.setDown(false);
            case 420 -> {
                shot("horse_swims");
                check(mc.player.getVehicle() instanceof Horse, "the rider is still in the saddle");
                onServer(() -> {
                    check(horse.isInWater() && horse.getZ() > base.getZ() + WATER, "the horse is in the water (z " + (horse.getZ() - base.getZ()) + ")");
                    check(horse.getY() > Y - 1.2D, "it swims with its back above the water (y " + (horse.getY() - Y) + ", ground at -5)");
                    check(ParrotCompanion.carriesLookout(player()), "the parrot came along");
                    player().stopRiding();
                    player().teleportTo(player().serverLevel(), base.getX() + 0.5D, Y + 1, base.getZ() + 0.5D, 0.0F, 10.0F);
                });
            }
            // ---- grave steed
            case 450 -> onServer(() -> check(player().startRiding(steed), "the player mounts the Grave Steed"));
            case 455 -> mc.options.setCameraType(CameraType.FIRST_PERSON);
            case 475 -> shot("steed_first_person");
            case 476 -> mc.options.setCameraType(CameraType.THIRD_PERSON_FRONT);
            case 490 -> {
                shot("steed_third_person");
                onServer(() -> {
                    player().stopRiding();
                    ServerLevel level = player().serverLevel();
                    Zombie rider = EntityType.ZOMBIE.create(level);
                    rider.moveTo(base.getX() + 3.5D, Y + 1, base.getZ() + 7.5D, 180.0F, 0.0F);
                    rider.setBaby(false);
                    rider.setNoAi(true);
                    level.addFreshEntity(rider);
                    level.setDayTime(14000L);
                    GraveSteedEntity mount = GraveSteedEvents.mount(level, rider);
                    check(mount != null, "a zombie comes on a Grave Steed");
                    if (mount != null) {
                        mount.setNoAi(true);
                        mount.setYRot(200.0F);
                        mount.setYBodyRot(200.0F);
                        mount.setYHeadRot(200.0F);
                    }
                });
            }
            case 495 -> {
                mc.options.setCameraType(CameraType.FIRST_PERSON);
                mc.player.setYRot(-22.0F);
                mc.player.setXRot(4.0F);
            }
            case 530 -> shot("steed_with_zombie");
            // ---- wolf
            case 535 -> onServer(() -> {
                ServerLevel level = player().serverLevel();
                level.setDayTime(6000L);
                Arrow arrow = new Arrow(level, player());
                arrow.moveTo(base.getX() - 3.5D, Y + 2.2D, base.getZ() + 8.5D);
                arrow.pickup = AbstractArrow.Pickup.ALLOWED;
                level.addFreshEntity(arrow);
                wolf.setOrderedToSit(false);
                mcLook(20.0F);
            });
            case 545 -> shot("wolf");
            case 760 -> {
                shot("wolf_after");
                onServer(() -> {
                    check(player().getInventory().countItem(Items.ARROW) == 1, "the wolf has brought the arrow (he is at " + wolf.position().subtract(player().position()) + ")");
                    check(wolf.getOwner() == player(), "and knows his owner");
                });
            }
            case 780 -> finish(mc);
            default -> {
            }
        }
    }

    private static void mcLook(float yaw) {
        Minecraft mc = Minecraft.getInstance();
        mc.execute(() -> {
            mc.player.setYRot(yaw);
            mc.player.setXRot(12.0F);
        });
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
            for (int z = -8; z <= 60; z++) {
                boolean water = z >= WATER && z < 58 && Math.abs(x) < 8;
                for (int y = -6; y <= 8; y++) {
                    level.setBlockAndUpdate(base.offset(x, y, z), (y > 0 ? Blocks.AIR : water && y > -5 ? Blocks.WATER : y == 0 ? Blocks.GRASS_BLOCK : Blocks.STONE).defaultBlockState());
                }
            }
        }
        player.teleportTo(level, base.getX() + 0.5D, Y + 1, base.getZ() + 0.5D, 0.0F, 10.0F);
        horse = EntityType.HORSE.create(level);
        horse.moveTo(base.getX() + 0.5D, Y + 1, base.getZ() + 3.5D, 0.0F, 0.0F);
        horse.setTamed(true);
        horse.setAge(0);
        horse.equipSaddle(null);
        level.addFreshEntity(horse);
        steed = ModEntities.GRAVE_STEED.get().create(level);
        steed.moveTo(base.getX() - 4.5D, Y + 1, base.getZ() + 2.5D, 0.0F, 0.0F);
        steed.setTamed(true);
        steed.equipSaddle(null);
        level.addFreshEntity(steed);
        wolf = ModEntities.LIVING_WOLF.get().create(level);
        wolf.moveTo(base.getX() - 1.5D, Y + 1, base.getZ() + 4.5D, 160.0F, 0.0F);
        wolf.tame(player);
        wolf.setArmor(new ItemStack(Items.IRON_HORSE_ARMOR));
        wolf.setOrderedToSit(true);
        level.addFreshEntity(wolf);
        LOGGER.info("CQA_ARENA base={}", base);
    }

    private static void finish(Minecraft mc) {
        LOGGER.info("CQA_FAILURES count={} {}", failures.size(), failures);
        LOGGER.info("CQA_DONE");
        ticks = 100000;
        mc.execute(mc::stop);
    }
}
