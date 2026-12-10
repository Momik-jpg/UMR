package com.Momik.usless_mobs.client;

import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.entity.LivingGlowSquidEntity;
import com.Momik.usless_mobs.entity.LivingOcelotEntity;
import com.Momik.usless_mobs.entity.OctopusEntity;
import com.Momik.usless_mobs.event.LivingRaidHandler;
import com.Momik.usless_mobs.registry.EditionRegister;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModItems;
import com.mojang.authlib.GameProfile;
import com.mojang.logging.LogUtils;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import java.util.function.ToIntFunction;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Difficulty;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.common.util.FakePlayerFactory;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.event.entity.living.LivingAttackEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.loading.FMLEnvironment;
import org.slf4j.Logger;

/**
 * Development-only playtest of the playtest-guide findings in a real client and a real survival world
 * (-PumrQaPlaytest=1, then -PumrQaPlaytest=2 for the same world after a full game restart):
 * octopus hunt, Living Glow Squid flash, ocelot with a second player, glow flare drops, Elder Soul Endermite from
 * /summon, and the Living Raid counter across a restart. Results are logged as PTQA_* lines.
 */
@Mod.EventBusSubscriber(modid = Usless_mobs.MODID, value = Dist.CLIENT, bus = Mod.EventBusSubscriber.Bus.FORGE)
public final class PlaytestQa {
    private static final Logger LOGGER = LogUtils.getLogger();
    private static final String PHASE = FMLEnvironment.production ? "" : System.getProperty("umr.qa.playtest", "");
    private static final Path WORLD_FILE = Path.of("umr-playtest-world.txt");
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
    private static BlockPos base;
    private static Entity attacker;
    private static float damageFromAttacker;
    private static int raidStart;

    private PlaytestQa() {}

    private static boolean enabled() {
        return "1".equals(PHASE) || "2".equals(PHASE);
    }

    @SubscribeEvent
    public static void onClientTick(TickEvent.ClientTickEvent event) {
        if (!enabled() || event.phase != TickEvent.Phase.END || opened) return;
        Minecraft mc = Minecraft.getInstance();
        if (!(mc.screen instanceof TitleScreen) || mc.level != null) return;
        opened = true;
        try {
            if ("1".equals(PHASE)) {
                String name = "umr-ptqa-" + (System.currentTimeMillis() / 1000L);
                Files.writeString(WORLD_FILE, name);
                // UMR Complete: the Repath pack on (as a player gets it), else its drops are filtered out
                net.minecraft.world.level.DataPackConfig packs = EditionRegister.has(ModItems.LIVING_CRYSTAL)
                        ? new net.minecraft.world.level.DataPackConfig(List.of("vanilla", com.Momik.usless_mobs.repath.RepathPack.PACK_ID), List.of())
                        : net.minecraft.world.level.DataPackConfig.DEFAULT;
                LevelSettings settings = new LevelSettings(name, GameType.SURVIVAL, false, Difficulty.NORMAL, true,
                        new GameRules(), new WorldDataConfiguration(packs, net.minecraft.world.flag.FeatureFlags.DEFAULT_FLAGS));
                LOGGER.info("PTQA_CREATE world={}", name);
                mc.createWorldOpenFlows().createFreshLevel(name, settings, new WorldOptions(20261210L, false, false),
                        WorldPresets::createNormalWorldDimensions);
            } else {
                String name = Files.readString(WORLD_FILE).trim();
                LOGGER.info("PTQA_LOAD world={}", name);
                mc.createWorldOpenFlows().loadLevel(mc.screen, name);
            }
        } catch (Exception exception) {
            LOGGER.error("PTQA_FAILED open", exception);
        }
    }

    @SubscribeEvent
    public static void onAttack(LivingAttackEvent event) {
        if (!enabled() || attacker == null || event.getEntity().level().isClientSide()) return;
        if (event.getEntity() instanceof ServerPlayer && event.getSource().getEntity() == attacker) {
            damageFromAttacker += event.getAmount();
        }
    }

    @SubscribeEvent
    public static void onServerTick(TickEvent.ServerTickEvent event) {
        if (!enabled() || event.phase != TickEvent.Phase.END) return;
        MinecraftServer server = event.getServer();
        ServerPlayer player = player(server);
        if (player == null) return;
        if (++playerTicks < 100) return;
        if (script.isEmpty()) buildScript();
        player.getFoodData().setFoodLevel(20);
        if (waitTicks > 0) {
            waitTicks--;
            return;
        }
        if (stepIndex >= script.size()) return;
        LOGGER.info("PTQA_STEP {} player={} health={} dead={}", stepIndex, player.blockPosition(), player.getHealth(), player.isDeadOrDying());
        try {
            waitTicks = script.get(stepIndex++).run(server);
        } catch (Exception exception) {
            LOGGER.error("PTQA_FAILED step={}", stepIndex - 1, exception);
            failures.add("step " + (stepIndex - 1) + " crashed: " + exception);
            waitTicks = 1;
        }
    }

    private static ServerPlayer player(MinecraftServer server) {
        List<ServerPlayer> players = server.getPlayerList().getPlayers();
        return players.isEmpty() ? null : players.get(0);
    }

    private static void check(boolean ok, String what) {
        LOGGER.info("PTQA_CHECK {} {}", ok ? "PASS" : "FAIL", what);
        if (!ok) failures.add(what);
    }

    private static void buildScript() {
        if ("1".equals(PHASE)) {
            script.add(PlaytestQa::buildArena);
            script.add(PlaytestQa::octopusStart);
            script.add(PlaytestQa::octopusEnd);
            script.add(PlaytestQa::glowSquidFlash);
            script.add(PlaytestQa::ocelot);
            for (int i = 0; i < 40; i++) script.add(PlaytestQa::killGlowSquid);
            script.add(PlaytestQa::countFlares);
            for (int i = 0; i < 5; i++) {
                script.add(PlaytestQa::elderSummon);
                script.add(PlaytestQa::elderKill);
                script.add(PlaytestQa::elderDrops);
            }
            script.add(PlaytestQa::raidStart);
            script.add(PlaytestQa::raidKillTwo);
            script.add(PlaytestQa::raidBeforeRestart);
        } else {
            script.add(PlaytestQa::raidAfterRestart);
            script.add(PlaytestQa::raidKillRest);
            script.add(PlaytestQa::raidReward);
        }
        script.add(server -> {
            LOGGER.info("PTQA_FAILURES count={} {}", failures.size(), failures);
            LOGGER.info("PTQA_DONE phase={} edition={}", PHASE, EditionRegister.has(ModItems.LIVING_CRYSTAL) ? "complete" : "core");
            Minecraft.getInstance().execute(() -> Minecraft.getInstance().stop());
            return 100000;
        });
    }

    // ------------------------------------------------------------------ phase 1

    private static int buildArena(MinecraftServer server) {
        ServerLevel level = server.overworld();
        ServerPlayer player = player(server);
        base = new BlockPos(player.getBlockX(), Y, player.getBlockZ());
        for (int x = -16; x <= 16; x++) {
            for (int z = -16; z <= 16; z++) {
                level.setBlockAndUpdate(base.offset(x, 0, z), Blocks.STONE.defaultBlockState());
                for (int y = 1; y <= 12; y++) level.setBlockAndUpdate(base.offset(x, y, z), Blocks.AIR.defaultBlockState());
            }
        }
        // water pool in one corner: 9 x 9, 4 deep, glass walls
        for (int x = -15; x <= -5; x++) {
            for (int z = -15; z <= -5; z++) {
                boolean wall = x == -15 || x == -5 || z == -15 || z == -5;
                for (int y = 1; y <= 4; y++) {
                    level.setBlockAndUpdate(base.offset(x, y, z), wall ? Blocks.GLASS.defaultBlockState() : Blocks.WATER.defaultBlockState());
                }
            }
        }
        level.setDayTime(6000);
        player.setGameMode(GameType.SURVIVAL);
        player.addEffect(new MobEffectInstance(MobEffects.WATER_BREATHING, 20 * 60 * 30, 0, false, false));
        player.addEffect(new MobEffectInstance(MobEffects.NIGHT_VISION, 20 * 60 * 30, 0, false, false));
        player.getAttribute(Attributes.MAX_HEALTH).setBaseValue(400.0D);
        player.setHealth(400.0F);
        player.teleportTo(level, base.getX() + 0.5, Y + 1, base.getZ() + 0.5, 0F, 0F);
        LOGGER.info("PTQA_ARENA base={} repath={}", base, com.Momik.usless_mobs.repath.RepathPack.isEnabled(server));
        return 20;
    }

    private static Vec3 pool(double x, double y, double z) {
        return new Vec3(base.getX() - 10 + x, Y + 1 + y, base.getZ() - 10 + z);
    }

    private static int octopusStart(MinecraftServer server) {
        ServerLevel level = server.overworld();
        ServerPlayer player = player(server);
        player.setHealth(player.getMaxHealth());
        Vec3 p = pool(-3.5, 0.5, -3.5);
        player.teleportTo(level, p.x, p.y, p.z, 0F, 0F);
        OctopusEntity octopus = ModEntities.OCTOPUS.get().create(level);
        Vec3 o = pool(3.5, 1.0, 3.5);
        octopus.moveTo(o.x, o.y, o.z, 0F, 0F);
        octopus.setPersistenceRequired();
        level.addFreshEntity(octopus);
        attacker = octopus;
        damageFromAttacker = 0F;
        LOGGER.info("PTQA_OCTOPUS start distance={}", String.format("%.1f", Math.sqrt(octopus.distanceToSqr(player))));
        return 300; // 15 s, nobody provokes it
    }

    private static int octopusEnd(MinecraftServer server) {
        ServerPlayer player = player(server);
        Entity octopus = attacker;
        LOGGER.info("PTQA_OCTOPUS damage={} healthLost={} distance={}", damageFromAttacker, player.getMaxHealth() - player.getHealth(),
                String.format("%.1f", Math.sqrt(octopus.distanceToSqr(player))));
        check(damageFromAttacker > 0F, "octopus attacks an unprovoking survival player in the water within 15 s");
        octopus.discard();
        attacker = null;
        player.removeAllEffects();
        player.addEffect(new MobEffectInstance(MobEffects.WATER_BREATHING, 20 * 60 * 30, 0, false, false));
        player.setHealth(player.getMaxHealth());
        return 10;
    }

    private static int glowSquidFlash(MinecraftServer server) {
        ServerLevel level = server.overworld();
        ServerPlayer player = player(server);
        LivingGlowSquidEntity squid = ModEntities.LIVING_GLOW_SQUID.get().create(level);
        Vec3 s = player.position().add(1.5, 0.3, 0.0);
        squid.moveTo(s.x, s.y, s.z, 0F, 0F);
        level.addFreshEntity(squid);
        float before = player.getHealth();
        attacker = squid;
        damageFromAttacker = 0F;
        player.attack(squid);
        LOGGER.info("PTQA_GLOW_FLASH damage={} healthLost={} blind={} glowing={}", damageFromAttacker, before - player.getHealth(),
                player.hasEffect(MobEffects.BLINDNESS), player.hasEffect(MobEffects.GLOWING));
        check(damageFromAttacker >= 2F, "Living Glow Squid flash hurts the attacking player");
        check(player.hasEffect(MobEffects.BLINDNESS) && player.hasEffect(MobEffects.GLOWING), "flash blinds and marks the attacker");
        attacker = null;
        squid.discard();
        player.removeAllEffects();
        player.addEffect(new MobEffectInstance(MobEffects.WATER_BREATHING, 20 * 60 * 30, 0, false, false));
        player.setHealth(player.getMaxHealth());
        player.teleportTo(level, base.getX() + 0.5, Y + 1, base.getZ() + 0.5, 0F, 0F);
        return 20;
    }

    private static int ocelot(MinecraftServer server) {
        ServerLevel level = server.overworld();
        ServerPlayer owner = player(server);
        net.minecraft.world.entity.animal.Ocelot wild = net.minecraft.world.entity.EntityType.OCELOT.create(level);
        wild.moveTo(base.getX() + 3.5, Y + 1, base.getZ() + 0.5, 0F, 0F);
        wild.setNoAi(true);
        level.addFreshEntity(wild);
        owner.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.COD, 4));
        owner.interactOn(wild, InteractionHand.MAIN_HAND);
        LivingOcelotEntity recruited = level.getEntitiesOfClass(LivingOcelotEntity.class, new AABB(base).inflate(8)).stream().findFirst().orElse(null);
        check(recruited != null && owner.getUUID().equals(ownerOf(recruited)), "player A recruits the jungle ocelot (becomes Living Ocelot)");
        check(owner.getMainHandItem().getCount() == 3, "player A's cod is eaten once");
        if (recruited == null) return 5;
        ServerPlayer other = FakePlayerFactory.get(level, new GameProfile(UUID.nameUUIDFromBytes("umr-ptqa-b".getBytes()), "PlayerB"));
        other.setGameMode(GameType.SURVIVAL);
        other.moveTo(base.getX() + 4.5, Y + 1, base.getZ() + 0.5, 0F, 0F);
        other.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.SALMON, 4));
        other.interactOn(recruited, InteractionHand.MAIN_HAND);
        LOGGER.info("PTQA_OCELOT owner={} playerA={} playerB={} bSalmon={}", ownerOf(recruited), owner.getUUID(), other.getUUID(),
                other.getMainHandItem().getCount());
        check(owner.getUUID().equals(ownerOf(recruited)), "player B cannot take over the ocelot");
        check(other.getMainHandItem().getCount() == 4, "player B keeps the salmon");
        recruited.discard();
        owner.setItemInHand(InteractionHand.MAIN_HAND, ItemStack.EMPTY);
        return 10;
    }

    private static UUID ownerOf(LivingOcelotEntity ocelot) {
        return ocelot.getPersistentData().hasUUID("UmrOcelotOwner") ? ocelot.getPersistentData().getUUID("UmrOcelotOwner") : null;
    }

    private static int flareKills;
    private static int flareTotal;
    private static int flareMax;

    private static int killGlowSquid(MinecraftServer server) {
        ServerLevel level = server.overworld();
        ServerPlayer player = player(server);
        clearItems(level);
        home(level, player); // each flash pushes the attacker away
        LivingGlowSquidEntity squid = ModEntities.LIVING_GLOW_SQUID.get().create(level);
        Vec3 s = pool(0, 1.5, 0);
        squid.moveTo(s.x, s.y, s.z, 0F, 0F);
        level.addFreshEntity(squid);
        squid.hurt(player.damageSources().playerAttack(player), 1000F);
        int flares = countItems(level, stack -> stack.is(ModItems.GLOW_FLARE.get()) ? stack.getCount() : 0);
        flareKills++;
        flareTotal += flares;
        flareMax = Math.max(flareMax, flares);
        player.setHealth(player.getMaxHealth());
        player.removeAllEffects();
        return 2;
    }

    private static int countFlares(MinecraftServer server) {
        LOGGER.info("PTQA_FLARES kills={} flares={} maxPerKill={}", flareKills, flareTotal, flareMax);
        check(flareMax <= 1, "never more than one glow flare per Living Glow Squid kill (" + flareTotal + " in " + flareKills + ")");
        check(flareTotal > 0, "Living Glow Squid still drops glow flares");
        return 5;
    }

    private static Mob elder;
    private static int elderRound;

    private static int elderSummon(MinecraftServer server) {
        ServerLevel level = server.overworld();
        ServerPlayer player = player(server);
        clearItems(level);
        home(level, player);
        String command = String.format(java.util.Locale.ROOT, "summon usless_mobs:soul_endermite %d %d %d {Elder:1b,NoAI:1b}",
                base.getX() + 6, Y + 1, base.getZ() + 6);
        server.getCommands().performPrefixedCommand(player.createCommandSourceStack().withPermission(4).withSuppressedOutput(), command);
        elder = level.getEntitiesOfClass(net.mysith.entity.SoulEndermite.class, new AABB(base).inflate(12), mite -> mite.isAlive() && !mite.isDeadOrDying()).stream().findFirst().orElse(null);
        if (elder == null) {
            check(false, "/summon with {Elder:1b} creates a soul endermite");
            return 1;
        }
        net.mysith.entity.SoulEndermite mite = (net.mysith.entity.SoulEndermite) elder;
        var nearest = level.getNearestPlayer(mite, -1.0D);
        LOGGER.info("PTQA_ELDER_NEAREST nearest={} dist={} players={} difficulty={} persistent={}", nearest == null ? null : nearest.getName().getString(),
                nearest == null ? -1 : Math.sqrt(nearest.distanceToSqr(mite)),
                level.players().stream().map(p -> p.getName().getString() + "@" + p.blockPosition()).toList(), level.getDifficulty(), mite.isPersistenceRequired());
        LOGGER.info("PTQA_ELDER removed={} reason={} pos={} round={} elder={} maxHealth={} health={} damage={} speed={} width={}", mite.isRemoved(), mite.getRemovalReason(), mite.blockPosition(), elderRound, mite.isElder(),
                mite.getMaxHealth(), mite.getHealth(), mite.getAttributeValue(Attributes.ATTACK_DAMAGE),
                mite.getAttributeValue(Attributes.MOVEMENT_SPEED), mite.getBbWidth());
        if (elderRound == 0) {
            check(mite.isElder() && Math.abs(mite.getMaxHealth() - 80F) < 0.01F && Math.abs(mite.getHealth() - 80F) < 0.01F,
                    "/summon {Elder:1b}: 80 of 80 health");
            check(Math.abs(mite.getAttributeValue(Attributes.ATTACK_DAMAGE) - 11D) < 0.01D, "/summon {Elder:1b}: 11 damage");
            check(mite.getBbWidth() > 0.6F, "/summon {Elder:1b}: Elder size");
        }
        return 5;
    }

    private static int elderKill(MinecraftServer server) {
        if (elder == null) return 1;
        ServerPlayer player = player(server);
        boolean hurt = elder.hurt(player.damageSources().playerAttack(player), 1000F);
        LOGGER.info("PTQA_ELDER_KILL removed={} reason={} hurt={} dying={} health={} pos={} itemsNow={}", elder.isRemoved(), elder.getRemovalReason(), hurt, elder.isDeadOrDying(), elder.getHealth(),
                elder.blockPosition(), server.overworld().getEntitiesOfClass(ItemEntity.class, elder.getBoundingBox().inflate(30)).stream()
                        .map(item -> item.getItem().toString()).toList());
        return 3;
    }

    private static int elderDrops(MinecraftServer server) {
        ServerLevel level = server.overworld();
        int shards = EditionRegister.has(net.mysith.registry.ModItems.SOUL_FRAGMENT)
                ? countItems(level, stack -> stack.is(net.mysith.registry.ModItems.SOUL_FRAGMENT.get()) ? stack.getCount() : 0) : -1;
        LOGGER.info("PTQA_ELDER_DROP round={} soulShards={} miteAlive={} miteRemoved={} items={}", elderRound, shards,
                elder != null && elder.isAlive(), elder != null && elder.isRemoved(),
                level.getEntitiesOfClass(ItemEntity.class, new AABB(base).inflate(24)).stream()
                        .map(item -> item.getItem().toString()).toList());
        if (shards >= 0) check(shards >= 1, "Elder round " + elderRound + " drops at least one soul shard");
        elderRound++;
        elder = null;
        return 2;
    }

    private static int raidStart(MinecraftServer server) {
        if (!EditionRegister.has(ModItems.LIVING_CRYSTAL)) {
            LOGGER.info("PTQA_RAID skipped=core");
            return 1;
        }
        ServerLevel level = server.overworld();
        ServerPlayer player = player(server);
        clearItems(level);
        player.teleportTo(level, base.getX() + 0.5, Y + 1, base.getZ() + 0.5, 0F, 0F);
        BlockPos moss = base.offset(0, 0, 2);
        level.setBlockAndUpdate(moss, Blocks.MOSS_BLOCK.defaultBlockState());
        player.setItemInHand(InteractionHand.MAIN_HAND, EditionRegister.stack(ModItems.LIVING_CRYSTAL));
        player.gameMode.useItemOn(player, level, player.getMainHandItem(), InteractionHand.MAIN_HAND,
                new BlockHitResult(Vec3.atCenterOf(moss).add(0, 0.5, 0), Direction.UP, moss, false));
        raidStart = LivingRaidHandler.remainingRaiders(server, player.getUUID());
        List<Mob> strays = raidStrays(level, player);
        LOGGER.info("PTQA_RAID started remaining={} straysNearby={}", raidStart, strays.size());
        check(raidStart >= 6 && strays.size() == raidStart, "Living Crystal starts a raid with 6 strays");
        player.addEffect(new MobEffectInstance(MobEffects.DAMAGE_RESISTANCE, 20 * 60 * 30, 4, false, false));
        return 20;
    }

    private static List<Mob> raidStrays(ServerLevel level, ServerPlayer player) {
        return level.getEntitiesOfClass(Mob.class, new AABB(base).inflate(24, 16, 24),
                mob -> mob.isAlive() && mob.getPersistentData().hasUUID("UslessMobsLivingRaidOwner")
                        && player.getUUID().equals(mob.getPersistentData().getUUID("UslessMobsLivingRaidOwner")));
    }

    private static int raidKillTwo(MinecraftServer server) {
        if (raidStart <= 0) return 1;
        ServerLevel level = server.overworld();
        ServerPlayer player = player(server);
        List<Mob> strays = raidStrays(level, player);
        for (int i = 0; i < 2 && i < strays.size(); i++) strays.get(i).hurt(player.damageSources().playerAttack(player), 1000F);
        return 10;
    }

    private static int raidBeforeRestart(MinecraftServer server) {
        if (raidStart <= 0) return 1;
        ServerLevel level = server.overworld();
        ServerPlayer player = player(server);
        int remaining = LivingRaidHandler.remainingRaiders(server, player.getUUID());
        List<Mob> strays = raidStrays(level, player);
        strays.forEach(stray -> stray.setNoAi(true)); // they wait for the restart instead of fighting meanwhile
        LOGGER.info("PTQA_RAID beforeRestart remaining={} straysNearby={}", remaining, strays.size());
        check(remaining == raidStart - 2, "raid counter goes down by the two killed strays");
        return 20;
    }

    // ------------------------------------------------------------------ phase 2 (after a full restart)

    private static int raidAfterRestart(MinecraftServer server) {
        ServerLevel level = server.overworld();
        ServerPlayer player = player(server);
        base = new BlockPos(player.getBlockX(), Y, player.getBlockZ());
        int remaining = LivingRaidHandler.remainingRaiders(server, player.getUUID());
        List<Mob> strays = raidStrays(level, player);
        LOGGER.info("PTQA_RAID afterRestart remaining={} straysNearby={}", remaining, strays.size());
        check(remaining > 0 && remaining == strays.size(), "after a full restart the raid counter matches the saved strays");
        return 5;
    }

    private static int raidKillRest(MinecraftServer server) {
        ServerLevel level = server.overworld();
        ServerPlayer player = player(server);
        for (Mob stray : raidStrays(level, player)) stray.hurt(player.damageSources().playerAttack(player), 1000F);
        return 10;
    }

    private static int raidReward(MinecraftServer server) {
        ServerPlayer player = player(server);
        boolean reward = player.getInventory().contains(EditionRegister.stack(ModItems.AWAKENED_LIVING_CRYSTAL));
        int remaining = LivingRaidHandler.remainingRaiders(server, player.getUUID());
        LOGGER.info("PTQA_RAID end reward={} remaining={}", reward, remaining);
        check(reward, "raid finished after the restart: Awakened Living Crystal received");
        check(remaining == -1, "raid is over after the last stray");
        return 5;
    }

    // ------------------------------------------------------------------ helpers

    private static void home(ServerLevel level, ServerPlayer player) {
        player.setDeltaMovement(Vec3.ZERO);
        player.teleportTo(level, base.getX() + 0.5, Y + 1, base.getZ() + 0.5, 0F, 0F);
    }

    private static void clearItems(ServerLevel level) {
        level.getEntitiesOfClass(ItemEntity.class, new AABB(base).inflate(24)).forEach(Entity::discard);
    }

    private static int countItems(ServerLevel level, ToIntFunction<ItemStack> count) {
        return level.getEntitiesOfClass(ItemEntity.class, new AABB(base).inflate(24)).stream()
                .mapToInt(item -> count.applyAsInt(item.getItem())).sum();
    }
}
