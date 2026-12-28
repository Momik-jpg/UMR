package com.Momik.usless_mobs.entity.boss;

import com.Momik.usless_mobs.network.BossCuePacket;
import com.Momik.usless_mobs.network.ModNetwork;
import java.util.UUID;
import net.minecraft.ChatFormatting;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.game.ClientboundSetSubtitleTextPacket;
import net.minecraft.network.protocol.game.ClientboundSetTitleTextPacket;
import net.minecraft.network.protocol.game.ClientboundSetTitlesAnimationPacket;
import net.minecraft.server.level.ServerBossEvent;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraftforge.network.PacketDistributor;

/**
 * The frame of a boss fight that all UMR bosses share: the entrance when the first player comes close, more health
 * for a group and on a harder difficulty, the name of each phase on the screen, drums that rise with the phases, the shaking ground and the
 * farewell with the time the fight took. The boss itself only says when something happens.
 */
public final class BossStage {
    private static final UUID FIGHT_HEALTH = UUID.fromString("2f0a6c1e-7b0f-4d0e-9a59-0c5f6d1b7e21");
    private static final double ENTRANCE_RANGE = 26.0D;
    private static final double FIGHT_RANGE = 48.0D;
    /** Every further player adds this share of the boss's health, up to {@link #MAX_EXTRA_PLAYERS}. */
    private static final double HEALTH_PER_PLAYER = 0.5D;
    private static final int MAX_EXTRA_PLAYERS = 4;

    private final Mob boss;
    private final ServerBossEvent bar;
    private final String key;
    private final boolean healthByDifficulty;
    private boolean started;
    /** Ticks without an opponent. */
    private int quiet;
    private int ticks;
    private float drums = 1.0F;
    /** Length of the entrance, during which the bar fills up like that of the wither. */
    private int fillTicks;

    /** @param id texts are {@code boss.usless_mobs.<id>.title}, {@code .phase.2}, {@code .phase.3}, {@code .finale} */
    public BossStage(Mob boss, ServerBossEvent bar, String id) {
        this(boss, bar, id, true);
    }

    /** @param healthByDifficulty false for a boss that sets its own health for each difficulty */
    public BossStage(Mob boss, ServerBossEvent bar, String id, boolean healthByDifficulty) {
        this.healthByDifficulty = healthByDifficulty;
        this.boss = boss;
        this.bar = bar;
        this.key = "boss.usless_mobs." + id + ".";
    }

    public boolean started() {
        return this.started;
    }

    /** Call once per server tick: the bar shows the health, and fills up from nothing during the entrance. */
    public void showHealth() {
        float health = Mth.clamp(this.boss.getHealth() / this.boss.getMaxHealth(), 0.0F, 1.0F);
        boolean filling = this.started && this.ticks < this.fillTicks;
        this.bar.setProgress(filling ? health * this.ticks / this.fillTicks : health);
    }

    /** The entrance begins and takes {@code length} ticks. */
    public void fillBar(int length) {
        this.fillTicks = length;
        this.bar.setProgress(0.0F);
    }

    /** Call once per server tick. True on the tick a player first comes close: the boss plays its entrance now. */
    public boolean tick() {
        if (this.started) {
            this.ticks++;
            if (this.ticks == this.fillTicks && this.boss.level() instanceof ServerLevel level) { // the bar is full
                level.sendParticles(ParticleTypes.EXPLOSION_EMITTER, this.boss.getX(), this.boss.getY(0.5D), this.boss.getZ(), 1, 0.0D, 0.0D, 0.0D, 0.0D);
            }
            watchForQuiet();
            return false;
        }
        if (!(this.boss.getTarget() instanceof Player player) || this.boss.distanceTo(player) > ENTRANCE_RANGE
                || !this.boss.hasLineOfSight(player)) {
            return false;
        }
        this.started = true;
        this.ticks = 0;
        this.quiet = 0;
        this.drums = 1.0F;
        gatherStrength();
        title(this.boss.getDisplayName().copy().withStyle(ChatFormatting.BOLD), Component.translatable(this.key + "title"), 8, 44, 14);
        cue(BossCuePacket.Cue.DRUMS, this.drums);
        return true;
    }

    /** No opponent any more: the drums fade, and a boss that was not even scratched forgets the fight. */
    private void watchForQuiet() {
        if (this.boss.getTarget() instanceof Player) {
            if (this.quiet >= BossRest.CALM_TICKS) {
                cue(BossCuePacket.Cue.DRUMS, this.drums);
            }
            this.quiet = 0;
        } else if (++this.quiet == BossRest.CALM_TICKS) {
            cue(BossCuePacket.Cue.DRUMS_END, 0.0F);
        } else if (this.quiet > BossRest.CALM_TICKS && this.boss.getHealth() >= this.boss.getMaxHealth()) {
            reset();
        }
    }

    /** More fighters or a harder difficulty, more health; the share of health it has left stays the same. */
    private void gatherStrength() {
        AttributeInstance health = this.boss.getAttribute(Attributes.MAX_HEALTH);
        if (health == null) {
            return;
        }
        int extra = (int) this.boss.level().players().stream()
                .filter(p -> !p.isCreative() && !p.isSpectator() && p.distanceTo(this.boss) <= FIGHT_RANGE).count() - 1;
        float share = this.boss.getHealth() / this.boss.getMaxHealth();
        health.removeModifier(FIGHT_HEALTH);
        double factor = 1.0D + HEALTH_PER_PLAYER * Mth.clamp(extra, 0, MAX_EXTRA_PLAYERS);
        if (this.healthByDifficulty) {
            factor *= BossDifficultyProfile.forDifficulty(this.boss.level().getDifficulty()).healthMultiplier();
        }
        if (factor > 1.0D) {
            health.addPermanentModifier(new AttributeModifier(FIGHT_HEALTH, "UMR boss fight", factor - 1.0D, AttributeModifier.Operation.MULTIPLY_BASE));
        }
        this.boss.setHealth(this.boss.getMaxHealth() * share);
    }

    /** A new phase: its name on the screen, faster drums. */
    public void phase(int phase) {
        announce("phase." + phase);
        raiseDrums(1.0F + 0.06F * (phase - 1));
    }

    /** The last stand. */
    public void finale() {
        announce("finale");
        raiseDrums(1.2F);
    }

    /** Shows the line {@code boss.usless_mobs.<id>.<line>} below the crosshair, without covering the fight. */
    public void announce(String line) {
        if (this.started) {
            title(Component.empty(), Component.translatable(this.key + line), 4, 34, 10);
        }
    }

    private void raiseDrums(float pitch) {
        this.drums = pitch;
        if (this.started) {
            cue(BossCuePacket.Cue.DRUMS, pitch);
        }
    }

    /** The ground shakes for everybody near; {@code strength} in degrees, weaker with the distance. */
    public void shake(float strength, double range) {
        for (ServerPlayer player : this.bar.getPlayers()) {
            float share = 1.0F - (float) (player.distanceTo(this.boss) / range);
            if (share > 0.0F) {
                send(player, BossCuePacket.Cue.SHAKE, strength * share);
            }
        }
    }

    /** Nobody fought on and the boss has recovered: the next player gets the entrance again. */
    public void reset() {
        if (this.started) {
            this.started = false;
            cue(BossCuePacket.Cue.DRUMS_END, 0.0F);
        }
        AttributeInstance health = this.boss.getAttribute(Attributes.MAX_HEALTH);
        if (health != null && health.getModifier(FIGHT_HEALTH) != null) {
            health.removeModifier(FIGHT_HEALTH);
            this.boss.setHealth(this.boss.getMaxHealth());
        }
    }

    /** The boss is dead: the drums fall silent and everybody sees how long the fight took. */
    public void victory() {
        if (!this.started) {
            return;
        }
        this.started = false;
        int seconds = this.ticks / 20;
        title(Component.empty(), Component.translatable("boss.usless_mobs.victory", this.boss.getType().getDescription(),
                String.format(java.util.Locale.ROOT, "%d:%02d", seconds / 60, seconds % 60)), 10, 60, 20);
        cue(BossCuePacket.Cue.DRUMS_END, 0.0F);
        shake(2.5F, 40.0D);
    }

    /** Somebody comes back into sight of a running fight. */
    public void joined(ServerPlayer player) {
        if (this.started) {
            send(player, BossCuePacket.Cue.DRUMS, this.drums);
        }
    }

    private void title(Component title, Component subtitle, int in, int stay, int out) {
        for (ServerPlayer player : this.bar.getPlayers()) {
            if (player.distanceTo(this.boss) <= FIGHT_RANGE) {
                player.connection.send(new ClientboundSetTitlesAnimationPacket(in, stay, out));
                player.connection.send(new ClientboundSetSubtitleTextPacket(subtitle));
                player.connection.send(new ClientboundSetTitleTextPacket(title));
            }
        }
    }

    private void cue(BossCuePacket.Cue cue, float strength) {
        for (ServerPlayer player : this.bar.getPlayers()) {
            send(player, cue, strength);
        }
    }

    private void send(ServerPlayer player, BossCuePacket.Cue cue, float strength) {
        ModNetwork.CHANNEL.send(PacketDistributor.PLAYER.with(() -> player), new BossCuePacket(this.boss.getId(), cue, strength));
    }

    public void save(CompoundTag tag) {
        tag.putBoolean("UmrFightStarted", this.started);
        tag.putInt("UmrFightTicks", this.ticks);
        tag.putFloat("UmrFightDrums", this.drums);
    }

    public void load(CompoundTag tag) {
        this.started = tag.getBoolean("UmrFightStarted");
        this.ticks = tag.getInt("UmrFightTicks");
        this.drums = tag.contains("UmrFightDrums") ? tag.getFloat("UmrFightDrums") : 1.0F;
    }
}
