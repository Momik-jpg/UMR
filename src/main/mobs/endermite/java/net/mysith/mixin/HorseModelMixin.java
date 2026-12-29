package net.mysith.mixin;

import com.Momik.usless_mobs.client.HorseView;
import net.minecraft.client.model.HorseModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.animal.horse.AbstractHorse;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** The horse's head does not block its rider's view in first person. */
@Mixin(HorseModel.class)
public abstract class HorseModelMixin {
    @Shadow
    @Final
    protected ModelPart headParts;

    @Inject(method = "prepareMobModel(Lnet/minecraft/world/entity/animal/horse/AbstractHorse;FFF)V", at = @At("TAIL"))
    private void umr$lowerHead(AbstractHorse horse, float limbSwing, float limbSwingAmount, float partialTick, CallbackInfo ci) {
        if (HorseView.lowersNeck(horse)) {
            this.headParts.xRot += HorseView.NECK_DIP * Mth.DEG_TO_RAD;
        }
    }
}
