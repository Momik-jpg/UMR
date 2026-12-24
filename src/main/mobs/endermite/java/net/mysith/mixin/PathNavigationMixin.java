package net.mysith.mixin;

import com.Momik.usless_mobs.Usless_mobs;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.navigation.PathNavigation;
import net.minecraft.world.level.pathfinder.Path;
import net.minecraft.world.phys.Vec3;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * Lets UMR mobs between 0.75 and 1 block wide start walking from the middle of a block.
 *
 * <p>For these widths Forge measures the way to a waypoint from (width + 1) / 2 while the waypoint itself lies at
 * 0.5: a mob standing exactly on it is off by width / 2, which is also the allowed distance. Rounding decides the
 * tie, and a mob that loses it keeps its first waypoint forever. Natural spawns stand exactly there.
 */
@Mixin(PathNavigation.class)
public abstract class PathNavigationMixin {
    private static final double REACHED = 0.05D;

    @Shadow
    @Final
    protected Mob mob;

    @Shadow
    protected Path path;

    @Inject(method = "followThePath", at = @At("HEAD"), cancellable = true)
    private void umr$leaveReachedWaypoint(CallbackInfo ci) {
        float width = this.mob.getBbWidth();
        if (width <= 0.75F || width >= 1.0F
                || !Usless_mobs.MODID.equals(EntityType.getKey(this.mob.getType()).getNamespace())) {
            return;
        }
        Vec3 waypoint = this.path.getNextEntityPos(this.mob);
        if (Math.abs(this.mob.getX() - waypoint.x) < REACHED && Math.abs(this.mob.getZ() - waypoint.z) < REACHED
                && Math.abs(this.mob.getY() - waypoint.y) < 1.0D) {
            this.path.advance();
            if (this.path.isDone()) {
                ci.cancel();
            }
        }
    }
}
