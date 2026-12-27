package com.Momik.usless_mobs.armor;

import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.registry.EditionRegister;
import com.Momik.usless_mobs.registry.ModItems;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.damagesource.DamageTypes;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraftforge.event.entity.living.LivingHurtEvent;
import net.minecraftforge.event.entity.player.PlayerEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/**
 * What a full set does by itself, without a potion effect on the wearer: a special strike on every fifth melee hit
 * and faster digging for the sets that used to give Haste.
 */
@Mod.EventBusSubscriber(modid = Usless_mobs.MODID)
public final class ArmorSetHandler {
    private static final String HITS_KEY = "UslessMobs_ArmorStrikeHits";
    /** Every n-th melee hit is the special strike. */
    public static final int STRIKE_EVERY = 5;

    private ArmorSetHandler() {
    }

    @SubscribeEvent
    public static void onHit(LivingHurtEvent event) {
        if (!(event.getSource().getEntity() instanceof Player attacker) || attacker.level().isClientSide
                || !event.getSource().is(DamageTypes.PLAYER_ATTACK)) {
            return;
        }
        ArmorSet set = ArmorSet.worn(attacker);
        if (set == null) {
            return;
        }
        if (set == ArmorSet.VOID && ArmorAbilities.consumeAmbush(attacker)) {
            event.setAmount(event.getAmount() * ArmorAbilities.AMBUSH_FACTOR);
        }
        int hits = attacker.getPersistentData().getInt(HITS_KEY) + 1;
        attacker.getPersistentData().putInt(HITS_KEY, hits % STRIKE_EVERY);
        if (hits >= STRIKE_EVERY) {
            strike(set, attacker, event.getEntity(), event);
        }
    }

    private static void strike(ArmorSet set, Player attacker, LivingEntity target, LivingHurtEvent event) {
        ServerLevel level = (ServerLevel) attacker.level();
        double y = target.getY(0.6D);
        switch (set) {
            case VOID -> {
                event.setAmount(event.getAmount() + 4.0F);
                target.addEffect(new MobEffectInstance(MobEffects.WITHER, 80, 1, false, false, true));
                level.sendParticles(ParticleTypes.REVERSE_PORTAL, target.getX(), y, target.getZ(), 16, 0.3D, 0.35D, 0.3D, 0.05D);
            }
            case CELESTIAL -> {
                event.setAmount(event.getAmount() + 3.0F);
                for (LivingEntity near : ArmorAbilities.enemies(attacker, target.getBoundingBox().inflate(3.0D))) {
                    if (near != target) {
                        near.hurt(level.damageSources().indirectMagic(attacker, attacker), 4.0F);
                    }
                }
                level.sendParticles(ParticleTypes.END_ROD, target.getX(), y, target.getZ(), 14, 0.3D, 0.35D, 0.3D, 0.12D);
            }
            case LIVING -> {
                event.setAmount(event.getAmount() + 2.0F);
                target.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 30, 5, false, false, true));
                attacker.heal(2.0F);
                level.sendParticles(ParticleTypes.COMPOSTER, target.getX(), y, target.getZ(), 12, 0.3D, 0.35D, 0.3D, 0.03D);
            }
            case BALANCE -> {
                event.setAmount(event.getAmount() + 3.0F);
                attacker.heal(1.0F);
                level.sendParticles(ParticleTypes.WAX_ON, target.getX(), y, target.getZ(), 10, 0.3D, 0.35D, 0.3D, 0.03D);
            }
            case SLIME -> {
                event.setAmount(event.getAmount() + 2.0F);
                ArmorAbilities.push(attacker, target, 0.9D, 0.3D);
                level.sendParticles(ParticleTypes.ITEM_SLIME, target.getX(), y, target.getZ(), 12, 0.3D, 0.35D, 0.3D, 0.03D);
            }
        }
    }

    @SubscribeEvent
    public static void onBreakSpeed(PlayerEvent.BreakSpeed event) {
        float bonus = diggingBonus(event.getEntity());
        if (bonus > 0.0F) {
            event.setNewSpeed(event.getNewSpeed() * (1.0F + bonus));
        }
    }

    /** Extra digging speed of the worn armour (0.4 = 40 % faster, like Haste II). */
    public static float diggingBonus(Player player) {
        ArmorSet set = ArmorSet.worn(player);
        if (set == ArmorSet.VOID || set == ArmorSet.BALANCE) {
            return 0.4F;
        }
        boolean cave = EditionRegister.is(player.getItemBySlot(EquipmentSlot.LEGS), ModItems.CORRUPTED_CRYSTAL_LEGGINGS)
                && isUnderground(player);
        boolean reactor = EditionRegister.is(player.getItemBySlot(EquipmentSlot.CHEST), ModItems.SCHLEIMREAKTOR_BRUSTPANZER);
        if (cave) {
            return reactor ? 0.4F : 0.2F;
        }
        return set == ArmorSet.SLIME ? 0.2F : 0.0F;
    }

    public static boolean isUnderground(Player player) {
        return player.blockPosition().getY() <= 48 || !player.level().canSeeSky(player.blockPosition());
    }
}
