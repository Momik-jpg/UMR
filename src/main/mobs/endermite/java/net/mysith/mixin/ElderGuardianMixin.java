package net.mysith.mixin;

import com.Momik.usless_mobs.event.ElderGuardianCurse;
import java.util.List;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.monster.ElderGuardian;
import net.minecraft.world.phys.Vec3;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Redirect;

/** Mining fatigue in and around the monument only, see {@link ElderGuardianCurse}. */
@Mixin(ElderGuardian.class)
public abstract class ElderGuardianMixin {
    @Redirect(method = "customServerAiStep", at = @At(value = "INVOKE",
            target = "Lnet/minecraft/world/effect/MobEffectUtil;addEffectToPlayersAround(Lnet/minecraft/server/level/ServerLevel;Lnet/minecraft/world/entity/Entity;Lnet/minecraft/world/phys/Vec3;DLnet/minecraft/world/effect/MobEffectInstance;I)Ljava/util/List;"))
    private List<ServerPlayer> umr$curseIntruders(ServerLevel level, Entity source, Vec3 center, double range, MobEffectInstance effect, int renewBelow) {
        return ElderGuardianCurse.curse(level, (ElderGuardian) source);
    }
}
