package com.Momik.usless_mobs.compat.curios;

import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.item.PathCrownItem;
import com.Momik.usless_mobs.registry.EditionRegister;
import com.Momik.usless_mobs.registry.ModItems;
import java.util.function.Supplier;
import net.minecraft.core.Direction;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.common.capabilities.Capability;
import net.minecraftforge.common.capabilities.ICapabilityProvider;
import net.minecraftforge.common.util.LazyOptional;
import net.minecraftforge.event.AttachCapabilitiesEvent;
import net.minecraftforge.eventbus.api.IEventBus;
import net.minecraftforge.fml.event.lifecycle.FMLClientSetupEvent;
import net.minecraftforge.fml.loading.FMLEnvironment;
import net.minecraftforge.registries.RegistryObject;
import top.theillusivec4.curios.api.CuriosCapability;
import top.theillusivec4.curios.api.client.CuriosRendererRegistry;
import top.theillusivec4.curios.api.type.capability.ICurio;

// Curios integration. NEVER reference this class without first checking
// ModList.get().isLoaded("curios") — otherwise classloading will fail when
// Curios is absent because of the top.theillusivec4.* imports.
public final class CuriosCompat {

    private static final ResourceLocation CAP_ID =
            ResourceLocation.tryBuild(Usless_mobs.MODID, "king_slime_crown_curio");
    private static final ResourceLocation BEARCLAW_CAP_ID =
            ResourceLocation.tryBuild(Usless_mobs.MODID, "bearclaw_necklace_curio");
    private static final ResourceLocation PATH_CROWN_CAP_ID =
            ResourceLocation.tryBuild(Usless_mobs.MODID, "path_crown_curio");

    private CuriosCompat() {}

    public static void init(IEventBus modEventBus) {
        MinecraftForge.EVENT_BUS.addGenericListener(ItemStack.class, CuriosCompat::onAttachCapabilities);
        if (FMLEnvironment.dist == Dist.CLIENT) {
            modEventBus.addListener(CuriosCompat::onClientSetup);
        }
    }

    private static void onAttachCapabilities(AttachCapabilitiesEvent<ItemStack> event) {
        ItemStack stack = event.getObject();
        if (EditionRegister.is(stack, ModItems.KING_SLIME_KRONE)
                || EditionRegister.is(stack, ModItems.NETHERITE_KINGS_KRONE)) {
            ICurio curio = new KingSlimeCrownCurio(stack);
            event.addCapability(CAP_ID, new SimpleCurioProvider(curio));
        }
        if (stack.getItem() == ModItems.BEARCLAW_NECKLACE.get()
                || EditionRegister.is(stack, ModItems.AWAKENED_BEARCLAW_NECKLACE)) {
            ICurio curio = new BearclawNecklaceCurio(stack);
            event.addCapability(BEARCLAW_CAP_ID, new SimpleCurioProvider(curio));
        }
        if (stack.getItem() instanceof PathCrownItem crown) {
            ICurio curio = new PathCrownCurio(stack, crown.getPath());
            event.addCapability(PATH_CROWN_CAP_ID, new SimpleCurioProvider(curio));
        }
    }

    private static void onClientSetup(FMLClientSetupEvent event) {
        event.enqueueWork(() -> {
            registerRenderer(ModItems.KING_SLIME_KRONE, KingSlimeCrownCurioRenderer::new);
            registerRenderer(ModItems.NETHERITE_KINGS_KRONE, KingSlimeCrownCurioRenderer::new);
            registerRenderer(ModItems.VOID_REAPER_KING, KingSlimeCrownCurioRenderer::new);
            registerRenderer(ModItems.GOD_KING, KingSlimeCrownCurioRenderer::new);
            registerRenderer(ModItems.LIVING_KING, KingSlimeCrownCurioRenderer::new);
            registerRenderer(ModItems.ROYAL_VOID_CROWN, PathCrownCurioRenderer::new);
            registerRenderer(ModItems.ROYAL_CELESTIAL_CROWN, PathCrownCurioRenderer::new);
            registerRenderer(ModItems.ROYAL_LIVING_CROWN, PathCrownCurioRenderer::new);
            registerRenderer(ModItems.ROYAL_BALANCE_CROWN, PathCrownCurioRenderer::new);
            registerRenderer(ModItems.TRUE_CROWN, PathCrownCurioRenderer::new);
            registerRenderer(ModItems.BEARCLAW_NECKLACE, BearclawNecklaceCurioRenderer::new);
            registerRenderer(ModItems.AWAKENED_BEARCLAW_NECKLACE, BearclawNecklaceCurioRenderer::new);
        });
    }

    /** Repath crowns and the awakened necklace are not registered in the core edition. */
    private static void registerRenderer(RegistryObject<? extends Item> item,
                                         Supplier<top.theillusivec4.curios.api.client.ICurioRenderer> renderer) {
        if (EditionRegister.has(item)) {
            CuriosRendererRegistry.register(item.get(), renderer);
        }
    }

    // Minimal ICapabilityProvider wrapping a single ICurio instance.
    private static final class SimpleCurioProvider implements ICapabilityProvider {
        private final LazyOptional<ICurio> opt;

        SimpleCurioProvider(ICurio curio) {
            this.opt = LazyOptional.of(() -> curio);
        }

        @Override
        public <T> LazyOptional<T> getCapability(
                Capability<T> cap,
                Direction side) {
            return CuriosCapability.ITEM.orEmpty(cap, opt);
        }
    }
}
