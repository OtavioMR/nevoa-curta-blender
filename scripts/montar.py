"""Monta o filme inteiro num arquivo so. uso: blender -b --factory-startup --python montar.py -- saida.blend"""
import bpy, sys, os, math, time, struct, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comum import *; import aplica, luz
from aplica import acao, chaves
from mathutils import Vector, Matrix, Quaternion
OUT = sys.argv[sys.argv.index("--") + 1]; T0 = time.time(); g = np.random.default_rng(99); D_ = bpy.data; AN = f"{RAIZ}/assets/personagem/anim"
bpy.ops.wm.open_mainfile(filepath=f"{RAIZ}/blend/floresta.blend", load_ui=False); sc = bpy.context.scene; sc.name = "Nevoa"
def anexa(arq, cs):
    with D_.libraries.load(f"{RAIZ}/{arq}", link=False) as (a, b): b.collections = list(cs)
    for c in b.collections: sc.collection.children.link(c)
    return b.collections
cb_, = anexa("assets/personagem/bento.blend", ["Bento"]); import re; BO = {re.sub(r"\.\d{3}$", "", o.name): o for o in cb_.objects}; rig, body, coat, cape = BO["Bento_rig"], BO["Bento_corpo"], BO["Bento_casaco"], BO["Bento_capa"]; BO["Lantern_01"].name, BO["Lantern_01_glass"].name = "Bento_lampiao", "Bento_lampiao_vidro"; LA, LV = D_.objects["Bento_lampiao"], D_.objects["Bento_lampiao_vidro"]; anexa("blend/cabana.blend", ["Cabana", "Cerca"])
def coll(n): c = D_.collections.new(n); sc.collection.children.link(c); return c
C_cam, C_luz, C_fx = coll("Cameras"), coll("Luzes"), coll("Efeitos"); SH = [s for s in PLANOS]; COM = [s for s in SH if s != "S8"]; ini = {s: q0(s) for s in COM}; T = {s: np.arange(-3, PLANOS[s]["n"] + 4) for s in SH}

# ================================================================ personagem
Z = aplica.corpo(rig, ini); piv = D_.objects.new("Lampiao_punho", None); piv.empty_display_size = .05; cb_.objects.link(piv); ALCA = .283
for o in (LA, LV): o.parent = piv; o.matrix_parent_inverse = Matrix(); o.location = (0, 0, -ALCA); o.rotation_euler = (0, 0, 0)
LV.visible_shadow = False; LA.visible_shadow = False; aplica.lampiao(piv, Z, ini); so = body.modifiers.new("Suave", "SUBSURF"); so.levels = 0; so.render_levels = 1
def pc2(arq, quadros):
    a = np.concatenate(quadros).astype("<f4"); open(arq, "wb").write(b"POINTCACHE2\0" + struct.pack("<iiffi", 1, a.shape[1], 0.0, 1.0, a.shape[0]) + a.tobytes()); return a.shape[0]
def cache(o, arq, faixas):
    """faixas: [(quadro inicial na cena, indice no arquivo, quantos)]"""
    m = o.modifiers.new("Tecido", "MESH_CACHE"); m.cache_format = "PC2"; m.filepath = bpy.path.relpath(arq, start=os.path.dirname(OUT)); m.play_mode = "CUSTOM"; m.time_mode = "FRAME"; m.deform_mode = "OVERWRITE"; m.forward_axis, m.up_axis = "POS_Y", "POS_Z"; m.interpolation = "LINEAR"; bpy.context.view_layer.objects.active = o
    with bpy.context.temp_override(object=o, active_object=o): bpy.ops.object.modifier_move_to_index(modifier=m.name, index=0)
    c = acao(o, "Cache_" + o.name)
    for f0, i0, n in faixas: chaves(c, f'modifiers["{m.name}"].eval_frame', None, np.array([f0, f0 + n - 1]), np.array([i0, i0 + n - 1]))
    return m
TE = {s: np.load(f"{AN}/{s}_tecido.npz") for s in COM}; ax = []; fx = []; k = 0
for s in COM: i0 = PRE - 3; n = len(T[s]); ax.append((TE[s]["casaco"][i0:i0 + n], TE[s]["capa"][i0:i0 + n])); fx.append((ini[s] - 3, k, n)); k += n
for o, j_, nm in ((coat, 0, "casaco"), (cape, 1, "capa")):
    pc2(f"{AN}/{nm}.pc2", [a[j_] for a in ax]); o.parent = None; o.matrix_world = Matrix(); [o.modifiers.remove(m) for m in list(o.modifiers) if m.type == "ARMATURE"]; cache(o, f"{AN}/{nm}.pc2", fx)
print("## personagem %.0fs" % (time.time() - T0))
# ---------------------------------------------------------------- rosto
KEY = body.data.shape_keys; ck = acao(KEY, "Bento_rosto"); medo = {"S1": .55, "S2": .7, "S3": .6, "S4": .6, "S5": .7, "S6": 1.0, "S7": .75, "S9": 1.0}
for s in COM:
    f = T[s]; i = f + PRE; rs = Z[s]["resp"][i]; t = f / FPS; m = medo[s] * np.ones(len(f)); pis = np.zeros(len(f)); u = g.uniform(6, 20)
    if s == "S9": m = .55 + .55 * ss(34, 52, f); u = 14
    if s == "S7": m = .75 - .25 * ss(130, 165, f)
    while u < f[-1]:
        if not (s == "S9" and u > 40): pis = np.maximum(pis, np.interp(f, [u - 2, u, u + 1, u + 4], [0, 1, 1, 0]))
        u += g.uniform(26, 62)
    jaw = np.clip(.19 + .16 * rs + .04 * np.sin(t * 9.1), .03, .5) * (1 if s != "S9" else .30 - .16 * ss(40, 50, f)); V = {"jawOpen": jaw, "browInnerUp": .62 * m, "browOuterUpLeft": .30 * m, "browOuterUpRight": .22 * m, "eyeWideLeft": .55 * m * (1 - pis), "eyeWideRight": .55 * m * (1 - pis), "eyeBlinkLeft": pis, "eyeBlinkRight": pis, "mouthStretchLeft": .04 * m, "mouthStretchRight": .03 * m, "mouthFrownLeft": .25 + .25 * m, "mouthFrownRight": .20 + .22 * m, "mouthUpperUpLeft": .02 + 0 * t, "mouthUpperUpRight": .02 + 0 * t, "mouthLowerDownLeft": (.05 + .04 * rs) * (s != "S9"), "mouthLowerDownRight": (.05 + .04 * rs) * (s != "S9"), "noseSneerLeft": .05 * m, "noseSneerRight": .04 * m}
    for n_, v in V.items(): chaves(ck, f'key_blocks["FX_{n_}"].value', None, f + ini[s], np.clip(v, 0, 1))

# ================================================================ lampiao aceso: chama + luz
def chama(nome, pai, loc, forca, cor=(1, .42, .10)):
    me = D_.meshes.new(nome); n = 12; pf = [(0, .0), (.0062, .004), (.0082, .010), (.0066, .018), (.0036, .026), (0, .034)]; V = [(math.cos(2 * math.pi * j / n) * r, math.sin(2 * math.pi * j / n) * r, z) for r, z in pf for j in range(n)]; me.from_pydata(V, [], [(a * n + j, a * n + (j + 1) % n, (a + 1) * n + (j + 1) % n, (a + 1) * n + j) for a in range(len(pf) - 1) for j in range(n)]); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); s = Mat(nome, bpy); s.t.nodes.remove(s.b); e = s.n("ShaderNodeEmission"); e.name = "brilho"; e.inputs[0].default_value = (*cor, 1); e.inputs[1].default_value = forca; s.l(e.outputs[0], s.out.inputs[0]); me.materials.append(s.m); o = D_.objects.new(nome, me); C_luz.objects.link(o); o.parent = pai; o.location = loc; o.visible_shadow = False; return o, s.t
def ponto(nome, pai, loc, e, r=.018, cor=(1, .58, .26)): l = D_.lights.new(nome, "POINT"); l.energy = e; l.color = cor; l.shadow_soft_size = r; o = D_.objects.new(nome, l); C_luz.objects.link(o); o.parent = pai; o.location = loc; return o
E_LAMP = 25.0; ch, tch = chama("Chama", piv, (0, 0, -ALCA + .078), 95); ll = ponto("Luz_lampiao", piv, (0, 0, -ALCA + .098), E_LAMP); cl, cc = acao(ll.data, "Luz_lampiao"), acao(tch, "Chama")
def tremula(f, sem, k=.13): return 1 + k * (.6 * vn(f / 3.1, sem, 5) + .5 * vn(f / 1.3, sem, 6) + .4 * vn(f / 9.0, sem, 7))
for s in COM:
    f = T[s]; e = tremula(f, PLANOS[s]["i"] * 3.7)
    if s == "S9": e = e * np.interp(f, [0, 52, 58, 61, 66, 70, 74, 77, 84, 86, 89, 92, 94, 200], [1, 1, .55, 1, .9, .35, .9, .5, .62, .12, .45, .10, 0, 0])
    chaves(cl, "energy", None, f + ini[s], E_LAMP * e); chaves(cc, 'nodes["brilho"].inputs[1].default_value', None, f + ini[s], 95 * e)

# ================================================================ o outro (duplo)
sc.frame_set(ini["S9"] + 8); dg = bpy.context.evaluated_depsgraph_get(); r9 = Vector(Z["S9"]["raiz"][PRE + 8]); f9 = float(Z["S9"]["fi"][PRE + 8]); inv = (Matrix.Translation(r9) @ Matrix.Rotation(f9, 4, "Z")).inverted(); obs = []; C_du = coll("O_outro")
for n_ in ("Bento_casaco", "Bento_capa", "Bento_capuz", "Bento_calca", "Bento_botas", "Bento_corpo", "Bento_barba", "Bento_cinto", "Bento_bolsa", "Bento_lampiao"):
    e = D_.objects[n_].evaluated_get(dg); me = D_.meshes.new_from_object(e, preserve_all_data_layers=True, depsgraph=dg); me.transform(inv @ e.matrix_world); o = D_.objects.new("d_" + n_, me); C_du.objects.link(o); obs.append(o)
bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in obs]; bpy.context.view_layer.objects.active = obs[0]; bpy.ops.object.join(); duplo = obs[0]; duplo.name = "O_outro"; ml = inv @ Vector(Z["S9"]["mao"][PRE + 8]) + Vector((0, 0, -ALCA + .098)); VERM = (1, .075, .028); du_l = ponto("Luz_outro", duplo, ml, 60, cor=VERM); du_c, tdc = chama("Chama_outro", duplo, ml - Vector((0, 0, .02)), 140, VERM)
CAB_M = Matrix.Translation((CAB[0], CAB[1], ZCAB - .03)) @ Matrix.Rotation(CAB_ROT, 4, "Z"); cv = lambda x, y, z: CAB_M @ Vector((x, y, z)); cd, cdl, cdc = acao(duplo, "O_outro"), acao(du_l.data, "Luz_outro"), acao(tdc, "Chama_outro")
def poe_duplo(f, p, rz_, vis, el): [chaves(cd, "location", i, [f], [p[i]], 0) for i in range(3)]; chaves(cd, "rotation_euler", 2, [f], [rz_], 0); chaves(cd, "hide_render", None, [f], [0 if vis else 1], 0)
def luz_duplo(fr, v): chaves(cdl, "energy", None, fr, np.asarray(v) * 60); chaves(cdc, 'nodes["brilho"].inputs[1].default_value', None, fr, np.asarray(v) * 140)
def na_trilha(y, v=0): x = float(px(y)) + v; return (x, y, alt1(x, y)), -math.atan(float(dpx(y)))
q = q0("S1"); p, r = na_trilha(-31.0, .1); poe_duplo(q - 40, p, r, False, 0); poe_duplo(q + 118, p, r, True, 0); fr = np.arange(-3, 184); luz_duplo(fr + q, np.interp(fr, [0, 122, 150, 183], [0, 0, 2.4, 4.5]) * tremula(fr, 9.1, .25))
q = q0("S2"); p, r = na_trilha(-13.5, .2); poe_duplo(q - 40, p, r, True, 0); fr = np.arange(-3, 124); luz_duplo(fr + q, np.interp(fr, [0, 52, 70, 124], [0, 0, 3.4, 4.6]) * tremula(fr, 4.1, .25))
for s in ("S3", "S4", "S5", "S6", "S7"): poe_duplo(q0(s) - 40, (0, -60, -5), 0, False, 0); luz_duplo(np.array([q0(s) - 30, q0(s) + 900]), [0, 0])
q = q0("S8"); fr = np.arange(-3, 136); luz_duplo(fr + q, np.interp(fr, [0, 116, 117, 118, 119, 120, 136], [0, 0, .9, .3, .2, 1.0, 1.15]) * .55 * tremula(fr, 6.6, .22)); poe_duplo(q - 40, (0, -60, -5), 0, False, 0); w_ = cv(-1.52, -1.50, .56); poe_duplo(q + 63, w_, math.pi + CAB_ROT, True, 0); w_ = cv(1.02, -2.22, .56); poe_duplo(q + 111, w_, math.pi + CAB_ROT, True, 0)
q = q0("S9"); p, r = na_trilha(80.6, 2.45); poe_duplo(q - 40, p, r, True, 0); fr = np.arange(-3, 112); luz_duplo(fr + q, np.interp(fr, [0, 44, 58, 92, 111], [0, 0, 1.6, 3.4, 4.2]) * tremula(fr, 2.3, .3))

# ================================================================ nevoa, lua, mundo
luz.mundo(); NV = luz.nevoa(); [c.objects.unlink(NV) for c in list(NV.users_collection)]; C_luz.objects.link(NV); LU = luz.lua(); LU.data.specular_factor = .45; [c.objects.unlink(LU) for c in list(LU.users_collection)]; C_luz.objects.link(LU); nt = NV.data.materials[0].node_tree; cn = nt.animation_data; co_, cll, cno = acao(LU, "Lua"), acao(LU.data, "Lua_forca"), None
def fixa(idb, path, idx, f, v):
    ad = idb.animation_data; 
    if not (ad and ad.action): acao(idb, "Luz_" + idb.name)
    act = idb.animation_data.action; chaves(act.layers[0].strips[0].channelbag(idb.animation_data.action_slot), path, idx, [f], [v], 0)
LUZ = {  # azimute, altura, forca da lua, densidade, camada baixa, janela, varanda
    "S1": (150, 27, 10.0, .025, .080, 0, 0), "S2": (208, 28, 7.0, .026, .07, 0, 0), "S3": (196, 24, 7.5, .022, .10, 0, 0), "S4": (72, 27, 9.0, .032, .09, 0, 0), "S5": (14, 27, 8.0, .028, .09, 0, 0), "S6": (214, 30, 6.5, .024, .06, 0, 0), "S7": (-27, 29, 6.6, .021, .070, 1000, 22), "S8": (228, 30, 3.0, .009, .03, 560, 16), "S9": (196, 26, 6.5, .026, .08, 0, 0)}
JAN, VAR = D_.objects["Luz_interior"].data, D_.objects["Luz_varanda"].data
for s, (az, el, e, d1, d2, ja, va) in LUZ.items():
    f = q0(s) - 40; eu = luz.mira(LU, az, el); [fixa(LU, "rotation_euler", i, f, eu[i]) for i in range(3)]; fixa(LU.data, "energy", None, f, e); fixa(nt, 'nodes["densidade"].outputs[0].default_value', None, f, d1); fixa(nt, 'nodes["baixa"].outputs[0].default_value', None, f, d2)
    if s != "S8": fr = np.arange(-3, PLANOS[s]["n"] + 4); [(chaves(idb.animation_data.action.layers[0].strips[0].channelbag(idb.animation_data.action_slot) if idb.animation_data and idb.animation_data.action else acao(idb, "Luz_" + idb.name), "energy", None, fr + q0(s), v * tremula(fr, k_, .07))) for idb, v, k_ in ((JAN, ja, 1.3), (VAR, va, 8.8))]
q = q0("S8"); fr = np.arange(-3, 136); ap = np.interp(fr, [-3, 60, 61, 63, 64, 66, 94, 96, 97, 98, 99, 101, 102, 104, 105, 136], [1, 1, .15, .1, .9, 1, 1, .3, .9, .2, .8, .75, .1, .4, 0, 0])
for idb, v, k_ in ((JAN, 620, 1.3), (VAR, 16, 8.8)): chaves(idb.animation_data.action.layers[0].strips[0].channelbag(idb.animation_data.action_slot), "energy", None, fr + q, v * ap * tremula(fr, k_, .10))

PR = D_.lights.new("Preenche_varanda", "AREA"); PR.shape = "RECTANGLE"; PR.size, PR.size_y = 3.2, 2.2; PR.color = (.42, .64, 1.0); po_ = D_.objects.new("Preenche_varanda", PR); C_luz.objects.link(po_); p_ = cv(-6.6, -8.6, 3.6); po_.location = p_; po_.rotation_euler = (cv(-.6, -2.5, 1.4) - p_).to_track_quat("-Z", "Y").to_euler()
for s in SH: fixa(PR, "energy", None, q0(s) - 40, 170 if s == "S8" else 0)

# ================================================================ cabana viva: cadeira, porta, sino, fumaca
cad = D_.objects["Cadeira_balanco"]; cad.rotation_mode = "XYZ"; r0 = cad.rotation_euler.copy(); l0 = cad.location.copy(); ca = acao(cad, "Cadeira"); por = D_.objects["Cabana_porta"]; cp = acao(por, "Porta"); sino = D_.objects["Sino_de_vento"]; cs = acao(sino, "Sino")
for s in ("S7", "S8"):
    fr = np.arange(-3, PLANOS[s]["n"] + 4); t = fr / FPS; am = np.radians(7.5 if s == "S8" else 6) * np.sin(2 * np.pi * .52 * t + (0 if s == "S8" else 1)); chaves(ca, "rotation_euler", 0, fr + q0(s), r0[0] + am); chaves(ca, "location", 1, fr + q0(s), l0[1] + .10 * am); po = np.radians(np.interp(fr, [-3, 40, 48, 56, 74, 88, 136], [0, 0, 6, 12, 48, 66, 70])) if s == "S8" else 0 * t; chaves(cp, "rotation_euler", 2, fr + q0(s), po); [chaves(cs, "rotation_euler", i, fr + q0(s), .13 * vn(t * 1.3, 3.3 + i, 4) + .07 * np.sin(t * 5.5 + i)) for i in (0, 1)]
fixa(por, "rotation_euler", 2, q0("S9") - 40, math.radians(35))
def fumaca():
    n, m = 14, 12; V = []; t0 = cv(3.2 + .33 + .06, .3, 6.95)
    for i in range(m + 1): u = i / m; c = t0 + Vector((.4 * u + 2.4 * u * u, .3 * u, 5.2 * u - .9 * u * u)); r = .24 + 1.15 * u**1.1; V += [(c.x + math.cos(2 * math.pi * j / n) * r, c.y + math.sin(2 * math.pi * j / n) * r, c.z) for j in range(n)]
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(m) for j in range(n)] + [tuple(range(n))[::-1], tuple(m * n + j for j in range(n))]; me = D_.meshes.new("Fumaca"); me.from_pydata(V, [], F); o = D_.objects.new("Fumaca", me); C_fx.objects.link(o); s = Mat("Fumaca", bpy); s.t.nodes.remove(s.b); v = s.n("ShaderNodeVolumePrincipled"); s.l(v.outputs[0], s.out.inputs["Volume"]); P = s.geo("Position"); tt = s.n("ShaderNodeValue"); tt.outputs[0].driver_add("default_value").driver.expression = "frame/24"; mv = s.n("ShaderNodeCombineXYZ"); s.l(s.math("MULTIPLY", tt.outputs[0], -.35), mv.inputs[0]); s.l(s.math("MULTIPLY", tt.outputs[0], -.85), mv.inputs[2]); a = s.n("ShaderNodeVectorMath", operation="ADD"); s.l(P, a.inputs[0]); s.l(mv.outputs[0], a.inputs[1])
    nn = s.noise(a.outputs[0], 1.25, 4, .6); alt = s.math("SUBTRACT", 1, s.step(t0.z + 1.5, t0.z + 4.6, s.sep(P)[2])); s.l(s.math("MULTIPLY", s.math("MULTIPLY", s.step(.46, .72, nn), alt), 1.5), v.inputs["Density"]); v.inputs["Color"].default_value = (.75, .80, .88, 1); v.inputs["Anisotropy"].default_value = .4; me.materials.append(s.m); return o
FU = fumaca()

# ================================================================ respingos nas pocas
NG = 520; ico = np.array([(0, 0, 1), (.894, 0, .447), (.276, .851, .447), (-.724, .526, .447), (-.724, -.526, .447), (.276, -.851, .447), (.724, .526, -.447), (-.276, .851, -.447), (-.894, 0, -.447), (-.276, -.851, -.447), (.724, -.526, -.447), (0, 0, -1)]); IF = [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 5), (0, 5, 1), (1, 6, 2), (2, 7, 3), (3, 8, 4), (4, 9, 5), (5, 10, 1), (6, 7, 2), (7, 8, 3), (8, 9, 4), (9, 10, 5), (10, 6, 1), (7, 6, 11), (8, 7, 11), (9, 8, 11), (10, 9, 11), (6, 10, 11)]
qs, fxs, k, EV = [], [], 0, {}
for s in COM:
    fr = T[s]; A = np.zeros((len(fr), NG * 12, 3), np.float32); A[..., 2] = -20; usados = 0; EV[s] = []
    for (f, lado, x, y, z) in Z[s]["passos"]:
        for i, (y0, v0, rx, ry, dp) in enumerate(POCAS):
            rr = math.hypot((x - float(px(y)) - v0) / rx, (y - y0) / ry)
            if rr < 1.0 and usados + 170 <= NG:
                nv = poca_malha(i)[2]; n = 170; th = g.uniform(0, 6.28, n); el = np.radians(g.uniform(28, 80, n)); sp = g.gamma(3.2, .62, n).clip(.5, 4.6); v = np.stack([np.cos(th) * np.cos(el) * sp, np.sin(th) * np.cos(el) * sp + 1.1, np.sin(el) * sp], -1); p0 = np.stack([x + np.cos(th) * g.uniform(.03, .13, n), y + np.sin(th) * g.uniform(.05, .17, n), np.full(n, nv)], -1); r = g.gamma(2.0, .0019, n).clip(.0014, .010); atr = g.uniform(0, .05, n); EV[s].append((f, x, y, nv, i))
                for a, ff in enumerate(fr):
                    t = (ff - f) / FPS - atr; viv = t > 0; pp = p0 + v * t[:, None] * np.exp(-.5 * np.maximum(t, 0))[:, None]; pp[:, 2] = p0[:, 2] + v[:, 2] * t - 4.905 * t * t; viv &= pp[:, 2] > nv - .004; ve = v.copy(); ve[:, 2] -= 9.81 * t; sn = np.linalg.norm(ve, axis=1, keepdims=True); d = ve / sn; al = 1 + np.minimum(sn[:, 0] * .55, 2.2); loc = ico[None] * r[:, None, None]; loc = loc + d[:, None] * ((loc * d[:, None]).sum(-1) * (al - 1)[:, None])[..., None]; q_ = pp[:, None] + loc; q_[~viv] = (0, 0, -20); A[a, usados * 12:(usados + n) * 12] = q_.reshape(-1, 3)
                usados += n
    qs.append(A); fxs.append((ini[s] - 3, k, len(fr))); k += len(fr)
me = D_.meshes.new("Respingos"); me.from_pydata(qs[0][0].tolist(), [], [tuple(12 * i + a for a in f) for i in range(NG) for f in IF]); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); s = Mat("Gota", bpy); s.set(Base_Color=(.62, .64, .66), Roughness=.06, Specular_IOR_Level=1.0); s.m.surface_render_method = "DITHERED"; me.materials.append(s.m); RES = D_.objects.new("Respingos", me); C_fx.objects.link(RES); pc2(f"{AN}/respingos.pc2", qs); cache(RES, f"{AN}/respingos.pc2", fxs); print("## respingos", {s: len(v) for s, v in EV.items()})
# aneis na agua
MA = D_.materials["Agua_poca"]
for s, ev in EV.items():
    for i in {e[4] for e in ev}:
        o = D_.objects[f"Poca_{i:02d}"]; m = o.data.materials[0]
        if m is MA: m = MA.copy(); m.name = f"Agua_poca_{i}"; o.data.materials[0] = m
        t = m.node_tree; bm = next(n for n in t.nodes if n.type == "BUMP"); tot = bm.inputs["Height"].links[0].from_socket; h = Mat.__new__(Mat); h.bpy = bpy; h.m = m; h.t = t; P = h.geo("Position"); base = h.math("MULTIPLY", tot, .4)
        for (f, x, y, z, _) in [e for e in ev if e[4] == i][:4]:
            vm = h.n("ShaderNodeVectorMath", operation="DISTANCE"); h.l(P, vm.inputs[0]); vm.inputs[1].default_value = (x, y, z); tv = h.n("ShaderNodeValue"); tv.outputs[0].driver_add("default_value").driver.expression = f"max(0,(frame-{ini[s] + f:.2f})/24) if frame<{ini[s] + 900} else 0"; r = vm.outputs["Value"]; fase = h.math("SUBTRACT", r, h.math("MULTIPLY", tv.outputs[0], .55)); env = h.math("MULTIPLY", h.math("EXPONENT", h.math("MULTIPLY", h.math("POWER", h.math("ABSOLUTE", h.math("ADD", fase, .06)), 2), -55)), h.math("MULTIPLY", h.math("EXPONENT", h.math("MULTIPLY", tv.outputs[0], -1.3)), h.math("GREATER_THAN", tv.outputs[0], 0))); base = h.math("ADD", base, h.math("MULTIPLY", h.math("MULTIPLY", h.math("SINE", h.math("MULTIPLY", fase, 95)), env), 1.6))
        t.links.new(base, bm.inputs["Height"]); bm.inputs["Strength"].default_value = .30

# ================================================================ cameras
def gau(a, s_): k_ = np.arange(-int(3 * s_), int(3 * s_) + 1); w = np.exp(-.5 * (k_ / s_)**2); w /= w.sum(); a = np.asarray(a, float); f_ = lambda c: np.convolve(np.pad(c, len(k_) // 2, mode="reflect", reflect_type="odd"), w, "valid"); return f_(a) if a.ndim == 1 else np.stack([f_(a[:, i]) for i in range(a.shape[1])], -1)
def cur(f, *pts): k_ = np.array([p[0] for p in pts], float); v = np.array([np.atleast_1d(p[1]) for p in pts], float); i = np.clip(np.searchsorted(k_, f, "right") - 1, 0, len(k_) - 2); u = ((f - k_[i]) / (k_[i + 1] - k_[i])).clip(0, 1); u = u * u * u * (u * (u * 6 - 15) + 10); r = v[i] * (1 - u[:, None]) + v[i + 1] * u[:, None]; return r[:, 0] if r.shape[1] == 1 else r
CQ = {}
def camera(s, pos, alvo, lente, foco, fst, tremor=(.012, .35), passo=0, rola=0.0, sem=None):
    f = T[s]; n = len(f); t = f / FPS; k_ = (sem or PLANOS[s]["i"]) * 7.7; ns = lambda a, b: .55 * vn(t * .55, k_ + a, b) + .32 * vn(t * 1.6, k_ + a, b + 1) + .16 * vn(t * 4.3, k_ + a, b + 2); p = np.asarray(pos, float) + tremor[0] * np.stack([ns(1, 1), ns(2, 4), ns(3, 7)], -1) * 2.2; ph = 2 * np.pi * 2.95 * t; p = p + passo * np.stack([.55 * np.sin(ph / 2), 0 * t, np.abs(np.sin(ph / 2 + .4)) - .6], -1); rl = np.broadcast_to(rola, n); Q = []
    for i in range(n):
        q_ = (Vector(alvo[i]) - Vector(p[i])).to_track_quat("-Z", "Y"); a = math.radians(tremor[1]); q_ = q_ @ Quaternion((1, 0, 0), a * 2.0 * ns(5, 11)[i] + passo * .16 * math.sin(ph[i] + 1)) @ Quaternion((0, 1, 0), a * 2.0 * ns(6, 14)[i]) @ Quaternion((0, 0, 1), math.radians(rl[i]) + a * 1.6 * ns(7, 17)[i] + passo * .20 * math.sin(ph[i] / 2 + .6)); q_ = -q_ if Q and Q[-1].dot(q_) < 0 else q_; Q.append(q_)
    cd_ = D_.cameras.new("CAM_" + s); cd_.sensor_width = 36; cd_.clip_start = .03; cd_.clip_end = 260; o = D_.objects.new("CAM_" + s, cd_); C_cam.objects.link(o); o.rotation_mode = "QUATERNION"; c = acao(o, "CAM_" + s); c2 = acao(cd_, "LENTE_" + s); F = f + q0(s); Q = np.array([tuple(x) for x in Q]); [chaves(c, "location", i, F, p[:, i]) for i in range(3)]; [chaves(c, "rotation_quaternion", i, F, Q[:, i]) for i in range(4)]; chaves(c2, "lens", None, F, np.broadcast_to(lente, n)); cd_.dof.use_dof = True; chaves(c2, "dof.focus_distance", None, F, np.maximum(.25, np.broadcast_to(foco if foco is not None else np.linalg.norm(np.asarray(alvo) - p, axis=1), n))); cd_.dof.aperture_fstop = fst; cd_.dof.aperture_blades = 7; mk = sc.timeline_markers.new(s, frame=q0(s)); mk.camera = o; CQ[s] = (p, Q, np.broadcast_to(lente, n)); return p
def ref(s): i = T[s] + PRE; z = Z[s]; full = lambda k_, sg: gau(z[k_], sg)[i]; return full
def chao(x, y): return altura(np.asarray(x), np.asarray(y))
def lado(y, v): return px(y) + v
dist = lambda a, b: np.linalg.norm(np.asarray(a) - np.asarray(b), axis=1); CP = {}
f = T["S1"]; R_ = ref("S1"); y = -2.4 + .010 * f * .4; x = lado(-2.4, -1.75) + 0 * f; zc = alt1(lado(-2.4, -1.75), -2.4) + cur(f, (0, 2.7), (120, 1.38), (184, 1.22)); cb = R_("cabeca", 4); longe = np.stack([lado(-20, .2) + 0 * f, -20 + 0 * f, 1.45 + 0 * f], -1); u = cur(f, (0, 0), (60, .15), (128, 1), (146, 1), (166, .0), (184, 0))[:, None]; alv = longe * (1 - u) + (cb + [0, 0, -.22]) * u; CP["S1"] = camera("S1", np.stack([x, y, zc], -1), alv, cur(f, (0, 27), (184, 31)), np.minimum(dist(cb, np.stack([x, y, zc], -1)), 24) * (1 - ss(158, 172, f)) + 26 * ss(158, 172, f), 2.8, (.008, .22))
f = T["S2"]; R_ = ref("S2"); r_ = R_("raiz", 9); cb = R_("cabeca", 3); yy = r_[:, 1] + cur(f, (0, 3.35), (124, 2.75)); xx = lado(yy, cur(f, (0, -.42), (124, .30))); p = np.stack([xx, yy, gau(chao(xx, yy), 8) + cur(f, (0, 1.12), (124, 1.42))], -1); alv = np.stack([cb[:, 0], cb[:, 1], r_[:, 2] + 1.33 + .30 * (cb[:, 2] - r_[:, 2] - 1.62)], -1); CP["S2"] = camera("S2", p, alv, 36, dist(cb, p) - .10, 2.0, (.018, .55), .016)
f = T["S3"]; R_ = ref("S3"); r_ = R_("raiz", 6); x0 = lado(31.75, .58); p = np.stack([x0 + 0 * f, 31.75 + 0 * f, alt1(x0, 31.75) + .17 + 0 * f], -1); tgt = np.stack([lado(29.4, .05) + 0 * f, 29.4 + 0 * f, alt1(lado(29.4, .05), 29.4) + .42 + 0 * f], -1); u = cur(f, (0, 0), (36, 0), (52, .20), (64, .25))[:, None]; CP["S3"] = camera("S3", p, tgt * (1 - u) + (r_ + [0, 0, .5]) * u, 27, np.clip(dist(r_ + [0, 0, .3], p), 1.7, 6) * (1 - ss(40, 48, f)) + 1.75 * ss(40, 48, f), 2.4, (.006, .30), 0, 2.0)
f = T["S4"]; R_ = ref("S4"); r_ = R_("raiz", 14); cb = R_("peito", 5); yy = r_[:, 1] + cur(f, (0, -.7), (112, 1.5)); xx = lado(yy, -6.15); p = np.stack([gau(xx, 6), yy, gau(chao(xx, yy), 12) + 1.22], -1); alv = np.stack([cb[:, 0], r_[:, 1] + cur(f, (0, .55), (112, .95)), r_[:, 2] + 1.10], -1); CP["S4"] = camera("S4", p, alv, 46, dist(cb, p), 2.2, (.012, .30))
f = T["S5"]; R_ = ref("S5"); r_ = R_("raiz", 9); cb = R_("cabeca", 5); at = cur(f, (0, 5.9), (60, 4.7), (100, 2.9)); yy = r_[:, 1] - at; xx = lado(yy, .42 + .35 * np.sin(f / 23.0)); p = np.stack([xx, yy, gau(chao(xx, yy), 7) + cur(f, (0, 1.05), (50, 1.75), (100, 1.72))], -1); alv = np.stack([cb[:, 0], cb[:, 1], r_[:, 2] + 1.25], -1); CP["S5"] = camera("S5", p, alv, 24, dist(cb, p), 2.8, (.045, 1.5), .040, 3.0 * np.sin(f / 17.0))
f = T["S6"]; R_ = ref("S6"); r_ = R_("raiz", 9); cb = R_("cabeca", 2.2); yy = cb[:, 1] + cur(f, (0, 1.22), (76, .98)); xx = cb[:, 0] + cur(f, (0, -.30), (76, .16)); p = np.stack([gau(xx, 3), yy, gau(cb[:, 2], 4) + .055], -1); CP["S6"] = camera("S6", p, cb + [0, .02, .022], 41, dist(cb, p) - .10, 1.8, (.012, .60), .010)
f = T["S7"]; R_ = ref("S7"); r_ = R_("raiz", 9); at = cur(f, (0, 4.1), (84, 3.9), (150, 3.55), (196, 3.40)); yy = r_[:, 1] - at; xx = lado(yy, cur(f, (0, .15), (90, .55), (196, .92))); p = np.stack([gau(xx, 8), yy, gau(chao(xx, yy), 9) + cur(f, (0, 1.05), (70, 1.25), (196, 1.60))], -1); cb = R_("cabeca", 7); cabv = np.array(cv(-.55, -2.0, 2.30)); u = cur(f, (0, .12), (60, .20), (128, .78), (196, .88))[:, None]; alv = np.stack([r_[:, 0] * .5 + px(r_[:, 1]) * .5, r_[:, 1], r_[:, 2] + 1.38], -1) * (1 - u) + cabv * u; CP["S7"] = camera("S7", p, alv, cur(f, (0, 29), (196, 27.5)), dist(cb, p) * (1 - ss(118, 150, f)) + 14.5 * ss(118, 150, f), 2.8, (.014, .40), .022 * (1 - ss(80, 112, f).mean()))
f = T["S8"]; a, b = np.array(cv(-2.85, -7.6, 1.35)), np.array(cv(-1.15, -5.9, 1.62)); u = cur(f, (0, 0), (136, 1))[:, None]; p = a * (1 - u) + b * u; a2, b2 = np.array(cv(-.75, -2.5, 1.95)), np.array(cv(-.28, -2.5, 1.86)); alv = a2 * (1 - u) + b2 * u; CP["S8"] = camera("S8", p, alv, cur(f, (0, 31), (136, 34)), dist(alv, p), 3.5, (.007, .20), 0, 0, 3)
f = T["S9"]; R_ = ref("S9"); cb = R_("cabeca", 12); u = cur(f, (0, 0), (112, 1)); p = np.stack([cb[:, 0] + .15 - .09 * u, cb[:, 1] + 1.66 - .40 * u, cb[:, 2] + .02 + 0 * f], -1); alv = cb + np.array([-.07, 0, .040]); CP["S9"] = camera("S9", p, alv, 38, dist(cb, p) - .09, 2.0, (.006, .25))
np.savez(f"{AN}/_cameras.npz", **CP)

# ================================================================ folhas caindo no ar
FO = [o for o in D_.meshes if o.name.startswith("FOLHAS_")]; fv = [(0, 0, 0), (.30, .16, .02), (.45, .42, .06), (.34, .72, .03), (0, 1, .09), (-.34, .72, .03), (-.45, .42, .06), (-.30, .16, .02)]; me = D_.meshes.new("Folha_ar"); me.from_pydata([((x) * .042, (y - .5) * .042, z * .06) for x, y, z in fv], [], [(0, 1, 2, 3, 4), (0, 4, 5, 6, 7)]); at = me.attributes.new("tom", "FLOAT", "POINT"); at.data.foreach_set("value", [.5] * 8); me.materials.append(D_.materials["Folha_caida"]); C_ar = coll("Folhas_no_ar")
for s in SH:
    if s in ("S6",): continue
    n = PLANOS[s]["n"]; c0 = CP[s]; f = T[s]; F = np.linspace(-3, n + 3, 7)
    for i in range(20 if s != "S8" else 12):
        k_ = int(g.integers(len(c0))); base = c0[k_] + np.array([g.normal(0, 2.6), g.normal(0, 3.6), g.uniform(-.6, 2.2)]); base = base if np.linalg.norm(base - c0, axis=1).min() > 1.5 else base + [2.1, 0, .9]; t = F / FPS; dr = np.array([g.normal(.22, .12), g.normal(-.08, .12), -g.uniform(.28, .62)]); am = g.uniform(.08, .25); ph = g.uniform(0, 6.28); P_ = base + dr * (t[:, None] - k_ / FPS) + am * np.stack([np.sin(t * 2.2 + ph), np.cos(t * 1.7 + ph), .25 * np.sin(t * 4.4 + ph)], -1); o = D_.objects.new(f"Folha_{s}_{i}", me); C_ar.objects.link(o); o.scale = (g.uniform(.5, 1.05),) * 3; c = acao(o, o.name); [chaves(c, "location", a, F + q0(s), P_[:, a], 2) for a in range(3)]; ro = g.uniform(0, 6.28, 3) + np.outer(t, g.normal(0, 2.6, 3)); [chaves(c, "rotation_euler", a, F + q0(s), ro[:, a], 2) for a in range(3)]; chaves(c, "hide_render", None, [1, q0(s) - 5, q0(s) + n + 5], [1, 0, 1], 0)

# ================================================================ o que aparece em cada plano
def visivel(objs, planos):
    for o in objs:
        c = (o.animation_data.action.layers[0].strips[0].channelbag(o.animation_data.action_slot) if o.animation_data and o.animation_data.action else acao(o, "Vis_" + o.name)); chaves(c, "hide_render", None, [1] + [q0(s) - 45 for s in SH], [1] + [0 if s in planos else 1 for s in SH], 0)
visivel([o for o in D_.collections["Cabana"].objects if o.type != "EMPTY"] + [FU], ("S7", "S8")); visivel(list(D_.collections["Cerca"].objects), ("S7", "S8", "S9")); visivel([o for o in cb_.objects if o.type == "MESH"] + [ch, ll], COM); visivel([RES], [s for s in COM if EV[s]])
ALC = {"abeto_perto": 72, "abeto_longe": 72, "seca": 72, "jovem": 50, "muda": 26, "samambaia": 25, "rocha_g": 42, "rocha_p": 24, "tronco": 40, "toco": 34, "raiz": 18, "galho": 14, "casca": 8, "folhas": 12, "capim": 22}; ALT = ("abeto_perto", "abeto_longe", "seca", "jovem"); tot = {s: 0 for s in SH}
for o in D_.collections["Floresta"].objects:
    nm = o.name[4:].rsplit("_", 1)[0]; me = o.data; n = len(me.vertices); P = np.zeros(n * 3, np.float32); me.vertices.foreach_get("co", P); P = P.reshape(-1, 3); S_ = np.zeros(n, np.float32); me.attributes["esc"].data.foreach_get("value", S_); ob = next(x for x in o.modifiers[0].node_group.nodes if x.type == "OBJECT_INFO").inputs[0].default_value; bb = np.array(ob.bound_box); c0 = (bb.min(0) + bb.max(0)) / 2; rr = np.linalg.norm(bb.max(0) - bb.min(0)) / 2; C_ = P + np.array([0, 0, c0[2]]) * S_[:, None]; Rr = rr * S_ + np.hypot(c0[0], c0[1]) * S_; m = np.full(n, 512.0); som = o.name.startswith("SOM_") or nm == "seca"
    for s in SH:
        p, Q, le = CQ[s]; az, el = math.radians(LUZ[s][0]), math.radians(LUZ[s][1]); Lm = np.array([math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)]); v = np.zeros(n, bool)
        for k in list(range(0, len(p), 9)) + [len(p) - 1]:
            M_ = np.array(Quaternion(Q[k]).to_matrix()); tx = 18 / le[k] * 1.06; ty = tx * 804 / 1920
            for t_, D_max in [(0, ALC[nm])] + ([(h, 40) for h in (7, 14, 21, 28, 36)] if som else []):
                rel = C_ - Lm * t_ - p[k]; x_, y_, z_ = rel @ M_[:, 0], rel @ M_[:, 1], -(rel @ M_[:, 2]); r_ = Rr if t_ == 0 else Rr * .55; v |= (z_ > -r_) & (np.abs(x_) < np.maximum(z_, 0) * tx + r_ * math.hypot(1, tx)) & (np.abs(y_) < np.maximum(z_, 0) * ty + r_ * math.hypot(1, ty)) & (np.linalg.norm(rel, axis=1) - np.minimum(r_, 6) < D_max)
        m += v * 2.0**(PLANOS[s]["i"] - 1); tot[s] += int(v.sum()) * len(ob.data.polygons) * (not o.name.startswith("SOM_"))
    me.attributes["vis"].data.foreach_set("value", m.astype(np.float32))
FL = D_.node_groups["Filtro_plano"]; cf = acao(FL, "Filtro_plano"); chaves(cf, 'nodes["fator"].outputs[0].default_value', None, [1] + [q0(s) - 45 for s in SH], [1 / 512] + [2.0**-(PLANOS[s]["i"] - 1) for s in SH], 0); print("## milhoes de faces por plano", {s: round(v / 1e6, 1) for s, v in tot.items()})
for m in D_.materials: m.use_transparent_shadow = False
for o in cb_.objects:                                         # pele, tecido e couro sao opacos: tira a transparencia do material
    if o.type == "MESH" and o.name not in ("Bento_cilios", "Bento_sobrancelhas", "Bento_lampiao_vidro", "Bento_olhos"):
        for m in o.data.materials:
            for x in (m.node_tree.nodes if m and m.use_nodes else ()):
                if x.type == "BSDF_PRINCIPLED": [m.node_tree.links.remove(l) for l in list(x.inputs["Alpha"].links)]; x.inputs["Alpha"].default_value = 1
luz.config(sc, 32); sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = .32; sc.eevee.motion_blur_steps = 1; sc.eevee.motion_blur_max = 40; sc.frame_start, sc.frame_end = q0("S1"), q0("S9") + PLANOS["S9"]["n"] - 1; sc.camera = D_.objects["CAM_S1"]; sc.frame_set(q0("S1"))
bpy.ops.outliner.orphans_purge(do_recursive=True); bpy.ops.wm.save_as_mainfile(filepath=OUT, relative_remap=True); print("## montado %d MB em %.0fs, %d objetos" % (os.path.getsize(OUT) / 1e6, time.time() - T0, len(sc.objects)))
