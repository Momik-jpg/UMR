package com.Momik.usless_mobs.gametest;

import com.Momik.usless_mobs.entity.Companions;
import com.Momik.usless_mobs.entity.LivingBatEntity;
import com.Momik.usless_mobs.entity.LivingPolarBearEntity;
import com.Momik.usless_mobs.registry.ModEntities;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.animal.Wolf;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;

/** Companions that catch up with their owner must land where their own body fits. */
@GameTestHolder("usless_mobs")
@PrefixGameTestTemplate(false)
public final class CompanionsGameTests {
    private CompanionsGameTests() {
    }

    @GameTest(template = "umr_combat_empty")
    public static void bearCatchesUpOnOpenGround(GameTestHelper helper) {
        fill(helper, 0, Blocks.STONE);
        Mob owner = still(helper.spawn(EntityType.VILLAGER, new Vec3(4.5D, 1.0D, 4.5D)));
        LivingPolarBearEntity bear = helper.spawn(ModEntities.LIVING_POLAR_BEAR.get(), new Vec3(1.5D, 1.0D, 1.5D));
        still(bear);
        boolean moved = false;
        for (int i = 0; i < 20 && !moved; i++) { // each call tries ten random spots, some lie outside the small floor
            moved = Companions.toOwner(bear, owner);
        }
        helper.assertTrue(moved, "Bear found no spot on open ground");
        helper.assertTrue(helper.getLevel().noCollision(bear), "Bear landed inside a block");
        helper.assertTrue(bear.distanceTo(owner) < 6.0F, "Bear landed too far away");
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty")
    public static void bearStaysOutOfNarrowTunnel(GameTestHelper helper) {
        for (int y = 0; y < 6; y++) {
            fill(helper, y, Blocks.STONE);
        }
        for (int z = 0; z < 8; z++) {
            helper.setBlock(new BlockPos(4, 1, z), Blocks.AIR);
            helper.setBlock(new BlockPos(4, 2, z), Blocks.AIR);
        }
        Mob owner = still(helper.spawn(EntityType.VILLAGER, new Vec3(4.5D, 1.0D, 4.5D)));
        LivingPolarBearEntity bear = ModEntities.LIVING_POLAR_BEAR.get().create(helper.getLevel());
        Vec3 away = helper.absoluteVec(new Vec3(4.5D, 40.0D, 4.5D));
        bear.moveTo(away);
        for (int i = 0; i < 20; i++) {
            if (Companions.toOwner(bear, owner)) {
                helper.assertTrue(helper.getLevel().noCollision(bear), "Bear was put into the tunnel wall");
                bear.moveTo(away);
            }
        }
        bear.discard();
        helper.succeed();
    }

    @GameTest(template = "umr_combat_empty")
    public static void petsAndCompanionsBelongToTheirOwner(GameTestHelper helper) {
        UUID owner = UUID.randomUUID();
        Wolf wolf = helper.spawn(EntityType.WOLF, new Vec3(2.5D, 1.0D, 2.5D));
        LivingBatEntity stranger = helper.spawn(ModEntities.LIVING_BAT.get(), new Vec3(4.5D, 2.0D, 4.5D));
        helper.assertTrue(!Companions.belongsTo(wolf, owner), "A wild wolf belongs to nobody");
        wolf.setOwnerUUID(owner);
        helper.assertTrue(Companions.belongsTo(wolf, owner), "The tamed wolf belongs to its owner");
        helper.assertTrue(!Companions.belongsTo(wolf, UUID.randomUUID()), "The wolf belongs to one owner only");
        helper.assertTrue(!Companions.belongsTo(stranger, owner) && !Companions.belongsTo(wolf, null), "Wrong owner");
        helper.succeed();
    }

    private static Mob still(Mob mob) {
        mob.setNoAi(true);
        return mob;
    }

    private static void fill(GameTestHelper helper, int y, Block block) {
        for (int x = 0; x < 8; x++) {
            for (int z = 0; z < 8; z++) {
                helper.setBlock(new BlockPos(x, y, z), block);
            }
        }
    }
}
