package net.mysith.mixin;

import com.Momik.usless_mobs.item.PhasePearlItem;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.ThrownEnderpearl;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.TheEndGatewayBlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.mysith.MySithMod;
import net.mysith.event.SoulEndermiteSpawnHandler;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(TheEndGatewayBlockEntity.class)
public class EndGatewayBlockEntityMixin {

    @Inject(
            method = "teleportEntity",
            at = @At("HEAD")
    )
    private static void mysith$queueGatewayPearlSpawn(Level level, BlockPos pos, BlockState state,
                                                      Entity entity, TheEndGatewayBlockEntity gateway,
                                                      CallbackInfo ci) {
        if (!(level instanceof ServerLevel serverLevel)) return;
        if (gateway.isCoolingDown()) return;
        if (!(entity instanceof ThrownEnderpearl pearl)) return;
        if (PhasePearlItem.isPhasePearl(pearl)) return; // a phase pearl brings no mite along

        Entity owner = pearl.getOwner();
        if (!(owner instanceof Player player)) {
            MySithMod.LOGGER.warn("[SoulEndermite] Gateway pearl had no player owner at {}", pos);
            return;
        }

        SoulEndermiteSpawnHandler.queueGatewayPearlTeleport(serverLevel, player, pearl.getUUID(), "gateway-mixin");
    }
}
