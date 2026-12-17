package com.Momik.usless_mobs.item.weapon;

import com.Momik.usless_mobs.Usless_mobs;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.damagesource.DamageTypes;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.event.entity.living.LivingHurtEvent;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/** Hit flash of every UMR weapon in one place (melee hits only, also the scythe whirlwind). */
@Mod.EventBusSubscriber(modid = Usless_mobs.MODID, bus = Mod.EventBusSubscriber.Bus.FORGE)
public final class WeaponFxEvents {
    private WeaponFxEvents() {
    }

    @SubscribeEvent(priority = EventPriority.LOWEST, receiveCanceled = false)
    public static void onHurt(LivingHurtEvent event) {
        DamageSource source = event.getSource();
        if (!(source.getEntity() instanceof LivingEntity attacker) || source.getDirectEntity() != attacker) return;
        if (!source.is(DamageTypes.PLAYER_ATTACK) && !source.is(DamageTypes.MOB_ATTACK)) return;
        ItemStack stack = attacker.getMainHandItem();
        if (!(stack.getItem() instanceof UmrWeapon weapon) || event.getAmount() <= 0F) return;
        WeaponFxServer.impact(attacker, event.getEntity(), weapon.weaponKind(), weapon.weaponFx(stack));
    }
}
