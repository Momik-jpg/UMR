#!/bin/bash
# Drache aus Referenz 3: Teile-Generator (eigene saubere Bemalung; PROJ=1 = Bildfarben projizieren) -> blockforge
set -e
W=$(dirname "$(readlink -f "$0")"); GEN=${GEN:-$W/beispiel_glutdrache}; BF=${BF:-/home/user/blockforge/target/release/blockforge}
REF=${REF:-/mnt/project-files/voxel-drache/referenz3/referenz3.png}
for var in eckig rund; do
  O=/tmp/ref3_$var; R=0; [ $var = rund ] && R=1
  RUND=$R python3 $GEN/drache_ref3.py $O >/dev/null
  python3 $GEN/anim_ref3.py $O/voxel_drache.animation.json >/dev/null 2>&1 || true
  if [ "${PROJ:-0}" = 1 ]; then python3 $W/b2m_paint.py $O/intern.json $O/voxel_drache.png $REF $O/voxel_drache.png --kalib $GEN/kalib_ref3.json | tail -1; fi
  cd $O; $BF import voxel_drache.geo.json --texture voxel_drache.png -o glutdrache.bf --force >/dev/null
  for v in front side iso; do $BF render glutdrache.bf --view $v --size 512 -o q_$v.png >/dev/null; done
  $BF render glutdrache.bf --view front --pose root=0,180,0 --size 512 -o q_back.png >/dev/null
done
