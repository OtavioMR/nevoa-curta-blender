"""Funcoes comuns: ruido, trilha, relevo, pocas, planos do filme e nos de material."""
import numpy as np, math, os
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
TEX = RAIZ + "/assets/texturas"
FPS = 24

# ------------------------------------------------------------------ ruido
def _hash(ix, iy, s):
    n = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263 + int(s) * 1274126177) & 0xffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
    return ((n ^ (n >> 16)) & 0xffffff) / 0xffffff * 2 - 1
def vn(x, y, s=0):
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); ix, iy = np.floor(x), np.floor(y); fx, fy = x - ix, y - iy
    ux, uy = fx**3 * (fx * (fx * 6 - 15) + 10), fy**3 * (fy * (fy * 6 - 15) + 10)
    a, b, c, d = _hash(ix, iy, s), _hash(ix + 1, iy, s), _hash(ix, iy + 1, s), _hash(ix + 1, iy + 1, s)
    return (a * (1 - ux) + b * ux) * (1 - uy) + (c * (1 - ux) + d * ux) * uy
def fbm(x, y, s=0, o=4, g=.5):
    t, a, n = 0, 1, 0
    for i in range(o): t = t + a * vn(np.asarray(x) * 2**i + 17.3 * i, np.asarray(y) * 2**i - 9.1 * i, s + i); n += a; a *= g
    return t / n
def ss(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

# ------------------------------------------------------------------ trilha e relevo
def px(y): return 3.0 * np.sin(np.asarray(y, float) / 16.0) + 1.4 * np.sin(np.asarray(y, float) / 37.0 + .6)
def dpx(y): return 3.0 / 16 * np.cos(np.asarray(y, float) / 16.0) + 1.4 / 37 * np.cos(np.asarray(y, float) / 37.0 + .6)
CAB = (0.9, 109.0); CAB_ROT = math.radians(16)
# pocas: y, v (lateral), raio x, raio y, fundo
POCAS = [(-22, .25, .55, .9, .07), (-13, -.2, .45, .7, .06), (-4, .3, .6, .95, .07), (4.5, -.25, .5, .8, .07), (12, .15, .62, 1.0, .08), (20.5, -.3, .5, .75, .06), (30, .05, .72, 1.05, .085), (38.5, .35, .5, .9, .07),
         (47, -.25, .62, .85, .07), (56, .2, .5, 1.0, .07), (64, -.3, .6, .8, .07), (73, .28, .55, .95, .075), (81.5, -.12, .6, .85, .07), (88.5, .45, .5, .8, .07), (95, -.5, .55, .9, .07)]
def trilha(x, y):
    a = np.abs(x - px(y)); w = 1.18 + .16 * vn(np.asarray(y) / 2.3, 3.1, 11)
    return (1 - ss(w - .38, w + .42, a)) * (1 - ss(101.5, 104.5, y))
def _base(y): return .60 * vn(np.asarray(y) / 26.0, 7.3, 1)
ZCAB = float(_base(np.array(103.0))) + .05
def altura(x, y):
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); v = x - px(y); a = np.abs(v); tr = trilha(x, y)
    bank = 4.2 * np.tanh(.052 * np.maximum(0, a - 3.0)**1.22 / 4.2)
    h = _base(y) + bank * (.82 + .35 * vn(y / 19, x * 0 + (v > 0) * 5.0, 21)) + 1.0 * fbm(x / 30, y / 30, 2, 2) * ss(2, 15, a)
    h = h + .17 * fbm(x / 4.6, y / 4.6, 3, 3) * ss(1.0, 3.5, a) + .045 * fbm(x / 1.0, y / 1.0, 4, 3) * ss(.8, 1.7, a)
    h = h + .055 * np.exp(-((a - 1.55) / .30)**2) * (.7 + .6 * vn(y / 1.7, v * 0 + (v > 0), 31)) * (1 - ss(100, 104, y))          # bordas da trilha
    d = np.hypot(x - CAB[0], y - CAB[1]); k = 1 - ss(8.5, 17, d); h = h * (1 - k) + (ZCAB + .05 * fbm(x / 1.6, y / 1.6, 6, 3)) * k                # clareira
    rut = np.exp(-((a - .60) / .13)**2) * (.045 + .02 * vn(y / .9, 1.5, 9))
    h = h - tr * (.10 + rut) + tr * (.020 * fbm(x / .42, y / .55, 5, 3) + .010 * fbm(x / .13, y / .13, 8, 2))
    for y0, v0, rx, ry, dp in POCAS:
        r = np.hypot((v - v0) / rx, (y - y0) / ry) + .16 * vn(x * 3.1, y * 3.1, 41); h = h - dp * (1 - ss(.45, 1.05, r))
    return h
def alt1(x, y): return float(altura(np.array([x]), np.array([y]))[0])

def poca_malha(i):
    """nivel da agua e contorno, onde o relevo segura a poca"""
    y0, v0, rx, ry, dp = POCAS[i]; x0 = float(px(y0)) + v0; T = np.linspace(0, 2 * np.pi, 72, endpoint=False); K = np.linspace(.05, 1.35, 60)
    X = x0 + np.outer(K, np.cos(T)) * rx; Y = y0 + np.outer(K, np.sin(T)) * ry; H = altura(X, Y)
    nivel = min(H.max(0).min() - .004, H[0].min() + dp * .66); R = np.array([K[np.argmax(H[:, j] > nivel)] for j in range(72)])
    return x0, y0, nivel, T, R + .02, rx, ry

# ------------------------------------------------------------------ nos de material
class Mat:
    def __init__(s, name, bpy):
        s.bpy = bpy; s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear()
        s.out = s.n("ShaderNodeOutputMaterial"); s.b = s.n("ShaderNodeBsdfPrincipled"); s.l(s.b.outputs[0], s.out.inputs[0]); s.L = {}
    def n(s, t, **k):
        x = s.t.nodes.new(t); [setattr(x, a, v) for a, v in k.items()]; return x
    def l(s, a, b): s.t.links.new(a, b)
    def put(s, v, sock):
        if hasattr(v, "links"): s.l(v, sock)
        elif isinstance(v, (tuple, list)) and len(sock.default_value) == 4: sock.default_value = (*v[:3], 1)
        else: sock.default_value = v
    def set(s, **k):
        for a, v in k.items(): s.put(v, s.b.inputs[a.replace("_", " ")])
    def math(s, op, a, b=None, c=None, clamp=False):
        x = s.n("ShaderNodeMath", operation=op, use_clamp=clamp); [s.put(v, x.inputs[i]) for i, v in enumerate((a, b, c)) if v is not None]; return x.outputs[0]
    def mix(s, f, a, b, mode="MIX"):
        x = s.n("ShaderNodeMix", data_type="RGBA", blend_type=mode); s.put(f, x.inputs[0]); s.put(a, x.inputs[6]); s.put(b, x.inputs[7]); return x.outputs[2]
    def fmix(s, f, a, b):
        x = s.n("ShaderNodeMix", data_type="FLOAT"); s.put(f, x.inputs[0]); s.put(a, x.inputs[2]); s.put(b, x.inputs[3]); return x.outputs[0]
    def step(s, a, b, f):
        x = s.n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP"); s.put(f, x.inputs[0]); x.inputs[1].default_value = a; x.inputs[2].default_value = b; return x.outputs[0]
    def attr(s, name, out="Fac"): return s.n("ShaderNodeAttribute", attribute_name=name).outputs[out]
    def geo(s, o): return s.n("ShaderNodeNewGeometry").outputs[o]
    def coord(s, o): return s.n("ShaderNodeTexCoord").outputs[o]
    def sep(s, v): x = s.n("ShaderNodeSeparateXYZ"); s.l(v, x.inputs[0]); return x.outputs
    def map(s, vec, k=1.0, loc=(0, 0, 0), rot=(0, 0, 0)):
        x = s.n("ShaderNodeMapping"); s.l(vec, x.inputs[0]); x.inputs["Scale"].default_value = k if isinstance(k, tuple) else (k, k, k); x.inputs["Rotation"].default_value = rot
        s.put(loc, x.inputs["Location"]); return x.outputs[0]
    def noise(s, vec, k=5, d=5, r=.55, dist=0, dim="3D", w=None):
        x = s.n("ShaderNodeTexNoise", noise_dimensions=dim); s.l(vec, x.inputs["Vector"]); x.inputs["Scale"].default_value = k; x.inputs["Detail"].default_value = d; x.inputs["Roughness"].default_value = r; x.inputs["Distortion"].default_value = dist
        if w is not None: s.put(w, x.inputs["W"])
        return x.outputs[0]
    def img(s, tex, kind, vec, box=None):
        im = s.bpy.data.images.load(f"{TEX}/{tex}/{tex}_{kind}.jpg", check_existing=True)
        if kind not in ("diff",): im.colorspace_settings.name = "Non-Color"
        x = s.n("ShaderNodeTexImage"); x.image = im; s.l(vec, x.inputs[0])
        if box is not None: x.projection = "BOX"; x.projection_blend = box
        return x.outputs[0]
    def nmap(s, col, k=1.0):
        x = s.n("ShaderNodeNormalMap"); s.put(k, x.inputs[0]); s.l(col, x.inputs[1]); return x.outputs[0]
    def bump(s, h, k=.5, d=.01, nrm=None):
        x = s.n("ShaderNodeBump"); s.put(k, x.inputs["Strength"]); x.inputs["Distance"].default_value = d; s.l(h, x.inputs["Height"])
        if nrm is not None: s.l(nrm, x.inputs["Normal"])
        return x.outputs[0]

# ------------------------------------------------------------------ planos do filme (quadros a 24 fps; cada plano fica na sua faixa: indice*1000 + 1)
PRE = 34                                        # quadros antes do plano, para o tecido assentar
PLANOS = {                                      # n = quadros, y0 = posicao na trilha no 1o quadro, olha = [(quadro, giro da cabeca em graus)], braco = [(quadro, lado, frente, altura)] da mao com o lampiao
    "S1": dict(i=1, n=180, y0=-28.6, sem=3, olha=[(0, 0), (96, 0), (118, 62), (134, 60), (152, 0)]),
    "S2": dict(i=2, n=120, y0=4.0, sem=5, olha=[(0, 0), (34, 0), (47, 52), (68, 47), (82, -3), (96, 0)]),
    "S3": dict(i=3, n=60, y0=23.9, sem=9, olha=[(0, 0)]),
    "S4": dict(i=4, n=108, y0=35.5, sem=12, olha=[(0, 0), (44, 0), (58, 64), (78, 60), (94, 0)]),
    "S5": dict(i=5, n=96, y0=57.0, sem=15, olha=[(0, 0), (56, 0), (69, 50), (84, 46), (97, 4), (110, 0)]),
    "S6": dict(i=6, n=72, y0=70.0, sem=21, olha=[(-40, 0), (12, 0), (23, 40), (43, 36), (54, -6), (72, 0)]),
    "S7": dict(i=7, n=192, y0=72.2, sem=27, para=True, olha=[(0, 0), (112, 0), (126, 16), (150, 12), (166, -7), (192, -5)]),
    "S8": dict(i=8, n=132),
    "S9": dict(i=9, n=108, para=True, parado=True, sem=27, olha=[(-40, -2), (30, -2), (46, 9), (66, 7), (80, -34), (108, -40)]),
}
def q0(s): return PLANOS[s]["i"] * 1000 + 1
