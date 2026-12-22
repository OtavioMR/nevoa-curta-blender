"""Cabana do guarda-florestal, modelada peca por peca. uso: blender -b --factory-startup --python cabana.py -- saida.blend"""
import bpy, sys, os, math, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comum import *
from mathutils import Vector, Matrix
OUT = sys.argv[sys.argv.index("--") + 1]; T0 = time.time(); g = np.random.default_rng(404)
bpy.ops.wm.read_homefile(use_empty=True, use_factory_startup=True); sc = bpy.context.scene; C = bpy.data.collections.new("Cabana"); sc.collection.children.link(C)
W, D, HW, ZF, OV, PIT = 6.4, 5.0, 2.45, .55, .55, math.radians(43); ZR = ZF + HW + W / 2 * math.tan(PIT); PD = 1.95; YF = -D / 2

def fr(o, x, y):                                              # quadro local: eixo x (comprimento), y (largura), z = normal
    x = np.asarray(x, float); x = x / np.linalg.norm(x); y = np.asarray(y, float); y = y - x * x.dot(y); y /= np.linalg.norm(y); M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, np.cross(x, y), o; return M
def giro(M, ax=0, ay=0, az=0): return M @ np.array(Matrix.Rotation(az, 4, "Z") @ Matrix.Rotation(ay, 4, "Y") @ Matrix.Rotation(ax, 4, "X"))
class Pecas:
    def __init__(s): s.V, s.F, s.UV, s.mi, s.rn, s.n = [], [], [], [], [], 0
    def add(s, P, F, UV, mat, r=None): s.V.append(P); s.F.append(F + s.n); s.UV.append(UV); s.mi.append(np.full(len(F), mat)); s.rn.append(np.full(len(P), g.random() if r is None else r)); s.n += len(P)
    def tabua(s, M, L, w, t, mat=0, seg=5, bev=.004, torto=.004, lasca=.010, k=1.0, t1=None, r=None):
        w2, t2 = w / 2, t / 2; b = min(bev, t2 * .6, w2 * .6); cs = np.array([[-w2 + b, -t2], [w2 - b, -t2], [w2, -t2 + b], [w2, t2 - b], [w2 - b, t2], [-w2 + b, t2], [-w2, t2 - b], [-w2, -t2 + b]]); xs = np.linspace(-L / 2, L / 2, seg + 1)
        ph = g.uniform(0, 6.28, 2); P = np.zeros((seg + 1, 8, 3))
        for i, x in enumerate(xs):
            kk = 1 if t1 is None else 1 + (t1 / t - 1) * i / seg; P[i, :, 0] = x + (g.normal(0, lasca, 8) if i in (0, seg) else 0); P[i, :, 1] = cs[:, 0] + torto * math.sin(ph[0] + x * 2.1) + g.normal(0, .0016, 8); P[i, :, 2] = cs[:, 1] * kk + torto * math.sin(ph[1] + x * 1.7)
        P = P.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; per = np.r_[0, np.cumsum(np.linalg.norm(np.roll(cs, -1, 0) - cs, axis=1))]; u0, v0 = g.random(2) * 3; F, UV = [], []
        for i in range(seg):
            for j in range(8):
                a, b_ = i * 8 + j, i * 8 + (j + 1) % 8; F.append((a, b_, b_ + 8, a + 8)); u, v = per[j] * k + u0, per[j + 1] * k + u0; y0, y1 = (xs[i] + L) * k + v0, (xs[i + 1] + L) * k + v0; UV.append(((u, y0), (v, y0), (v, y1), (u, y1)))
        for base, q in ((0, ((3, 2, 1, 0), (7, 4, 3, 0), (7, 6, 5, 4))), (seg * 8, ((0, 1, 2, 3), (0, 3, 4, 7), (4, 5, 6, 7)))):
            for f in q: F.append(tuple(base + x for x in f)); UV.append(tuple((cs[x][0] * k * .4 + u0, cs[x][1] * k * .4 + v0) for x in f))
        s.add(P, np.array(F), np.array(UV), mat, r)
    def pedra(s, c, sz, mat, yaw=0, e=.55, r=None):
        P = CUB_V.copy(); P = np.sign(P) * np.abs(P)**1.0; q = P / np.linalg.norm(P, axis=1, keepdims=True) * 1.12; P = P * e + q * (1 - e); P *= 1 + .10 * np.stack([vn(P[:, 0] * 1.7 + c[0] * 9, P[:, 1] * 1.7 + P[:, 2] * 1.3 + c[2] * 7, i) for i in range(3)], -1)
        P = P * np.asarray(sz) / 2; cy, sy = math.cos(yaw), math.sin(yaw); P = np.stack([P[:, 0] * cy - P[:, 1] * sy, P[:, 0] * sy + P[:, 1] * cy, P[:, 2]], -1) + c; uv = np.stack([P[CUB_F][..., 0] + P[CUB_F][..., 1], P[CUB_F][..., 2]], -1); s.add(P, CUB_F, uv + g.random(2), mat, r)
    def lenha(s, M, L, r, mat, tip, ang=None):
        n = 9; ang = ang or 2 * math.pi; th = np.linspace(0, ang, n) if ang < 6.2 else np.linspace(0, ang, n, endpoint=False); cs = np.stack([np.cos(th) * r, np.sin(th) * r], -1) * (1 + g.normal(0, .05, (n, 1)))
        if ang < 6.2: cs = np.vstack([cs, [[0, 0]]]); cs -= cs.mean(0)
        m = len(cs); P = np.concatenate([np.c_[np.full(m, x) + g.normal(0, .004, m), cs * (1 + g.normal(0, .02))] for x in (-L / 2, 0, L / 2)] + [[[-L / 2, 0, 0]], [[L / 2, 0, 0]]]) @ M[:3, :3].T + M[:3, 3]; u0, v0 = g.random(2)
        F = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(2) for j in range(m)]; UV = [((j / m + u0, i * .4 + v0), ((j + 1) / m + u0, i * .4 + v0), ((j + 1) / m + u0, (i + 1) * .4 + v0), (j / m + u0, (i + 1) * .4 + v0)) for i in range(2) for j in range(m)]
        s.add(P, np.array(F), np.array(UV), mat); E = [(3 * m, (j + 1) % m, j, j) for j in range(m)] + [(3 * m + 1, 2 * m + j, 2 * m + (j + 1) % m, 2 * m + (j + 1) % m) for j in range(m)]; T = [((.5, .5),) + tuple((.5 + cs[a % m][0] * 3, .5 + cs[a % m][1] * 3) for a in e[1:]) for e in E]
        s.F.append(np.array(E) + s.n - len(P)); s.UV.append(np.array(T)); s.mi.append(np.full(len(E), tip))
    def obj(s, nome, mats, warp=True, origem=None, col=C):
        V = np.concatenate(s.V); alt = V[:, 2].copy(); F = np.concatenate(s.F); UV = np.concatenate(s.UV); mi = np.concatenate(s.mi); rn = np.concatenate(s.rn)
        if warp: V = envelhece(V)
        if origem is not None: V = V - np.asarray(origem)
        tri = F[:, 2] == F[:, 3]; order = np.r_[np.where(~tri)[0], np.where(tri)[0]]; F, UV, mi, tri = F[order], UV[order], mi[order], tri[order]; mask = np.ones(F.shape, bool); mask[tri, 3] = False; li = F[mask]; cnt = np.where(tri, 3, 4); me = bpy.data.meshes.new(nome)
        me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel()); me.loops.add(len(li)); me.loops.foreach_set("vertex_index", li.astype(np.int32)); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.r_[0, np.cumsum(cnt)[:-1]].astype(np.int32)); me.polygons.foreach_set("material_index", mi.astype(np.int32)); me.update(calc_edges=True)
        uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", UV[mask].astype(np.float32).ravel()); a = me.attributes.new("rnd", "FLOAT", "POINT"); a.data.foreach_set("value", rn.astype(np.float32)); a = me.attributes.new("alt", "FLOAT", "POINT"); a.data.foreach_set("value", alt.astype(np.float32))
        for m in mats: me.materials.append(m)
        me.validate(); o = bpy.data.objects.new(nome, me); col.objects.link(o)
        if origem is not None: o.location = origem
        return o
_q = np.linspace(-1, 1, 5); _v, _f, _id = [], [], {}
def _vi(p):
    k = tuple(np.round(p, 4)); 
    if k not in _id: _id[k] = len(_v); _v.append(p)
    return _id[k]
for ax in range(3):
    for sg in (-1, 1):
        for i in range(4):
            for j in range(4):
                c = []
                for a, b in ((0, 0), (1, 0), (1, 1), (0, 1)): p = [0, 0, 0]; p[ax] = sg; p[(ax + 1) % 3] = _q[i + a]; p[(ax + 2) % 3] = _q[j + b]; c.append(_vi(tuple(p)))
                _f.append(c if sg > 0 else c[::-1])
CUB_V, CUB_F = np.array(_v, float), np.array(_f)
def envelhece(V):                                             # casa velha: cumeeira cede e as paredes entortam
    x, y, z = V[:, 0], V[:, 1], V[:, 2]; k = ss(2.2, 5.8, z); V = V.copy()
    V[:, 2] -= .17 * k * (1 - np.clip((y + .5) / 3.6, -1, 1)**2) * (1 - .25 * np.abs(x) / 3.2); V[:, 0] += .055 * ss(0, 6, z) + .018 * vn(y / 1.6, z / 1.4, 3) * ss(.3, 1.2, z); V[:, 1] += .018 * vn(x / 1.7, z / 1.5, 4) * ss(.3, 1.2, z); V[:, 2] += .022 * vn(x / 1.9, y / 1.7, 5) * ss(.6, 2.5, z); return V

# ------------------------------------------------------------------ materiais
def madeira(nome, tint, musgo=.25, rug=.62, tex="rough_wood", var=.7, tinta=None):
    s = Mat(nome, bpy); uv = s.coord("UV"); P = s.coord("Object"); r, alt = s.attr("rnd"), s.attr("alt"); c = s.mix(1.0, s.img(tex, "diff", uv), tint, "MULTIPLY"); v = s.math("ADD", 1 - var / 2, s.math("MULTIPLY", r, var)); vv = s.n("ShaderNodeCombineColor"); [s.l(v, vv.inputs[i]) for i in range(3)]; c = s.mix(1.0, c, vv.outputs[0], "MULTIPLY"); n = s.noise(P, 2.4, 6, .62)
    if tinta: c = s.mix(s.step(.46, .53, s.noise(s.map(P, (6, 6, 1.4)), 2.2, 7, .7)), c, tinta)
    suj = s.math("MULTIPLY", s.math("SUBTRACT", 1, s.step(.2, 1.6, alt)), s.step(.25, .7, n)); c = s.mix(s.math("MULTIPLY", suj, .65), c, (.018, .014, .009)); up = s.step(.25, .85, s.sep(s.geo("Normal"))[2]); mg = s.math("MULTIPLY", s.math("MULTIPLY", up, s.step(.44, .60, n)), musgo, clamp=True)
    c = s.mix(mg, c, s.mix(s.noise(P, 40, 3), (.018, .028, .008), (.075, .095, .028))); s.set(Base_Color=c, Roughness=s.math("ADD", s.math("SUBTRACT", rug, s.math("MULTIPLY", up, .10)), s.math("MULTIPLY", s.math("SUBTRACT", n, .5), .35)), Specular_IOR_Level=.45)
    s.set(Normal=s.bump(s.math("ADD", s.img(tex, "disp", uv), s.math("MULTIPLY", mg, s.noise(P, 60, 3))), .5, .010, s.nmap(s.img(tex, "nor", uv), 1.3))); return s.m
def pedra_m():
    s = Mat("Pedra", bpy); P = s.coord("Object"); r = s.attr("rnd"); n = s.noise(P, 6, 8, .65); c = s.mix(n, (.050, .046, .042), (.21, .19, .165)); c = s.mix(s.math("MULTIPLY", r, .55), c, (.085, .060, .045)); up = s.step(.0, .8, s.sep(s.geo("Normal"))[2]); mg = s.math("MULTIPLY", up, s.step(.45, .58, s.noise(P, 2.1, 5))); c = s.mix(s.math("MULTIPLY", mg, .8), c, (.045, .058, .018))
    s.set(Base_Color=c, Roughness=s.math("SUBTRACT", .82, s.math("MULTIPLY", n, .3)), Normal=s.bump(s.math("ADD", s.noise(P, 22, 8, .7), n), .8, .03)); return s.m
def simples(nome, cor, rug, metal=0, **k):
    s = Mat(nome, bpy); s.set(Base_Color=cor, Roughness=rug, Metallic=metal, **k); return s.m
def ferro():
    s = Mat("Ferro_velho", bpy); P = s.coord("Object"); n = s.noise(P, 26, 6, .65); s.set(Base_Color=s.mix(s.step(.42, .62, n), (.030, .029, .028), (.115, .042, .016)), Metallic=s.fmix(s.step(.42, .62, n), .9, .1), Roughness=s.fmix(n, .35, .85), Normal=s.bump(n, .4, .004)); return s.m
def vidro():
    s = Mat("Vidro_sujo", bpy); P = s.coord("Object"); n = s.noise(P, 5, 7, .65); a = s.math("ADD", .10, s.math("MULTIPLY", s.step(.45, .8, n), .45)); s.set(Base_Color=(.045, .040, .030), Roughness=s.fmix(n, .06, .5), Alpha=a, Specular_IOR_Level=.6); s.m.surface_render_method = "BLENDED"; s.m.use_transparent_shadow = True; return s.m
def tecido():
    s = Mat("Cortina", bpy); P = s.coord("Object"); n = s.noise(P, 9, 6); t = s.n("ShaderNodeBsdfTranslucent"); s.put((.62, .36, .16), t.inputs[0]); mx = s.n("ShaderNodeMixShader"); mx.inputs[0].default_value = .62; s.set(Base_Color=s.mix(n, (.22, .13, .07), (.42, .28, .16)), Roughness=.95); s.l(s.b.outputs[0], mx.inputs[1]); s.l(t.outputs[0], mx.inputs[2]); s.l(mx.outputs[0], s.out.inputs[0]); return s.m
M_par, M_tel, M_vig, M_por = madeira("Madeira_parede", (.50, .37, .27), .12), madeira("Telha_madeira", (.34, .27, .22), .95, .70, var=.95), madeira("Madeira_viga", (.40, .28, .20), .22), madeira("Madeira_porta", (.44, .33, .25), .0, tinta=(.030, .070, .062))
M_ped, M_arg, M_fer, M_vid, M_cor, M_pon = pedra_m(), simples("Argamassa", (.035, .031, .027), .95), ferro(), vidro(), tecido(), madeira("Madeira_cortada", (.95, .70, .45), .0, .8)

# ------------------------------------------------------------------ fundacao, piso, paredes
p = Pecas(); X, Y, Z = np.eye(3)
for z in (.06, .22, .38):
    for (a, b, fx) in (((-W / 2, YF), (W / 2, YF), 0), ((W / 2, YF), (W / 2, -YF), 1), ((W / 2, -YF), (-W / 2, -YF), 0), ((-W / 2, -YF), (-W / 2, YF), 1)):
        a, b = np.array(a), np.array(b); L = np.linalg.norm(b - a); q = -.1
        while q < L: w = g.uniform(.24, .46); c = a + (b - a) / L * (q + w / 2); p.pedra((c[0] + g.normal(0, .012), c[1] + g.normal(0, .012), z + g.normal(0, .008)), (w * .98, .32, .185) if not fx else (.32, w * .98, .185), 3); q += w
for i in range(int(W / .17)): p.tabua(fr((-W / 2 + .085 + i * .17, 0, ZF - .02), Y, X), D - .1, .163, .035, 2)
ROW = .188
def parede(o, dx, normal, L, aberturas=(), nrow=13, mat=0):
    dx = np.array(dx, float)
    for i in range(nrow):
        z0 = ZF + i * ROW; z1 = z0 + ROW; iv = [(0, L)]
        for (a, b, c, d) in aberturas:
            if z1 > c + .03 and z0 < d - .03: iv = [q for (s, e) in iv for q in ((s, min(e, a)), (max(s, b), e)) if q[1] - q[0] > .04]
        for s, e in iv:
            cuts = [s]
            while e - cuts[-1] > 2.6: cuts.append(cuts[-1] + g.uniform(1.1, 2.4))
            cuts.append(e)
            for a, b in zip(cuts, cuts[1:]):
                if g.random() < .012: continue
                w = ROW - abs(g.normal(.004, .005)); M = fr(np.array(o, float) + dx * (a + b) / 2 + np.array([0, 0, z0 + ROW / 2]) + np.array(normal) * g.normal(0, .004), dx, Z); p.tabua(giro(M, 0, 0, g.normal(0, .0035)), b - a - .006, w, .030, mat)
JX0, JX1, JZ0, JZ1 = 1.05, 2.45, ZF + .92, ZF + 2.02; PX0, PX1, PZ1 = 3.70, 4.68, ZF + 2.04
parede((-W / 2, YF, 0), X, -Y, W, [(JX0, JX1, JZ0, JZ1), (PX0, PX1, 0, PZ1)]); parede((-W / 2, -YF, 0), X, Y, W); parede((-W / 2, YF, 0), Y, -X, D, [(1.75, 2.85, JZ0, JZ1 - .1)]); parede((W / 2, YF, 0), Y, X, D)
for sx in (-1, 1):
    for sy in (-1, 1): p.tabua(fr((sx * W / 2, sy * D / 2, ZF + HW / 2), Z, X), HW + .1, .17, .17, 2, bev=.015)
for sy in (-1, 1):                                            # empenas com tabuas verticais
    n = int(W / .18)
    for i in range(n):
        x = -W / 2 + (i + .5) * W / n; h = (W / 2 - abs(x)) * math.tan(PIT)
        if h < .08: continue
        if sy < 0 and abs(x) < .36: a, b = 1.62, h; p.tabua(fr((x, sy * D / 2, ZF + HW + .45), Z, X), .9, W / n - .008, .028, 0); p.tabua(fr((x, sy * D / 2, ZF + HW + (a + b) / 2), Z, X), max(.05, b - a), W / n - .008, .028, 0); continue
        p.tabua(giro(fr((x, sy * D / 2, ZF + HW + h / 2), Z, X), 0, 0, g.normal(0, .003)), h, W / n - abs(g.normal(.006, .004)), .028, 0)
    p.tabua(fr((0, sy * (D / 2 + .02), ZF + HW), X, Z), W + .2, .16, .06, 2)
    for sx in (-1, 1): L = (W / 2 + OV) / math.cos(PIT); d = np.array([sx * math.cos(PIT), 0, -math.sin(PIT)]); p.tabua(fr(np.array([0, sy * (D / 2 + OV - .02), ZR - .02]) + d * L / 2, d, Z), L, .19, .05, 2)
# ------------------------------------------------------------------ telhado: forro + telhas de madeira
def agua_t(o, desce, ao_longo, L, comp, exp=.215, falha=.022, tw=(.13, .25)):
    o, d, a = np.array(o, float), np.array(desce, float), np.array(ao_longo, float); d /= np.linalg.norm(d); nm = np.cross(d, a); nm = nm if nm[2] > 0 else -nm; k = int(L / .2)
    for i in range(k + 1): p.tabua(fr(o + d * (i + .5) * L / (k + 1) - nm * .02, a, d), comp, L / (k + 1) - .006, .022, 2, seg=6)
    nr = int(L / exp) + 1
    for i in range(nr):
        s = L - i * exp + .03; q = -comp / 2 - .02 - (i % 2) * .08
        while q < comp / 2:
            w = g.uniform(*tw); xx = q + w / 2; q += w + abs(g.normal(.004, .004))
            if g.random() < falha: continue
            ll = .46 + g.normal(0, .018); c = o + a * xx + d * (s - ll / 2 + (g.normal(.0, .012) if g.random() > .02 else .10)) + nm * .030; M = giro(fr(c, d, a), 0, .045 + abs(g.normal(0, .012)), g.normal(0, .022) if g.random() > .03 else g.normal(0, .16)); p.tabua(M, ll, w, .010, 1, seg=2, bev=.003, lasca=.012, t1=.021, torto=.003, k=1.3)
for sx in (-1, 1): agua_t((sx * .02, 0, ZR + .03), (sx * math.cos(PIT), 0, -math.sin(PIT)), Y, (W / 2 + OV) / math.cos(PIT), D + 2 * OV)
for sx in (-1, 1): p.tabua(fr((sx * .085, 0, ZR + .055), Y, (math.cos(PIT), 0, -sx * math.sin(PIT))), D + 2 * OV + .06, .21, .026, 2, seg=9)
# ------------------------------------------------------------------ varanda
zt, zb = ZF + HW - .12, ZF + 2.10; ps = math.atan2(zt - zb, PD + .25); agua_t((0, YF - .02, zt + .05), (0, -math.cos(ps), -math.sin(ps)), X, (PD + .42) / math.cos(ps), W + .7, .20, .03)
for i in range(int((W + .1) / .155)):
    if i == 9: continue
    p.tabua(giro(fr((-W / 2 + .03 + i * .155, YF - PD / 2 - .03, ZF - .03 + g.normal(0, .003)), Y, X), g.normal(0, .012)), PD + g.normal(0, .02), .147, .034, 2)
POST = (-W / 2 + .1, 0.20, 1.85, W / 2 - .1); yp = YF - PD + .10
for x in POST: p.tabua(giro(fr((x, yp, (ZF + zb) / 2 - .02), Z, X), g.normal(0, .008), g.normal(0, .008)), zb - ZF + .08, .135, .135, 2, bev=.014, seg=8); p.pedra((x, yp, .24), (.42, .40, .56), 3, g.uniform(0, 1))
p.tabua(fr((0, yp, zb + .03), X, Z), W + .45, .17, .12, 2, bev=.012, seg=9); p.tabua(fr((0, yp, ZF - .12), X, Z), W + .1, .15, .07, 2, seg=9)
for x in POST:
    for sx in (-1, 1):
        if abs(x + sx * .4) < W / 2: p.tabua(fr((x + sx * .19, yp, zb - .20), (sx, 0, 1), Y), .52, .07, .07, 2, bev=.008)
for a, b, solto in ((POST[0], POST[1], 1), (POST[2], POST[3], 0)):
    p.tabua(giro(fr(((a + b) / 2, yp, ZF + .90), X, Y), 0, .012 * solto), b - a, .10, .045, 2); p.tabua(fr(((a + b) / 2, yp, ZF + .16), X, Y), b - a, .07, .045, 2); n = int((b - a) / .17)
    for i in range(1, n):
        if g.random() < .10: continue
        an = g.normal(0, .02) if g.random() > .12 else g.normal(0, .22); p.tabua(giro(fr((a + (b - a) * i / n, yp, ZF + .53), Z, X), 0, 0, an), .74, .038, .038, 2, bev=.005, seg=3)
sxm = (POST[1] + POST[2]) / 2
for i in range(3): p.tabua(giro(fr((sxm, YF - PD - .10 - .27 * i, ZF - .16 * (i + 1) + .02), X, Y), g.normal(0, .012), g.normal(0, .008)), 1.52, .29, .045, 2, bev=.008)
for sx in (-1, 1): p.tabua(fr((sxm + sx * .68, YF - PD - .33, ZF * .42), (0, -.86, -.50), Z), 1.05, .20, .05, 2)
# ------------------------------------------------------------------ janelas e porta
def janela(o, dx, n, w, h, cruz=(1, 1)):
    o, dx, n = np.array(o, float), np.array(dx, float), np.array(n, float); c = o + dx * w / 2 + Z * h / 2
    for s_ in (-1, 1): p.tabua(fr(c + dx * s_ * (w / 2 + .045) + n * .03, Z, dx), h + .22, .11, .045, 2, bev=.006); p.tabua(fr(c + Z * s_ * (h / 2 + .05) + n * (.036 if s_ > 0 else .055), dx, Z), w + .30, .11, .045 if s_ > 0 else .09, 2, bev=.006)
    for i in range(cruz[0]): p.tabua(fr(c + dx * w * ((i + 1) / (cruz[0] + 1) - .5), Z, dx), h, .032, .032, 2, bev=.005, torto=.001)
    for i in range(cruz[1]): p.tabua(fr(c + Z * h * ((i + 1) / (cruz[1] + 1) - .5), dx, Z), w, .032, .032, 2, bev=.005, torto=.001)
    return c
J = [(np.array([-W / 2 + JX0, YF, JZ0]), X, -Y, JX1 - JX0, JZ1 - JZ0, (2, 1)), (np.array([-W / 2, YF + 1.75, JZ0]), Y, -X, 1.10, JZ1 - JZ0 - .1, (1, 1)), (np.array([-.34, YF, ZF + HW + .92]), X, -Y, .68, .68, (1, 1))]
cj = [janela(*j) for j in J]; xa, xb = -W / 2 + PX0, -W / 2 + PX1
for x in (xa - .05, xb + .05): p.tabua(fr((x, YF - .03, ZF + 1.05), Z, X), 2.18, .12, .05, 2)
p.tabua(fr(((xa + xb) / 2, YF - .035, PZ1 + .06), X, Z), PX1 - PX0 + .34, .13, .055, 2); p.tabua(fr(((xa + xb) / 2, YF - .02, ZF + .012), X, Y), PX1 - PX0, .20, .03, 2)
# ------------------------------------------------------------------ chamine de pedras
p.tabua(fr((W / 2 + .42, .3, 1.35), Z, X), 2.7, .60, 1.10, 4, bev=.02); p.tabua(fr((W / 2 + .34, .3, 4.5), Z, X), 4.6, .46, .66, 4, bev=.02); z = .08
while z < 6.75:
    k = ss(2.3, 3.1, z); hx, hy = .84 * (1 - k) + .62 * k, 1.36 * (1 - k) + .86 * k; cx = W / 2 + .42 * (1 - k) + .33 * k; h = g.uniform(.13, .20)
    if z > 6.5: hx += .10; hy += .10
    per = 2 * (hx + hy); q = g.uniform(0, .2)
    while q < per:
        w = g.uniform(.16, .34); s_ = (q + w / 2) % per
        if s_ < hy: c, yw = (cx - hx / 2, .3 - hy / 2 + s_), 1
        elif s_ < hy + hx: c, yw = (cx - hx / 2 + s_ - hy, .3 + hy / 2), 0
        elif s_ < 2 * hy + hx: c, yw = (cx + hx / 2, .3 + hy / 2 - (s_ - hy - hx)), 1
        else: c, yw = (cx + hx / 2 - (s_ - 2 * hy - hx), .3 - hy / 2), 0
        p.pedra((c[0] + g.normal(0, .010), c[1] + g.normal(0, .010), z + h / 2), (w, g.uniform(.17, .23), h * 1.02), 3, math.pi / 2 * yw + g.normal(0, .07)); q += w * .97
    z += h * .95
# ------------------------------------------------------------------ interior: mesa, prateleiras
p.tabua(fr((-1.2, .9, ZF + .76), X, Y), 1.5, .75, .045, 2)
for sx in (-1, 1):
    for sy in (-1, 1): p.tabua(fr((-1.2 + sx * .66, .9 + sy * .3, ZF + .37), Z, X), .74, .07, .07, 2)
for k in range(3):
    z = ZF + .95 + k * .42; p.tabua(fr((-1.5, D / 2 - .16, z), X, Y), 2.2, .24, .03, 2); q = -2.5
    while q < -.6:
        w = g.uniform(.05, .13); h = g.uniform(.12, .30); (p.pedra((q + w / 2, D / 2 - .16, z + .015 + h / 2), (w, .12, h), 5, 0, .9) if g.random() < .75 else None); q += w + g.uniform(.01, .10)
casa = p.obj("Cabana_estrutura", [M_par, M_tel, M_vig, M_ped, M_arg, M_por])
# ------------------------------------------------------------------ lenha empilhada
p = Pecas(); col_ = 0
for i in range(15):
    for j in range(int(7 - abs(i - 6) * .25 + g.normal(0, .5))):
        r = g.uniform(.055, .085); y = -1.95 + i * .155 + (j % 2) * .07; M = fr((-W / 2 - .33 + g.normal(0, .02), y, .10 + j * .135), X, (0, math.cos(j), math.sin(j) + .01)); M = giro(M, g.uniform(0, 6.28), g.normal(0, .02), g.normal(0, .03)); p.lenha(M, .40 + g.normal(0, .02), r * 1.15, 0, 1, None if g.random() < .35 else g.uniform(1.7, 3.1))
for i in range(9): M = giro(fr((-W / 2 - .9 + g.normal(0, .3), -2.1 + g.normal(0, .5), .06), X, Y), g.uniform(0, 6), 0, g.uniform(0, 3)); p.lenha(M, .40, .07, 0, 1, g.uniform(1.7, 3.1))
lenha = p.obj("Lenha", [madeira("Casca_lenha", (.34, .25, .19), .2, .85), M_pon], warp=False)
# ------------------------------------------------------------------ porta (dobradica na esquerda, abre para dentro)
p = Pecas(); w = (xb - xa - .02) / 5
for i in range(5): p.tabua(fr((xa + .01 + w * (i + .5), YF, ZF + .03 + 1.0), Z, X), 1.985, w - .005, .036, 0, torto=.0015)
for z in (.30, 1.05, 1.78): p.tabua(fr(((xa + xb) / 2, YF - .030, ZF + z), X, Z), xb - xa - .10, .12, .026, 0, torto=.001)
p.tabua(fr(((xa + xb) / 2, YF - .028, ZF + .67), (.82, 0, .60), Z), 1.0, .10, .022, 0, torto=.001)
for z in (.30, 1.78): p.tabua(fr((xa + .30, YF - .047, ZF + z), X, Z), .56, .045, .008, 1, torto=0, bev=.003, k=.2)
p.tabua(fr((xb - .11, YF - .075, ZF + 1.0), Z, X), .17, .022, .018, 1, bev=.005, torto=0); [p.tabua(fr((xb - .11, YF - .052, ZF + 1.0 + s_ * .075), Y, X), .05, .018, .018, 1, bev=.004, torto=0) for s_ in (-1, 1)]; p.tabua(fr((xb - .11, YF - .036, ZF + 1.0), Z, X), .24, .06, .006, 1, bev=.002, torto=0)
porta = p.obj("Cabana_porta", [M_por, M_fer], origem=envelhece(np.array([[xa + .01, YF, ZF + .03]]))[0])
# ------------------------------------------------------------------ vidros e cortinas
for k, (o, dx, n, w, h, cz) in enumerate(J):
    q = [o + n * -.005, o + dx * w - n * .005, o + dx * w + Z * h - n * .005, o + Z * h - n * .005]; me = bpy.data.meshes.new(f"Vidro_{k}"); me.from_pydata([tuple(v) for v in envelhece(np.array(q))], [], [(0, 1, 2, 3)]); me.materials.append(M_vid); ob = bpy.data.objects.new(me.name, me); C.objects.link(ob); ob.visible_shadow = False
    if k == 2: continue
    for sd in (0, 1):
        nx, nz = 26, 14; cw = w * (.30 if sd else .24); V = []
        for j in range(nz + 1):
            for i in range(nx + 1):
                u = i / nx; t = j / nz; x = (u * cw * (1 - .25 * math.sin(math.pi * t)**2 * .8)); x = x if sd == 0 else w - x; dep = .055 + .022 * math.sin(u * 21 + sd * 2 + t * .8) + .008 * math.sin(u * 47); lo = -.04 + .05 * vn(u * 6, sd * 3.3 + k, 8); V.append(o + dx * x - n * dep + Z * (h + .03 - t * (h + .03 - lo)))
        me = bpy.data.meshes.new(f"Cortina_{k}{sd}"); me.from_pydata([tuple(v) for v in envelhece(np.array(V))], [], [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(nz) for i in range(nx)]); me.materials.append(M_cor); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); C.objects.link(bpy.data.objects.new(me.name, me))
# ------------------------------------------------------------------ sino de vento
p = Pecas(); wx, wy, wz = -.55, yp + .28, zb - .04
p.tabua(fr((0, 0, -.16), Z, X), .30, .004, .004, 1, seg=2, torto=0); p.pedra((0, 0, -.31), (.13, .13, .022), 0, 0, .3)
for i in range(5): a = i * 1.2566; p.tabua(fr((.05 * math.cos(a), .05 * math.sin(a), -.36), Z, X), .09, .003, .003, 1, seg=1, torto=0, lasca=0); p.lenha(fr((.05 * math.cos(a), .05 * math.sin(a), -.50 - .022 * i), Z, X), .19 + .03 * i, .0085, 1, 1)
sino = p.obj("Sino_de_vento", [M_vig, M_fer], warp=False); sino.location = (wx, wy, wz)
# ------------------------------------------------------------------ objetos da biblioteca
with bpy.data.libraries.load(f"{RAIZ}/blend/bib_chao.blend", link=False) as (a, b): b.objects = [n for n in a.objects if n.startswith(("Rockingchair", "wooden_barrels_01_barrel", "wooden_bucket", "wooden_axe", "rusted", "Lantern", "tree_stump_01"))]
L_ = {o.name: o for o in b.objects if o}
def poe(n, loc, rot=(0, 0, 0), s=1.0, nome=None, pai=None):
    o = bpy.data.objects.new(nome or n, L_[n].data); C.objects.link(o); o.location = loc; o.rotation_euler = rot; o.scale = (s,) * 3
    if pai: o.parent = pai
    return o
poe("Rockingchair_01", (-2.15, YF - .98, ZF - .115), (0, 0, math.radians(200)), 1.0, "Cadeira_balanco"); poe("wooden_barrels_01_barrel01", (2.72, YF - .62, ZF - .01), (0, 0, .7), .82, "Barril_a"); poe("wooden_barrels_01_barrel02", (W / 2 + .75, YF - .4, .0), (0, 0, 2), .95, "Barril_b")
bk = poe("wooden_bucket_01", (.55, YF - .33, ZF - .01), (0, 0, .4), .85, "Balde"); poe("wooden_bucket_01_handle", (0, 0, 0), pai=bk) if "wooden_bucket_01_handle" in L_ else None
toco = poe("tree_stump_01", (-4.1, YF - 3.1, -.02), (0, 0, 1.1), .62, "Toco_lenha"); poe("wooden_axe_03", (-4.02, YF - 3.12, .56), (math.radians(162), math.radians(14), .5), 1.05, "Machado"); poe("rusted_spade_01", (-W / 2 + .62, YF - .17, ZF + .50), (math.radians(-11), 0, .3), 1.0, "Pa")
lt = poe("Lantern_01", (POST[2] - .34, yp + .22, zb - .40), (0, 0, .5), 1.15, "Lampiao_varanda"); poe("Lantern_01_glass", (0, 0, 0), pai=lt)
# ------------------------------------------------------------------ luzes da cabana
def luz(n, loc, e, r, cor=(1, .52, .20)): l = bpy.data.lights.new(n, "POINT"); l.energy = e; l.color = cor; l.shadow_soft_size = r; o = bpy.data.objects.new(n, l); C.objects.link(o); o.location = loc; return o
luz("Luz_interior", (-1.15, .55, ZF + 1.62), 150, .09); luz("Luz_varanda", (POST[2] - .34, yp + .22, zb - .28), 9, .025, (1, .47, .15))
# ------------------------------------------------------------------ tudo preso a um vazio e colocado na clareira
E = bpy.data.objects.new("Cabana", None); E.empty_display_size = 2; C.objects.link(E)
for o in C.objects:
    if o is not E and o.parent is None: o.parent = E
E.location = (CAB[0], CAB[1], ZCAB - .03); E.rotation_euler = (0, 0, CAB_ROT); bpy.context.view_layer.update()
# ------------------------------------------------------------------ cerca velha na chegada (mundo)
p = Pecas(); CF = bpy.data.collections.new("Cerca"); sc.collection.children.link(CF)
for sd in (-1, 1):
    ys = np.arange(82.0, 102.5, 2.05); topo = []
    for i, y in enumerate(ys):
        x = float(px(y)) + sd * (2.05 + .35 * ss(96, 102, y)); z = alt1(x, y); le = g.normal(0, .05, 2); up = np.array([le[0], le[1], 1]); h = 1.25 + g.normal(0, .05); p.tabua(fr(np.array([x, y, z + h / 2 - .2]), up, X), h + .4, .115, .105, 0, bev=.02, seg=6, lasca=.02); topo.append((np.array([x, y, z]), up))
    for i in range(len(ys) - 1):
        for hz in (.48, .95):
            q = g.random(); a, b = topo[i][0] + topo[i][1] * hz, topo[i + 1][0] + topo[i + 1][1] * hz
            if q < .13: continue
            if q < .30: b = b + np.array([sd * .25, -.3, -hz + .06])
            p.tabua(fr((a + b) / 2 - np.array([sd * .07, 0, 0]), b - a, Z), np.linalg.norm(b - a) + .2, .105, .035, 0, bev=.008, seg=8, torto=.012)
p.obj("Cerca", [madeira("Madeira_cerca", (.36, .29, .23), .7, .75)], warp=False, col=CF)
for o in list(L_.values()): bpy.data.objects.remove(o)
bpy.ops.outliner.orphans_purge(do_recursive=True); print("## cabana faces", sum(len(o.data.polygons) for o in C.objects if o.type == "MESH"), "pecas-verts", len(casa.data.vertices), "cumeeira", round(ZR, 2))
bpy.ops.wm.save_as_mainfile(filepath=OUT, relative_remap=True); print("## salvo %d MB em %.0fs" % (os.path.getsize(OUT) / 1e6, time.time() - T0))
