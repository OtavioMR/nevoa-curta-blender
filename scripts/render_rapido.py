"""Render final em modo animacao: a cena fica na placa de video entre um quadro e outro. Retomavel (pula quadro pronto).
uso: blender -b blend/Nevoa_filme.blend --python render_rapido.py -- pasta amostras S1 S2 ... [S7:100-107]"""
import bpy, sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comum import *
A = sys.argv[sys.argv.index("--") + 1:]; sc = bpy.context.scene; r = sc.render; sc.eevee.taa_render_samples = int(A[1]); r.resolution_percentage = 100; r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGB"; r.image_settings.color_depth = "16"; r.image_settings.compression = 15; r.use_file_extension = True; r.use_overwrite = True; r.use_placeholder = False; T0 = time.time(); E = dict(n=0, t=0, ts=[])
FL = bpy.data.node_groups["Filtro_plano"]
def gravado(cena, *a):
    f = cena.frame_current; src, dst = f"{E['d']}/q{f:04d}.png", f"{E['d']}/{f - q0(E['s']):04d}.png"
    if os.path.exists(src): os.replace(src, dst)
    t = time.time(); E["ts"].append(t - E["t"]); E["t"] = t; E["n"] += 1
bpy.app.handlers.render_write.append(gravado)
for x in A[2:]:
    s, _, fx = x.partition(":"); a0, b0 = map(int, fx.split("-")) if fx else (0, PLANOS[s]["n"] - 1); d = f"{A[0]}/{s}"; os.makedirs(d, exist_ok=True); E.update(s=s, d=d, ts=[], t=time.time())
    falta = [f for f in range(a0, b0 + 1) if not os.path.exists(f"{d}/{f:04d}.png")]; bl = []
    for f in falta:
        if bl and f == bl[-1][1] + 1: bl[-1][1] = f
        else: bl.append([f, f])
    if not bl: continue
    sc.frame_set(q0(s)); FL.animation_data.action = None; FL.nodes["fator"].outputs[0].default_value = 2.0 ** -(PLANOS[s]["i"] - 1)      # vegetacao fixa durante o plano
    for a, b in bl: sc.camera = bpy.data.objects["CAM_" + s]; sc.frame_start, sc.frame_end = q0(s) + a, q0(s) + b; r.filepath = f"{d}/q####"; bpy.ops.render.render(animation=True)
    ts = E["ts"]; print("## %s %d quadros, 1o %.1fs, demais %.2fs cada" % (s, len(ts), ts[0], sum(ts[1:]) / max(1, len(ts) - 1)), flush=True)
print("## fim: %d quadros em %.1f min" % (E["n"], (time.time() - T0) / 60), flush=True)
