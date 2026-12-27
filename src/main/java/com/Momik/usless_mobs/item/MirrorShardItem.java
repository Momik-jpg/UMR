package com.Momik.usless_mobs.item;

import com.Momik.usless_mobs.entity.MirrorDecoyEntity;
import com.Momik.usless_mobs.registry.ModEntities;
import com.Momik.usless_mobs.registry.ModSounds;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;

/** Dropped by the Mirror Mage: leaves an image of the player behind that monsters attack instead of him. */
public class MirrorShardItem extends Item {
    public static final int COOLDOWN = 600;

    public MirrorShardItem(Properties properties) {
        super(properties);
    }

    @Override
    public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
        ItemStack stack = player.getItemInHand(hand);
        if (level instanceof ServerLevel server) {
            MirrorDecoyEntity decoy = ModEntities.MIRROR_DECOY.get().create(server);
            if (decoy == null) {
                return InteractionResultHolder.fail(stack);
            }
            decoy.mirror(player);
            server.addFreshEntity(decoy);
            decoy.lure();
            // those that had already seen him forget him
            for (Mob mob : server.getEntitiesOfClass(Mob.class, player.getBoundingBox().inflate(MirrorDecoyEntity.LURE_RANGE), mob -> mob.getTarget() == decoy)) {
                mob.setLastHurtByMob(null);
            }
            server.playSound(null, player.blockPosition(), ModSounds.MIRROR_MAGE_SWAP.get(), SoundSource.PLAYERS, 1.0F, 1.2F);
            player.getCooldowns().addCooldown(this, COOLDOWN);
            stack.hurtAndBreak(1, player, broken -> broken.broadcastBreakEvent(hand));
        }
        return InteractionResultHolder.sidedSuccess(stack, level.isClientSide);
    }
}
