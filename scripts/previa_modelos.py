"""Folha de previa de modelos. uso: -- bib.blend saida.png altura_vista nome1 nome2 ..."""
import bpy, sys, math
from mathutils import Vector
A = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=A[0], load_ui=False)
sc = bpy.context.scene
for o in bpy.data.objects: o.hide_render = True
names = A[3:]; x = 0; H = float(A[2]); xs = []
for n in names:
    s = bpy.data.objects[n]; o = bpy.data.objects.new("pv_" + n, s.data); sc.collection.objects.link(o)
    w = max(s.dimensions.x, s.dimensions.y) ; x += w / 2; o.location = (x, 0, 0); xs.append(x); x += w / 2 + .05 * H
W = x
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.30, .36, .42, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .9
l = bpy.data.objects.new("sol", bpy.data.lights.new("sol", "SUN")); l.data.energy = 3; l.rotation_euler = (math.radians(50), 0, math.radians(35)); sc.collection.objects.link(l)
cd = bpy.data.cameras.new("c"); cd.type = "ORTHO"; asp = W / H; cd.ortho_scale = max(W, H) * 1.04; c = bpy.data.objects.new("c", cd); sc.collection.objects.link(c); c.location = (W / 2, -60, H / 2); c.rotation_euler = (math.radians(90), 0, 0); cd.clip_end = 200; sc.camera = c
sc.render.engine = "BLENDER_EEVEE"; sc.eevee.taa_render_samples = 16
hpx = 760; sc.render.resolution_y = hpx if asp < 2.2 else int(1700 / asp); sc.render.resolution_x = int(sc.render.resolution_y * asp); sc.view_settings.view_transform = "AgX"
sc.render.filepath = A[1]; bpy.ops.render.render(write_still=True)
