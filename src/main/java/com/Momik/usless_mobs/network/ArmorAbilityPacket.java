package com.Momik.usless_mobs.network;

import com.Momik.usless_mobs.UmrEdition;
import com.Momik.usless_mobs.armor.ArmorAbilities;
import java.util.function.Supplier;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.server.level.ServerPlayer;
import net.minecraftforge.network.NetworkEvent;

/** The armour ability key was pressed. Set, cooldown and target are decided by the server alone. */
public record ArmorAbilityPacket() {
    public static void encode(ArmorAbilityPacket packet, FriendlyByteBuf buffer) {
    }

    public static ArmorAbilityPacket decode(FriendlyByteBuf buffer) {
        return new ArmorAbilityPacket();
    }

    public static void handle(ArmorAbilityPacket packet, Supplier<NetworkEvent.Context> context) {
        ServerPlayer player = context.get().getSender();
        if (UmrEdition.COMPLETE && player != null) {
            ArmorAbilities.use(player);
        }
        context.get().setPacketHandled(true);
    }
}
