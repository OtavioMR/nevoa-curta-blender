"""Render final, retomavel: pula quadro pronto e reserva os quadros (varios processos podem dividir o trabalho).
uso: blender -b blend/Nevoa_filme.blend --python render.py -- amostras S1 S2 ... [passo=N]"""
import bpy, sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comum import *
A = sys.argv[sys.argv.index("--") + 1:]; sc = bpy.context.scene; r = sc.render; sc.eevee.taa_render_samples = int(A[0]); r.resolution_percentage = 100; r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGB"; r.image_settings.color_depth = "16"; r.image_settings.compression = 15; T0 = time.time(); tot = 0
for s in A[1:]:
    d = f"{RAIZ}/render/final/{s}"; os.makedirs(d, exist_ok=True); sc.camera = bpy.data.objects["CAM_" + s]; t = time.time(); n = 0
    for f in range(PLANOS[s]["n"]):
        p = f"{d}/{f:04d}.png"; k = p + ".lock"
        if os.path.exists(p): continue
        try: os.close(os.open(k, os.O_CREAT | os.O_EXCL))
        except FileExistsError: continue
        sc.frame_set(q0(s) + f); r.filepath = p[:-4] + "_tmp.png"; bpy.ops.render.render(write_still=True); os.replace(p[:-4] + "_tmp.png", p); os.remove(k); n += 1; tot += 1
    if n: print("## %s %d quadros, %.1fs cada" % (s, n, (time.time() - t) / n), flush=True)
print("## fim: %d quadros em %.0f min" % (tot, (time.time() - T0) / 60), flush=True)
