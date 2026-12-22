"""Previa rapida: corpo (frente, lado, costas) e rosto (frente, 3/4). uso: -- arquivo.blend saida.png [ocultar,...]"""
import bpy, sys, math, os
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0], load_ui=False)
out = a[1]; hide = a[2].split(",") if len(a) > 2 and a[2] else []
views = a[3].split(",") if len(a) > 3 else ["f", "l", "c", "r", "q"]
sc = bpy.context.scene
for o in bpy.data.objects:
    if any(h and h in o.name for h in hide): o.hide_render = True
    if o.type in ("LIGHT", "CAMERA"): o.hide_render = True
sc.render.engine = "BLENDER_EEVEE"
sc.eevee.taa_render_samples = 24
sc.render.resolution_percentage = 100
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (.10, .12, .15, 1); bg.inputs[1].default_value = 1
def light(loc, e, size, col=(1, 1, 1)):
    l = bpy.data.lights.new("l", "AREA"); l.energy = e; l.size = size; l.color = col
    o = bpy.data.objects.new("l", l); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector((0, 0, 1.2)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
light((-2.2, -3, 2.8), 190, 1.6, (1, .93, .85)); light((3, -1.5, 1.6), 60, 2.5, (.8, .9, 1)); light((1.2, 3, 3), 260, 1.2, (.7, .85, 1))
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam
body = next((o for o in bpy.data.objects if o.name.startswith("Bento_corpo") and o.name.count(".") == 0), None)
H = 1.85
V = {"f": ((0, -5.2, .9), (0, 0, .86), 62, (520, 1000)), "l": ((-5.2, 0, .9), (0, 0, .86), 62, (520, 1000)), "c": ((0, 5.2, .9), (0, 0, .86), 62, (520, 1000)),
     "r": ((0, -1.5, H - .10), (0, 0, H - .13), 85, (760, 1000)), "q": ((-.95, -1.2, H - .06), (0, 0, H - .13), 85, (760, 1000)), "p": ((-1.5, -.02, H - .10), (0, -.02, H - .13), 85, (760, 1000)), "z": ((1.25, -.85, H + .02), (0, 0, H - .13), 85, (760, 1000)), "t": ((-2.6, -3.6, 1.5), (0, 0, 1.12), 62, (760, 1000))}
files = []
for v in views:
    loc, tgt, lens, res = V[v]
    cam.location = loc; cam.data.lens = lens; cam.data.sensor_fit = "VERTICAL"; cam.data.sensor_height = 36
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.render.resolution_x, sc.render.resolution_y = res
    f = out.replace(".png", f"_{v}.png"); sc.render.filepath = f; bpy.ops.render.render(write_still=True); files.append(f)
print("##", files)
