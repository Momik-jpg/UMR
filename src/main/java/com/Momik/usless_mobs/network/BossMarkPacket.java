package com.Momik.usless_mobs.network;

import com.Momik.usless_mobs.client.BossMarkRenderer;
import com.Momik.usless_mobs.entity.boss.BossMark;
import java.util.function.Supplier;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.fml.DistExecutor;
import net.minecraftforge.network.NetworkEvent;

/**
 * Paints one warning of a boss on the ground. A mark with the same boss and slot replaces the old one; no mark at all
 * ({@code null}) wipes the slot or, with {@link #ALL_SLOTS}, every mark of that boss, e.g. because its attack was
 * interrupted.
 */
public record BossMarkPacket(int bossId, int slot, BossMark mark) {
    public static final int ALL_SLOTS = 255;

    public static void encode(BossMarkPacket packet, FriendlyByteBuf buffer) {
        buffer.writeVarInt(packet.bossId);
        buffer.writeVarInt(packet.slot);
        buffer.writeBoolean(packet.mark != null);
        if (packet.mark != null) {
            packet.mark.write(buffer);
        }
    }

    public static BossMarkPacket decode(FriendlyByteBuf buffer) {
        return new BossMarkPacket(buffer.readVarInt(), buffer.readVarInt(), buffer.readBoolean() ? BossMark.read(buffer) : null);
    }

    public static void handle(BossMarkPacket packet, Supplier<NetworkEvent.Context> context) {
        DistExecutor.unsafeRunWhenOn(Dist.CLIENT, () -> () -> BossMarkRenderer.accept(packet.bossId, packet.slot, packet.mark));
        context.get().setPacketHandled(true);
    }
}
