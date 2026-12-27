package com.Momik.usless_mobs.client;

import java.util.Map;
import java.util.WeakHashMap;
import net.minecraft.client.Minecraft;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;

/** How far the wings of the Void and Celestial chestplate are open: folded on the ground, spread while gliding. */
public final class WornWings {
    /** Share of the way to the target pose per tick. */
    private static final float SPEED = 0.35F;
    private static final Map<LivingEntity, State> STATES = new WeakHashMap<>();
    /** Set by the visual check only, to look at the open wings on the ground. */
    static boolean forceOpen;

    private WornWings() {
    }

    private static final class State {
        private float open;
        private float time;
    }

    public static float openness(LivingEntity entity) {
        if (forceOpen) {
            return 1.0F;
        }
        float now = entity.tickCount + Minecraft.getInstance().getFrameTime();
        boolean flying = entity.isFallFlying();
        State state = STATES.get(entity);
        if (state == null) {
            state = new State();
            state.open = flying ? 1.0F : 0.0F;
            state.time = now;
            STATES.put(entity, state);
        }
        float passed = Mth.clamp(now - state.time, 0.0F, 20.0F);
        state.time = now;
        state.open += ((flying ? 1.0F : 0.0F) - state.open) * (1.0F - (float) Math.pow(1.0F - SPEED, passed));
        // slow beat while gliding, a quiet breath on the ground
        float beat = Mth.sin(now * 0.12F) * (0.02F + 0.05F * state.open);
        return Mth.clamp(state.open + beat - 0.05F * state.open, 0.0F, 1.0F);
    }
}
