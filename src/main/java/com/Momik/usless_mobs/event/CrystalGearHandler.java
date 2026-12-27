package com.Momik.usless_mobs.event;

import net.minecraft.world.entity.MobType;
import com.Momik.usless_mobs.effect.SlimePowerToggle;
import com.Momik.usless_mobs.effect.KingSlimeCrownEffects;
import com.Momik.usless_mobs.armor.ArmorSet;
import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.allegiance.AllegiancePath;
import com.Momik.usless_mobs.allegiance.AllegianceUtil;
import com.Momik.usless_mobs.registry.EditionRegister;
import com.Momik.usless_mobs.registry.ModItems;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.Projectile;
import net.minecraft.world.entity.projectile.ThrownTrident;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.event.entity.living.LivingHurtEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

@Mod.EventBusSubscriber(modid = Usless_mobs.MODID)
public class CrystalGearHandler {
    private CrystalGearHandler() {
    }

    @SubscribeEvent
    public static void onLivingHurt(LivingHurtEvent event) {
        if (event.getSource().getEntity() instanceof Player attacker) {
            applyWeaponEffect(attacker, event.getEntity(), attacker.getMainHandItem(), event);
        }

        if (event.getEntity() instanceof Player defender && defender.isBlocking()) {
            ItemStack shield = defender.getUseItem();
            if (isVoidShield(shield)) {
                event.setAmount(event.getAmount() * 0.82F);
            } else if (isCelestialShield(shield)) {
                event.setAmount(event.getAmount() * 0.78F);
            } else if (isBalanceShield(shield)) {
                event.setAmount(event.getAmount() * 0.70F);
            }
            if (AllegianceUtil.hasPath(defender, AllegiancePath.CELESTIAL)) {
                event.setAmount(event.getAmount() * 0.86F);
                sendParticles(defender, defender, ParticleTypes.END_ROD);
            }
        }

        if (event.getEntity() instanceof Player defender && !defender.level().isClientSide && ArmorSet.wearsKingCrown(defender)
                && !SlimePowerToggle.areEffectsDisabled(defender)
                && event.getSource().getDirectEntity() instanceof LivingEntity attacker && attacker != defender) {
            KingSlimeCrownEffects.answerHit(defender, attacker);
        }

        if (event.getEntity() instanceof Player defender && AllegianceUtil.hasPath(defender, AllegiancePath.VOID)
                && event.getSource().getDirectEntity() instanceof Projectile projectile
                && defender.getRandom().nextFloat() < 0.22F) {
            event.setAmount(0.0F);
            if (!(projectile instanceof ThrownTrident)) {
                projectile.discard(); // a thrown trident belongs to someone and falls to the ground instead
            }
            sendParticles(defender, defender, ParticleTypes.SCULK_SOUL);
        }
    }

    private static void applyWeaponEffect(Player attacker, LivingEntity target, ItemStack stack, LivingHurtEvent event) {
        if (isVoidTool(stack)) {
            target.addEffect(new MobEffectInstance(MobEffects.WITHER, 60, 0, true, true, true));
            sendParticles(attacker, target, ParticleTypes.SCULK_SOUL);
        } else if (isCelestialTool(stack)) {
            if (target.getMobType() == MobType.UNDEAD) {
                event.setAmount(event.getAmount() + 3.0F);
            }
            sendParticles(attacker, target, ParticleTypes.END_ROD);
        } else if (isBalanceTool(stack)) {
            target.addEffect(new MobEffectInstance(MobEffects.WEAKNESS, 80, 0, true, true, true));
            attacker.heal(0.5F);
            sendParticles(attacker, target, ParticleTypes.WAX_ON);
        }
    }

    private static void sendParticles(Player attacker, LivingEntity target, ParticleOptions particle) {
        if (attacker.level() instanceof ServerLevel serverLevel) {
            serverLevel.sendParticles(particle, target.getX(), target.getY(0.65D), target.getZ(),
                    6, 0.3D, 0.35D, 0.3D, 0.03D);
        }
    }

    private static boolean isVoidTool(ItemStack stack) {
        return EditionRegister.is(stack, ModItems.VOIDBOUND_AXE) || EditionRegister.is(stack, ModItems.VOIDBOUND_PICKAXE)
                || EditionRegister.is(stack, ModItems.VOIDBOUND_SHOVEL) || EditionRegister.is(stack, ModItems.VOIDBOUND_HOE);
    }

    private static boolean isCelestialTool(ItemStack stack) {
        return EditionRegister.is(stack, ModItems.CELESTIAL_AXE) || EditionRegister.is(stack, ModItems.CELESTIAL_PICKAXE)
                || EditionRegister.is(stack, ModItems.CELESTIAL_SHOVEL) || EditionRegister.is(stack, ModItems.CELESTIAL_HOE);
    }

    private static boolean isBalanceTool(ItemStack stack) {
        return EditionRegister.is(stack, ModItems.BALANCE_AXE) || EditionRegister.is(stack, ModItems.BALANCE_PICKAXE)
                || EditionRegister.is(stack, ModItems.BALANCE_SHOVEL) || EditionRegister.is(stack, ModItems.BALANCE_HOE);
    }

    private static boolean isVoidShield(ItemStack stack) {
        return EditionRegister.is(stack, ModItems.VOIDBOUND_SHIELD);
    }

    private static boolean isCelestialShield(ItemStack stack) {
        return EditionRegister.is(stack, ModItems.CELESTIAL_SHIELD);
    }

    private static boolean isBalanceShield(ItemStack stack) {
        return EditionRegister.is(stack, ModItems.BALANCE_SHIELD);
    }
}
