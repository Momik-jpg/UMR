package com.Momik.usless_mobs.registry;

import net.minecraft.core.Registry;
import net.minecraft.resources.ResourceKey;
import net.minecraftforge.eventbus.api.IEventBus;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.RegistryObject;

import java.util.Collection;
import java.util.function.Supplier;

/**
 * A {@link DeferredRegister} that leaves out what the build edition does not include (see {@link EditionRegister}):
 * UMR Complete registers everything, the core edition skips UMR Repath content. Same calls as a DeferredRegister.
 */
public final class EditionDeferredRegister<T> {
    private final DeferredRegister<T> register;

    private EditionDeferredRegister(DeferredRegister<T> register) {
        this.register = register;
    }

    public static <T> EditionDeferredRegister<T> of(DeferredRegister<T> register) {
        return new EditionDeferredRegister<>(register);
    }

    public <I extends T> RegistryObject<I> register(String name, Supplier<? extends I> supplier) {
        return EditionRegister.register(this.register, name, supplier);
    }

    public void register(IEventBus bus) {
        this.register.register(bus);
    }

    public Collection<RegistryObject<T>> getEntries() {
        return this.register.getEntries();
    }

    public ResourceKey<? extends Registry<T>> getRegistryKey() {
        return this.register.getRegistryKey();
    }
}
