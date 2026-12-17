package com.Momik.usless_mobs.registry;

import com.Momik.usless_mobs.UmrEdition;
import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.repath.RepathContent;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.ItemLike;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.RegistryObject;

import java.util.function.Supplier;

/**
 * Registers an object only when the build edition includes it. UMR Complete registers everything; the core edition
 * skips everything {@link RepathContent} counts as UMR Repath (bosses, paths, endgame gear). A skipped entry still gets
 * a {@link RegistryObject}, so code compiles unchanged, but it is never present: check {@link RegistryObject#isPresent()}
 * or {@link #has(RegistryObject)} before calling {@code get()} wherever core code can reach it.
 */
public final class EditionRegister {
    private EditionRegister() {}

    public static <T, I extends T> RegistryObject<I> register(DeferredRegister<T> register, String name,
                                                             Supplier<? extends I> supplier) {
        ResourceLocation id = ResourceLocation.tryBuild(Usless_mobs.MODID, name);
        if (included(id)) {
            return register.register(name, supplier);
        }
        return RegistryObject.create(id, register.getRegistryKey(), Usless_mobs.MODID);
    }

    /** True when this edition registers the given id of this mod. */
    public static boolean included(ResourceLocation id) {
        return UmrEdition.COMPLETE || !RepathContent.isCompleteOnly(id);
    }

    /** A stack of the item, or {@link ItemStack#EMPTY} when this edition does not register it. */
    public static ItemStack stack(RegistryObject<? extends ItemLike> item) {
        return has(item) ? new ItemStack(item.get()) : ItemStack.EMPTY;
    }

    /** A stack of the item, or {@link ItemStack#EMPTY} when this edition does not register it. */
    public static ItemStack stack(RegistryObject<? extends ItemLike> item, int count) {
        return has(item) ? new ItemStack(item.get(), count) : ItemStack.EMPTY;
    }

    /** {@code stack.is(item)}, false when this edition does not register the item. */
    public static boolean is(ItemStack stack, RegistryObject<? extends Item> item) {
        return has(item) && stack.is(item.get());
    }

    /** {@code state.is(block)}, false when this edition does not register the block. */
    public static boolean is(BlockState state, RegistryObject<? extends Block> block) {
        return has(block) && state.is(block.get());
    }

    /** Null-safe presence check for optional (Complete-only) registry objects. */
    public static boolean has(RegistryObject<?> object) {
        return object != null && object.isPresent();
    }
}
