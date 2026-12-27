package com.Momik.usless_mobs.armor;

import com.Momik.usless_mobs.effect.GuardCooldown;
import com.Momik.usless_mobs.item.TruePathArmorItem;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.monster.Enemy;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.event.ForgeEventFactory;

/**
 * The active ability of each full armour set, one key for all of them. Runs on the server only. The cooldown counts
 * world time ({@link GuardCooldown}) and is shown as the item cooldown of the chestplate, which the game already
 * sends to the client.
 */
public final class ArmorAbilities {
    private static final String COOLDOWN_KEY = "UslessMobs_ArmorAbility_";
    /** World time until which the next hit after a Void Step is stronger. */
    private static final String AMBUSH_KEY = "UslessMobs_VoidAmbush";
    /** World time of the leap and the set that leapt; the landing strikes the ground once. */
    private static final String LEAP_KEY = "UslessMobs_ArmorLeap";
    private static final String LEAP_SET_KEY = "UslessMobs_ArmorLeapSet";
    private static final int LEAP_LONGEST = 200;

    private static final double STEP_RANGE = 10.0D;
    private static final double STEP_SHORTEST = 2.0D;
    /** A Void Step needs ground this close below, so it never drops its user into a ravine. */
    private static final int STEP_GROUND = 6;
    public static final float AMBUSH_FACTOR = 1.5F;

    private ArmorAbilities() {
    }

    /** Uses the ability of the worn set. Returns true when it really happened (and the cooldown started). */
    public static boolean use(ServerPlayer player) {
        ArmorSet set = ArmorSet.worn(player);
        if (set == null || player.isSpectator() || !player.isAlive()
                || !GuardCooldown.isReady(player, COOLDOWN_KEY + set.name())) {
            return false;
        }
        ItemStack helmet = player.getItemBySlot(EquipmentSlot.HEAD);
        if (helmet.getItem() instanceof TruePathArmorItem armor && !armor.claimOrValidatePath(player)) {
            player.displayClientMessage(Component.translatable("ability.usless_mobs.other_path"), true);
            return false;
        }
        boolean used = switch (set) {
            case VOID -> voidStep(player);
            case CELESTIAL -> leap(player, set, 1.25D, 0.85D);
            case LIVING -> rootGrasp(player);
            case BALANCE -> balanceStrike(player);
            case SLIME -> leap(player, set, 0.45D, 1.05D);
        };
        if (used) {
            GuardCooldown.start(player, COOLDOWN_KEY + set.name(), set.cooldownTicks(player));
            showCooldown(player, set, set.cooldownTicks(player));
        }
        return used;
    }

    /** The item cooldown is lost when the player leaves; the ability's own cooldown is not. */
    public static void restoreCooldownDisplay(ServerPlayer player) {
        ArmorSet set = ArmorSet.worn(player);
        if (set != null) {
            int left = GuardCooldown.remaining(player, COOLDOWN_KEY + set.name());
            if (left > 0) {
                showCooldown(player, set, left);
            }
        }
    }

    private static void showCooldown(ServerPlayer player, ArmorSet set, int ticks) {
        player.getCooldowns().addCooldown(player.getItemBySlot(EquipmentSlot.CHEST).getItem(), ticks);
    }

    // ---- Void: short step through everything in the way of the eye -----------------------------------------------

    private static boolean voidStep(ServerPlayer player) {
        ServerLevel level = player.serverLevel();
        Vec3 from = player.position();
        Vec3 look = player.getLookAngle();
        Vec3 target = stepTarget(player, look);
        if (target != null) {
            var event = ForgeEventFactory.onEnderTeleport(player, target.x, target.y, target.z);
            target = event.isCanceled() ? null : event.getTarget();
        }
        if (target == null) {
            player.displayClientMessage(Component.translatable("ability.usless_mobs.void.blocked"), true);
            return false;
        }
        double centre = player.getBbHeight() * 0.5D;
        burst(level, ParticleTypes.REVERSE_PORTAL, from.add(0.0D, centre, 0.0D), 30, 0.35D, 0.05D);
        if (player.isPassenger()) {
            player.stopRiding();
        }
        player.teleportTo(target.x, target.y, target.z);
        player.fallDistance = 0.0F;
        Vec3 start = from.add(0.0D, centre, 0.0D);
        Vec3 end = target.add(0.0D, centre, 0.0D);
        for (LivingEntity enemy : enemies(player, new AABB(start, end).inflate(1.5D))) {
            if (enemy.getBoundingBox().inflate(1.0D).clip(start, end).isPresent()
                    || enemy.getBoundingBox().inflate(1.0D).contains(start)) {
                enemy.hurt(level.damageSources().indirectMagic(player, player), 6.0F);
            }
        }
        player.getPersistentData().putLong(AMBUSH_KEY, level.getGameTime() + 80L);
        for (ServerPlayer viewer : level.players()) {   // not for the wearer: they would fill their own view
            if (viewer != player) {
                level.sendParticles(viewer, ParticleTypes.PORTAL, false, end.x, end.y, end.z, 24, 0.4D, 0.4D, 0.4D, 0.2D);
            }
        }
        sound(level, target, SoundEvents.ENDERMAN_TELEPORT, 0.8F, 0.7F);
        return true;
    }

    /** The farthest free place with ground below it along the line of sight. */
    private static Vec3 stepTarget(ServerPlayer player, Vec3 look) {
        Vec3 eye = player.getEyePosition();
        HitResult wall = player.level().clip(new ClipContext(eye, eye.add(look.scale(STEP_RANGE)),
                ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, player));
        double reach = wall.getLocation().distanceTo(eye);
        for (double distance = reach; distance >= STEP_SHORTEST; distance -= 0.5D) {
            Vec3 feet = player.position().add(look.scale(distance));
            for (double up = 0.0D; up <= 1.0D; up += 0.5D) {
                Vec3 spot = feet.add(0.0D, up, 0.0D);
                AABB box = player.getBoundingBox().move(spot.subtract(player.position()));
                if (player.level().getWorldBorder().isWithinBounds(box) && player.level().noCollision(player, box)
                        && hasGround(player, spot)) {
                    return spot;
                }
            }
        }
        return null;
    }

    private static boolean hasGround(ServerPlayer player, Vec3 spot) {
        BlockPos pos = BlockPos.containing(spot);
        for (int down = 0; down <= STEP_GROUND; down++) {
            BlockPos below = pos.below(down);
            if (!player.level().getFluidState(below).isEmpty()) {
                return !player.level().getFluidState(below).is(net.minecraft.tags.FluidTags.LAVA);
            }
            if (!player.level().getBlockState(below).getCollisionShape(player.level(), below).isEmpty()) {
                return true;
            }
        }
        return false;
    }

    /** Uses up the stronger hit after a Void Step. */
    public static boolean consumeAmbush(Player player) {
        CompoundTag data = player.getPersistentData();
        boolean ready = data.contains(AMBUSH_KEY) && data.getLong(AMBUSH_KEY) >= player.level().getGameTime();
        data.remove(AMBUSH_KEY);
        return ready;
    }

    // ---- Celestial and Slime: leap, then strike where the player lands -------------------------------------------

    private static boolean leap(ServerPlayer player, ArmorSet set, double forward, double up) {
        ServerLevel level = player.serverLevel();
        Vec3 look = player.getLookAngle();
        Vec3 flat = new Vec3(look.x, 0.0D, look.z);
        flat = flat.lengthSqr() < 1.0E-4D ? Vec3.ZERO : flat.normalize();
        player.setDeltaMovement(flat.x * forward, up, flat.z * forward);
        player.hurtMarked = true;
        player.fallDistance = 0.0F;
        player.getPersistentData().putLong(LEAP_KEY, level.getGameTime());
        player.getPersistentData().putString(LEAP_SET_KEY, set.name());
        if (set == ArmorSet.CELESTIAL) {
            burst(level, ParticleTypes.END_ROD, player.position(), 14, 0.35D, 0.06D);
            sound(level, player.position(), SoundEvents.AMETHYST_BLOCK_CHIME, 1.0F, 1.5F);
            sound(level, player.position(), SoundEvents.ENDER_DRAGON_FLAP, 0.5F, 1.4F);
        } else {
            burst(level, ParticleTypes.ITEM_SLIME, player.position(), 18, 0.5D, 0.05D);
            sound(level, player.position(), SoundEvents.SLIME_JUMP, 1.0F, 0.7F);
        }
        return true;
    }

    public static boolean isLeaping(Player player) {
        return player.getPersistentData().contains(LEAP_KEY);
    }

    /** Every tick of a leaping player: no fall damage, and one strike on landing. */
    public static void tickLeap(ServerPlayer player) {
        CompoundTag data = player.getPersistentData();
        long age = player.level().getGameTime() - data.getLong(LEAP_KEY);
        player.fallDistance = 0.0F;
        boolean soft = player.isInWaterOrBubble() || player.getAbilities().flying || player.isFallFlying() || player.isPassenger();
        if (age >= 0 && age < LEAP_LONGEST && !soft && (age < 4 || !player.onGround())) {
            return;
        }
        boolean slime = ArmorSet.SLIME.name().equals(data.getString(LEAP_SET_KEY));
        data.remove(LEAP_KEY);
        data.remove(LEAP_SET_KEY);
        if (soft || !player.onGround()) {
            return;
        }
        ServerLevel level = player.serverLevel();
        double radius = slime ? 5.0D : 4.0D;
        for (LivingEntity enemy : enemies(player, player.getBoundingBox().inflate(radius, 1.5D, radius))) {
            if (enemy.distanceTo(player) <= radius + enemy.getBbWidth()) {
                enemy.hurt(level.damageSources().indirectMagic(player, player), slime ? 7.0F : 8.0F);
                push(player, enemy, slime ? 1.1D : 0.6D, slime ? 0.45D : 0.3D);
            }
        }
        if (slime) {
            ring(level, ParticleTypes.ITEM_SLIME, player.position(), radius * 0.7D, 28);
            ring(level, ParticleTypes.FALLING_HONEY, player.position().add(0.0D, 0.4D, 0.0D), radius * 0.45D, 14);
            sound(level, player.position(), SoundEvents.SLIME_ATTACK, 1.2F, 0.5F);
        } else {
            ring(level, ParticleTypes.END_ROD, player.position(), radius * 0.7D, 28);
            sound(level, player.position(), SoundEvents.FIREWORK_ROCKET_BLAST, 1.0F, 1.3F);
        }
    }

    // ---- Living: roots hold everyone nearby and feed the wearer ---------------------------------------------------

    private static boolean rootGrasp(ServerPlayer player) {
        ServerLevel level = player.serverLevel();
        int held = 0;
        for (LivingEntity enemy : enemies(player, player.getBoundingBox().inflate(6.0D, 3.0D, 6.0D))) {
            enemy.hurt(level.damageSources().indirectMagic(player, player), 4.0F);
            enemy.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 50, 6, false, false, false));
            enemy.setDeltaMovement(0.0D, Math.min(0.0D, enemy.getDeltaMovement().y), 0.0D);
            enemy.hurtMarked = true;
            level.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, Blocks.MANGROVE_ROOTS.defaultBlockState()),
                    enemy.getX(), enemy.getY(0.25D), enemy.getZ(), 18, enemy.getBbWidth() * 0.4D, 0.3D, enemy.getBbWidth() * 0.4D, 0.02D);
            held++;
        }
        player.heal(2.0F + Math.min(8.0F, held * 2.0F));
        ring(level, new BlockParticleOption(ParticleTypes.BLOCK, Blocks.MOSS_BLOCK.defaultBlockState()), player.position(), 3.0D, 40);
        ring(level, ParticleTypes.COMPOSTER, player.position(), 1.2D, 12);
        sound(level, player.position(), SoundEvents.ROOTED_DIRT_BREAK, 1.4F, 0.6F);
        sound(level, player.position(), SoundEvents.AZALEA_LEAVES_PLACE, 1.2F, 0.7F);
        return true;
    }

    // ---- Balance: gives where something is missing, strikes where nothing is missing ------------------------------

    private static boolean balanceStrike(ServerPlayer player) {
        ServerLevel level = player.serverLevel();
        if (player.getHealth() < player.getMaxHealth() * 0.5F) {
            player.heal(10.0F);
            burst(level, ParticleTypes.WAX_ON, player.position().add(0.0D, 0.4D, 0.0D), 14, 0.45D, 0.02D);
            sound(level, player.position(), SoundEvents.AMETHYST_BLOCK_CHIME, 1.0F, 0.8F);
            sound(level, player.position(), SoundEvents.BEACON_POWER_SELECT, 0.4F, 1.6F);
            return true;
        }
        for (LivingEntity enemy : enemies(player, player.getBoundingBox().inflate(5.0D, 2.0D, 5.0D))) {
            enemy.hurt(level.damageSources().indirectMagic(player, player), 9.0F);
            push(player, enemy, 0.8D, 0.35D);
        }
        ring(level, ParticleTypes.CRIT, player.position(), 2.5D, 30);
        ring(level, ParticleTypes.SMOKE, player.position(), 3.2D, 20);
        sound(level, player.position(), SoundEvents.ANVIL_LAND, 0.4F, 1.5F);
        sound(level, player.position(), SoundEvents.PLAYER_ATTACK_SWEEP, 1.0F, 0.6F);
        return true;
    }

    // ---- shared ------------------------------------------------------------------------------------------------

    /** Monsters and whatever hunts the player; never other players, pets or cattle. */
    static List<LivingEntity> enemies(Player player, AABB area) {
        return player.level().getEntitiesOfClass(LivingEntity.class, area, target -> target != player && target.isAlive()
                && (target instanceof Enemy || target instanceof Mob mob && mob.getTarget() == player)
                && !target.isAlliedTo(player));
    }

    static void push(Player player, LivingEntity target, double strength, double up) {
        double resist = 1.0D - Mth.clamp(target.getAttributeValue(net.minecraft.world.entity.ai.attributes.Attributes.KNOCKBACK_RESISTANCE), 0.0D, 1.0D);
        Vec3 away = target.position().subtract(player.position()).multiply(1.0D, 0.0D, 1.0D);
        away = away.lengthSqr() < 1.0E-4D ? new Vec3(0.0D, 0.0D, 1.0D) : away.normalize();
        target.push(away.x * strength * resist, up * resist, away.z * strength * resist);
        target.hurtMarked = true;
    }

    private static void burst(ServerLevel level, ParticleOptions particle, Vec3 at, int count, double spread, double speed) {
        level.sendParticles(particle, at.x, at.y, at.z, count, spread, spread, spread, speed);
    }

    /** A ring just above the ground, so nothing hides the view of the wearer. */
    private static void ring(ServerLevel level, ParticleOptions particle, Vec3 at, double radius, int count) {
        for (int i = 0; i < count; i++) {
            double angle = i * Math.PI * 2.0D / count;
            level.sendParticles(particle, at.x + Math.cos(angle) * radius, at.y + 0.15D, at.z + Math.sin(angle) * radius,
                    1, 0.05D, 0.05D, 0.05D, 0.02D);
        }
    }

    private static void sound(ServerLevel level, Vec3 at, SoundEvent sound, float volume, float pitch) {
        level.playSound(null, at.x, at.y, at.z, sound, SoundSource.PLAYERS, volume, pitch);
    }
}
