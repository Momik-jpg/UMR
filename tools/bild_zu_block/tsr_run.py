"""TripoSR auf der CPU: eine Ansicht aus dem 6-Ansichten-Bogen -> 3D-Netz (.obj).
Aufruf: tsr_run.py <bogen.png> <ansicht> <aus.obj> [marching-cubes-aufloesung]"""
import sys, time
sys.path.insert(0, '/home/user/b2m/TripoSR')
import numpy as np, torch
from PIL import Image
import b2m_ref as R
from tsr.system import TSR

sheet, view, out = sys.argv[1], sys.argv[2], sys.argv[3]
res = int(sys.argv[4]) if len(sys.argv) > 4 else 192
V = R.views(sheet); v = V[view]
x0, y0, x1, y1 = v['bbox']
img = v['img'][y0:y1, x0:x1].astype(np.float32) / 255
m = v['mask'][y0:y1, x0:x1].astype(np.float32)[..., None]
img = img * m + 0.5 * (1 - m)                      # grauer Hintergrund wie TripoSR erwartet
h, w = m.shape[:2]; S = int(max(h, w) / 0.85)
can = np.full((S, S, 3), 0.5, np.float32)
can[(S - h) // 2:(S - h) // 2 + h, (S - w) // 2:(S - w) // 2 + w] = img
im = Image.fromarray((can * 255).astype(np.uint8)).resize((512, 512), Image.LANCZOS)
im.save(out.replace('.obj', '_in.png'))
t = time.time()
model = TSR.from_pretrained('stabilityai/TripoSR', config_name='config.yaml', weight_name='model.ckpt')
model.renderer.set_chunk_size(8192)
with torch.no_grad():
    codes = model([im], device='cpu')
    meshes = model.extract_mesh(codes, True, resolution=res)
meshes[0].export(out)
print('fertig', out, round(time.time() - t), 's')
