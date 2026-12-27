package net.mysith.event;

import com.Momik.usless_mobs.Usless_mobs;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.damagesource.DamageTypes;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.level.block.Blocks;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.event.entity.EntityJoinLevelEvent;
import net.minecraftforge.event.entity.living.LivingDamageEvent;
import net.minecraftforge.event.level.LevelEvent;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import net.mysith.enchantment.SlipperyCurseEnchantment;
import net.mysith.registry.ModEnchantments;

import java.util.HashMap;
import java.util.Iterator;
import java.util.Map;
import java.util.WeakHashMap;

/** The two sides of the Curse of Slippery: weapons slip away in a fight, and a bubble column washes the jelly off. */
@Mod.EventBusSubscriber(modid = Usless_mobs.MODID)
public final class SlipperyCurseHandler {
    /** Ticks a thrown weapon has to spend in the bubbles. */
    public static final int WASH_TICKS = 40;

    /** Slippery weapons lying in the world, with the ticks they have been washed for. */
    private static final Map<ServerLevel, Map<ItemEntity, Integer>> LYING = new WeakHashMap<>();

    private SlipperyCurseHandler() {
    }

    @SubscribeEvent(priority = EventPriority.LOWEST)
    public static void onDamage(LivingDamageEvent event) {
        if (event.getAmount() <= 0.0F) {
            return;
        }
        if (event.getEntity() instanceof ServerPlayer victim) {
            maySlip(victim);
        }
        DamageSource source = event.getSource();
        // only blows with the weapon itself, not arrows or thorns
        if (source.is(DamageTypes.PLAYER_ATTACK)
                && source.getDirectEntity() instanceof ServerPlayer attacker && attacker != event.getEntity()) {
            maySlip(attacker);
        }
    }

    private static void maySlip(ServerPlayer player) {
        if (player.isAlive() && !player.isCreative() && SlipperyCurseEnchantment.isOn(player.getMainHandItem())
                && player.getRandom().nextFloat() < SlipperyCurseEnchantment.SLIP_CHANCE) {
            SlipperyCurseEnchantment.slip(player);
        }
    }

    @SubscribeEvent
    public static void onJoinLevel(EntityJoinLevelEvent event) {
        if (event.getLevel() instanceof ServerLevel level && event.getEntity() instanceof ItemEntity item
                && SlipperyCurseEnchantment.isOn(item.getItem())) {
            LYING.computeIfAbsent(level, key -> new HashMap<>()).put(item, 0);
        }
    }

    @SubscribeEvent
    public static void onUnload(LevelEvent.Unload event) {
        if (event.getLevel() instanceof ServerLevel level) {
            LYING.remove(level);
        }
    }

    @SubscribeEvent
    public static void onLevelTick(TickEvent.LevelTickEvent event) {
        if (event.phase != TickEvent.Phase.END || !(event.level instanceof ServerLevel level)) {
            return;
        }
        Map<ItemEntity, Integer> lying = LYING.get(level);
        if (lying == null) {
            return;
        }
        for (Iterator<Map.Entry<ItemEntity, Integer>> entries = lying.entrySet().iterator(); entries.hasNext(); ) {
            Map.Entry<ItemEntity, Integer> entry = entries.next();
            ItemEntity item = entry.getKey();
            if (item.isRemoved()) {
                entries.remove();
            } else if (level.isLoaded(item.blockPosition()) && level.getBlockState(item.blockPosition()).is(Blocks.BUBBLE_COLUMN)) {
                int washed = entry.getValue() + 1;
                entry.setValue(washed);
                if (washed % 4 == 0) {
                    level.sendParticles(ParticleTypes.ITEM_SLIME, item.getX(), item.getY() + 0.3D, item.getZ(), 3, 0.2D, 0.2D, 0.2D, 0.05D);
                }
                if (washed >= WASH_TICKS) {
                    wash(level, item);
                    entries.remove();
                }
            }
        }
    }

    private static void wash(ServerLevel level, ItemEntity item) {
        ItemStack clean = item.getItem().copy();
        Map<Enchantment, Integer> enchantments = EnchantmentHelper.getEnchantments(clean);
        enchantments.remove(ModEnchantments.SLIPPERY_CURSE.get());
        EnchantmentHelper.setEnchantments(enchantments, clean);
        item.setItem(clean);
        level.playSound(null, item.blockPosition(), SoundEvents.SLIME_SQUISH, SoundSource.BLOCKS, 1.0F, 1.4F);
        level.playSound(null, item.blockPosition(), SoundEvents.PLAYER_SPLASH, SoundSource.BLOCKS, 0.6F, 1.3F);
        level.sendParticles(ParticleTypes.SPLASH, item.getX(), item.getY() + 0.4D, item.getZ(), 25, 0.3D, 0.2D, 0.3D, 0.1D);
        level.sendParticles(ParticleTypes.HAPPY_VILLAGER, item.getX(), item.getY() + 0.4D, item.getZ(), 6, 0.3D, 0.3D, 0.3D, 0.0D);
    }
}
