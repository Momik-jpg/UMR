package com.Momik.usless_mobs.entity;

/**
 * Body of a young mob next to its parent. Everything is drawn at half size like the hitbox; on top of that the head is
 * larger, the neck and ears shorter, and the legs stubby (calf, lamb, cub) or long (foal, cria).
 *
 * @param head factor of the head as it is seen (a scaled neck is taken into account)
 * @param neck factor of the neck; 1 for mobs without a {@code neck} bone
 * @param ears factor of the ears on top of the head
 * @param legs factor of the leg length
 * @param lift how far (model pixels) the large head is held up and back, so that a long muzzle stays off the ground
 * @param hip height of the hip in model pixels: the body sinks or rises by what the legs lose or gain
 */
public record BabyShape(float head, float neck, float ears, float legs, float hip, float lift) {
    /** The same shape as the parent, only half as large. */
    public static final BabyShape SMALL_ADULT = new BabyShape(1.0F, 1.0F, 1.0F, 1.0F, 0.0F, 0.0F);

    /** Size factors of this bone relative to its parent bone, or null when it keeps its size. */
    public float[] scaleOf(String bone) {
        if (bone.equals("head")) {
            return uniform(this.head / this.neck);
        }
        if (bone.equals("neck")) {
            return uniform(this.neck);
        }
        if (bone.startsWith("ear_") && !bone.startsWith("ear_tip")) {
            return uniform(this.ears);
        }
        // only the upper leg: the shin and foot bones hang on it
        if (this.legs != 1.0F && bone.startsWith("leg_") && !bone.endsWith("_lower") && !bone.endsWith("_fleece")) {
            return new float[] {1.0F, this.legs, 1.0F};
        }
        return null;
    }

    /** How far (model pixels) the body sinks so that the feet stay on the ground. */
    public float drop() {
        return this.hip * (1.0F - this.legs);
    }

    private static float[] uniform(float factor) {
        return factor == 1.0F ? null : new float[] {factor, factor, factor};
    }
}
