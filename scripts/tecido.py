"""Simula saia do casaco e meia-capa durante a corrida. uso: blender -b --factory-startup --python tecido.py -- S2 [quadros_max]"""
import bpy, sys, os, math, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comum import *; import aplica
from movimento import qm, rz, nlerp
A = sys.argv[sys.argv.index("--") + 1:]; s = A[0]; T0 = time.time(); bpy.ops.wm.open_mainfile(filepath=f"{RAIZ}/assets/personagem/bento.blend", load_ui=False); sc = bpy.context.scene; sc.render.fps = FPS; O = bpy.data.objects; rig, body, coat, cape = O["Bento_rig"], O["Bento_corpo"], O["Bento_casaco"], O["Bento_capa"]
z = dict(aplica.dados(s)); N = len(z["quadros"]); BN = [str(b) for b in z["ossos"]]; q = z["q"].copy(); ESQ = 15                       # sai da pose neutra e entra na corrida
R0 = np.array(rig.data.bones["pelvis"].matrix_local)[:3, :3]; B = np.diag([-1.0, -1.0, 1.0]); q0 = np.zeros_like(q[:ESQ]); q0[..., 0] = 1; q0[:, BN.index("pelvis")] = qm(R0.T @ rz(z["fi"][:ESQ]) @ B @ R0); w = ss(3, ESQ, np.arange(ESQ))[:, None, None]; q[:ESQ] = nlerp(q0, q[:ESQ], w)
np.savez(f"{RAIZ}/assets/personagem/anim/_tmp_{s}.npz", **{**z, "q": q}); _d = aplica.dados; aplica.dados = lambda k: np.load(f"{RAIZ}/assets/personagem/anim/_tmp_{s}.npz"); aplica.corpo(rig, {s: PRE + 1})
for o in list(sc.objects):
    if o not in (rig, body, coat, cape): bpy.data.objects.remove(o)
for o in (coat, cape):
    for m in list(o.modifiers):
        if m.type in ("SOLIDIFY", "SUBSURF"): o.modifiers.remove(m)
col = bpy.data.objects.new("colisor", body.data.copy()); sc.collection.objects.link(col); col.parent = rig; col.shape_key_clear() if col.data.shape_keys else None
kb = body.data.shape_keys.key_blocks; co = np.array([p.co[:] for p in kb[0].data])
for k in kb[1:]:
    if k.value: co += (np.array([p.co[:] for p in k.data]) - np.array([p.co[:] for p in k.relative_key.data])) * k.value
col.data.vertices.foreach_set("co", co.astype(np.float32).ravel()); [col.vertex_groups.new(name=g.name) for g in body.vertex_groups] if not col.vertex_groups else None
m = col.modifiers.new("so", "MASK"); m.vertex_group = "helper-tights"; m = col.modifiers.new("a", "ARMATURE"); m.object = rig; m = col.modifiers.new("s", "SUBSURF"); m.levels = 1; col.modifiers.new("c", "COLLISION"); c = col.collision; c.thickness_outer = .012; c.thickness_inner = .05; c.cloth_friction = 4; body.hide_viewport = True
def pino(o, f):
    g = o.vertex_groups.get("fixo") or o.vertex_groups.new(name="fixo"); g.remove(range(len(o.data.vertices)))
    for v in o.data.vertices:
        w = f(v.co)
        if w > 0: g.add([v.index], w, "REPLACE")
pino(coat, lambda c: float(ss(.925, 1.02, c.z)) if abs(c.x) < .34 else 1.0); pino(cape, lambda c: float(1 - .975 * ss(.190, .345, math.hypot(c.x / 1.06, (c.y - .012) / .92))))
def pano(o, bend, massa, ar, auto):
    m = o.modifiers.new("tecido", "CLOTH"); k = m.settings; k.quality = 8; k.mass = massa; k.tension_stiffness = k.compression_stiffness = 26; k.shear_stiffness = 12; k.bending_stiffness = bend; k.tension_damping = k.compression_damping = 8; k.shear_damping = 6; k.bending_damping = .7; k.air_damping = ar; k.vertex_group_mass = "fixo"; k.pin_stiffness = 1.0
    c = m.collision_settings; c.collision_quality = 3; c.distance_min = .010; c.friction = 4; c.use_self_collision = auto; c.self_distance_min = .006; c.impulse_clamp = 0; m.point_cache.frame_start = 1; m.point_cache.frame_end = N; return m
pano(coat, 1.7, .46, .9, False); pano(cape, 2.2, .75, .28, False); coat.modifiers.new("c", "COLLISION"); coat.collision.thickness_outer = .010; coat.collision.thickness_inner = .03; coat.collision.cloth_friction = 6
f_ = bpy.data.objects.new("vento", None); sc.collection.objects.link(f_); bpy.context.view_layer.objects.active = f_; f_.select_set(True); bpy.ops.object.forcefield_toggle() if f_.field is None or f_.field.type == "NONE" else None; f_.field.type = "TURBULENCE"; f_.field.strength = 1.1; f_.field.size = .55; f_.field.noise = 1.0; f_.field.flow = .4
sc.frame_start, sc.frame_end = 1, N; lim = int(A[1]) if len(A) > 1 else N; V = {o.name: np.zeros((N, len(o.data.vertices), 3), np.float32) for o in (coat, cape)}
for f in range(1, lim + 1):
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    for o in (coat, cape): e = o.evaluated_get(dg); a = np.zeros(len(e.data.vertices) * 3, np.float32); e.data.vertices.foreach_get("co", a); M_ = np.array(e.matrix_world); V[o.name][f - 1] = a.reshape(-1, 3) @ M_[:3, :3].T + M_[:3, 3]
os.remove(f"{RAIZ}/assets/personagem/anim/_tmp_{s}.npz"); a, b = V["Bento_casaco"], V["Bento_capa"]; np.savez(f"{RAIZ}/assets/personagem/anim/{s}_tecido.npz", casaco=a, capa=b)
r = z["raiz"][:, None]; k = slice(PRE, lim); d = np.linalg.norm(a[k] - r[k], axis=-1).max(1); d2 = np.linalg.norm(b[k] - r[k], axis=-1).max(1); ac = np.linalg.norm(np.diff(b[k], 2, axis=0), axis=-1); print("##", s, "quadros", lim, "%.0fs" % (time.time() - T0), "casaco alcance max %.2f" % d.max(), "capa %.2f" % d2.max(), "capa tremor med %.4f p99 %.3f" % (np.median(ac), np.quantile(ac, .99)), "nan", bool(np.isnan(a).any() or np.isnan(b).any()))
