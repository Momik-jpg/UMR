package com.Momik.usless_mobs.event;

import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.entity.LivingOcelotEntity;
import com.Momik.usless_mobs.registry.EditionRegister;
import com.Momik.usless_mobs.registry.ModItems;
import com.Momik.usless_mobs.registry.ModSounds;
import java.util.Comparator;
import java.util.UUID;
import net.minecraft.ChatFormatting;
import net.minecraft.advancements.Advancement;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.NeutralMob;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.animal.Ocelot;
import net.minecraft.world.entity.monster.Creeper;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.event.entity.living.LivingAttackEvent;
import net.minecraftforge.event.entity.living.LivingDeathEvent;
import net.minecraftforge.event.entity.player.PlayerInteractEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/**
 * The recruited Living Ocelot ("Raubkatze"): a jungle hunting companion that sets itself apart from a cat.
 * <ul>
 *   <li>Recruited with three fish (a Nature Crystal in UMR Complete convinces it at once), then it follows its owner,
 *       stays when the owner sneak-clicks it with an empty hand, and is healed with fish.</li>
 *   <li>It hunts monsters that threaten its owner with its real bite and scratch; its pounce pins prey (glowing,
 *       slowness). Neutral mobs are left alone unless they go for the owner, creepers are never attacked.</li>
 *   <li>Creeper scout: it hisses and makes creepers near its owner glow (creepers already flee from ocelots).</li>
 *   <li>Kills count as the owner's: experience and player-only drops, and the advancement "Gemeinsame Jagd".</li>
 *   <li>It backs off to its owner when badly hurt and regenerates slowly out of combat.</li>
 * </ul>
 */
@Mod.EventBusSubscriber(modid = Usless_mobs.MODID)
public final class OcelotCompanion {
    public static final String OWNER_KEY = LivingOcelotEntity.OWNER_KEY;
    public static final String TRUST_KEY = "UmrOcelotTrust";
    public static final String STAY_KEY = "UmrOcelotStay";
    public static final String NEXT_POUNCE_KEY = "UmrOcelotNextPounce";
    public static final String NEXT_WARN_KEY = "UmrOcelotNextWarn";
    public static final String LAST_COMBAT_KEY = "UmrOcelotLastCombat";
    public static final String RETREAT_KEY = "UmrOcelotRetreat";
    public static final String MARK_OWNER_KEY = "UmrOcelotMarkOwner";
    public static final String MARK_UNTIL_KEY = "UmrOcelotMarkUntil";
    /** Fish a wild ocelot needs before it joins (vanilla taming needs three on average, at random). */
    public static final int FISH_TO_RECRUIT = 3;
    public static final double RECRUITED_SPEED = 0.42D;
    public static final ResourceLocation HUNT_ADVANCEMENT =
            new ResourceLocation(Usless_mobs.MODID, "wilds/ocelot_hunt");

    private static final double GUARD_RADIUS = 10.0D;
    private static final double CREEPER_WARN_RADIUS = 14.0D;
    private static final int POUNCE_COOLDOWN = 60;
    private static final int WARN_COOLDOWN = 200;
    private static final int REGEN_DELAY = 200;

    private OcelotCompanion() {
    }

    public static boolean isOwnedBy(Entity entity, UUID playerId) {
        return entity instanceof LivingOcelotEntity ocelot && playerId.equals(ocelot.getOwnerId());
    }

    // ------------------------------------------------------------------ recruiting, healing, stay

    /** Right-click on an ocelot (wild vanilla or Living) with fish, crystal or an empty hand. */
    public static void interact(PlayerInteractEvent.EntityInteract event, ServerLevel level, ServerPlayer player, Ocelot ocelot) {
        ItemStack stack = event.getItemStack();
        boolean crystal = EditionRegister.is(stack, ModItems.NATURE_CRYSTAL);
        boolean fish = stack.is(Items.COD) || stack.is(Items.SALMON);
        UUID owner = ocelot instanceof LivingOcelotEntity living ? living.getOwnerId() : null;
        if (owner == null && ocelot.getPersistentData().hasUUID(OWNER_KEY)) {
            owner = ocelot.getPersistentData().getUUID(OWNER_KEY);
        }

        if (owner != null && !owner.equals(player.getUUID())) {
            if (fish || crystal) {
                // already hunts with another player: no takeover, and the fish is not eaten by the vanilla taming
                player.displayClientMessage(Component.translatable("entity.usless_mobs.raid_ocelot.taken")
                        .withStyle(ChatFormatting.GRAY), true);
                consume(event, InteractionResult.FAIL);
            }
            return;
        }

        if (owner != null && ocelot instanceof LivingOcelotEntity companion) {
            if (stack.isEmpty() && player.isShiftKeyDown()) {
                toggleStay(companion, player);
                consume(event, InteractionResult.SUCCESS);
            } else if (fish && companion.getHealth() < companion.getMaxHealth()) {
                companion.heal(stack.is(Items.SALMON) ? 6.0F : 4.0F);
                if (!player.getAbilities().instabuild) {
                    stack.shrink(1);
                }
                level.sendParticles(ParticleTypes.HEART, companion.getX(), companion.getY(0.8D), companion.getZ(),
                        3, 0.25D, 0.2D, 0.25D, 0.02D);
                level.playSound(null, companion.blockPosition(), ModSounds.LIVING_OCELOT_PURR.get(), SoundSource.NEUTRAL, 0.8F, 1.1F);
                consume(event, InteractionResult.SUCCESS);
            }
            // fish at full health: vanilla handles it (breeding), crystal: nothing to do
            return;
        }

        if (!fish && !crystal) {
            return;
        }
        int trust = ocelot.getPersistentData().getInt(TRUST_KEY) + 1;
        if (!player.getAbilities().instabuild && !crystal) {
            stack.shrink(1);
        }
        if (!crystal && trust < FISH_TO_RECRUIT) {
            ocelot.getPersistentData().putInt(TRUST_KEY, trust);
            level.sendParticles(ParticleTypes.SMOKE, ocelot.getX(), ocelot.getY(0.8D), ocelot.getZ(),
                    5, 0.25D, 0.2D, 0.25D, 0.01D);
            level.playSound(null, ocelot.blockPosition(), ModSounds.LIVING_OCELOT_AMBIENT.get(), SoundSource.NEUTRAL, 0.7F, 1.2F);
            player.displayClientMessage(Component.translatable("entity.usless_mobs.raid_ocelot.trust",
                    trust, FISH_TO_RECRUIT).withStyle(ChatFormatting.GRAY), true);
            consume(event, InteractionResult.SUCCESS);
            return;
        }
        recruit(level, player, ocelot);
        consume(event, InteractionResult.SUCCESS);
    }

    private static void consume(PlayerInteractEvent.EntityInteract event, InteractionResult result) {
        event.setCancellationResult(result);
        event.setCanceled(true);
    }

    private static void recruit(ServerLevel level, ServerPlayer player, Ocelot wild) {
        Ocelot ocelot = LivingMobReworkHandler.becomeLivingOcelot(wild);
        ocelot.getPersistentData().remove(TRUST_KEY);
        ocelot.getPersistentData().putUUID(OWNER_KEY, player.getUUID());
        ocelot.setPersistenceRequired();
        ocelot.setCustomName(Component.translatable("entity.usless_mobs.raid_ocelot"));
        if (ocelot.getAttribute(Attributes.MOVEMENT_SPEED) != null) {
            ocelot.getAttribute(Attributes.MOVEMENT_SPEED).setBaseValue(RECRUITED_SPEED);
        }
        if (ocelot.getAttribute(Attributes.MAX_HEALTH) != null) {
            ocelot.getAttribute(Attributes.MAX_HEALTH).setBaseValue(LivingOcelotEntity.RECRUITED_MAX_HEALTH);
            ocelot.setHealth(ocelot.getMaxHealth());
        }
        level.sendParticles(ParticleTypes.HEART, ocelot.getX(), ocelot.getY(0.7D), ocelot.getZ(),
                8, 0.3D, 0.25D, 0.3D, 0.02D);
        level.playSound(null, ocelot.blockPosition(), ModSounds.LIVING_OCELOT_PURR.get(), SoundSource.NEUTRAL, 1.0F, 1.0F);
        player.displayClientMessage(Component.translatable("entity.usless_mobs.raid_ocelot.recruited")
                .withStyle(ChatFormatting.GREEN), true);
        CoreAdvancements.grant(player, CoreAdvancements.RECRUIT_OCELOT);
    }

    private static void toggleStay(LivingOcelotEntity ocelot, Player owner) {
        boolean stay = !ocelot.getPersistentData().getBoolean(STAY_KEY);
        ocelot.getPersistentData().putBoolean(STAY_KEY, stay);
        ocelot.getNavigation().stop();
        ocelot.setTarget(null);
        owner.displayClientMessage(Component.translatable(stay
                ? "entity.usless_mobs.raid_ocelot.stay" : "entity.usless_mobs.raid_ocelot.follow")
                .withStyle(ChatFormatting.GOLD), true);
    }

    // ------------------------------------------------------------------ every tick

    public static void tick(LivingOcelotEntity ocelot, ServerLevel level) {
        UUID ownerId = ocelot.getOwnerId();
        if (ownerId == null) {
            return;
        }
        long now = level.getGameTime();
        // slow regeneration out of combat (a wolf needs meat, the ocelot licks its wounds)
        if (now % 40L == 0L && ocelot.getHealth() < ocelot.getMaxHealth()
                && now - ocelot.getPersistentData().getLong(LAST_COMBAT_KEY) > REGEN_DELAY) {
            ocelot.heal(1.0F);
        }
        Player owner = level.getPlayerByUUID(ownerId);
        if (owner == null || !owner.isAlive() || owner.isSpectator()) {
            return;
        }
        boolean stay = ocelot.getPersistentData().getBoolean(STAY_KEY);
        double distSq = ocelot.distanceToSqr(owner);

        if (!stay && distSq > 28.0D * 28.0D) {
            if (canTeleportTo(level, owner)) {
                ocelot.setTarget(null);
                ocelot.getNavigation().stop();
                ocelot.teleportTo(owner.getX(), owner.getY(), owner.getZ());
            }
            return;
        }

        if (now % 20L == 0L && distSq < 24.0D * 24.0D) {
            warnOfCreepers(ocelot, owner, level, now);
        }

        // badly hurt: break off and stay close to the owner until it has recovered a bit
        boolean retreat = ocelot.getPersistentData().getBoolean(RETREAT_KEY);
        if (!retreat && ocelot.getHealth() < ocelot.getMaxHealth() * 0.3F) {
            ocelot.getPersistentData().putBoolean(RETREAT_KEY, true);
            ocelot.setTarget(null);
            retreat = true;
        } else if (retreat && ocelot.getHealth() >= ocelot.getMaxHealth() * 0.6F) {
            ocelot.getPersistentData().remove(RETREAT_KEY);
            retreat = false;
        }

        LivingEntity target = ocelot.getTarget();
        if (target != null && (!target.isAlive() || target instanceof Creeper || target == owner)) {
            ocelot.setTarget(null);
            target = null;
        }
        if (target == null && !retreat && now % 5L == 0L) {
            target = pickTarget(level, owner, ocelot, now, stay);
            if (target != null) {
                ocelot.setTarget(target);
            }
        }

        if (target != null && !retreat) {
            ocelot.getPersistentData().putLong(LAST_COMBAT_KEY, now);
            tryPounce(ocelot, target, now);
        } else if (!stay && distSq > 8.0D * 8.0D && now % 10L == 0L) {
            ocelot.getNavigation().moveTo(owner, retreat ? 1.5D : 1.35D);
        }
    }

    private static boolean canTeleportTo(ServerLevel level, Player owner) {
        BlockPos feet = owner.blockPosition();
        return owner.onGround() && !owner.isInWater() && !owner.isInLava()
                && level.getFluidState(feet).isEmpty()
                && level.noCollision(owner.getBoundingBox());
    }

    /** Marked prey first, then monsters going for the owner, then hostile monsters near the owner. */
    public static LivingEntity pickTarget(ServerLevel level, Player owner, LivingOcelotEntity ocelot, long now, boolean stay) {
        UUID ownerId = owner.getUUID();
        // a following ocelot guards its owner; one ordered to stay guards its own spot
        LivingEntity center = stay ? ocelot : owner;
        return level.getEntitiesOfClass(Monster.class, center.getBoundingBox().inflate(stay ? 8.0D : GUARD_RADIUS),
                        monster -> stay ? isValidPrey(monster, ocelot, ocelot) && ocelot.hasLineOfSight(monster)
                                : isValidPrey(monster, owner, ocelot))
                .stream()
                .min(Comparator.comparingDouble((Monster monster) -> {
                    double score = center.distanceToSqr(monster);
                    if (isMarkedBy(monster, ownerId, now)) {
                        score -= 1000.0D;
                    }
                    if (monster.getTarget() == owner) {
                        score -= 500.0D;
                    }
                    return score;
                }))
                .orElse(null);
    }

    public static boolean isValidPrey(Monster monster, LivingEntity owner, LivingOcelotEntity ocelot) {
        if (!monster.isAlive() || monster instanceof Creeper || monster.isInvisible()) {
            return false;
        }
        // Endermen, zombified piglins, spiders by day ...: only when they already go for the owner or the ocelot
        boolean hostileNow = monster.getTarget() == owner || monster.getTarget() == ocelot
                || isMarkedBy(monster, owner.getUUID(), owner.level().getGameTime());
        if (monster instanceof NeutralMob && !hostileNow) {
            return false;
        }
        return hostileNow || monster.hasLineOfSight(owner);
    }

    private static boolean isMarkedBy(Monster monster, UUID ownerId, long now) {
        return monster.getPersistentData().hasUUID(MARK_OWNER_KEY)
                && monster.getPersistentData().getUUID(MARK_OWNER_KEY).equals(ownerId)
                && monster.getPersistentData().getLong(MARK_UNTIL_KEY) > now;
    }

    /** A leap at prey a few blocks away; the bite itself is the ocelot's normal pounce attack on contact. */
    private static void tryPounce(LivingOcelotEntity ocelot, LivingEntity target, long now) {
        if (ocelot.getPersistentData().getLong(NEXT_POUNCE_KEY) > now || !ocelot.onGround()) {
            return;
        }
        double distSq = ocelot.distanceToSqr(target);
        if (distSq < 2.5D * 2.5D || distSq > 5.0D * 5.0D || !ocelot.hasLineOfSight(target)) {
            return;
        }
        Vec3 dir = target.position().subtract(ocelot.position()).multiply(1.0D, 0.0D, 1.0D).normalize();
        ocelot.setDeltaMovement(dir.x * 0.75D, 0.42D, dir.z * 0.75D);
        ocelot.hasImpulse = true;
        ocelot.getPersistentData().putLong(NEXT_POUNCE_KEY, now + POUNCE_COOLDOWN);
        ocelot.level().playSound(null, ocelot.blockPosition(), ModSounds.LIVING_OCELOT_POUNCE.get(),
                SoundSource.NEUTRAL, 0.6F, 1.15F);
    }

    /** The ocelot is the creeper scout: a hiss, glowing creepers and a short warning for its owner. */
    public static boolean warnOfCreepers(LivingOcelotEntity ocelot, Player owner, ServerLevel level, long now) {
        if (ocelot.getPersistentData().getLong(NEXT_WARN_KEY) > now) {
            return false;
        }
        var creepers = level.getEntitiesOfClass(Creeper.class, owner.getBoundingBox().inflate(CREEPER_WARN_RADIUS),
                Creeper::isAlive);
        if (creepers.isEmpty()) {
            return false;
        }
        for (Creeper creeper : creepers) {
            creeper.addEffect(new MobEffectInstance(MobEffects.GLOWING, 100, 0));
        }
        Creeper nearest = creepers.stream().min(Comparator.comparingDouble(owner::distanceToSqr)).get();
        ocelot.getLookControl().setLookAt(nearest, 30.0F, 30.0F);
        level.playSound(null, ocelot.blockPosition(), SoundEvents.CAT_HISS, SoundSource.NEUTRAL, 1.0F, 1.1F);
        owner.displayClientMessage(Component.translatable("entity.usless_mobs.raid_ocelot.creeper")
                .withStyle(ChatFormatting.YELLOW), true);
        ocelot.getPersistentData().putLong(NEXT_WARN_KEY, now + WARN_COOLDOWN);
        return true;
    }

    // ------------------------------------------------------------------ marks, kills, friendly fire

    /** A monster the owner hits, or that hits the owner, is marked as prey for a while. */
    public static void markTarget(ServerLevel level, Player owner, Monster monster) {
        boolean hasBoundOcelot = !level.getEntitiesOfClass(LivingOcelotEntity.class, owner.getBoundingBox().inflate(12.0D),
                ocelot -> ocelot.isAlive() && owner.getUUID().equals(ocelot.getOwnerId())).isEmpty();
        if (!hasBoundOcelot || monster instanceof Creeper) {
            return;
        }
        monster.getPersistentData().putUUID(MARK_OWNER_KEY, owner.getUUID());
        monster.getPersistentData().putLong(MARK_UNTIL_KEY, level.getGameTime() + 120L);
        monster.addEffect(new MobEffectInstance(MobEffects.GLOWING, 50, 0));
        level.sendParticles(ParticleTypes.CRIT, monster.getX(), monster.getY(0.75D), monster.getZ(),
                5, 0.2D, 0.25D, 0.2D, 0.02D);
    }

    /** Called from LivingHurtEvent: credit the owner and let the ocelot fight back. */
    public static void onHurt(LivingEntity hurt, Entity source, ServerLevel level) {
        if (source instanceof LivingOcelotEntity ocelot && ocelot.getOwnerId() != null) {
            // kills by the companion count as the owner's: experience and player-only drops
            Player owner = level.getPlayerByUUID(ocelot.getOwnerId());
            if (owner != null) {
                creditOwner(hurt, owner);
            }
            ocelot.getPersistentData().putLong(LAST_COMBAT_KEY, level.getGameTime());
        }
        if (hurt instanceof LivingOcelotEntity ocelot && ocelot.getOwnerId() != null) {
            ocelot.getPersistentData().putLong(LAST_COMBAT_KEY, level.getGameTime());
            if (source instanceof Monster monster && !(monster instanceof Creeper)
                    && !ocelot.getPersistentData().getBoolean(RETREAT_KEY)) {
                ocelot.setTarget(monster);
            }
        }
    }

    /** Damage by the companion counts as the owner's: experience and player-only drops on a kill. */
    public static void creditOwner(LivingEntity hurt, Player owner) {
        if (hurt != owner) {
            hurt.setLastHurtByPlayer(owner);
        }
    }

    /** No friendly fire: the owner's sweeps and arrows pass the ocelot unless the owner sneaks. */
    @SubscribeEvent
    public static void onAttack(LivingAttackEvent event) {
        if (!(event.getEntity() instanceof LivingOcelotEntity ocelot) || ocelot.getOwnerId() == null) {
            return;
        }
        if (event.getSource().getEntity() instanceof Player player && player.getUUID().equals(ocelot.getOwnerId())
                && !player.isShiftKeyDown()) {
            event.setCanceled(true);
        }
    }

    @SubscribeEvent
    public static void onDeath(LivingDeathEvent event) {
        if (!(event.getSource().getEntity() instanceof LivingOcelotEntity ocelot) || ocelot.getOwnerId() == null
                || !(event.getEntity() instanceof Monster) || !(ocelot.level() instanceof ServerLevel level)) {
            return;
        }
        if (level.getPlayerByUUID(ocelot.getOwnerId()) instanceof ServerPlayer owner
                && !(owner instanceof net.minecraftforge.common.util.FakePlayer)) {
            Advancement advancement = level.getServer().getAdvancements().getAdvancement(HUNT_ADVANCEMENT);
            if (advancement != null) {
                owner.getAdvancements().award(advancement, "hunt");
            }
        }
    }
}
