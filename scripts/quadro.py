"""Renderiza quadros soltos para teste. uso: blender -b filme.blend --python quadro.py -- pasta escala amostras S2:40 S7:150 ..."""
import bpy, sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comum import *
A = sys.argv[sys.argv.index("--") + 1:]; sc = bpy.context.scene; sc.render.resolution_percentage = int(A[1]); sc.eevee.taa_render_samples = int(A[2]); os.makedirs(A[0], exist_ok=True)
for kv in [a for a in A[3:] if "=" in a]:
    k, v = kv.split("="); setattr(sc.eevee, k, type(getattr(sc.eevee, k))(v if not isinstance(getattr(sc.eevee, k), bool) else v == "1"))
for x in [a for a in A[3:] if ":" in a]:
    s, f = x.split(":"); sc.camera = bpy.data.objects["CAM_" + s]; t = time.time(); sc.frame_set(q0(s) + int(f)); sc.render.filepath = f"{A[0]}/{s}_{int(f):03d}.png"; bpy.ops.render.render(write_still=True); print("##", x, "%.1fs" % (time.time() - t), flush=True)
