package com.Momik.usless_mobs.client.weapon;

import com.Momik.usless_mobs.item.weapon.UmrWeapon;
import com.Momik.usless_mobs.item.weapon.WeaponFx;
import com.Momik.usless_mobs.item.weapon.WeaponFxOptions;
import com.Momik.usless_mobs.item.weapon.WeaponKind;
import com.Momik.usless_mobs.Usless_mobs;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.registries.ForgeRegistries;
import net.mysith.registry.ModParticles;

/**
 * Client-side weapon effects for every player in view: the coloured swing trail (crescents along the arc of the
 * cut, plus glints), a soft swing sound, and a few glints rising from a held weapon. Purely visual: nothing here
 * touches the game state, so the swing of other players looks the same on every client.
 */
@Mod.EventBusSubscriber(modid = Usless_mobs.MODID, value = Dist.CLIENT, bus = Mod.EventBusSubscriber.Bus.FORGE)
public final class WeaponFxClient {
    private WeaponFxClient() {
    }

    @SubscribeEvent
    public static void onClientTick(TickEvent.ClientTickEvent event) {
        if (event.phase != TickEvent.Phase.END) return;
        Minecraft mc = Minecraft.getInstance();
        ClientLevel level = mc.level;
        if (level == null || mc.player == null || mc.isPaused()) return;
        for (Player player : level.players()) {
            if (player.distanceToSqr(mc.player) > 48 * 48 || player.isInvisible()) continue;
            ItemStack stack = player.getMainHandItem();
            if (stack.getItem() instanceof UmrWeapon weapon) {
                WeaponKind kind = weapon.weaponKind();
                WeaponFx fx = weapon.weaponFx(stack);
                // the trail appears when the blade reaches the cut (swing time 2 of 6, the hand animation strikes
                // at about half the swing), not while it is still winding up;
                // not while mining: a block in reach means the swing is a dig, not a cut
                if (player.swinging && player.swingTime == 2 && player.swingingArm == InteractionHand.MAIN_HAND
                        && player.pick(player.isCreative() ? 5.0D : 4.5D, 1F, false).getType() != HitResult.Type.BLOCK) {
                    trail(level, player, kind, fx);
                }
                boolean firstPerson = player == mc.player && mc.options.getCameraType() == CameraType.FIRST_PERSON;
                if (!firstPerson && player.tickCount % 5 == 0) heldGlint(level, player, kind, fx);
                if (isSithScythe(stack) && player.tickCount % 3 == 0) bloodDrip(level, player, firstPerson);
            }
            WeaponArmorFx.tick(mc, level, player);
        }
    }

    /** Crescents along the arc of the cut, in front of the eyes, turned to the cut's angle. */
    static void trail(ClientLevel level, Player player, WeaponKind kind, WeaponFx fx) {
        RandomSource random = level.getRandom();
        boolean left = player.getMainArm() == HumanoidArm.LEFT;
        int side = left ? -1 : 1;
        Vec3 eye = player.getEyePosition();
        Vec3 look = player.getViewVector(1F);
        Vec3 flat = new Vec3(look.x, 0, look.z);
        if (flat.lengthSqr() < 1e-4) flat = Vec3.directionFromRotation(0, player.getYRot());
        flat = flat.normalize();
        Vec3 rightV = new Vec3(-flat.z, 0, flat.x);            // screen right
        Vec3 up = rightV.cross(look).normalize().scale(-1);      // screen up (perpendicular to the view)
        if (up.y < 0) up = up.scale(-1);
        // one crescent across the cut, turned to its angle, and a fainter one just behind it (the after-image)
        float roll = side * kind.trailRoll;
        double depth = kind.reach;
        Vec3 centre = eye.add(look.scale(depth)).add(up.scale(-0.12D));
        // half-extent of the quad (a particle's size is measured from its centre)
        float size = switch (kind) {
            case BLADE -> 0.55F;
            case AXE -> 0.6F;
            case GREATSWORD, GREATAXE -> 0.75F;
            case SCYTHE -> 1.0F;
        };
        // the sprite reveals its crescent left to right: mirrored for a right-handed cut (upper right to lower left)
        level.addParticle(new WeaponFxOptions(ModParticles.WEAPON_SLASH.get(), fx.light, roll, size, !left),
                centre.x, centre.y, centre.z, look.x * 0.03D, look.y * 0.03D, look.z * 0.03D);
        if (kind == WeaponKind.SCYTHE) {
            // the reaping cut: two more crescents follow the blade's path from upper right down to the lower left,
            // so the swing reads as one long sweep (Momik 2026-12-15)
            for (int k = 1; k <= 2; k++) {
                Vec3 p = centre.add(rightV.scale(-side * 0.32D * k)).add(up.scale(-0.22D * k)).add(look.scale(0.08D * k));
                level.addParticle(new WeaponFxOptions(ModParticles.WEAPON_SLASH.get(), k == 1 ? fx.light : mix(fx.light, fx.dark),
                        roll + side * 10F * k, size * (1F - 0.12F * k), !left), p.x, p.y, p.z, look.x * 0.02D, look.y * 0.02D, look.z * 0.02D);
            }
        }
        Vec3 behind = centre.add(look.scale(0.12D)).add(rightV.scale(side * 0.08D)).add(up.scale(0.06D));
        level.addParticle(new WeaponFxOptions(ModParticles.WEAPON_SLASH.get(), mix(fx.light, fx.dark), roll + side * 8F, size * 0.82F, !left),
                behind.x, behind.y, behind.z, look.x * 0.02D, look.y * 0.02D, look.z * 0.02D);
        // glints shed along the line of the cut
        double tilt = Math.toRadians(kind.trailRoll);
        int n = kind.trailCount + 2;
        for (int i = 0; i < n; i++) {
            double u = i / (double) (n - 1) - 0.5D;
            double along = u * size * 1.8D;
            Vec3 p = centre.add(rightV.scale(-side * along * Math.cos(tilt))).add(up.scale(-along * Math.sin(tilt) + 0.3D * size));
            Vec3 v = look.scale(0.02D).add(random.nextGaussian() * 0.025D, 0.01D + random.nextDouble() * 0.03D, random.nextGaussian() * 0.025D);
            level.addParticle(new WeaponFxOptions(ModParticles.WEAPON_GLINT.get(), i % 3 == 1 ? fx.dark : fx.light, 0F,
                    0.06F + random.nextFloat() * 0.05F, false), p.x, p.y, p.z, v.x, v.y, v.z);
        }
        float pitch = switch (kind) {
            case BLADE -> 1.35F;
            case GREATSWORD -> 1.0F;
            case AXE -> 1.15F;
            case GREATAXE -> 0.85F;
            case SCYTHE -> 0.9F;
        };
        level.playLocalSound(player.getX(), player.getEyeY(), player.getZ(), SoundEvents.PLAYER_ATTACK_SWEEP,
                SoundSource.PLAYERS, 0.18F, pitch + random.nextFloat() * 0.12F, false);
    }

    /** One glint near the weapon in the hand (third person), rising slowly. */
    static void heldGlint(ClientLevel level, Player player, WeaponKind kind, WeaponFx fx) {
        RandomSource random = level.getRandom();
        int side = player.getMainArm() == HumanoidArm.LEFT ? -1 : 1;
        float yaw = Mth.DEG_TO_RAD * player.yBodyRot;
        double cos = Mth.cos(yaw), sin = Mth.sin(yaw);
        // hand: 0.35 to the side, ~0.75 up; the blade reaches further up and forward
        double reach = random.nextDouble() * (kind.twoHanded ? 1.1D : 0.8D);
        double sx = -side * 0.36D, fz = 0.25D + reach * 0.45D, h = 0.7D + reach * 0.7D;
        double x = player.getX() + sx * cos - fz * sin;
        double z = player.getZ() + sx * sin + fz * cos;
        double y = player.getY() + h * (player.isCrouching() ? 0.85D : 1D);
        level.addParticle(new WeaponFxOptions(ModParticles.WEAPON_GLINT.get(), random.nextInt(3) == 0 ? fx.dark : fx.light, 0F,
                0.05F + random.nextFloat() * 0.04F, false), x, y, z, 0, 0.012D, 0);
    }

    static boolean isSithScythe(ItemStack stack) {
        ResourceLocation key = ForgeRegistries.ITEMS.getKey(stack.getItem());
        return key != null && "sith_scythe".equals(key.getPath());
    }

    /**
     * Blood running off the Sith blade: a drop falls from somewhere under the blade's cutting edge. Third person:
     * the blade stands above the head on the weapon side, leaning out; first person: the blade sits in the upper
     * right of the view, so the drops fall through the right half of the screen, well in front of the camera.
     */
    static void bloodDrip(ClientLevel level, Player player, boolean firstPerson) {
        RandomSource random = level.getRandom();
        int side = player.getMainArm() == HumanoidArm.LEFT ? -1 : 1;
        double u = random.nextDouble();
        double x, y, z;
        if (firstPerson) {
            Vec3 look = player.getViewVector(1F);
            Vec3 flat = new Vec3(look.x, 0, look.z);
            if (flat.lengthSqr() < 1e-4) flat = Vec3.directionFromRotation(0, player.getYRot());
            flat = flat.normalize();
            Vec3 rightV = new Vec3(-flat.z, 0, flat.x);
            Vec3 p = player.getEyePosition().add(look.scale(1.5D + u * 0.4D)).add(rightV.scale(side * (0.35D + u * 0.5D)))
                    .add(0, 0.35D - u * 0.15D, 0);
            x = p.x; y = p.y; z = p.z;
        } else {
            float yaw = Mth.DEG_TO_RAD * player.yBodyRot;
            double cos = Mth.cos(yaw), sin = Mth.sin(yaw);
            double sx = side * (0.35D + u * 0.55D), fz = 0.15D + u * 0.35D, h = 2.1D - u * 0.3D;
            x = player.getX() + sx * cos - fz * sin;
            z = player.getZ() + sx * sin + fz * cos;
            y = player.getY() + h * (player.isCrouching() ? 0.85D : 1D);
        }
        level.addParticle(ModParticles.WEAPON_BLOOD.get(), x, y, z, 0, -0.02D, 0);
    }

    static int mix(int a, int b) {
        int r = (((a >> 16) & 0xFF) * 2 + ((b >> 16) & 0xFF)) / 3;
        int g = (((a >> 8) & 0xFF) * 2 + ((b >> 8) & 0xFF)) / 3;
        int bl = ((a & 0xFF) * 2 + (b & 0xFF)) / 3;
        return (r << 16) | (g << 8) | bl;
    }
}
