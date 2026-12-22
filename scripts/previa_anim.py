"""Folha rapida da animacao. uso: -- plano camera(frente|lado|tras|rosto) quadros..."""
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comum import *; import aplica
from mathutils import Vector
A = sys.argv[sys.argv.index("--") + 1:]; s, vis = A[0], A[1]; Q = [int(x) for x in A[2:] if x.isdigit()]; bpy.ops.wm.open_mainfile(filepath=f"{RAIZ}/assets/personagem/bento.blend", load_ui=False); sc = bpy.context.scene; rig = bpy.data.objects["Bento_rig"]; Z = aplica.corpo(rig, {s: 0}); piv = aplica.pega_lampiao(sc.collection); aplica.lampiao(piv, Z, {s: 0}); z = Z[s]
if os.path.exists(f"{RAIZ}/assets/personagem/anim/{s}_tecido.npz") and "sem" not in sys.argv:
    T = np.load(f"{RAIZ}/assets/personagem/anim/{s}_tecido.npz")
else: T = None
i0 = -int(z["quadros"][0]); r = z["raiz"][i0:]; y0, y1 = r[:, 1].min() - 3, r[:, 1].max() + 3; ys = np.arange(y0, y1, .06); vs = np.arange(-2.2, 2.2, .06); Y, V = np.meshgrid(ys, vs, indexing="ij"); X = px(Y) + V; H = altura(X, Y); n, m = X.shape; idx = np.arange(n * m).reshape(n, m); me = bpy.data.meshes.new("chao"); me.from_pydata(np.stack([X, Y, H], -1).reshape(-1, 3).tolist(), [], np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4).tolist()); o = bpy.data.objects.new("chao", me); sc.collection.objects.link(o); mt = bpy.data.materials.new("c"); mt.use_nodes = True; mt.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (.10, .09, .08, 1); me.materials.append(mt); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.32, .38, .46, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .8
l = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); l.data.energy = 3; l.rotation_euler = (math.radians(50), math.radians(12), math.radians(200 if vis in ("frente", "rosto") else 60 if vis == "lado" else 20)); sc.collection.objects.link(l)
sc.render.engine = "BLENDER_EEVEE"; sc.eevee.taa_render_samples = 12; sc.view_settings.view_transform = "AgX"; sc.render.resolution_x, sc.render.resolution_y = (360, 520) if vis != "rosto" else (460, 460); c = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(c); sc.camera = c; sc.render.use_persistent_data = True
for f in Q:
    sc.frame_set(f); k = f + i0; p = Vector(z["raiz"][k]); fi = float(z["fi"][k]); fw = Vector((-math.sin(fi), math.cos(fi), 0)); rt = Vector((fw.y, -fw.x, 0)); hd = Vector(z["cabeca"][k])
    if T is not None:
        for n_, key in (("Bento_casaco", "casaco"), ("Bento_capa", "capa")): ob = bpy.data.objects[n_]; ob.parent = None; ob.matrix_world.identity(); [ob.modifiers.remove(md) for md in list(ob.modifiers) if md.type == "ARMATURE"]; ob.data.vertices.foreach_set("co", T[key][k].astype(np.float32).ravel()); ob.data.update()
    al = p + Vector((0, 0, .93)); pos = {"frente": al + fw * 4.4 + rt * .5, "lado": al - rt * 4.6, "tras": al - fw * 4.4 - rt * .8 + Vector((0, 0, .5)), "tq": al + fw * 3.4 - rt * 2.9, "rosto": hd + fw * .95 - rt * .25 + Vector((0, 0, .06))}[vis]; tg = al if vis != "rosto" else hd + Vector((0, 0, .09)); c.location = pos; c.rotation_euler = (tg - pos).to_track_quat("-Z", "Y").to_euler(); c.data.lens = 60 if vis != "rosto" else 55; sc.render.filepath = f"{RAIZ}/render/testes/an_{s}_{vis}_{f:03d}.png"; bpy.ops.render.render(write_still=True)
