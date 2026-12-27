package com.Momik.usless_mobs.registry;

import com.Momik.usless_mobs.effect.ElasticityMobEffect;
import com.Momik.usless_mobs.effect.GoldenFlowMobEffect;
import com.Momik.usless_mobs.effect.GuardMobEffect;
import com.Momik.usless_mobs.effect.RabbitFormMobEffect;
import com.Momik.usless_mobs.Usless_mobs;
import net.minecraft.world.effect.MobEffect;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

public final class ModEffects {
    private ModEffects() {}

    public static final DeferredRegister<MobEffect> MOB_EFFECTS = DeferredRegister.create(ForgeRegistries.MOB_EFFECTS, Usless_mobs.MODID);

    public static final RegistryObject<MobEffect> ELASTICITY = MOB_EFFECTS.register("elasticity", ElasticityMobEffect::new);

    public static final RegistryObject<MobEffect> GOLDEN_FLOW = MOB_EFFECTS.register("golden_flow", GoldenFlowMobEffect::new);

    public static final RegistryObject<MobEffect> RABBIT_FORM = MOB_EFFECTS.register("rabbit_form", RabbitFormMobEffect::new);

    // Armour guards (UMR Complete only, like the armour)
    public static final RegistryObject<MobEffect> SHADOW_FORM = EditionRegister.register(MOB_EFFECTS, "shadow_form", () -> new GuardMobEffect(0x6B3FA0));
    public static final RegistryObject<MobEffect> STAR_SHIELD = EditionRegister.register(MOB_EFFECTS, "star_shield", () -> new GuardMobEffect(0xF2CE5C));
    public static final RegistryObject<MobEffect> BARK_SKIN = EditionRegister.register(MOB_EFFECTS, "bark_skin", () -> new GuardMobEffect(0x6E8B3D));
}
