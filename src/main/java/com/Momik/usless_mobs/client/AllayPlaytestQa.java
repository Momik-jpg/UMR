package com.Momik.usless_mobs.client;

import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.entity.HelpingAllayEntity;
import com.Momik.usless_mobs.event.HelpingAllayAdvancements;
import com.Momik.usless_mobs.registry.EditionRegister;
import com.Momik.usless_mobs.registry.ModItems;
import com.mojang.logging.LogUtils;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.ConcurrentLinkedQueue;
import net.minecraft.advancements.Advancement;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Difficulty;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.animal.allay.Allay;
import net.minecraft.world.entity.monster.Creeper;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.loading.FMLEnvironment;
import org.slf4j.Logger;

/**
 * Development-only playtest of the Helping Allay in a real client and a real survival world
 * ({@code -PumrQaPlaytest=allay}): bond a vanilla allay with a Helping Amethyst through the real interact path, heal,
 * reveal and shield against a real zombie, warn about a real hissing creeper, Soul Sight, the Glow Flare cap and the
 * three advancements. Results are logged as ALQA_* lines; screenshots go to run/screenshots/umr-alqa-*.png.
 */
@Mod.EventBusSubscriber(modid = Usless_mobs.MODID, value = Dist.CLIENT, bus = Mod.EventBusSubscriber.Bus.FORGE)
public final class AllayPlaytestQa {
    private static final Logger LOGGER = LogUtils.getLogger();
    private static final boolean ENABLED = !FMLEnvironment.production
            && "allay".equals(System.getProperty("umr.qa.playtest", ""));
    private static final int Y = 200;

    private interface Step {
        int run(MinecraftServer server);
    }

    private static boolean opened;
    private static int playerTicks;
    private static int waitTicks;
    private static int stepIndex;
    private static final List<Step> script = new ArrayList<>();
    private static final List<String> failures = new ArrayList<>();
    private static final ConcurrentLinkedQueue<String> captures = new ConcurrentLinkedQueue<>();
    private static BlockPos base;
    private static HelpingAllayEntity allay;
    private static Zombie zombie;
    private static Creeper creeper;
    private static float healthBefore;
    private static int creeperPolls;
    private static boolean creeperWarned;

    private AllayPlaytestQa() {}

    @SubscribeEvent
    public static void onClientTick(TickEvent.ClientTickEvent event) {
        if (!ENABLED || event.phase != TickEvent.Phase.END || opened) return;
        Minecraft mc = Minecraft.getInstance();
        if (!(mc.screen instanceof TitleScreen) || mc.level != null) return;
        opened = true;
        String name = "umr-alqa-" + (System.currentTimeMillis() / 1000L);
        LevelSettings settings = new LevelSettings(name, GameType.SURVIVAL, false, Difficulty.NORMAL, true,
                new GameRules(), new WorldDataConfiguration(net.minecraft.world.level.DataPackConfig.DEFAULT,
                net.minecraft.world.flag.FeatureFlags.DEFAULT_FLAGS));
        LOGGER.info("ALQA_CREATE world={}", name);
        mc.createWorldOpenFlows().createFreshLevel(name, settings, new WorldOptions(20261210L, false, false),
                WorldPresets::createNormalWorldDimensions);
    }

    @SubscribeEvent
    public static void onRenderTick(TickEvent.RenderTickEvent event) {
        if (!ENABLED || event.phase != TickEvent.Phase.END) return;
        String name = captures.poll();
        if (name == null) return;
        Minecraft minecraft = Minecraft.getInstance();
        String file = "umr-alqa-" + name + ".png";
        Screenshot.grab(minecraft.gameDirectory, file, minecraft.getMainRenderTarget(),
                message -> LOGGER.info("ALQA_CAPTURE file=screenshots/{}", file));
    }

    @SubscribeEvent
    public static void onServerTick(TickEvent.ServerTickEvent event) {
        if (!ENABLED || event.phase != TickEvent.Phase.END) return;
        MinecraftServer server = event.getServer();
        ServerPlayer player = player(server);
        if (player == null) return;
        if (++playerTicks < 100) return;
        if (script.isEmpty()) buildScript();
        player.getFoodData().setFoodLevel(18); // no natural regeneration from a full food bar
        if (waitTicks > 0) {
            waitTicks--;
            return;
        }
        if (stepIndex >= script.size()) return;
        LOGGER.info("ALQA_STEP {} player={} health={}", stepIndex, player.blockPosition(), player.getHealth());
        try {
            waitTicks = script.get(stepIndex++).run(server);
        } catch (Exception exception) {
            LOGGER.error("ALQA_FAILED step={}", stepIndex - 1, exception);
            failures.add("step " + (stepIndex - 1) + " crashed: " + exception);
            waitTicks = 1;
        }
    }

    private static ServerPlayer player(MinecraftServer server) {
        List<ServerPlayer> players = server.getPlayerList().getPlayers();
        return players.isEmpty() ? null : players.get(0);
    }

    private static void check(boolean ok, String what) {
        LOGGER.info("ALQA_CHECK {} {}", ok ? "PASS" : "FAIL", what);
        if (!ok) failures.add(what);
    }

    private static void buildScript() {
        script.add(AllayPlaytestQa::arena);
        script.add(AllayPlaytestQa::bond);
        script.add(AllayPlaytestQa::bondCheck);
        script.add(AllayPlaytestQa::healCheck);
        script.add(AllayPlaytestQa::zombieStart);
        script.add(AllayPlaytestQa::zombieCheck);
        script.add(AllayPlaytestQa::creeperStart);
        script.add(AllayPlaytestQa::creeperPoll);
        script.add(AllayPlaytestQa::soulSightStart);
        script.add(AllayPlaytestQa::soulSightCheck);
        script.add(AllayPlaytestQa::flares);
        script.add(AllayPlaytestQa::advancements);
        script.add(server -> {
            LOGGER.info("ALQA_FAILURES count={} {}", failures.size(), failures);
            LOGGER.info("ALQA_DONE edition={}", EditionRegister.has(ModItems.LIVING_CRYSTAL) ? "complete" : "core");
            Minecraft.getInstance().execute(() -> Minecraft.getInstance().stop());
            return 100000;
        });
    }

    private static void face(ServerPlayer player, Vec3 target) {
        Vec3 eye = player.getEyePosition();
        Vec3 d = target.subtract(eye);
        float yaw = (float) (Math.toDegrees(Math.atan2(d.z, d.x)) - 90.0D);
        float pitch = (float) -Math.toDegrees(Math.atan2(d.y, Math.sqrt(d.x * d.x + d.z * d.z)));
        player.connection.teleport(player.getX(), player.getY(), player.getZ(), yaw, pitch);
    }

    private static int arena(MinecraftServer server) {
        ServerLevel level = server.overworld();
        ServerPlayer player = player(server);
        base = new BlockPos(player.getBlockX(), Y, player.getBlockZ());
        for (int x = -24; x <= 24; x++) {
            for (int z = -24; z <= 24; z++) {
                level.setBlockAndUpdate(base.offset(x, 0, z), Blocks.STONE.defaultBlockState());
                for (int y = 1; y <= 10; y++) level.setBlockAndUpdate(base.offset(x, y, z), Blocks.AIR.defaultBlockState());
            }
        }
        level.setDayTime(6000);
        player.setGameMode(GameType.SURVIVAL);
        player.getAttribute(Attributes.MAX_HEALTH).setBaseValue(40.0D);
        player.teleportTo(level, base.getX() + 0.5, Y + 1, base.getZ() + 0.5, 0F, 0F);
        player.setHealth(30.0F);
        LOGGER.info("ALQA_ARENA base={}", base);
        return 20;
    }

    private static int bond(MinecraftServer server) {
        ServerLevel level = server.overworld();
        ServerPlayer player = player(server);
        Allay vanilla = EntityType.ALLAY.create(level);
        vanilla.moveTo(base.getX() + 0.5, Y + 2.0, base.getZ() + 3.5, 180F, 0F);
        level.addFreshEntity(vanilla);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(ModItems.HELPING_AMETHYST.get(), 2));
        face(player, vanilla.position());
        // the real right-click path: ServerPlayer#interactOn fires PlayerInteractEvent.EntityInteract
        player.interactOn(vanilla, InteractionHand.MAIN_HAND);
        return 10;
    }

    private static int bondCheck(MinecraftServer server) {
        ServerLevel level = server.overworld();
        ServerPlayer player = player(server);
        allay = level.getEntitiesOfClass(HelpingAllayEntity.class, player.getBoundingBox().inflate(12.0D)).stream()
                .findFirst().orElse(null);
        check(allay != null, "vanilla allay became a Helping Allay");
        if (allay == null) return 1;
        check(allay.isSupporting(level.getGameTime())
                && allay.ownerId().filter(player.getUUID()::equals).isPresent(), "Helping Allay bound to the player");
        check(player.getMainHandItem().getCount() == 1, "one amethyst used");
        check(player.getInventory().countItem(ModItems.HELPING_SOUL.get()) == 1, "Helping Soul received");
        check(allay.getBrain().getMemory(net.minecraft.world.entity.ai.memory.MemoryModuleType.LIKED_PLAYER)
                .filter(player.getUUID()::equals).isPresent(), "owner is the allay's liked player");
        LOGGER.info("ALQA_BOND remaining={}s", allay.remainingSupport(level.getGameTime()) / 20);
        face(player, allay.position());
        captures.add("bond");
        healthBefore = player.getHealth();
        return 220;
    }

    private static int healCheck(MinecraftServer server) {
        ServerPlayer player = player(server);
        LOGGER.info("ALQA_HEAL before={} after={} distance={}", healthBefore, player.getHealth(),
                String.format("%.1f", Math.sqrt(allay.distanceToSqr(player))));
        check(player.getHealth() > healthBefore, "the allay heals its owner");
        check(allay.distanceToSqr(player) < 10.0D * 10.0D, "the allay stays near its owner");
        return 1;
    }

    private static int zombieStart(MinecraftServer server) {
        ServerLevel level = server.overworld();
        ServerPlayer player = player(server);
        player.removeEffect(MobEffects.ABSORPTION);
        zombie = EntityType.ZOMBIE.create(level);
        zombie.moveTo(base.getX() + 6.5, Y + 1, base.getZ() + 6.5, 0F, 0F);
        zombie.setPersistenceRequired();
        level.addFreshEntity(zombie);
        zombie.setTarget(player);
        face(player, zombie.position());
        return 100;
    }

    private static int zombieCheck(MinecraftServer server) {
        ServerPlayer player = player(server);
        LOGGER.info("ALQA_ZOMBIE target={} glowing={} weakness={} absorption={} resistance={} shieldCooldown={}",
                zombie.getTarget() == player, zombie.hasEffect(MobEffects.GLOWING), zombie.hasEffect(MobEffects.WEAKNESS),
                player.hasEffect(MobEffects.ABSORPTION), player.hasEffect(MobEffects.DAMAGE_RESISTANCE), allay.shieldCooldown());
        check(zombie.hasEffect(MobEffects.GLOWING), "the hunting zombie glows");
        check(!zombie.hasEffect(MobEffects.WEAKNESS), "no Weakness on the zombie");
        check(player.hasEffect(MobEffects.ABSORPTION), "owner got the Absorption shield");
        check(!player.hasEffect(MobEffects.DAMAGE_RESISTANCE), "no Resistance for the owner");
        check(allay.shieldCooldown() > 0, "the shield is on cooldown");
        captures.add("zombie");
        return 10;
    }

    private static int creeperStart(MinecraftServer server) {
        ServerLevel level = server.overworld();
        ServerPlayer player = player(server);
        zombie.discard();
        player.removeEffect(MobEffects.MOVEMENT_SPEED);
        creeper = EntityType.CREEPER.create(level);
        creeper.moveTo(base.getX() + 0.5, Y + 1, base.getZ() - 2.5, 0F, 0F);
        creeper.setPersistenceRequired();
        level.addFreshEntity(creeper);
        face(player, creeper.position());
        creeperPolls = 0;
        return 5;
    }

    private static int creeperPoll(MinecraftServer server) {
        ServerPlayer player = player(server);
        creeperPolls++;
        if (creeper.getSwellDir() > 0 && player.hasEffect(MobEffects.MOVEMENT_SPEED)) {
            creeperWarned = true;
        }
        if (!creeperWarned && creeperPolls < 40) {
            stepIndex--; // poll again
            return 2;
        }
        LOGGER.info("ALQA_CREEPER polls={} swell={} speed={} glowing={}", creeperPolls, creeper.getSwellDir(),
                player.hasEffect(MobEffects.MOVEMENT_SPEED), creeper.hasEffect(MobEffects.GLOWING));
        check(creeperWarned, "the allay warned about the hissing creeper (speed burst)");
        check(creeper.hasEffect(MobEffects.GLOWING), "the hissing creeper glows");
        captures.add("creeper");
        creeper.discard(); // before it blows the arena up
        return 5;
    }

    private static int soulSightStart(MinecraftServer server) {
        ServerLevel level = server.overworld();
        ServerPlayer player = player(server);
        zombie = EntityType.ZOMBIE.create(level);
        zombie.moveTo(base.getX() - 20.5, Y + 1, base.getZ() + 20.5, 0F, 0F);
        zombie.setPersistenceRequired();
        zombie.setNoAi(true);
        level.addFreshEntity(zombie);
        allay.teleportTo(base.getX() + 18.5, Y + 3, base.getZ() - 18.5);
        player.getCooldowns().removeCooldown(ModItems.HELPING_SOUL.get());
        player.getInventory().clearOrCountMatchingItems(stack -> stack.is(ModItems.HELPING_SOUL.get()), -1,
                player.inventoryMenu.getCraftSlots());
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(ModItems.HELPING_SOUL.get()));
        player.gameMode.useItem(player, level, player.getMainHandItem(), InteractionHand.MAIN_HAND);
        return 5;
    }

    private static int soulSightCheck(MinecraftServer server) {
        ServerPlayer player = player(server);
        LOGGER.info("ALQA_SOUL_SIGHT zombieGlowing={} allayDistance={} soulsLeft={}", zombie.hasEffect(MobEffects.GLOWING),
                String.format("%.1f", Math.sqrt(allay.distanceToSqr(player))), player.getInventory().countItem(ModItems.HELPING_SOUL.get()));
        check(zombie.hasEffect(MobEffects.GLOWING), "Soul Sight: a zombie 29 blocks away glows");
        check(allay.distanceToSqr(player) < 4.0D * 4.0D, "Soul Sight called the allay back");
        check(player.getInventory().countItem(ModItems.HELPING_SOUL.get()) == 0, "the Helping Soul was used up");
        face(player, zombie.position());
        captures.add("soul_sight");
        zombie.discard();
        return 10;
    }

    private static int flares(MinecraftServer server) {
        ServerLevel level = server.overworld();
        ServerPlayer player = player(server);
        allay.teleportTo(base.getX() + 0.5, Y + 2, base.getZ() + 2.5);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(ModItems.GLOW_FLARE.get(), 16));
        for (int i = 0; i < 6; i++) player.interactOn(allay, InteractionHand.MAIN_HAND);
        long remaining = allay.remainingSupport(level.getGameTime());
        LOGGER.info("ALQA_FLARES remaining={}s flaresLeft={}", remaining / 20, player.getMainHandItem().getCount());
        check(remaining <= HelpingAllayEntity.MAX_SUPPORT_TICKS && remaining >= HelpingAllayEntity.MAX_SUPPORT_TICKS - 200,
                "Glow Flares fill the song up to 20 minutes, not more");
        check(player.getMainHandItem().getCount() >= 12, "flares past the cap are kept");
        return 20;
    }

    private static int advancements(MinecraftServer server) {
        ServerPlayer player = player(server);
        for (String id : new String[] {HelpingAllayAdvancements.SOUL_SIGHT, HelpingAllayAdvancements.CREEPER_WARNING,
                HelpingAllayAdvancements.LONG_SONG}) {
            Advancement adv = server.getAdvancements().getAdvancement(ResourceLocation.tryBuild(Usless_mobs.MODID, id));
            check(adv != null && player.getAdvancements().getOrStartProgress(adv).isDone(), "advancement earned: " + id);
        }
        return 20;
    }
}
