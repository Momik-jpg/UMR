package com.Momik.usless_mobs.item.weapon;

import com.mojang.brigadier.StringReader;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleType;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraftforge.registries.ForgeRegistries;

import java.util.Locale;

/**
 * Data of the weapon effect particles (slash crescent and glint): tint, roll in degrees, size and whether the
 * sprite is mirrored (left-to-right swing). Velocity stays free for drift.
 */
public record WeaponFxOptions(ParticleType<WeaponFxOptions> type, int color, float roll, float size, boolean mirror)
        implements ParticleOptions {

    public static Codec<WeaponFxOptions> makeCodec(ParticleType<WeaponFxOptions> type) {
        return RecordCodecBuilder.create(i -> i.group(
                Codec.INT.fieldOf("color").forGetter(WeaponFxOptions::color),
                Codec.FLOAT.fieldOf("roll").forGetter(WeaponFxOptions::roll),
                Codec.FLOAT.fieldOf("size").forGetter(WeaponFxOptions::size),
                Codec.BOOL.fieldOf("mirror").forGetter(WeaponFxOptions::mirror))
                .apply(i, (c, r, s, m) -> new WeaponFxOptions(type, c, r, s, m)));
    }

    @SuppressWarnings("deprecation")
    public static final ParticleOptions.Deserializer<WeaponFxOptions> DESERIALIZER = new ParticleOptions.Deserializer<>() {
        @Override
        public WeaponFxOptions fromCommand(ParticleType<WeaponFxOptions> type, StringReader reader) throws CommandSyntaxException {
            reader.expect(' ');
            int color = reader.readInt();
            reader.expect(' ');
            float roll = reader.readFloat();
            reader.expect(' ');
            float size = reader.readFloat();
            reader.expect(' ');
            boolean mirror = reader.readBoolean();
            return new WeaponFxOptions(type, color, roll, size, mirror);
        }

        @Override
        public WeaponFxOptions fromNetwork(ParticleType<WeaponFxOptions> type, FriendlyByteBuf buf) {
            return new WeaponFxOptions(type, buf.readInt(), buf.readFloat(), buf.readFloat(), buf.readBoolean());
        }
    };

    @Override
    public ParticleType<?> getType() {
        return type;
    }

    @Override
    public void writeToNetwork(FriendlyByteBuf buf) {
        buf.writeInt(color);
        buf.writeFloat(roll);
        buf.writeFloat(size);
        buf.writeBoolean(mirror);
    }

    @Override
    public String writeToString() {
        return String.format(Locale.ROOT, "%s %d %.1f %.2f %s", ForgeRegistries.PARTICLE_TYPES.getKey(type), color, roll, size, mirror);
    }

    /** Particle type of this mod whose data is a {@link WeaponFxOptions}. */
    public static final class Type extends ParticleType<WeaponFxOptions> {
        private final Codec<WeaponFxOptions> codec = makeCodec(this);

        @SuppressWarnings("deprecation")
        public Type() {
            super(false, DESERIALIZER);
        }

        @Override
        public Codec<WeaponFxOptions> codec() {
            return codec;
        }
    }
}
