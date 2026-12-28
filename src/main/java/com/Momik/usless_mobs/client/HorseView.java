package com.Momik.usless_mobs.client;

import net.minecraft.client.Minecraft;
import net.minecraft.world.entity.Entity;

/** In first person the rider's own horse lowers its head and neck, so that it does not block the view. */
public final class HorseView {
    public static final float NECK_DIP = 26.0F;

    private HorseView() {}

    public static boolean lowersNeck(Entity mount) {
        Minecraft minecraft = Minecraft.getInstance();
        return minecraft.options.getCameraType().isFirstPerson() && minecraft.getCameraEntity() != null
                && minecraft.getCameraEntity().getVehicle() == mount;
    }
}
