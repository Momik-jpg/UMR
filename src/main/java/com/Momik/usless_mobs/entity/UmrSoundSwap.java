package com.Momik.usless_mobs.entity;

import com.Momik.usless_mobs.registry.ModSounds;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;

import java.util.Map;
import java.util.function.Supplier;

/**
 * Swaps the vanilla sounds a reworked Core animal still plays through {@code Entity#playSound}
 * (inside vanilla code we do not override, e.g. the panda's eating or the pufferfish puffing up)
 * for the mob's own sound from tools/sounds/generate_umr_sounds.py.
 */
final class UmrSoundSwap {
    private static final Map<SoundEvent, Supplier<SoundEvent>> SWAPS = Map.ofEntries(
            Map.entry(SoundEvents.PANDA_EAT, ModSounds.LIVING_PANDA_EAT),
            Map.entry(SoundEvents.PANDA_SNEEZE, ModSounds.LIVING_PANDA_SNEEZE),
            Map.entry(SoundEvents.STRIDER_HAPPY, ModSounds.LIVING_STRIDER_HAPPY),
            Map.entry(SoundEvents.PUFFER_FISH_BLOW_UP, ModSounds.LIVING_PUFFERFISH_PUFF),
            Map.entry(SoundEvents.PUFFER_FISH_BLOW_OUT, ModSounds.LIVING_PUFFERFISH_DEFLATE),
            Map.entry(SoundEvents.PUFFER_FISH_STING, ModSounds.LIVING_PUFFERFISH_STING));

    private UmrSoundSwap() {
    }

    static SoundEvent swap(SoundEvent sound) {
        Supplier<SoundEvent> own = SWAPS.get(sound);
        return own == null ? sound : own.get();
    }
}
