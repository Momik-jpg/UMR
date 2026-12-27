package com.Momik.usless_mobs.network;

import com.Momik.usless_mobs.client.BossCues;
import java.util.function.Supplier;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.fml.DistExecutor;
import net.minecraftforge.network.NetworkEvent;

/** What a player feels and hears of a boss fight: a ground shake, or the fight drums starting, rising and ending. */
public record BossCuePacket(int bossId, Cue cue, float strength) {
    public enum Cue {
        /** Shakes the camera; strength is the first swing in degrees. */
        SHAKE,
        /** Starts the drums or changes their pitch to {@code strength}. */
        DRUMS,
        DRUMS_END
    }

    public static void encode(BossCuePacket packet, FriendlyByteBuf buffer) {
        buffer.writeVarInt(packet.bossId);
        buffer.writeEnum(packet.cue);
        buffer.writeFloat(packet.strength);
    }

    public static BossCuePacket decode(FriendlyByteBuf buffer) {
        return new BossCuePacket(buffer.readVarInt(), buffer.readEnum(Cue.class), buffer.readFloat());
    }

    public static void handle(BossCuePacket packet, Supplier<NetworkEvent.Context> context) {
        DistExecutor.unsafeRunWhenOn(Dist.CLIENT, () -> () -> BossCues.accept(packet));
        context.get().setPacketHandled(true);
    }
}
