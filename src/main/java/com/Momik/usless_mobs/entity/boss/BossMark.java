package com.Momik.usless_mobs.entity.boss;

import com.Momik.usless_mobs.network.BossMarkPacket;
import com.Momik.usless_mobs.network.ModNetwork;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.network.PacketDistributor;

/**
 * The warning of one boss attack, painted on the ground as Minecraft-sized pixels. The colour fills up while the
 * warning runs, and the attack lands on the tick the shape is full. {@link BossZones} decides who is hit with the
 * same centre, direction and sizes.
 *
 * @param reach  radius of a disc, sector or wave, length of a lane
 * @param spread half angle in degrees of a sector, half width of a lane, start radius of a wave
 * @param gap    degrees (half angle) of a safe green corridor round {@code yaw} in a disc or wave, 0 = none
 * @param yaw    direction in radians (atan2 of z and x) of a sector, a lane or the safe corridor
 * @param warn   ticks until the hit (for a wave: ticks it takes to run out to {@code reach})
 * @param age    ticks of the warning that are already over (marks that are sent again while they follow a target)
 */
public record BossMark(Shape shape, Vec3 centre, float yaw, float reach, float spread, float gap, int warn, int age, int colour) {
    public enum Shape {
        DISC, SECTOR, LANE, WAVE,
        /** A disc that is dangerous from the first to the last tick of {@code warn}. */
        ZONE
    }

    public static BossMark disc(Vec3 centre, double radius, int warn, int colour) {
        return new BossMark(Shape.DISC, centre, 0.0F, (float) radius, 0.0F, 0.0F, warn, 0, colour);
    }

    /** A disc with one green way out. */
    public static BossMark discWithCorridor(Vec3 centre, double radius, double safeAngle, double safeHalfAngle, int warn, int colour) {
        return new BossMark(Shape.DISC, centre, (float) safeAngle, (float) radius, 0.0F, (float) Math.toDegrees(safeHalfAngle), warn, 0, colour);
    }

    public static BossMark sector(Vec3 centre, Vec3 direction, double halfAngle, double radius, int warn, int colour) {
        return new BossMark(Shape.SECTOR, centre, yaw(direction), (float) radius, (float) halfAngle, 0.0F, warn, 0, colour);
    }

    public static BossMark lane(Vec3 origin, Vec3 direction, double length, double halfWidth, int warn, int colour) {
        return new BossMark(Shape.LANE, origin, yaw(direction), (float) length, (float) halfWidth, 0.0F, warn, 0, colour);
    }

    /** A ring that runs outwards; it only touches who stands on the ground when it passes. */
    public static BossMark wave(Vec3 centre, double from, double to, int ticks, int colour) {
        return new BossMark(Shape.WAVE, centre, 0.0F, (float) to, (float) from, 0.0F, ticks, 0, colour);
    }

    /** Ground that stays dangerous for {@code ticks}. */
    public static BossMark zone(Vec3 centre, double radius, int ticks, int colour) {
        return new BossMark(Shape.ZONE, centre, 0.0F, (float) radius, 0.0F, 0.0F, ticks, 0, colour);
    }

    /** The same mark with {@code age} ticks of its warning already over. */
    public BossMark aged(int age) {
        return new BossMark(this.shape, this.centre, this.yaw, this.reach, this.spread, this.gap, this.warn, age, this.colour);
    }

    private static float yaw(Vec3 direction) {
        return (float) Mth.atan2(direction.z, direction.x);
    }

    /** Shows the mark to everybody who sees the boss; it replaces the mark in the same slot. */
    public void show(Entity boss, int slot) {
        send(boss, slot, this);
    }

    /** Wipes every mark of the boss at once. */
    public static void wipe(Entity boss) {
        send(boss, BossMarkPacket.ALL_SLOTS, null);
    }

    /** Wipes one mark of the boss. */
    public static void wipe(Entity boss, int slot) {
        send(boss, slot, null);
    }

    private static void send(Entity boss, int slot, BossMark mark) {
        if (!boss.level().isClientSide) {
            ModNetwork.CHANNEL.send(PacketDistributor.TRACKING_ENTITY.with(() -> boss), new BossMarkPacket(boss.getId(), slot, mark));
        }
    }

    public void write(FriendlyByteBuf buffer) {
        buffer.writeEnum(this.shape);
        buffer.writeDouble(this.centre.x);
        buffer.writeDouble(this.centre.y);
        buffer.writeDouble(this.centre.z);
        buffer.writeFloat(this.yaw);
        buffer.writeFloat(this.reach);
        buffer.writeFloat(this.spread);
        buffer.writeFloat(this.gap);
        buffer.writeVarInt(this.warn);
        buffer.writeVarInt(this.age);
        buffer.writeInt(this.colour);
    }

    public static BossMark read(FriendlyByteBuf buffer) {
        return new BossMark(buffer.readEnum(Shape.class), new Vec3(buffer.readDouble(), buffer.readDouble(), buffer.readDouble()),
                buffer.readFloat(), buffer.readFloat(), buffer.readFloat(), buffer.readFloat(),
                buffer.readVarInt(), buffer.readVarInt(), buffer.readInt());
    }
}
