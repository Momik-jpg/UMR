package com.Momik.usless_mobs.event;

import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.entity.CoralDrownedEntity;
import com.Momik.usless_mobs.entity.LivingGlowSquidEntity;
import com.Momik.usless_mobs.entity.LivingOcelotEntity;
import com.Momik.usless_mobs.entity.LivingPolarBearEntity;
import com.Momik.usless_mobs.entity.LivingSquidEntity;
import com.Momik.usless_mobs.entity.OctopusEntity;
import com.Momik.usless_mobs.entity.WitchBossEntity;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModItems;
import com.Momik.usless_mobs.registry.ModSounds;
import java.util.UUID;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.Difficulty;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.GlowSquid;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.memory.MemoryModuleType;
import net.minecraft.world.entity.animal.Animal;
import net.minecraft.world.entity.animal.Ocelot;
import net.minecraft.world.entity.animal.PolarBear;
import net.minecraft.world.entity.animal.Squid;
import net.minecraft.world.entity.animal.axolotl.Axolotl;
import net.minecraft.world.entity.monster.Drowned;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.monster.Vex;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.event.entity.living.LivingEvent;
import net.minecraftforge.event.entity.living.LivingHurtEvent;
import net.minecraftforge.event.entity.player.PlayerInteractEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

@Mod.EventBusSubscriber(modid = Usless_mobs.MODID)
public final class LivingMobReworkHandler {
    private static final String NEXT_ATTACK_KEY = "UmrNatureNextAttack";
    private static final String DROWNED_PULL_AT_KEY = "UmrDrownedPullAt";
    private static final int DROWNED_PULL_WARMUP = 16;
    private static final String POLAR_CHARGE_KEY = "UmrPolarCharge";
    private static final String POLAR_CHARGE_UNTIL_KEY = "UmrPolarChargeUntil";
    private static final String SQUID_INK_BURST_KEY = "UmrSquidInkBurstUntil";
    private static final String GLOW_SQUID_NEXT_GIFT_KEY = "UmrGlowSquidNextGift";
    private static final String GLOW_SQUID_FLASH_COOLDOWN_KEY = "UmrGlowSquidFlashCooldown";

    private LivingMobReworkHandler() {
    }

    @SubscribeEvent
    public static void onLivingTick(LivingEvent.LivingTickEvent event) {
        LivingEntity entity = event.getEntity();
        if (!(entity.level() instanceof ServerLevel serverLevel)) {
            return;
        }

        if (entity.getPersistentData().getBoolean(WitchBossEntity.HUNT_HOUND_KEY)) {
            tickWitchHound(entity, serverLevel);
            return;
        }
        if (entity.getPersistentData().getBoolean(WitchBossEntity.DECOY_KEY)) {
            tickWitchDecoy(entity, serverLevel);
            return;
        }
        if (entity.getPersistentData().getBoolean(WitchBossEntity.ROOT_SPIRIT_KEY)) {
            tickWitchRootSpirit(entity, serverLevel);
            return;
        }

        if (entity instanceof Axolotl axolotl) {
            tickAxolotl(axolotl, serverLevel);
        } else if (entity instanceof Drowned drowned && !(entity instanceof CoralDrownedEntity)) {
            tickDrowned(drowned, serverLevel);
        } else if (entity instanceof GlowSquid glowSquid) {
            tickGlowSquid(glowSquid, serverLevel);
        } else if (entity instanceof Squid squid && !(entity instanceof OctopusEntity)
                && !(entity instanceof LivingSquidEntity)) {
            tickSquid(squid, serverLevel);
        } else if (entity instanceof PolarBear polarBear) {
            tickPolarBear(polarBear, serverLevel);
        } else if (entity instanceof LivingOcelotEntity ocelot) {
            OcelotCompanion.tick(ocelot, serverLevel);
        }
    }

    @SubscribeEvent
    public static void onLivingHurt(LivingHurtEvent event) {
        if (event.getSource().getEntity() instanceof PolarBear bear
                && bear.getPersistentData().getBoolean(POLAR_CHARGE_KEY)) {
            event.setAmount(event.getAmount() + 5.0F);
            bear.getPersistentData().remove(POLAR_CHARGE_KEY);
            bear.getPersistentData().remove(POLAR_CHARGE_UNTIL_KEY);
            pushAway(bear, event.getEntity(), 0.9D);
            event.getEntity().setTicksFrozen(Math.max(event.getEntity().getTicksFrozen(), 120));
            if (event.getEntity().level() instanceof ServerLevel serverLevel) {
                serverLevel.sendParticles(ParticleTypes.SNOWFLAKE,
                        event.getEntity().getX(), event.getEntity().getY(0.65D), event.getEntity().getZ(),
                        18, 0.35D, 0.25D, 0.35D, 0.04D);
            }
        }

        Entity source = event.getSource().getEntity();
        LivingEntity hurtEntity = event.getEntity();
        if (hurtEntity.level() instanceof ServerLevel serverLevel) {
            if (source instanceof Player owner && hurtEntity instanceof Monster monster) {
                OcelotCompanion.markTarget(serverLevel, owner, monster);
            } else if (hurtEntity instanceof Player owner && source instanceof Monster monster) {
                OcelotCompanion.markTarget(serverLevel, owner, monster);
            }
            OcelotCompanion.onHurt(hurtEntity, source, serverLevel);

            if (hurtEntity instanceof LivingGlowSquidEntity) {
                // flashes on its own (LivingGlowSquidEntity#flash): bystanders and its friend are spared
            } else if (hurtEntity instanceof GlowSquid glowSquid && source instanceof LivingEntity attacker) {
                glowSquidFlash(glowSquid, attacker, serverLevel);
            } else if (hurtEntity instanceof Squid squid && !(hurtEntity instanceof OctopusEntity)
                    && !(hurtEntity instanceof LivingSquidEntity) && source instanceof LivingEntity attacker) {
                squidInkBurst(squid, attacker, serverLevel);
            }
        }
    }

    @SubscribeEvent
    public static void onEntityInteract(PlayerInteractEvent.EntityInteract event) {
        if (!(event.getLevel() instanceof ServerLevel serverLevel) || !(event.getEntity() instanceof ServerPlayer player)) {
            return;
        }
        if (event.getTarget() instanceof Ocelot ocelot) {
            // a wild (vanilla) jungle ocelot too: feeding turns it into the Living Ocelot, the only way to get one
            OcelotCompanion.interact(event, serverLevel, player, ocelot);
        } else if (event.getTarget() instanceof GlowSquid glowSquid) {
            feedGlowSquid(event, serverLevel, player, glowSquid);
        }
    }

    @SubscribeEvent
    public static void onRightClickItem(PlayerInteractEvent.RightClickItem event) {
        Level level = event.getLevel();
        Player player = event.getEntity();
        ItemStack stack = event.getItemStack();
        if (!stack.is(Items.INK_SAC) || player.getCooldowns().isOnCooldown(Items.INK_SAC)) {
            return;
        }

        if (!level.isClientSide && level instanceof ServerLevel serverLevel) {
            AABB area = player.getBoundingBox().inflate(5.5D);
            for (Mob mob : level.getEntitiesOfClass(Mob.class, area,
                    mob -> mob.isAlive() && mob.getTarget() == player)) {
                mob.addEffect(new MobEffectInstance(MobEffects.BLINDNESS, 80, 0));
                mob.setTarget(null);
            }
            serverLevel.sendParticles(ParticleTypes.SQUID_INK,
                    player.getX(), player.getY(0.7D), player.getZ(),
                    44, 0.75D, 0.45D, 0.75D, 0.08D);
            level.playSound(null, player.blockPosition(), ModSounds.LIVING_SQUID_SQUIRT.get(), SoundSource.PLAYERS, 0.9F, 0.85F);
            player.getCooldowns().addCooldown(Items.INK_SAC, 12 * 20);
            if (!player.getAbilities().instabuild) {
                stack.shrink(1);
            }
        }
        event.setCancellationResult(InteractionResult.SUCCESS);
        event.setCanceled(true);
    }

    /**
     * Heilblase: an axolotl that is not hunting heals the players and animals in the water around it.
     * (An older ranged "bubble" attack here read Mob#getTarget, which axolotls never set: their brain keeps
     * the target in a memory. The Living Axolotl has its real water bolt in LivingAxolotlEntity.)
     */
    private static void tickAxolotl(Axolotl axolotl, ServerLevel level) {
        if (axolotl.getBrain().hasMemoryValue(MemoryModuleType.ATTACK_TARGET)
                || axolotl.isPlayingDead() || !axolotl.isInWaterOrBubble() || !cooldownReady(axolotl, 95)) {
            return;
        }
        AABB area = axolotl.getBoundingBox().inflate(4.0D);
        int healed = 0;
        for (LivingEntity living : level.getEntitiesOfClass(LivingEntity.class, area,
                living -> living.isAlive() && living != axolotl && !(living instanceof Monster))) {
            if ((living instanceof Player || living instanceof Animal) && living.isInWaterOrBubble() && living.getHealth() < living.getMaxHealth()) {
                living.heal(2.0F);
                healed++;
            }
        }
        if (healed > 0) {
            level.sendParticles(ParticleTypes.BUBBLE_POP,
                    axolotl.getX(), axolotl.getY(0.6D), axolotl.getZ(),
                    18, 0.45D, 0.25D, 0.45D, 0.03D);
            level.playSound(null, axolotl.blockPosition(), ModSounds.LIVING_AXOLOTL_HEAL.get(), SoundSource.NEUTRAL, 0.9F, 1.0F);
        }
    }

    /**
     * Undertow of the plain drowned: a line of bubbles shows it for 0.8 s, then it pulls the target closer.
     * Breaking the line of sight or getting out of range during the bubbles avoids it.
     */
    private static void tickDrowned(Drowned drowned, ServerLevel level) {
        CompoundTag data = drowned.getPersistentData();
        LivingEntity target = drowned.getTarget();
        if (target == null || !target.isAlive() || drowned.distanceToSqr(target) > 10.0D * 10.0D
                || drowned.distanceToSqr(target) < 2.0D * 2.0D || !drowned.isInWaterOrBubble()
                || !drowned.hasLineOfSight(target)) {
            data.remove(DROWNED_PULL_AT_KEY);
            return;
        }
        if (!data.contains(DROWNED_PULL_AT_KEY)) {
            if (cooldownReady(drowned, 90)) {
                data.putLong(DROWNED_PULL_AT_KEY, level.getGameTime() + DROWNED_PULL_WARMUP);
                level.playSound(null, drowned.blockPosition(), ModSounds.CORAL_DROWNED_SURGE.get(), SoundSource.HOSTILE, 0.6F, 1.5F);
            }
            return;
        }
        if (level.getGameTime() < data.getLong(DROWNED_PULL_AT_KEY)) {
            if (drowned.tickCount % 4 == 0) {
                Vec3 from = drowned.getEyePosition();
                Vec3 line = target.getEyePosition().subtract(from);
                for (int i = 1; i <= 8; i++) {
                    Vec3 point = from.add(line.scale(i / 9.0D));
                    level.sendParticles(ParticleTypes.BUBBLE, point.x, point.y, point.z, 2, 0.05D, 0.05D, 0.05D, 0.01D);
                }
            }
            return;
        }
        data.remove(DROWNED_PULL_AT_KEY);
        target.hurt(drowned.damageSources().mobAttack(drowned), 1.0F);
        target.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 60, 0));
        Vec3 pull = drowned.position().subtract(target.position()).normalize().scale(0.45D);
        target.setDeltaMovement(target.getDeltaMovement().add(pull.x, 0.08D, pull.z));
        target.hurtMarked = true;
        level.sendParticles(ParticleTypes.SPLASH,
                target.getX(), target.getY(0.55D), target.getZ(),
                24, 0.45D, 0.25D, 0.45D, 0.06D);
        level.playSound(null, target.blockPosition(), ModSounds.CORAL_DROWNED_SURGE.get(), SoundSource.HOSTILE, 0.9F, 1.1F);
    }

    private static void tickGlowSquid(GlowSquid glowSquid, ServerLevel level) {
        if (glowSquid.tickCount % 80 != 0) {
            return;
        }
        AABB area = glowSquid.getBoundingBox().inflate(7.0D);
        for (Monster monster : level.getEntitiesOfClass(Monster.class, area, LivingEntity::isAlive)) {
            monster.addEffect(new MobEffectInstance(MobEffects.GLOWING, 8 * 20, 0));
        }
        level.sendParticles(ParticleTypes.GLOW,
                glowSquid.getX(), glowSquid.getY(0.5D), glowSquid.getZ(),
                10, 0.45D, 0.3D, 0.45D, 0.03D);
    }

    private static void tickSquid(Squid squid, ServerLevel level) {
        Player player = level.getNearestPlayer(squid, 2.7D);
        if (level.getDifficulty() == Difficulty.PEACEFUL || player == null || player.isSpectator()
                || player.getAbilities().instabuild || !player.isInWaterOrBubble()
                || !squid.hasLineOfSight(player) || !cooldownReady(squid, 65)) {
            return;
        }
        player.hurt(squid.damageSources().mobAttack(squid), 1.5F);
        player.addEffect(new MobEffectInstance(MobEffects.BLINDNESS, 45, 0));
        level.sendParticles(ParticleTypes.SQUID_INK,
                player.getX(), player.getY(0.55D), player.getZ(),
                20, 0.35D, 0.2D, 0.35D, 0.04D);
        level.playSound(null, player.blockPosition(), ModSounds.LIVING_SQUID_SQUIRT.get(), SoundSource.NEUTRAL, 0.7F, 1.0F);
    }

    private static void tickPolarBear(PolarBear bear, ServerLevel level) {
        if (bear.getHealth() <= bear.getMaxHealth() * 0.4F && bear.tickCount % 35 == 0) {
            bear.addEffect(new MobEffectInstance(MobEffects.DAMAGE_RESISTANCE, 60, 0));
        }
        if (bear instanceof LivingPolarBearEntity) {
            return; // the Living Polar Bear has its own announced charge (ChargeGoal); a second one stacked on top
        }
        long now = level.getGameTime();
        if (bear.getPersistentData().getBoolean(POLAR_CHARGE_KEY)) {
            if (bear.getPersistentData().getLong(POLAR_CHARGE_UNTIL_KEY) <= now) {
                bear.getPersistentData().remove(POLAR_CHARGE_KEY);
                bear.getPersistentData().remove(POLAR_CHARGE_UNTIL_KEY);
            } else if (bear.tickCount % 4 == 0) {
                level.sendParticles(ParticleTypes.SNOWFLAKE,
                        bear.getX(), bear.getY(0.1D), bear.getZ(),
                        7, 0.35D, 0.05D, 0.35D, 0.04D);
            }
        }

        LivingEntity target = bear.getTarget();
        if (target == null || !target.isAlive() || bear.distanceToSqr(target) > 11.0D * 11.0D
                || bear.distanceToSqr(target) < 3.0D * 3.0D || !cooldownReady(bear, 130)) {
            return;
        }
        Vec3 charge = target.position().subtract(bear.position()).normalize().scale(0.82D);
        bear.setDeltaMovement(bear.getDeltaMovement().add(charge.x, 0.08D, charge.z));
        bear.getPersistentData().putBoolean(POLAR_CHARGE_KEY, true);
        bear.getPersistentData().putLong(POLAR_CHARGE_UNTIL_KEY, now + 45L);
        bear.hurtMarked = true;
        level.sendParticles(ParticleTypes.SNOWFLAKE,
                bear.getX(), bear.getY(0.4D), bear.getZ(),
                18, 0.45D, 0.15D, 0.45D, 0.08D);
        level.playSound(null, bear.blockPosition(), ModSounds.POLAR_BEAR_CHARGE.get(), SoundSource.HOSTILE, 1.1F, 0.75F);
    }

    /**
     * A recruited vanilla ocelot becomes the reworked Living Ocelot (model, gaits, sounds). convertTo keeps
     * name, health and equipment; the persistent data (owner, pounce timers) is copied over.
     */
    public static Ocelot becomeLivingOcelot(Ocelot ocelot) {
        if (ocelot instanceof LivingOcelotEntity) {
            return ocelot;
        }
        CompoundTag data = ocelot.getPersistentData().copy();
        Ocelot living = ocelot.convertTo(ModEntities.LIVING_OCELOT.get(), true);
        if (living == null) {
            return ocelot;
        }
        living.getPersistentData().merge(data);
        return living;
    }

    private static void feedGlowSquid(PlayerInteractEvent.EntityInteract event, ServerLevel serverLevel, ServerPlayer player, GlowSquid glowSquid) {
        ItemStack stack = event.getItemStack();
        if (!stack.is(Items.GLOW_INK_SAC)) {
            return;
        }

        long now = serverLevel.getGameTime();
        if (glowSquid.getPersistentData().getLong(GLOW_SQUID_NEXT_GIFT_KEY) > now) {
            return;
        }
        glowSquid.getPersistentData().putLong(GLOW_SQUID_NEXT_GIFT_KEY, now + 20L * 60L * 5L);
        if (!player.getAbilities().instabuild) {
            stack.shrink(1);
        }
        ItemStack reward = new ItemStack(ModItems.GLOW_FLARE.get());
        if (!player.getInventory().add(reward)) {
            player.drop(reward, false);
        }
        serverLevel.sendParticles(ParticleTypes.GLOW,
                glowSquid.getX(), glowSquid.getY(0.6D), glowSquid.getZ(),
                28, 0.45D, 0.35D, 0.45D, 0.03D);
        serverLevel.playSound(null, glowSquid.blockPosition(), ModSounds.LIVING_GLOW_SQUID_FEED.get(), SoundSource.NEUTRAL, 0.9F, 1.0F);
        CoreAdvancements.grant(player, CoreAdvancements.FEED_GLOW_SQUID);
        event.setCancellationResult(InteractionResult.SUCCESS);
        event.setCanceled(true);
    }

    private static void squidInkBurst(Squid squid, LivingEntity attacker, ServerLevel level) {
        long now = level.getGameTime();
        if (squid.getPersistentData().getLong(SQUID_INK_BURST_KEY) > now) {
            return;
        }
        squid.getPersistentData().putLong(SQUID_INK_BURST_KEY, now + 140L);

        AABB area = squid.getBoundingBox().inflate(4.8D);
        for (Mob mob : level.getEntitiesOfClass(Mob.class, area, mob -> mob.isAlive() && mob.getTarget() == squid)) {
            mob.addEffect(new MobEffectInstance(MobEffects.BLINDNESS, 70, 0));
            mob.setTarget(null);
        }
        attacker.addEffect(new MobEffectInstance(MobEffects.BLINDNESS, 55, 0));
        pushAway(squid, attacker, 0.5D);
        Vec3 flee = squid.position().subtract(attacker.position()).normalize().scale(0.45D);
        squid.setDeltaMovement(squid.getDeltaMovement().add(flee.x, 0.05D, flee.z));
        squid.hurtMarked = true;
        level.sendParticles(ParticleTypes.SQUID_INK,
                squid.getX(), squid.getY(0.5D), squid.getZ(),
                36, 0.65D, 0.35D, 0.65D, 0.07D);
        level.playSound(null, squid.blockPosition(), ModSounds.LIVING_SQUID_SQUIRT.get(), SoundSource.NEUTRAL, 0.9F, 0.8F);
    }

    private static void glowSquidFlash(GlowSquid squid, LivingEntity attacker, ServerLevel level) {
        long now = level.getGameTime();
        if (squid.getPersistentData().getLong(GLOW_SQUID_FLASH_COOLDOWN_KEY) > now) {
            return;
        }
        squid.getPersistentData().putLong(GLOW_SQUID_FLASH_COOLDOWN_KEY, now + 180L);

        AABB area = squid.getBoundingBox().inflate(5.5D);
        for (LivingEntity living : level.getEntitiesOfClass(LivingEntity.class, area,
                living -> living.isAlive() && living != squid)) {
            living.addEffect(new MobEffectInstance(MobEffects.BLINDNESS, 45, 0));
            living.addEffect(new MobEffectInstance(MobEffects.GLOWING, 90, 0));
        }
        pushAway(squid, attacker, 0.65D);
        Vec3 flee = squid.position().subtract(attacker.position()).normalize().scale(0.52D);
        squid.setDeltaMovement(squid.getDeltaMovement().add(flee.x, 0.10D, flee.z));
        squid.hurtMarked = true;
        level.sendParticles(ParticleTypes.FLASH,
                squid.getX(), squid.getY(0.55D), squid.getZ(),
                4, 0.28D, 0.20D, 0.28D, 0.0D);
        level.sendParticles(ParticleTypes.END_ROD,
                squid.getX(), squid.getY(0.55D), squid.getZ(),
                46, 0.85D, 0.55D, 0.85D, 0.12D);
        level.playSound(null, squid.blockPosition(), ModSounds.LIVING_GLOW_SQUID_FLASH.get(),
                SoundSource.NEUTRAL, 1.15F, 1.0F);
    }

    private static void tickWitchDecoy(LivingEntity decoy, ServerLevel level) {
        int ticks = decoy.getPersistentData().getInt(WitchBossEntity.DECOY_TICKS_KEY) - 1;
        decoy.getPersistentData().putInt(WitchBossEntity.DECOY_TICKS_KEY, ticks);
        if (ticks <= 0) {
            level.sendParticles(ParticleTypes.POOF,
                    decoy.getX(), decoy.getY(0.5D), decoy.getZ(),
                    12, 0.25D, 0.25D, 0.25D, 0.02D);
            decoy.discard();
        }
    }

    private static void tickWitchRootSpirit(LivingEntity spirit, ServerLevel level) {
        int ticks = spirit.getPersistentData().getInt(WitchBossEntity.ROOT_SPIRIT_TICKS_KEY) - 1;
        spirit.getPersistentData().putInt(WitchBossEntity.ROOT_SPIRIT_TICKS_KEY, ticks);
        if (spirit instanceof Vex vex && ticks % 20 == 0 && vex.getTarget() != null) {
            vex.getTarget().addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 45, 0));
        }
        if (ticks % 10 == 0) {
            level.sendParticles(ParticleTypes.SPORE_BLOSSOM_AIR,
                    spirit.getX(), spirit.getY(0.5D), spirit.getZ(),
                    4, 0.2D, 0.2D, 0.2D, 0.01D);
        }
        if (ticks <= 0 || !spirit.isAlive()) {
            level.sendParticles(ParticleTypes.POOF,
                    spirit.getX(), spirit.getY(0.5D), spirit.getZ(),
                    10, 0.25D, 0.25D, 0.25D, 0.02D);
            spirit.discard();
        }
    }

    private static void tickWitchHound(LivingEntity hound, ServerLevel level) {
        int ticks = hound.getPersistentData().getInt(WitchBossEntity.HUNT_HOUND_TICKS_KEY) - 1;
        hound.getPersistentData().putInt(WitchBossEntity.HUNT_HOUND_TICKS_KEY, ticks);

        boolean ownerAlive = false;
        if (hound.getPersistentData().hasUUID(WitchBossEntity.HUNT_OWNER_KEY)) {
            UUID ownerId = hound.getPersistentData().getUUID(WitchBossEntity.HUNT_OWNER_KEY);
            ownerAlive = level.getEntity(ownerId) instanceof WitchBossEntity owner && owner.isAlive();
        }
        if (ticks <= 0 || !ownerAlive || !hound.isAlive()) {
            level.sendParticles(ParticleTypes.POOF,
                    hound.getX(), hound.getY(0.5D), hound.getZ(),
                    10, 0.3D, 0.25D, 0.3D, 0.02D);
            hound.discard();
        }
    }

    private static boolean isNight(ServerLevel level) {
        long time = level.getDayTime() % 24000L;
        return time >= 13000L && time <= 23000L;
    }

    private static boolean cooldownReady(LivingEntity entity, int cooldownTicks) {
        long now = entity.level().getGameTime();
        long next = entity.getPersistentData().getLong(NEXT_ATTACK_KEY);
        if (next > now) {
            return false;
        }
        entity.getPersistentData().putLong(NEXT_ATTACK_KEY, now + cooldownTicks);
        return true;
    }

    private static void pushAway(LivingEntity source, LivingEntity target, double strength) {
        Vec3 push = target.position().subtract(source.position()).normalize().scale(strength);
        target.setDeltaMovement(target.getDeltaMovement().add(push.x, 0.1D, push.z));
        target.hurtMarked = true;
    }
}
