package com.Momik.usless_mobs.client.weapon;

import com.Momik.usless_mobs.item.ArmorOfBalanceItem;
import com.Momik.usless_mobs.item.TruePathArmorItem;
import com.Momik.usless_mobs.item.weapon.WeaponFx;
import com.Momik.usless_mobs.item.weapon.WeaponFxOptions;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.player.Player;
import net.mysith.registry.ModParticles;

/**
 * Set aura of the endgame armour (client only): a player in a full True Path or Balance set sheds a few glints in
 * the path's colours. Each path moves differently: void sparks sink and spiral inward, celestial ones orbit and
 * rise, living spores drift sideways, balance alternates light and shadow. Sparse on purpose (one every few ticks);
 * the own first-person view gets none.
 */
public final class WeaponArmorFx {
    private WeaponArmorFx() {
    }

    static void tick(Minecraft mc, ClientLevel level, Player player) {
        if (player.isInvisible()) return;
        if (player == mc.player && mc.options.getCameraType() == CameraType.FIRST_PERSON) return;
        TruePathArmorItem.Path path = TruePathArmorItem.getWornFullSetPath(player);
        boolean balance = path == null && isBalanceSet(player);
        if (path == null && !balance) return;
        if (player.tickCount % 3 != 0) return;
        RandomSource random = level.getRandom();
        double t = (player.tickCount + player.getId() * 7) * 0.12D;
        double a = t + random.nextDouble() * 0.6D;
        double r = 0.45D + random.nextDouble() * 0.15D;
        double y = player.getY() + 0.2D + random.nextDouble() * 1.5D;
        double x = player.getX() + Math.cos(a) * r, z = player.getZ() + Math.sin(a) * r;
        WeaponFx fx;
        double vx = 0, vy, vz = 0;
        if (balance) {
            fx = WeaponFx.BALANCE;
            vy = 0.008D;
        } else {
            switch (path) {
                case VOID -> { fx = WeaponFx.VOID; vx = -Math.cos(a) * 0.012D; vz = -Math.sin(a) * 0.012D; vy = -0.012D; }
                case CELESTIAL -> { fx = WeaponFx.CELESTIAL; vx = -Math.sin(a) * 0.02D; vz = Math.cos(a) * 0.02D; vy = 0.015D; }
                default -> { fx = WeaponFx.LIVING; vx = Mth.sin((float) t) * 0.015D; vz = Mth.cos((float) t * 0.7F) * 0.015D; vy = 0.004D; }
            }
        }
        boolean darkOne = balance ? (player.tickCount / 3) % 2 == 0 : random.nextInt(4) == 0;
        level.addParticle(new WeaponFxOptions(ModParticles.WEAPON_GLINT.get(), darkOne ? fx.dark : fx.light, 0F,
                0.05F + random.nextFloat() * 0.035F, false), x, y, z, vx, vy, vz);
    }

    private static boolean isBalanceSet(Player player) {
        for (EquipmentSlot slot : new EquipmentSlot[]{EquipmentSlot.HEAD, EquipmentSlot.CHEST, EquipmentSlot.LEGS, EquipmentSlot.FEET}) {
            if (!(player.getItemBySlot(slot).getItem() instanceof ArmorOfBalanceItem)) return false;
        }
        return true;
    }
}
