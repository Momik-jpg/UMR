package com.Momik.usless_mobs.network;

import com.Momik.usless_mobs.client.ClientPlayerProgress;
import java.util.function.Supplier;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.fml.DistExecutor;
import net.minecraftforge.network.NetworkEvent;

/** The part of a player's own progress that their HUD shows (path, trial kills, soul stacks). */
public record PlayerProgressPacket(CompoundTag progress) {
    public static void encode(PlayerProgressPacket packet, FriendlyByteBuf buffer) {
        buffer.writeNbt(packet.progress);
    }

    public static PlayerProgressPacket decode(FriendlyByteBuf buffer) {
        CompoundTag progress = buffer.readNbt();
        return new PlayerProgressPacket(progress == null ? new CompoundTag() : progress);
    }

    public static void handle(PlayerProgressPacket packet, Supplier<NetworkEvent.Context> context) {
        DistExecutor.unsafeRunWhenOn(Dist.CLIENT, () -> () -> ClientPlayerProgress.accept(packet.progress));
        context.get().setPacketHandled(true);
    }
}
