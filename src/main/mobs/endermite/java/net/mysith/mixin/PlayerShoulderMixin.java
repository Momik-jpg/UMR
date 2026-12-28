package net.mysith.mixin;

import com.Momik.usless_mobs.event.ParrotCompanion;
import net.minecraft.world.entity.player.Player;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** The Lookout Parrot stays on the shoulder where vanilla throws its parrots off. */
@Mixin(Player.class)
public abstract class PlayerShoulderMixin {
    @Inject(method = "removeEntitiesOnShoulder", at = @At("HEAD"), cancellable = true)
    private void umr$holdOn(CallbackInfo ci) {
        if (ParrotCompanion.holdsOn((Player) (Object) this)) {
            ci.cancel();
        }
    }
}
