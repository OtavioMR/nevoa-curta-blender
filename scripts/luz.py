"""Noite: mundo, nevoa volumetrica, lua e ajustes de render (EEVEE)."""
import bpy, math
from comum import *
from mathutils import Vector
def mundo(forca=.055):
    w = bpy.data.worlds.get("Noite") or bpy.data.worlds.new("Noite"); bpy.context.scene.world = w; w.use_nodes = True; t = w.node_tree; t.nodes.clear()
    out, bg = t.nodes.new("ShaderNodeOutputWorld"), t.nodes.new("ShaderNodeBackground"); tc, sp, rp = t.nodes.new("ShaderNodeTexCoord"), t.nodes.new("ShaderNodeSeparateXYZ"), t.nodes.new("ShaderNodeValToRGB"); L = t.links.new
    L(tc.outputs["Generated"], sp.inputs[0]); L(sp.outputs[2], rp.inputs[0]); e = rp.color_ramp.elements; e[0].position = .0; e[0].color = (.20, .36, .55, 1); e[1].position = .75; e[1].color = (.045, .10, .20, 1); L(rp.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = forca; L(bg.outputs[0], out.inputs[0]); return w
def nevoa(dens=.030, baixa=.10, alt=1.7, aniso=.55, centro=(0, 40, 9.0), tam=(130, 230, 20)):
    """caixa de nevoa: base + camada baixa com bancos que andam devagar"""
    me = bpy.data.meshes.new("Nevoa"); x, y, z = (a / 2 for a in tam); me.from_pydata([(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)], [], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    o = bpy.data.objects.new("Nevoa", me); bpy.context.scene.collection.objects.link(o); o.location = centro; o.display_type = "WIRE"; s = Mat("Nevoa", bpy); s.t.nodes.remove(s.b); v = s.n("ShaderNodeVolumePrincipled"); s.l(v.outputs[0], s.out.inputs["Volume"]); me.materials.append(s.m); s.m.volume_intersection_method = "FAST"
    P = s.geo("Position"); t = s.n("ShaderNodeValue"); t.label = "tempo"; t.name = "tempo"; d = t.outputs[0].driver_add("default_value").driver; d.expression = "frame/24"
    mv = s.n("ShaderNodeCombineXYZ"); s.l(s.math("MULTIPLY", t.outputs[0], .10), mv.inputs[0]); s.l(s.math("MULTIPLY", t.outputs[0], -.035), mv.inputs[1]); vv = s.n("ShaderNodeVectorMath", operation="ADD"); s.l(P, vv.inputs[0]); s.l(mv.outputs[0], vv.inputs[1])
    n1 = s.noise(s.map(vv.outputs[0], (1, 1, 1.9)), .16, 2.5, .55); n2 = s.noise(s.map(vv.outputs[0], (1, 1, 1.6)), .55, 2, .5); z_ = s.sep(P)[2]; base = s.n("ShaderNodeValue"); base.name = "densidade"; base.outputs[0].default_value = dens; bx = s.n("ShaderNodeValue"); bx.name = "baixa"; bx.outputs[0].default_value = baixa
    low = s.math("EXPONENT", s.math("MULTIPLY", s.math("MAXIMUM", s.math("ADD", z_, .2), 0), -1 / alt)); f1 = s.step(.36, .66, n1); f = s.math("MULTIPLY", s.math("MULTIPLY", low, bx.outputs[0]), s.math("ADD", .12, s.math("MULTIPLY", f1, s.math("ADD", .45, n2)))); g = s.math("MULTIPLY", base.outputs[0], s.math("ADD", .62, s.math("MULTIPLY", n1, .75)))
    s.l(s.math("ADD", f, g), v.inputs["Density"]); v.inputs["Color"].default_value = (.80, .90, 1.0, 1); v.inputs["Anisotropy"].default_value = aniso; return o
def lua(nome="Lua", e=2.6, cor=(.50, .72, 1.0), ang=.9):
    l = bpy.data.lights.new(nome, "SUN"); l.energy = e; l.color = cor; l.angle = math.radians(ang); o = bpy.data.objects.new(nome, l); bpy.context.scene.collection.objects.link(o); return o
def mira(o, az, el):
    """luz vindo do azimute az (graus, 0 = +Y, 90 = +X) e altura el"""
    a, e = math.radians(az), math.radians(el); d = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e))); o.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); return o.rotation_euler
def config(sc, amostras=32, rx=1920, ry=804, tile="4", vs=96, fim=75):
    sc.render.engine = "BLENDER_EEVEE"; e = sc.eevee; sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage, sc.render.fps = rx, ry, 100, FPS
    for k, v in dict(taa_render_samples=amostras, volumetric_start=.25, volumetric_end=fim, volumetric_tile_size=tile, volumetric_samples=vs, volumetric_sample_distribution=.82, use_volumetric_shadows=True, volumetric_shadow_samples=24, volumetric_ray_depth=8, use_shadows=True, shadow_pool_size="1024", shadow_ray_count=1, shadow_step_count=4, light_threshold=.004, use_raytracing=True, ray_tracing_method="SCREEN", use_fast_gi=True, gi_irradiance_pool_size="32", shadow_resolution_scale=.75).items():
        try: setattr(e, k, v)
        except Exception as x: print("!! eevee", k, x)
    try: e.ray_tracing_options.resolution_scale = "2"; e.ray_tracing_options.trace_max_roughness = .45
    except Exception as x: print("!! rt", x)
    sc.view_settings.view_transform = "AgX"; sc.view_settings.exposure = 0; sc.render.image_settings.file_format = "PNG"; sc.render.use_persistent_data = True
