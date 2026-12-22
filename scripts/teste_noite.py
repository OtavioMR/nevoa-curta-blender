import bpy, sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comum import *; import luz
A = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.open_mainfile(filepath=f"{RAIZ}/blend/floresta.blend", load_ui=False); sc = bpy.context.scene
with bpy.data.libraries.load(f"{RAIZ}/blend/cabana.blend", link=False) as (a, b): b.collections = ["Cabana", "Cerca"]
for c in b.collections: sc.collection.children.link(c)
luz.mundo(); luz.nevoa(); L = luz.lua(); luz.config(sc, 24, 1200, 502); c = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(c); sc.camera = c; c.data.clip_end = 300; sc.frame_set(1)
l = bpy.data.lights.new("lamp", "POINT"); l.energy = 40; l.color = (1, .5, .18); l.shadow_soft_size = .03; lo = bpy.data.objects.new("lamp", l); sc.collection.objects.link(lo)
V = {"a": ((float(px(-6)) - 6.5, -9, 2.6), (float(px(12)), 12, 2.0), 32, (18, 24), (float(px(6)), 6, 1.2)), "b": ((float(px(26)), 26, 1.35), (float(px(18)), 18, 1.3), 40, (200, 26), (float(px(21.5)) - .3, 21.5, 1.2)), "c": ((-2.0, 89.5, 1.75), (.6, 109, 2.5), 32, (-28, 30), (-.3, 93.5, 1.15)), "d": ((float(px(40)) - 6.2, 40, 1.4), (float(px(41)), 41, 1.2), 35, (75, 26), (float(px(41)) - .2, 41.4, 1.2))}
for k in A:
    p, t, f, (az, el), lp = V[k]; g = lambda q: (q[0], q[1], q[2] + alt1(q[0], q[1])); c.location = g(p); t = g(t); c.rotation_euler = (luz.Vector(t) - c.location).to_track_quat("-Z", "Y").to_euler(); c.data.lens = f; luz.mira(L, az, el); lo.location = g(lp)
    t0 = time.time(); sc.render.filepath = f"{RAIZ}/render/testes/noite_{k}.png"; bpy.ops.render.render(write_still=True); print("##", k, "%.1fs" % (time.time() - t0))
