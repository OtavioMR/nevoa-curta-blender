import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comum import *
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=f"{RAIZ}/blend/cabana.blend", load_ui=False); sc = bpy.context.scene
bpy.data.objects["Cabana"].location = (0, 0, 0); bpy.data.objects["Cabana"].rotation_euler = (0, 0, 0); [setattr(o, "hide_render", True) for o in bpy.data.collections["Cerca"].objects]
me = bpy.data.meshes.new("g"); me.from_pydata([(-40, -40, 0), (40, -40, 0), (40, 40, 0), (-40, 40, 0)], [], [(0, 1, 2, 3)]); o = bpy.data.objects.new("g", me); sc.collection.objects.link(o); m = bpy.data.materials.new("g"); m.use_nodes = True; m.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (.07, .06, .05, 1); me.materials.append(m)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.30, .38, .50, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .55
l = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); l.data.energy = 2.2; l.data.angle = .05; l.rotation_euler = (math.radians(48), 0, math.radians(-38)); sc.collection.objects.link(l)
sc.render.engine = "BLENDER_EEVEE"; sc.eevee.taa_render_samples = 32; sc.eevee.use_raytracing = True; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast" if "AgX - Medium High Contrast" in [i.identifier for i in sc.view_settings.bl_rna.properties["look"].enum_items] else sc.view_settings.look
sc.render.resolution_x, sc.render.resolution_y = 1000, 760; c = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(c); sc.camera = c
for n, p, t, f in (("a", (-6.8, -12.5, 1.9), (-.1, -1.5, 2.6), 32), ("b", (-3.6, -8.0, 1.75), (-1.0, -2.5, 1.8), 32)):
    c.location = p; c.rotation_euler = (Vector(t) - Vector(p)).to_track_quat("-Z", "Y").to_euler(); c.data.lens = f; sc.render.filepath = f"{RAIZ}/render/testes/cabana_{n}.png"; bpy.ops.render.render(write_still=True)
