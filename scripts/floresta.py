"""Terreno, pocas, arvores secas proprias e distribuicao da floresta. uso: blender -b --factory-startup --python floresta.py -- saida.blend"""
import bpy, sys, os, math, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comum import *
from mathutils import Vector, Matrix, Quaternion
OUT = sys.argv[sys.argv.index("--") + 1]; T0 = time.time(); rng = np.random.default_rng(2026)
bpy.ops.wm.read_homefile(use_empty=True, use_factory_startup=True); sc = bpy.context.scene
def coll(n, p=None): c = bpy.data.collections.new(n); (p or sc.collection).children.link(c); return c
C_ter, C_flo, C_bib = coll("Terreno"), coll("Floresta"), coll("Biblioteca")
def mesh(name, V, F, col, mat=None, smooth=True, attrs=None):
    me = bpy.data.meshes.new(name); V = np.asarray(V, np.float32); F = np.asarray(F, np.int32); n = F.shape[1]
    me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel()); me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, n)); me.update(calc_edges=True)
    if smooth: me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    for k, a in (attrs or {}).items(): at = me.attributes.new(k, "FLOAT" if a.ndim == 1 else "FLOAT_VECTOR", "POINT"); at.data.foreach_set("value" if a.ndim == 1 else "vector", a.astype(np.float32).ravel())
    if mat: me.materials.append(mat)
    o = bpy.data.objects.new(name, me); col.objects.link(o); return o

# ---------------------------------------------------------------- material do chao
def chao():
    s = Mat("Chao_floresta", bpy); P = s.geo("Position"); tr, wet, cl = s.attr("trilha"), s.attr("poca"), s.attr("clareira")
    n1 = s.noise(P, .55, 6, .6); n2 = s.noise(P, 3.2, 6, .6); n3 = s.noise(P, 23, 4, .6)
    A, B = s.map(P, .42), s.map(P, .31, (3.1, 1.7, 0), (0, 0, 1.13)); m = s.step(.42, .58, s.noise(P, .9, 4))
    leaf = s.mix(m, s.img("forest_leaves_03", "diff", A), s.img("forest_leaves_03", "diff", B)); leafn = s.mix(m, s.img("forest_leaves_03", "nor", A), s.img("forest_leaves_03", "nor", B))
    earth = s.img("mud_forest", "diff", s.map(P, .38)); earthn = s.img("mud_forest", "nor", s.map(P, .38))
    C, D = s.map(P, .55), s.map(P, .43, (1.3, .2, 0), (0, 0, .8)); mud = s.mix(m, s.img("brown_mud_03", "diff", C), s.img("brown_mud_03", "diff", D)); mudn = s.mix(m, s.img("brown_mud_03", "nor", C), s.img("brown_mud_03", "nor", D)); mudd = s.mix(m, s.img("brown_mud_03", "disp", C), s.img("brown_mud_03", "disp", D))
    kl = s.step(.40, .62, n1); g0 = s.mix(kl, earth, leaf); gn = s.mix(kl, earthn, leafn); g0 = s.mix(1.0, g0, (.62, .56, .50), "MULTIPLY")
    e = s.math("ADD", tr, s.math("MULTIPLY", s.math("SUBTRACT", n2, .5), .75)); km = s.step(.38, .62, e)
    mudc = s.mix(1.0, mud, (.40, .33, .27), "MULTIPLY"); mudc = s.mix(s.math("MULTIPLY", wet, .6), mudc, (.018, .013, .009))
    lv = s.math("MULTIPLY", s.step(.60, .68, s.noise(P, 7, 3)), s.math("SUBTRACT", 1, wet)); c = s.mix(km, g0, s.mix(s.math("MULTIPLY", lv, .7), mudc, s.mix(1.0, leaf, (.7, .6, .5), "MULTIPLY")))
    s.set(Base_Color=c); w2 = s.step(.45, .60, s.noise(P, 1.7, 4)); rm = s.fmix(s.math("MAXIMUM", wet, s.math("MULTIPLY", w2, .75)), .66, .30); rm = s.math("ADD", rm, s.math("MULTIPLY", s.math("SUBTRACT", mudd, .5), .30))
    s.set(Roughness=s.fmix(km, .74, rm), Specular_IOR_Level=.5)
    nm = s.nmap(s.mix(km, gn, mudn), 1.0); s.set(Normal=s.bump(s.math("ADD", s.math("MULTIPLY", n3, .35), s.math("MULTIPLY", mudd, km)), .55, .035, nm)); return s.m
def agua():
    s = Mat("Agua_poca", bpy); P = s.geo("Position"); s.set(Base_Color=(.010, .008, .006), Roughness=.035, Specular_IOR_Level=.6)
    s.set(Normal=s.bump(s.noise(P, 9, 3, .5), .05, .02)); return s.m
M_ch, M_ag = chao(), agua()

# ---------------------------------------------------------------- terreno
dv = [0.0]; st = .034
while dv[-1] < 62: dv.append(dv[-1] + st); st = st if dv[-1] < 1.5 else min(1.9, st * 1.085)
v = np.array([-x for x in dv[:0:-1]] + dv); ys = [-36.0]
while ys[-1] < 103.5: ys.append(ys[-1] + .05)
up, st = [ys[-1]], .06
while up[-1] < 160: up.append(up[-1] + st); st = min(1.4, st * 1.03)
dn, st = [-36.0], .06
while dn[-1] > -75: dn.append(dn[-1] - st); st = min(1.4, st * 1.05)
y = np.array(dn[:0:-1] + ys + up[1:]); Y, V_ = np.meshgrid(y, v, indexing="ij"); X = px(Y) + V_; Z = altura(X, Y); nr, nc = X.shape; idx = np.arange(nr * nc).reshape(nr, nc)
F = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4)
wet = np.zeros_like(X)
for y0, v0, rx, ry, dp in POCAS: wet = np.maximum(wet, 1 - ss(.7, 1.5, np.hypot((V_ - v0) / rx, (Y - y0) / ry)))
rut = trilha(X, Y) * np.exp(-((np.abs(V_) - .60) / .16)**2) * ss(-.1, .5, vn(Y / 3.0, 2.2, 77)); wet = np.maximum(wet, rut * .85)
ter = mesh("Terreno", np.stack([X, Y, Z], -1).reshape(-1, 3), F, C_ter, M_ch, attrs={"trilha": trilha(X, Y).ravel(), "poca": wet.ravel(), "clareira": (1 - ss(8, 16, np.hypot(X - CAB[0], Y - CAB[1]))).ravel()})
print("## terreno", nr, nc, len(F), "faces %.1fs" % (time.time() - T0))
for i in range(len(POCAS)):
    x0, y0, z, T, Rr, rx, ry = poca_malha(i); K = np.linspace(0, 1, 9)[1:]; pts = [(x0, y0, z)] + [(x0 + math.cos(t) * r * rx * k, y0 + math.sin(t) * r * ry * k, z) for k in K for t, r in zip(T, Rr)]
    n = len(T); f = [(0, 1 + j, 1 + (j + 1) % n, 1 + (j + 1) % n) for j in range(n)]; f = [a[:3] for a in f]; q = [(1 + a * n + j, 1 + a * n + (j + 1) % n, 1 + (a + 1) * n + (j + 1) % n, 1 + (a + 1) * n + j) for a in range(len(K) - 1) for j in range(n)]
    me = bpy.data.meshes.new(f"Poca_{i:02d}"); me.from_pydata(pts, [], f + [(a, d, c, b)[::-1] for a, b, c, d in q]); me.validate(); me.materials.append(M_ag); o = bpy.data.objects.new(me.name, me); C_ter.objects.link(o)
    me.update(); 
    if me.polygons[0].normal.z < 0: me.flip_normals()

# ---------------------------------------------------------------- arvores secas (modeladas por codigo)
def casca():
    s = Mat("Casca_seca", bpy); uv = s.coord("UV"); c = s.img("bark_willow", "diff", uv); P = s.geo("Position"); n = s.noise(P, 1.3, 5)
    c = s.mix(1.0, c, (.55, .52, .50), "MULTIPLY"); up = s.math("MULTIPLY", s.step(.1, .8, s.sep(s.geo("Normal"))[2]), s.step(.45, .6, n)); s.set(Base_Color=s.mix(s.math("MULTIPLY", up, .55), c, (.045, .060, .022)), Roughness=.82, Normal=s.nmap(s.img("bark_willow", "nor", uv), 1.4)); return s.m
M_cs = casca()
def arvore_seca(seed, H, r0, nome):
    g = np.random.default_rng(seed); V, F, UV = [], [], []
    def ramo(p, d, L, r, nivel):
        seg = max(4, int(L / (.34 if nivel == 0 else .22 if nivel == 1 else .16))); sides = (14, 8, 5, 4)[min(nivel, 3)]; P, D, Rr = [np.array(p, float)], [np.array(d, float)], [r]
        for k in range(seg):
            t = (k + 1) / seg; up = np.array([0, 0, 1.0]); jit = g.normal(0, (.10, .20, .26, .30)[min(nivel, 3)], 3); dd = D[-1] + jit + up * (.10 if nivel == 0 else .07 if nivel == 1 else -.03); dd /= np.linalg.norm(dd)
            P.append(P[-1] + dd * L / seg); D.append(dd); Rr.append(r * (1 - t * (.72 if nivel == 0 else .90)) * (1 + .10 * g.normal()))
        n0 = len(V); a = np.cross(D[0], [.3, .8, .1]); a /= np.linalg.norm(a); vlen = 0; ph = g.uniform(0, 6.28, 3)
        for k, (q, dd, rr) in enumerate(zip(P, D, Rr)):
            a = a - dd * a.dot(dd); a /= np.linalg.norm(a); b = np.cross(dd, a); vlen += L / seg if k else 0
            for j in range(sides + 1):
                th = 2 * math.pi * j / sides; rad = rr
                if nivel == 0: z = q[2] - p[2]; rad = rr * (1 + .10 * math.sin(3 * th + ph[0] + z) + .07 * math.sin(5 * th + ph[1])) + r * .95 * math.exp(-z / .30) * max(0, .35 + .9 * math.cos(2.5 * th + ph[2]))**1.5 * .55
                V.append(q + (a * math.cos(th) + b * math.sin(th)) * rad); UV.append((j / sides * max(1, round(6.28 * r / .8)), vlen / .8))
        w = sides + 1
        for k in range(seg):
            for j in range(sides): F.append((n0 + k * w + j, n0 + k * w + j + 1, n0 + (k + 1) * w + j + 1, n0 + (k + 1) * w + j))
        if nivel < 3:
            nb = ((9, 15), (5, 9), (2, 5))[nivel]; nb = int(g.integers(*nb))
            for i in range(nb):
                t = g.uniform(.30 if nivel == 0 else .18, .97); k = min(seg - 1, int(t * seg)); th = g.uniform(0, 6.28); dd = D[k]; aa = np.cross(dd, [.2, .5, .8]); aa /= np.linalg.norm(aa); bb = np.cross(dd, aa)
                an = math.radians(g.uniform(38, 78)); nd = dd * math.cos(an) + (aa * math.cos(th) + bb * math.sin(th)) * math.sin(an)
                ramo(P[k] + dd * 0, nd, L * g.uniform(.22, .42) * (1.15 - .6 * t if nivel == 0 else 1), max(.0035, Rr[k] * g.uniform(.34, .58)), nivel + 1)
    ramo((0, 0, -.25), (g.normal(0, .06), g.normal(0, .06), 1), H, r0, 0); o = mesh(nome, V, F, C_bib, M_cs); uv = o.data.uv_layers.new(name="UVMap"); li = np.asarray(F).ravel(); uv.data.foreach_set("uv", np.asarray(UV, np.float32)[li].ravel()); return o
SEC = [arvore_seca(s, h, r, f"ARV_seca_{c}") for s, h, r, c in ((11, 9.5, .24, "a"), (23, 11.5, .30, "b"), (37, 7.5, .19, "c"), (41, 10.5, .22, "d"), (58, 6.0, .13, "e"))]
print("## secas", [len(o.data.polygons) for o in SEC])

# ---------------------------------------------------------------- folhas caidas (modeladas)
def folha_mat():
    s = Mat("Folha_caida", bpy); r = s.attr("tom"); ramp = s.n("ShaderNodeValToRGB"); s.l(r, ramp.inputs[0]); e = ramp.color_ramp.elements; e[0].color = (.055, .026, .010, 1); e[1].color = (.20, .115, .030, 1)
    for p, c in ((.35, (.10, .045, .014, 1)), (.7, (.15, .070, .018, 1))): x = e.new(p); x.color = c
    s.set(Base_Color=ramp.outputs[0], Roughness=.55, Specular_IOR_Level=.45); return s.m
M_fo = folha_mat()
def monte(seed, n, raio, nome):
    g = np.random.default_rng(seed); V, F, tom = [], [], []; prof = np.array([[0, 0], [.30, .16], [.45, .42], [.34, .72], [0, 1.0], [-.34, .72], [-.45, .42], [-.30, .16]])
    for i in range(n):
        r = raio * math.sqrt(g.random()); a = g.uniform(0, 6.28); c = np.array([math.cos(a) * r, math.sin(a) * r, .004 + .018 * g.random()**2]); s = g.uniform(.030, .065); q = Matrix.Rotation(g.uniform(0, 6.28), 3, "Z") @ Matrix.Rotation(g.normal(0, .38), 3, "X") @ Matrix.Rotation(g.normal(0, .38), 3, "Y"); cur = g.uniform(-.5, .9); n0 = len(V); wd = g.uniform(.7, 1.25)
        for x, y_ in prof: V.append(c + np.array(q @ Vector((x * s * wd, (y_ - .5) * s, cur * s * (x * x * 1.6 + (y_ - .5)**2 * .9)))))
        V.append(c + np.array(q @ Vector((0, -.02 * s, -.004)))); t = g.random(); tom += [t] * 9
        F += [(n0, n0 + 1, n0 + 2, n0 + 8), (n0 + 8, n0 + 2, n0 + 3, n0 + 4), (n0 + 8, n0 + 4, n0 + 5, n0 + 6), (n0 + 8, n0 + 6, n0 + 7, n0)]
    return mesh(nome, V, F, C_bib, M_fo, attrs={"tom": np.array(tom)})
FOL = [monte(70 + i, 46, .62, f"FOLHAS_{i}") for i in range(5)]

# ---------------------------------------------------------------- importa bibliotecas
def traz(arq):
    with bpy.data.libraries.load(f"{RAIZ}/blend/{arq}", link=False) as (a, b): b.objects = [n for n in a.objects]
    r = {}
    for o in b.objects:
        if o: C_bib.objects.link(o); r[o.name] = o
    return r
BA, BC = traz("bib_arvores.blend"), traz("bib_chao.blend"); BB = {**BA, **BC}
def sel(*subs): return [BB[n] for n in sorted(BB) if any(s in n for s in subs)]

# ---------------------------------------------------------------- espalhador (geometry nodes)
def filtro():
    g = bpy.data.node_groups.new("Filtro_plano", "GeometryNodeTree"); g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); N = g.nodes; L = g.links.new; i_, o_ = N.new("NodeGroupInput"), N.new("NodeGroupOutput"); f = N.new("ShaderNodeValue"); f.name = f.label = "fator"; f.outputs[0].default_value = 1 / 512
    a = N.new("GeometryNodeInputNamedAttribute"); a.data_type = "FLOAT"; a.inputs[0].default_value = "vis"; m = N.new("ShaderNodeMath"); m.operation = "MULTIPLY"; fl = N.new("ShaderNodeMath"); fl.operation = "FLOOR"; md = N.new("ShaderNodeMath"); md.operation = "MODULO"; md.inputs[1].default_value = 2; gt = N.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = .5; sp = N.new("GeometryNodeSeparateGeometry"); sp.domain = "POINT"
    L(a.outputs[0], m.inputs[0]); L(f.outputs[0], m.inputs[1]); L(m.outputs[0], fl.inputs[0]); L(fl.outputs[0], md.inputs[0]); L(md.outputs[0], gt.inputs[0]); L(i_.outputs[0], sp.inputs[0]); L(gt.outputs[0], sp.inputs[1]); L(sp.outputs[0], o_.inputs[0]); return g
FILTRO = filtro()
def espalha(nome, obj, P, R, S):
    if not len(P): return
    me = bpy.data.meshes.new("pts_" + nome); me.vertices.add(len(P)); me.vertices.foreach_set("co", np.asarray(P, np.float32).ravel())
    a = me.attributes.new("rot", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", np.asarray(R, np.float32).ravel()); a = me.attributes.new("esc", "FLOAT", "POINT"); a.data.foreach_set("value", np.asarray(S, np.float32).ravel())
    o = bpy.data.objects.new("ESP_" + nome, me); C_flo.objects.link(o); g = bpy.data.node_groups.new("Espalhar_" + nome, "GeometryNodeTree"); g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = g.nodes; i_, o_ = N.new("NodeGroupInput"), N.new("NodeGroupOutput"); ip = N.new("GeometryNodeInstanceOnPoints"); oi = N.new("GeometryNodeObjectInfo"); oi.inputs[0].default_value = obj; oi.inputs[1].default_value = True
    r = N.new("GeometryNodeInputNamedAttribute"); r.data_type = "FLOAT_VECTOR"; r.inputs[0].default_value = "rot"; e = N.new("GeometryNodeInputNamedAttribute"); e.data_type = "FLOAT"; e.inputs[0].default_value = "esc"; er = N.new("FunctionNodeEulerToRotation")
    a = me.attributes.new("vis", "FLOAT", "POINT"); a.data.foreach_set("value", np.full(len(P), 512, np.float32)); ft = N.new("GeometryNodeGroup"); ft.node_tree = FILTRO; L = g.links.new; L(i_.outputs[0], ft.inputs[0]); L(ft.outputs[0], ip.inputs["Points"]); L(oi.outputs["Geometry"], ip.inputs["Instance"]); L(r.outputs[0], er.inputs[0]); L(er.outputs[0], ip.inputs["Rotation"]); L(e.outputs[0], ip.inputs["Scale"]); L(ip.outputs[0], o_.inputs[0])
    m = o.modifiers.new("Espalhar", "NODES"); m.node_group = g; return len(P)
def normal_em(x, y, e=.25):
    dx = (altura(x + e, y) - altura(x - e, y)) / (2 * e); dy = (altura(x, y + e) - altura(x, y - e)) / (2 * e); return dx, dy
TOT = {}
def planta(nome, objs, xy, esc=(.8, 1.2), incl=.03, segue=0.0, afunda=0.0, pesos=None):
    if len(xy) == 0: return
    xy = np.asarray(xy); n = len(xy); z = altura(xy[:, 0], xy[:, 1]); s = rng.uniform(*esc, n); k = rng.choice(len(objs), n, p=None if pesos is None else np.array(pesos) / sum(pesos)); dx, dy = normal_em(xy[:, 0], xy[:, 1])
    R = np.stack([rng.normal(0, incl, n) + segue * np.arctan(dy), rng.normal(0, incl, n) - segue * np.arctan(dx), np.zeros(n)], -1); yaw = rng.uniform(0, 2 * np.pi, n)
    # gira em Z primeiro (ordem XYZ: aplica X, Y e depois Z), por isso a inclinacao e desfeita no giro
    c, s_ = np.cos(yaw), np.sin(yaw); R2 = np.stack([R[:, 0] * c + R[:, 1] * s_, -R[:, 0] * s_ + R[:, 1] * c, yaw], -1); P = np.stack([xy[:, 0], xy[:, 1], z - afunda * s], -1)
    for i, o in enumerate(objs): m = k == i; espalha(f"{nome}_{i}", o, P[m], R2[m], s[m])
    TOT[nome] = n
def poisson(dmin, vmax, y0, y1, aceita, tent=1.0, bias=None):
    n = int(tent * 2 * vmax * (y1 - y0) / dmin**2 * 2.2); yy = rng.uniform(y0, y1, n); vv = rng.uniform(-vmax, vmax, n); xx = px(yy) + vv; ok = aceita(xx, yy, np.abs(vv)); xx, yy = xx[ok], yy[ok]; cel, out = {}, []
    for x, y_ in zip(xx, yy):
        c = (int(x // dmin), int(y_ // dmin))
        if any((x - a)**2 + (y_ - b)**2 < dmin * dmin for i in (-1, 0, 1) for j in (-1, 0, 1) for a, b in cel.get((c[0] + i, c[1] + j), ())): continue
        cel.setdefault(c, []).append((x, y_)); out.append((x, y_))
    return np.array(out).reshape(-1, 2)
dcab = lambda x, y: np.hypot(x - CAB[0], y - CAB[1])
def fora_corredor(x, y, a):                                    # caminhos de camera livres de tronco
    v = x - px(y); lado = (v < -5.0) & (v > -7.4) & (y > 20) & (y < 58); reta = (np.abs(x - .5) < 5.5) & (y > 84) & (y < 104); return ~lado & ~reta
arv = poisson(2.75, 44, -60, 150, lambda x, y, a: (a > 2.5) & (dcab(x, y) > 9.5) & fora_corredor(x, y, a) & (rng.random(len(x)) < np.where(a < 24, 1, .8)))
a_ = np.abs(arv[:, 0] - px(arv[:, 1])); d_ = dcab(arv[:, 0], arv[:, 1]); perto = (a_ < 5.5) & (arv[:, 1] < 112); sec = rng.random(len(arv)) < np.where(d_ < 18, .30, .12)
planta("abeto_perto", sel("fir_tree_01_a_LOD1", "fir_tree_01_b_LOD1", "fir_tree_01_c_LOD1"), arv[perto & ~sec], (.85, 1.2), .025, afunda=.10, pesos=(1, 1, 1.4))
planta("abeto_longe", sel("fir_tree_01_a_LOD2", "fir_tree_01_b_LOD2", "fir_tree_01_c_LOD2"), arv[~perto & ~sec], (.85, 1.25), .025, afunda=.10, pesos=(.8, .8, 2.2)); planta("seca", SEC, arv[sec], (.8, 1.25), .06)
livre = lambda x, y, a: (dcab(x, y) > 7.5) & fora_corredor(x, y, a)
planta("jovem", sel("fir_sapling_medium"), poisson(4.6, 40, -60, 150, lambda x, y, a: (a > 4.2) & livre(x, y, a) & (dcab(x, y) > 10) & (rng.random(len(x)) < .55)), (.45, 1.0), .03, afunda=.05)
planta("muda", sel("fir_sapling_a", "fir_sapling_b", "fir_sapling_c", "pine_sapling_small"), poisson(1.75, 25, -45, 128, lambda x, y, a: (a > 1.75) & (dcab(x, y) > 6) & (vn(x / 6, y / 6, 55) > -.1 - .25 * (a > 7))), (.7, 1.5), .06, .3, .01)
planta("samambaia", sel("fern_02_a", "fern_02_b", "fern_02_c"), poisson(.66, 23, -42, 126, lambda x, y, a: (a > 1.5) & (dcab(x, y) > 5.2) & (fbm(x / 5, y / 5, 61, 3) > .10 - .12 * (a < 4) - .10 * (a > 8)) & (rng.random(len(x)) < .8)), (.7, 1.45), .10, .7, .01, (1, 2, 2))
planta("rocha_g", sel("rock_moss_set_01"), poisson(6.5, 24, -45, 130, lambda x, y, a: (a > 3.3) & (dcab(x, y) > 9) & livre(x, y, a) & (rng.random(len(x)) < .55)), (.35, .95), .15, .5, .05)
planta("rocha_p", sel("rock_moss_set_02"), poisson(2.6, 14, -40, 125, lambda x, y, a: (a > 1.55) & (dcab(x, y) > 5.5) & (rng.random(len(x)) < .42)), (.12, .42), .2, .6, .02)
planta("tronco", sel("dead_tree_trunk"), poisson(9, 22, -45, 125, lambda x, y, a: (a > 4.0) & livre(x, y, a) & (dcab(x, y) > 10) & (rng.random(len(x)) < .75)), (.9, 1.7), .04, .8, -.05); planta("toco", sel("tree_stump"), poisson(8, 20, -45, 125, lambda x, y, a: (a > 2.7) & (dcab(x, y) > 8) & (rng.random(len(x)) < .6)), (.55, 1.1), .05, .6, .03)
planta("raiz", sel("pine_roots"), poisson(3.2, 3.2, -38, 100, lambda x, y, a: (a > 1.0) & (rng.random(len(x)) < .6)), (.7, 1.3), .03, 1, -.015); planta("galho", sel("dry_branches"), poisson(.95, 9, -40, 118, lambda x, y, a: (a > .75) & (dcab(x, y) > 5) & (rng.random(len(x)) < np.where(a < 1.6, .16, .55))), (.6, 1.3), .10, 1, -.02); planta("casca", sel("bark_debris"), poisson(.8, 5, -40, 110, lambda x, y, a: (a > .7) & (rng.random(len(x)) < .5)), (.4, 1.1), .1, 1, -.01)
planta("folhas", FOL, poisson(.72, 6.5, -40, 116, lambda x, y, a: (a > .55) & (rng.random(len(x)) < np.where(a < 1.2, .45, .95))), (.8, 1.25), .02, 1, -.004)

# ---------------------------------------------------------------- moitas de capim (juntadas para renderizar leve)
CAP = sel("grass_medium_01"); g = np.random.default_rng(5); PCAP = np.array([1 / max(200, len(o.data.polygons)) for o in CAP]); PCAP /= PCAP.sum()
def moita(i):
    bpy.ops.object.select_all(action="DESELECT"); obs = []
    for k in range(15):
        s = CAP[int(g.choice(len(CAP), p=PCAP))]; r = .62 * math.sqrt(g.random()); a = g.uniform(0, 6.28); o = bpy.data.objects.new("t", s.data.copy()); C_bib.objects.link(o); o.matrix_world = Matrix.LocRotScale(Vector((math.cos(a) * r, math.sin(a) * r, 0)), Matrix.Rotation(g.uniform(0, 6.28), 3, "Z").to_quaternion(), Vector([g.uniform(1.0, 2.1)] * 3)); obs.append(o)
    bpy.context.view_layer.update()
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]; bpy.ops.object.join(); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); obs[0].name = f"MOITA_{i}"; return obs[0]
MOI = [moita(i) for i in range(4)]; print("## moitas", [len(o.data.polygons) for o in MOI])
planta("capim", MOI, poisson(.84, 19, -40, 124, lambda x, y, a: (a > 1.45) & (dcab(x, y) > 3.8) & (fbm(x / 3.7, y / 3.7, 71, 3) > -.12 - .25 * (a < 3))), (.7, 1.35), .02, .9, .012)
# ---------------------------------------------------------------- malhas de sombra: folhas recortadas pela textura, opacas (evita refazer sombra a cada amostra)
M_so = bpy.data.materials.new("Sombra")
def bari(n):
    P = lambda i, j: (i / n, j / n, 1 - (i + j) / n); return np.array([(P(i, j), P(i + 1, j), P(i, j + 1)) for i in range(n) for j in range(n - i)] + [(P(i + 1, j), P(i + 1, j + 1), P(i, j + 1)) for i in range(n) for j in range(n - i - 1)])
def sombra(o, n):
    me = o.data; me.calc_loop_triangles(); k = len(me.loop_triangles); vt, lp, pi = (np.zeros(k * c, np.int32) for c in (3, 3, 1)); me.loop_triangles.foreach_get("vertices", vt); me.loop_triangles.foreach_get("loops", lp); me.loop_triangles.foreach_get("polygon_index", pi); vt, lp = vt.reshape(-1, 3), lp.reshape(-1, 3); mi = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get("material_index", mi); mi = mi[pi]; co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); fo = [i for i, m in enumerate(me.materials) if "twig" in m.name]; F = np.isin(mi, fo); TR = [co[vt[~F]]]
    for i in fo:
        im = next(x.image for x in me.materials[i].node_tree.nodes if x.type == "TEX_IMAGE" and x.image and "alpha" in x.image.name); w, h = im.size; px_ = np.zeros(w * h * im.channels, np.float32); im.pixels.foreach_get(px_); al = px_.reshape(h, w, im.channels)[..., 0]; at = me.attributes["UVMap"]; uv = np.zeros(len(me.loops) * (3 if at.data_type == "FLOAT_VECTOR" else 2), np.float32); at.data.foreach_get("vector", uv); uv = uv.reshape(len(me.loops), -1)[:, :2]; q = mi == i; B_ = bari(n); P = np.einsum("bvc,tcx->tbvx", B_, co[vt[q]]); U = np.einsum("bc,tcx->tbx", B_.mean(1), uv[lp[q]]) % 1; ok = al[(U[..., 1] * (h - 1)).astype(int), (U[..., 0] * (w - 1)).astype(int)] > .42; TR.append(P[ok])
    V = np.concatenate(TR).reshape(-1, 3); r = mesh("SOMBRA_" + o.name, V, np.arange(len(V)).reshape(-1, 3), C_bib, M_so, smooth=False); print("## sombra", o.name, len(V) // 3); return r
SO = {}
for o in list(C_flo.objects):
    nm = o.name[4:].rsplit("_", 1)[0]
    if nm not in ("abeto_perto", "abeto_longe", "jovem"): continue
    ng = o.modifiers[0].node_group; ob = next(x for x in ng.nodes if x.type == "OBJECT_INFO").inputs[0].default_value; ob = BB.get(ob.name.replace("_LOD1", "_LOD2"), ob) if "sapling" not in ob.name else ob
    if ob.name not in SO: SO[ob.name] = sombra(ob, 4 if "_c_" in ob.name or "sapling" in ob.name else 3)
    q = o.copy(); q.data = o.data.copy(); q.name = "SOM_" + o.name[4:]; C_flo.objects.link(q); g2 = ng.copy(); g2.name = "Sombra_" + o.name[4:]; next(x for x in g2.nodes if x.type == "OBJECT_INFO").inputs[0].default_value = SO[ob.name]; q.modifiers[0].node_group = g2; o.visible_shadow = False; ob.visible_shadow = False
    for x in (q, SO[ob.name]): x.visible_camera = x.visible_diffuse = x.visible_glossy = x.visible_transmission = False
    q.hide_viewport = True
for m in bpy.data.materials: m.use_transparent_shadow = False
usados = {o for g_ in bpy.data.node_groups for n in g_.nodes if n.type == "OBJECT_INFO" for o in [n.inputs[0].default_value]}
for o in list(C_bib.objects):
    if o not in usados and not o.name.startswith(("Rockingchair", "wooden_", "rusted", "Lantern", "tree_stump")): bpy.data.objects.remove(o)
bpy.ops.outliner.orphans_purge(do_recursive=True); vl = bpy.context.view_layer.layer_collection.children["Biblioteca"]; vl.exclude = True; C_bib.hide_render = True
for o in C_bib.objects: o.location = (0, 0, 0)
print("## plantados", TOT); tri = sum(len(n.inputs[0].default_value.data.polygons) * len(o.data.vertices) for o in C_flo.objects for n in o.modifiers[0].node_group.nodes if n.type == "OBJECT_INFO"); print("## faces instanciadas %.1f M" % (tri / 1e6))
bpy.ops.wm.save_as_mainfile(filepath=OUT, relative_remap=True); print("## salvo %d MB em %.0fs" % (os.path.getsize(OUT) / 1e6, time.time() - T0))
