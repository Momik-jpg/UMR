package com.Momik.usless_mobs.effect;

import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectCategory;

/** An armour guard: it only marks its wearer, {@link com.Momik.usless_mobs.armor.ArmorGuards} does the work. */
public class GuardMobEffect extends MobEffect {
    public GuardMobEffect(int color) {
        super(MobEffectCategory.BENEFICIAL, color);
    }
}
