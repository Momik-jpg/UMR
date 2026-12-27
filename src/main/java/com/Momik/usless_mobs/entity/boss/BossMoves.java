package com.Momik.usless_mobs.entity.boss;

import net.minecraft.util.RandomSource;

import java.util.EnumMap;
import java.util.Map;

/**
 * The attack clock of a boss: exactly one move runs at a time, every move has a length and its own cooldown, and a
 * short pause follows each move, so a fight always reads as warning, hit, opening. The boss decides what a move does
 * on which tick; this class only keeps the time.
 */
public final class BossMoves<M extends Enum<M> & BossMoves.Move> {
    /** One attack of a boss. */
    public interface Move {
        /** Ticks the move occupies the boss, warning and recovery included. */
        int length();

        /** Ticks until the move may be chosen again (normal difficulty). */
        int cooldown();
    }

    private final Map<M, Integer> cooldowns;
    private M current;
    private M last;
    private int tick;
    private int pause;
    private BossDifficultyProfile profile;

    public BossMoves(Class<M> type) {
        this.cooldowns = new EnumMap<>(type);
    }

    /** Runs all cooldowns down; the tick count of the running move goes up by one. */
    public void tick() {
        this.cooldowns.replaceAll((move, left) -> Math.max(0, left - 1));
        if (this.current != null) {
            this.tick++;
        } else if (this.pause > 0) {
            this.pause--;
        }
    }

    public M current() {
        return this.current;
    }

    /** Ticks since the running move began (1 on its first tick). */
    public int elapsed() {
        return this.tick;
    }

    public boolean busy() {
        return this.current != null;
    }

    /** No move is running and the pause after the last one is over. */
    public boolean free() {
        return this.current == null && this.pause <= 0;
    }

    public boolean ready(M move) {
        return this.cooldowns.getOrDefault(move, 0) <= 0;
    }

    public void start(M move, BossDifficultyProfile profile) {
        this.current = move;
        if (move.cooldown() > 0) {
            this.last = move; // a follow-up, a phase change or a stagger does not hide which attack came before it
        }
        this.tick = 0;
        this.profile = profile;
        this.cooldowns.put(move, profile.cooldown(move.cooldown()));
    }

    /** Ends the running move; the next one may start after {@code pauseTicks}, sooner on Hard and later on Easy. */
    public void end(int pauseTicks) {
        this.current = null;
        this.tick = 0;
        this.pause = this.profile == null ? pauseTicks : this.profile.pause(pauseTicks);
    }

    /** Keeps a move back for at least {@code ticks}, e.g. so a fight does not open with it. */
    public void delay(M move, int ticks) {
        this.cooldowns.merge(move, ticks, Math::max);
    }

    /**
     * Picks one of the offered moves by weight; moves on cooldown and weights of 0 are left out. The move that ran
     * last counts a third, so a fight does not repeat itself while there is something else to do. Null = none.
     */
    public M choose(Map<M, Integer> offers, RandomSource random) {
        int total = 0;
        for (Map.Entry<M, Integer> offer : offers.entrySet()) {
            if (ready(offer.getKey())) {
                total += weight(offer);
            }
        }
        if (total <= 0) {
            return null;
        }
        int roll = random.nextInt(total);
        for (Map.Entry<M, Integer> offer : offers.entrySet()) {
            if (ready(offer.getKey())) {
                roll -= weight(offer);
                if (roll < 0) {
                    return offer.getKey();
                }
            }
        }
        return null;
    }

    private int weight(Map.Entry<M, Integer> offer) {
        int weight = Math.max(0, offer.getValue());
        return offer.getKey() == this.last ? (weight + 2) / 3 : weight;
    }
}
