package com.Momik.usless_mobs.client;

import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.entity.boss.BossMark;
import com.Momik.usless_mobs.network.BossMarkPacket;
import com.mojang.blaze3d.vertex.DefaultVertexFormat;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.blaze3d.vertex.VertexFormat;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.util.Mth;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.VoxelShape;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.ClientPlayerNetworkEvent;
import net.minecraftforge.client.event.RenderLevelStageEvent;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import org.joml.Matrix4f;

/**
 * Paints the warnings of the bosses ({@link BossMark}) on the ground: pixels of a quarter block that lie on whatever
 * block is there, a strong outline, and a fill that reaches the outline on the tick the attack lands.
 */
@Mod.EventBusSubscriber(modid = Usless_mobs.MODID, value = Dist.CLIENT)
public final class BossMarkRenderer {
    private static final double PIXEL = 0.25D;
    /** Ticks a mark flashes after the hit. */
    private static final int FLASH = 5;
    private static final int SAFE_COLOUR = 0x4CFF5A;
    private static final double LIFT = 0.02D;

    private static final Map<Long, Painted> MARKS = new HashMap<>();

    private BossMarkRenderer() {
    }

    /** One pixel: its corner, the share of the warning after which the fill reaches it, and what it belongs to. */
    private record Pixel(float x, float y, float z, float reached, boolean edge, boolean safe, boolean dark) {
    }

    private static final class Painted {
        private final BossMark mark;
        private final List<Pixel> pixels;
        private int age;

        private Painted(BossMark mark, List<Pixel> pixels) {
            this.mark = mark;
            this.pixels = pixels;
            this.age = mark.age();
        }
    }

    public static void accept(int bossId, int slot, BossMark mark) {
        ClientLevel level = Minecraft.getInstance().level;
        if (mark == null || level == null) {
            MARKS.keySet().removeIf(key -> (int) (key >> 32) == bossId && (slot == BossMarkPacket.ALL_SLOTS || key.intValue() == slot));
            return;
        }
        MARKS.put((long) bossId << 32 | slot, new Painted(mark, pixels(level, mark)));
    }

    @SubscribeEvent
    public static void onTick(TickEvent.ClientTickEvent event) {
        if (event.phase == TickEvent.Phase.END && !Minecraft.getInstance().isPaused()) {
            MARKS.values().removeIf(painted -> ++painted.age > painted.mark.warn() + (lands(painted.mark) ? FLASH : 0));
        }
    }

    /** Discs, sectors and lanes hit at the end of their warning; waves and zones are dangerous all along. */
    private static boolean lands(BossMark mark) {
        return mark.shape() != BossMark.Shape.WAVE && mark.shape() != BossMark.Shape.ZONE;
    }

    @SubscribeEvent
    public static void onLogout(ClientPlayerNetworkEvent.LoggingOut event) {
        MARKS.clear();
    }

    // ------------------------------------------------------------------------------------ shape to pixels
    private static List<Pixel> pixels(ClientLevel level, BossMark mark) {
        List<Pixel> pixels = new ArrayList<>();
        Map<Long, Double> floors = new HashMap<>();
        Vec3 centre = mark.centre();
        double reach = mark.reach() + PIXEL;
        double x0 = Math.floor((centre.x - reach) / PIXEL) * PIXEL;
        double z0 = Math.floor((centre.z - reach) / PIXEL) * PIXEL;
        int steps = Mth.ceil(2.0D * reach / PIXEL) + 1;
        for (int ix = 0; ix <= steps; ix++) {
            for (int iz = 0; iz <= steps; iz++) {
                double x = x0 + ix * PIXEL;
                double z = z0 + iz * PIXEL;
                double dx = x + PIXEL / 2 - centre.x;
                double dz = z + PIXEL / 2 - centre.z;
                double inside = depth(mark, dx, dz);
                if (inside <= 0.0D) {
                    continue;
                }
                int bx = Mth.floor(x);
                int bz = Mth.floor(z);
                double floor = floors.computeIfAbsent(BlockPos.asLong(bx, 0, bz), k -> floor(level, bx, centre.y, bz));
                if (Double.isNaN(floor)) {
                    continue;
                }
                double distance = Math.hypot(dx, dz);
                double way = mark.shape() == BossMark.Shape.LANE
                        ? dx * Math.cos(mark.yaw()) + dz * Math.sin(mark.yaw()) : distance;
                boolean safe = mark.gap() > 0.0F && inGap(mark, dx, dz);
                pixels.add(new Pixel((float) (x - centre.x), (float) (floor - centre.y + LIFT), (float) (z - centre.z),
                        (float) (mark.shape() == BossMark.Shape.WAVE ? distance : way / mark.reach()),
                        inside <= PIXEL * 1.05D, safe, (Math.floorMod(Math.round(x / PIXEL), 2) ^ Math.floorMod(Math.round(z / PIXEL), 2)) == 0));
            }
        }
        return pixels;
    }

    /** How far a point lies inside the shape (blocks to the nearest border), 0 or less outside. */
    private static double depth(BossMark mark, double dx, double dz) {
        double distance = Math.hypot(dx, dz);
        double c = Math.cos(mark.yaw());
        double s = Math.sin(mark.yaw());
        double along = dx * c + dz * s;
        double aside = Math.abs(-dx * s + dz * c);
        return switch (mark.shape()) {
            case DISC, WAVE, ZONE -> mark.reach() - distance;
            case SECTOR -> {
                double angle = Math.toRadians(mark.spread()) - Math.abs(Math.atan2(aside, along));
                double side = angle >= Math.PI / 2 ? distance : distance * Math.sin(angle);
                yield Math.min(mark.reach() - distance, side);
            }
            case LANE -> Math.min(Math.min(along, mark.reach() - along), mark.spread() - aside);
        };
    }

    private static boolean inGap(BossMark mark, double dx, double dz) {
        double turn = Math.atan2(dz, dx) - mark.yaw();
        return Math.abs(Math.atan2(Math.sin(turn), Math.cos(turn))) <= Math.toRadians(mark.gap());
    }

    /** Top of the ground in this column, at most two blocks above or four below the mark; NaN = no ground. */
    private static double floor(ClientLevel level, int x, double y, int z) {
        BlockPos.MutableBlockPos pos = new BlockPos.MutableBlockPos(x, Mth.floor(y + 0.01D) + 1, z);
        boolean open = level.getBlockState(pos).getCollisionShape(level, pos).isEmpty();
        for (int step = 0; step < 6; step++) {
            pos.move(Direction.DOWN);
            VoxelShape shape = level.getBlockState(pos).getCollisionShape(level, pos);
            if (!shape.isEmpty()) {
                if (open) {
                    return pos.getY() + shape.max(Direction.Axis.Y);
                }
            } else {
                open = true;
            }
        }
        return Double.NaN;
    }

    // ------------------------------------------------------------------------------------ drawing
    @SubscribeEvent
    public static void onRender(RenderLevelStageEvent event) {
        if (event.getStage() != RenderLevelStageEvent.Stage.AFTER_ENTITIES || MARKS.isEmpty()) {
            return;
        }
        Vec3 camera = event.getCamera().getPosition();
        PoseStack pose = event.getPoseStack();
        MultiBufferSource.BufferSource buffers = Minecraft.getInstance().renderBuffers().bufferSource();
        VertexConsumer buffer = buffers.getBuffer(Paint.GROUND);
        for (Painted painted : MARKS.values()) {
            Vec3 at = painted.mark.centre().subtract(camera);
            pose.pushPose();
            pose.translate(at.x, at.y, at.z);
            draw(buffer, pose.last().pose(), painted, painted.age + event.getPartialTick());
            pose.popPose();
        }
        buffers.endBatch(Paint.GROUND);
    }

    private static void draw(VertexConsumer buffer, Matrix4f matrix, Painted painted, float age) {
        BossMark mark = painted.mark;
        boolean wave = mark.shape() == BossMark.Shape.WAVE;
        float share = Mth.clamp(age / mark.warn(), 0.0F, 1.0F);
        boolean zone = mark.shape() == BossMark.Shape.ZONE;
        float front = wave ? Mth.lerp(share, mark.spread(), mark.reach()) : zone ? 1.0F : share;
        float flash = Mth.clamp((age - mark.warn()) / FLASH, 0.0F, 1.0F);
        boolean hit = lands(mark) && age >= mark.warn();
        // the outline blinks faster in the last third
        float blink = share > 0.66F && lands(mark) && !hit && ((int) (age / 2.0F) & 1) == 0 ? 0.65F : 1.0F;
        for (Pixel pixel : painted.pixels) {
            int colour = pixel.safe ? SAFE_COLOUR : mark.colour();
            float alpha;
            float white = 0.0F;
            if (wave) {
                float behind = front - pixel.reached;
                if (behind < -0.3F || behind > 1.2F) {
                    continue;
                }
                alpha = behind < 0.35F ? 0.95F : 0.5F * (1.2F - behind);
                white = behind < 0.1F ? 0.45F : 0.0F;
            } else if (hit) {
                alpha = (pixel.safe ? 0.25F : 0.85F) * (1.0F - flash);
                white = pixel.safe ? 0.0F : 0.55F * (1.0F - flash);
            } else if (pixel.edge) {
                alpha = 0.92F * blink;
            } else if (pixel.safe) {
                alpha = pixel.dark ? 0.34F : 0.24F;
            } else if (pixel.reached <= front) {
                alpha = pixel.dark ? 0.62F : 0.48F;
                white = !zone && front - pixel.reached < 0.05F ? 0.35F : 0.0F;
            } else {
                alpha = pixel.dark ? 0.22F : 0.12F;
            }
            float shade = pixel.dark ? 0.88F : 1.0F;
            float r = Mth.lerp(white, (colour >> 16 & 255) / 255.0F * shade, 1.0F);
            float g = Mth.lerp(white, (colour >> 8 & 255) / 255.0F * shade, 1.0F);
            float b = Mth.lerp(white, (colour & 255) / 255.0F * shade, 1.0F);
            float x1 = pixel.x + (float) PIXEL;
            float z1 = pixel.z + (float) PIXEL;
            buffer.vertex(matrix, pixel.x, pixel.y, pixel.z).color(r, g, b, alpha).endVertex();
            buffer.vertex(matrix, pixel.x, pixel.y, z1).color(r, g, b, alpha).endVertex();
            buffer.vertex(matrix, x1, pixel.y, z1).color(r, g, b, alpha).endVertex();
            buffer.vertex(matrix, x1, pixel.y, pixel.z).color(r, g, b, alpha).endVertex();
        }
    }

    /** Plain see-through colour at full brightness that lies on the ground without flickering. */
    private static final class Paint extends RenderType {
        private static final RenderType GROUND = create("usless_mobs_boss_mark", DefaultVertexFormat.POSITION_COLOR,
                VertexFormat.Mode.QUADS, 1 << 18, false, false, CompositeState.builder()
                        .setShaderState(POSITION_COLOR_SHADER)
                        .setTransparencyState(TRANSLUCENT_TRANSPARENCY)
                        .setCullState(NO_CULL)
                        .setLayeringState(VIEW_OFFSET_Z_LAYERING)
                        .setWriteMaskState(COLOR_WRITE)
                        .createCompositeState(false));

        private Paint(String name, VertexFormat format, VertexFormat.Mode mode, int size, boolean crumbling, boolean sort,
                      Runnable setup, Runnable clear) {
            super(name, format, mode, size, crumbling, sort, setup, clear);
        }
    }
}
