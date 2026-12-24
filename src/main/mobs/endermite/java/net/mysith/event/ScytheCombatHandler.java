package net.mysith.event;

import com.Momik.usless_mobs.Usless_mobs;
import com.Momik.usless_mobs.registry.EditionRegister;
import net.minecraft.ChatFormatting;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.event.entity.living.LivingDeathEvent;
import net.minecraftforge.event.entity.living.LivingHurtEvent;
import net.minecraftforge.event.entity.player.CriticalHitEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import net.mysith.item.ScytheItem;
import net.mysith.item.SoulContainerItem;
import net.mysith.registry.ModItems;
import org.joml.Vector3f;

@Mod.EventBusSubscriber(modid = Usless_mobs.MODID)
public class ScytheCombatHandler {

    private static final String SOUL_STACKS_KEY = "MysithSoulStacks";
    private static final String LAST_KILL_KEY = "MysithLastKill";
    private static final int MAX_STACKS = 10;
    private static final long STACK_DECAY_TICKS = 200; // 10 sec

    @SubscribeEvent
    public static void onCritHit(CriticalHitEvent event) {
        Player player = event.getEntity();
        if (ModItems.isReaperScythe(player.getMainHandItem())) {
            // 2.0x crit statt vanilla 1.5x
            event.setDamageModifier(2.0F);
        }
    }

    @SubscribeEvent
    public static void onKillHeal(LivingDeathEvent event) {
        if (!(event.getSource().getEntity() instanceof Player killer)) return;
        ItemStack weapon = killer.getMainHandItem();
        if (!ModItems.isReaperScythe(weapon)) return;

        // Passive Heilung: 0.5 HP pro Kill
        killer.heal(0.5F);

        // Sith scythe: every kill feeds the sleeping eye; the 30th wakes it
        if (ScytheItem.hasEye(weapon)
                && ScytheItem.addEyeKill(weapon, killer.level().getGameTime())
                && killer.level() instanceof ServerLevel sl) {
            killer.displayClientMessage(Component.translatable("item.usless_mobs.sith_scythe.eye_open")
                    .withStyle(ChatFormatting.DARK_RED, ChatFormatting.ITALIC), true);
            sl.playSound(null, killer.blockPosition(), SoundEvents.WARDEN_HEARTBEAT,
                    SoundSource.PLAYERS, 1.0F, 0.6F);
            sl.playSound(null, killer.blockPosition(), SoundEvents.ENDER_EYE_DEATH,
                    SoundSource.PLAYERS, 0.8F, 0.5F);
            sl.sendParticles(new DustParticleOptions(new Vector3f(0.75F, 0.05F, 0.08F), 1.4F),
                    killer.getX(), killer.getY(1.0D), killer.getZ(), 40, 0.9D, 0.7D, 0.9D, 0.02D);
        }

        // Soul-Stack erhöhen (max 10)
        CompoundTag data = killer.getPersistentData();
        int stacks = data.getInt(SOUL_STACKS_KEY);
        stacks = Math.min(MAX_STACKS, stacks + 1);
        data.putInt(SOUL_STACKS_KEY, stacks);
        data.putLong(LAST_KILL_KEY, killer.level().getGameTime());

        // Soul Container im Inventar füllen
        for (int i = 0; i < killer.getInventory().getContainerSize(); i++) {
            ItemStack invStack = killer.getInventory().getItem(i);
            if (EditionRegister.is(invStack, ModItems.SOUL_CONTAINER)) {
                if (SoulContainerItem.addSoul(invStack)) break;
            }
        }
    }

    @SubscribeEvent
    public static void onAttack(LivingHurtEvent event) {
        if (!(event.getSource().getEntity() instanceof Player attacker)) return;
        ItemStack weapon = attacker.getMainHandItem();
        if (!ModItems.isReaperScythe(weapon)) return;

        // Decay Soul-Stacks wenn zu lange her
        CompoundTag data = attacker.getPersistentData();
        long lastKill = data.getLong(LAST_KILL_KEY);
        long now = attacker.level().getGameTime();
        if (now - lastKill > STACK_DECAY_TICKS) {
            data.putInt(SOUL_STACKS_KEY, 0);
            return;
        }

        // Bonus-Damage pro Stack (+1.0 pro Stack, max +10)
        int stacks = data.getInt(SOUL_STACKS_KEY);
        if (stacks > 0) {
            event.setAmount(event.getAmount() + stacks * 1.0F);
        }

        // Curse Mode: HP < 30% → 2x damage
        if (attacker.getHealth() / attacker.getMaxHealth() < 0.3F) {
            event.setAmount(event.getAmount() * 2.0F);
        }
    }

    public static int getSoulStacks(Player player) {
        CompoundTag data = player.getPersistentData();
        long lastKill = data.getLong(LAST_KILL_KEY);
        long now = player.level().getGameTime();
        if (now - lastKill > STACK_DECAY_TICKS) {
            data.putInt(SOUL_STACKS_KEY, 0);
            return 0;
        }
        return data.getInt(SOUL_STACKS_KEY);
    }
}
