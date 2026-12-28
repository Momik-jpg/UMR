package com.Momik.usless_mobs.client;

import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.network.BossCuePacket;
import com.Momik.usless_mobs.registry.ModSounds;
import net.minecraft.client.Minecraft;
import net.minecraft.client.resources.sounds.AbstractTickableSoundInstance;
import net.minecraft.client.resources.sounds.SoundInstance;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.ViewportEvent;
import net.minecraftforge.client.event.sound.PlaySoundEvent;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/** Client side of {@link BossCuePacket}: the camera shake and the fight drums (music volume of the player's options). */
@Mod.EventBusSubscriber(modid = Usless_mobs.MODID, value = Dist.CLIENT)
public final class BossCues {
    private static final float MAX_SHAKE = 3.5F;
    private static final float SHAKE_DECAY = 0.82F;

    private static float shake;
    private static float lastShake;
    private static Drums drums;

    private BossCues() {
    }

    public static void accept(BossCuePacket packet) {
        switch (packet.cue()) {
            case SHAKE -> shake = Math.min(MAX_SHAKE, Math.max(shake, packet.strength()));
            case DRUMS -> {
                if (drums != null && drums.bossId == packet.bossId() && !drums.isStopped()) {
                    drums.wantedPitch = packet.strength();
                    drums.ending = false;
                    return;
                }
                if (drums != null) {
                    drums.ending = true;
                }
                Minecraft minecraft = Minecraft.getInstance();
                minecraft.getMusicManager().stopPlaying();
                drums = new Drums(packet.bossId(), packet.strength());
                minecraft.getSoundManager().queueTickingSound(drums);
            }
            case DRUMS_END -> {
                if (drums != null && drums.bossId == packet.bossId()) {
                    drums.ending = true;
                }
            }
        }
    }

    @SubscribeEvent
    public static void onTick(TickEvent.ClientTickEvent event) {
        if (event.phase == TickEvent.Phase.END) {
            lastShake = shake;
            shake = shake < 0.02F ? 0.0F : shake * SHAKE_DECAY;
            if (drums != null && drums.isStopped()) {
                drums = null;
            }
        }
    }

    @SubscribeEvent
    public static void onCamera(ViewportEvent.ComputeCameraAngles event) {
        Minecraft minecraft = Minecraft.getInstance();
        if (lastShake <= 0.0F || minecraft.player == null) {
            return;
        }
        // the option "distortion effects" turns the shake down to nothing
        float strength = Mth.lerp((float) event.getPartialTick(), lastShake, shake)
                * minecraft.options.screenEffectScale().get().floatValue();
        double time = minecraft.player.tickCount + event.getPartialTick();
        event.setPitch(event.getPitch() + strength * (float) Math.sin(time * 2.9D));
        event.setYaw(event.getYaw() + strength * 0.6F * (float) Math.sin(time * 2.3D + 1.0D));
        event.setRoll(event.getRoll() + strength * 0.5F * (float) Math.sin(time * 3.7D + 2.0D));
    }

    /** The calm background music waits until the fight is over. */
    @SubscribeEvent(priority = EventPriority.LOW)
    public static void onSound(PlaySoundEvent event) {
        SoundInstance sound = event.getSound();
        if (sound != null && drums != null && !(sound instanceof Drums) && sound.getSource() == SoundSource.MUSIC) {
            event.setSound(null);
        }
    }

    private static final class Drums extends AbstractTickableSoundInstance {
        private static final float VOLUME = 0.7F;
        private final int bossId;
        private float wantedPitch;
        private boolean ending;
        private int lost;

        private Drums(int bossId, float pitch) {
            super(ModSounds.BOSS_DRUMS.get(), SoundSource.MUSIC, SoundInstance.createUnseededRandom());
            this.bossId = bossId;
            this.wantedPitch = pitch;
            this.pitch = pitch;
            this.volume = 0.05F;
            this.looping = true;
            this.delay = 0;
            this.relative = true;
            this.attenuation = Attenuation.NONE;
        }

        @Override
        public boolean canStartSilent() {
            return true;
        }

        @Override
        public void tick() {
            Minecraft minecraft = Minecraft.getInstance();
            Entity boss = minecraft.level == null ? null : minecraft.level.getEntity(this.bossId);
            boolean here = boss instanceof LivingEntity living && living.isAlive();
            this.lost = here ? 0 : this.lost + 1;
            boolean fade = this.ending || this.lost > 40;
            this.volume = Mth.clamp(this.volume + (fade ? -0.02F : 0.03F), 0.0F, VOLUME);
            this.pitch = Mth.approach(this.pitch, this.wantedPitch, 0.004F);
            if (minecraft.level == null || fade && this.volume <= 0.0F) {
                this.stop();
            }
        }
    }
}
