package com.Momik.usless_mobs.entity.boss;

import com.Momik.usless_mobs.registry.ModEntities;
import java.util.HashSet;
import java.util.Set;
import java.util.UUID;
import java.util.function.Consumer;
import java.util.function.Predicate;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.Vec3;

/** The spikes of one attack: rows, rings and single ones. All of them together hit somebody only once. */
public final class BossSpikes {
    private static final int HOLD_TICKS = 10;

    private final LivingEntity boss;
    private final BossSpike.Kind kind;
    private final int warn;
    private final Predicate<LivingEntity> victim;
    private final Consumer<LivingEntity> hit;
    private final Set<UUID> struck = new HashSet<>();
    private int raised;

    /** @param warn ticks the tip of every spike shows before it strikes */
    public BossSpikes(LivingEntity boss, BossSpike.Kind kind, int warn, Predicate<LivingEntity> victim, Consumer<LivingEntity> hit) {
        this.boss = boss;
        this.kind = kind;
        this.warn = warn;
        this.victim = victim;
        this.hit = hit;
    }

    /** One spike that strikes in {@code strike} ticks (not before its warning is over). */
    public BossSpikes one(Vec3 at, int strike, float size, int hold) {
        return raise(at, strike, size, hold, this.boss.getRandom().nextFloat() * 360.0F, 0.0F);
    }

    private BossSpikes raise(Vec3 at, int strike, float size, int hold, float yaw, float lean) {
        Vec3 ground = BossSpike.ground(this.boss.level(), at);
        if (ground == null) {
            return this;
        }
        BossSpike spike = new BossSpike(ModEntities.BOSS_SPIKE.get(), this.boss.level());
        spike.moveTo(ground.x, ground.y, ground.z, yaw, 0.0F);
        spike.prepare(this.boss, this.kind, Math.max(0, strike - this.warn), this.warn, hold, size, lean, this.raised++ % 4 == 0, this.victim, living -> {
            if (this.struck.add(living.getUUID())) {
                this.hit.accept(living);
            }
        });
        this.boss.level().addFreshEntity(spike);
        return this;
    }

    /** A row that runs away from {@code origin}, one spike every {@code spacing} blocks and {@code pace} blocks per tick. */
    public BossSpikes row(Vec3 origin, Vec3 direction, double from, double to, double spacing, int strike, double pace) {
        for (double away = from; away <= to; away += spacing) {
            float size = 0.85F + this.boss.getRandom().nextFloat() * 0.35F;
            one(origin.add(direction.scale(away)), strike + (int) ((away - from) / pace), size, HOLD_TICKS);
        }
        return this;
    }

    /** {@code count} spikes in a circle that all strike together. */
    public BossSpikes ring(Vec3 centre, double radius, int count, int strike, float size, int hold) {
        for (int i = 0; i < count; i++) {
            double angle = Math.PI * 2.0D * i / count;
            one(centre.add(Math.cos(angle) * radius, 0.0D, Math.sin(angle) * radius), strike, size, hold);
        }
        return this;
    }

    /** Like {@link #ring}, but they bend {@code lean} degrees to the middle as they strike, like the fingers of a hand. */
    public BossSpikes grip(Vec3 centre, double radius, int count, int strike, float size, int hold, float lean) {
        for (int i = 0; i < count; i++) {
            double angle = Math.PI * 2.0D * i / count;
            raise(centre.add(Math.cos(angle) * radius, 0.0D, Math.sin(angle) * radius), strike, size, hold,
                    (float) Math.toDegrees(angle) + 90.0F, lean);
        }
        return this;
    }
}
