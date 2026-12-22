"""Aplica a captura no Bento e grava a animacao de cada plano. uso: blender -b --factory-startup --python animar.py -- [S1 S2 ...]"""
import bpy, sys, os, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comum import *; import movimento as M
from movimento import rx, ry, rz, qm, mq, nlerp, JS, HZ
A = [a for a in sys.argv[sys.argv.index("--") + 1:]] or [s for s in PLANOS if "y0" in PLANOS[s] or PLANOS[s].get("parado")]; OUT = f"{RAIZ}/assets/personagem/anim"; os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=f"{RAIZ}/assets/personagem/bento.blend", load_ui=False); rig = bpy.data.objects["Bento_rig"]; BN = [b.name for b in rig.data.bones]; BI = {n: i for i, n in enumerate(BN)}; PAR = [BI[b.parent.name] if b.parent else -1 for b in rig.data.bones]
REST = np.array([np.array(b.matrix_local) for b in rig.data.bones]); RR, RH = REST[:, :3, :3], REST[:, :3, 3]; TAIL = np.array([b.tail_local[:] for b in rig.data.bones]); B = np.diag([-1.0, -1.0, 1.0])
MAP = {"pelvis": "Hips", "spine_01": "LowerBack", "spine_02": "Spine", "spine_03": "Spine1", "neck_01": "Neck", "head": "Head"}
for s, S in (("l", "Left"), ("r", "Right")): MAP.update({f"clavicle_{s}": S + "Shoulder", f"upperarm_{s}": S + "Arm", f"lowerarm_{s}": S + "ForeArm", f"hand_{s}": S + "Hand", f"thigh_{s}": S + "UpLeg", f"calf_{s}": S + "Leg", f"foot_{s}": S + "Foot", f"ball_{s}": S + "ToeBase"})
def entre(a, b):                                             # menor rotacao que leva a em b (vetorizado)
    a = a / np.linalg.norm(a, axis=-1, keepdims=True); b = b / np.linalg.norm(b, axis=-1, keepdims=True); v = np.cross(a, b); c = (a * b).sum(-1)[..., None, None]; K = np.zeros(v.shape[:-1] + (3, 3)); K[..., 0, 1], K[..., 0, 2], K[..., 1, 0], K[..., 1, 2], K[..., 2, 0], K[..., 2, 1] = -v[..., 2], v[..., 1], v[..., 2], -v[..., 0], -v[..., 1], v[..., 0]; return np.eye(3) + K + K @ K / (1 + c + 1e-9)
T0 = M.clipe("35_20")["T0"]; j = JS.index; Q = {n: np.eye(3) for n in BN}
for s, S in (("l", "Left"), ("r", "Right")):
    for b, c, a1, a2 in ((f"upperarm_{s}", f"lowerarm_{s}", "Arm", "ForeArm"), (f"lowerarm_{s}", f"hand_{s}", "ForeArm", "Hand"), (f"thigh_{s}", f"calf_{s}", "UpLeg", "Leg"), (f"calf_{s}", f"foot_{s}", "Leg", "Foot")): Q[b] = entre(B @ (RH[BI[c]] - RH[BI[b]]), T0[j(S + a2)] - T0[j(S + a1)])
    Q[f"hand_{s}"] = Q[f"lowerarm_{s}"]
def curva(pts, x):                                           # chaves com suavizacao
    k = np.array([p[0] for p in pts], float); v = np.array([p[1:] for p in pts], float); i = np.clip(np.searchsorted(k, x, "right") - 1, 0, len(k) - 1); i2 = np.minimum(i + 1, len(k) - 1); u = np.where(k[i2] > k[i], (x - k[i]) / np.maximum(k[i2] - k[i], 1e-9), 0).clip(0, 1); u = (u * u * u * (u * (u * 6 - 15) + 10))[:, None]; return (v[i] * (1 - u) + v[i2] * u).squeeze(-1) if v.shape[1] == 1 else v[i] * (1 - u) + v[i2] * u
def gau(a, s): k = np.arange(-int(3 * s), int(3 * s) + 1); w = np.exp(-.5 * (k / s)**2); w /= w.sum(); a = np.asarray(a, float); f = lambda c: np.convolve(np.pad(c, len(k) // 2, mode="edge"), w, "valid"); return f(a) if a.ndim == 1 else np.stack([f(a[:, i]) for i in range(a.shape[1])], -1)
ang = lambda g: np.radians(g)
def ik(H, K, An, alvo, polo=None):
    """dois ossos: devolve rotacoes extras (coxa, canela) e novas posicoes"""
    l1, l2 = np.linalg.norm(K - H, axis=-1), np.linalg.norm(An - K, axis=-1); d = alvo - H; D = np.linalg.norm(d, axis=-1); D2 = np.clip(D, abs(l1 - l2) + .02, (l1 + l2) * .9985); u = d / D[:, None]; alvo = H + u * D2[:, None]; p = (K - H) if polo is None else polo; p = p - u * (p * u).sum(-1, keepdims=True); p /= np.linalg.norm(p, axis=-1, keepdims=True); c = (l1**2 + D2**2 - l2**2) / (2 * l1 * D2); K2 = H + u * (l1 * c)[:, None] + p * (l1 * np.sqrt(np.maximum(1 - c * c, 0)))[:, None]; return K2, alvo
# posicoes na sola, no referencial do pe (repouso)
SOLA = {}
for s in "lr":
    bo = bpy.data.objects["Bento_botas"]; V = np.array([v.co[:] for v in bo.data.vertices]); V = V[(V[:, 0] > 0) == (s == "l")]; lo = V[V[:, 2] < .012]; ys = lo[:, 1]; pts = [lo[np.argmin(np.abs(ys - q))] for q in np.linspace(ys.min() + .005, ys.max() - .005, 5)]; SOLA[s] = np.array([p * [1, 1, 0] + [0, 0, V[:, 2].min()] for p in pts])
FING, POL = {}, {}
for s in "lr":
    pn = np.cross(RH[BI[f"index_01_{s}"]] - RH[BI[f"hand_{s}"]], RH[BI[f"pinky_01_{s}"]] - RH[BI[f"hand_{s}"]]); pn /= np.linalg.norm(pn); pn = pn if s == "r" else -pn                 # normal da palma
    for f in ("index", "middle", "ring", "pinky", "thumb"):
        for k in "123": n = f"{f}_0{k}_{s}"; d = TAIL[BI[n]] - RH[BI[n]]; ax = np.cross(d, pn); ax /= np.linalg.norm(ax); FING[n] = (RR[BI[n]].T @ ax, f, int(k), s)
    fd = RH[BI[f"middle_01_{s}"]] - RH[BI[f"hand_{s}"]]; fd /= np.linalg.norm(fd); tv = RH[BI[f"index_01_{s}"]] - RH[BI[f"pinky_01_{s}"]]; tv -= fd * tv.dot(fd); tv /= np.linalg.norm(tv); nv_ = pn - fd * pn.dot(fd); nv_ -= tv * nv_.dot(tv); nv_ /= np.linalg.norm(nv_)
    for k, (a_, b_, c_) in enumerate(((.46, .50, .74), (.02, .70, .72), (-.52, .70, .50)), 1): n = f"thumb_0{k}_{s}"; POL[n] = entre(TAIL[BI[n]] - RH[BI[n]], tv * a_ + fd * b_ + nv_ * c_) @ RR[BI[n]]      # polegar fecha por cima dos dedos
def eixo(ax, a): ax = ax / np.linalg.norm(ax); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); a = np.asarray(a)[..., None, None]; return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * (K @ K)

def plano(nome):
    P = PLANOS[nome]; n = P["n"]; F = np.arange(-PRE, n + 6); S5 = HZ // FPS; dur = (n + PRE + 12) / FPS; par = P.get("parado"); D, H, AL, tp = M.corrida(dur if not P.get("para") else (3.05 + PRE / FPS if not par else 1.5), P["sem"], P.get("para", False))
    if P.get("para"):                                        # segura o fim da parada: respiracao depois
        falta = int(20 * HZ); D = np.concatenate([D, np.repeat(D[-1:], falta, 0)]); H = np.concatenate([H, np.repeat(H[-1:], falta, 0)]); AL = np.concatenate([AL, np.repeat(AL[-1:] * 0, falta, 0)])
    i0 = 0 if not par else int(tp + 2.6 * HZ); N = len(F) * S5; D, H, AL = D[i0:i0 + N], H[i0:i0 + N], AL[i0:i0 + N]; fr = F[0] + np.arange(N) / S5; t = fr / FPS; corre = np.ones(N)
    if P.get("para"): corre = np.zeros(N) if par else 1 - ss(tp - .10 * HZ, tp + 1.7 * HZ, np.arange(N))
    # ------------------------------------------ caminho
    yy = np.linspace(-70, 125, 20000); xx = px(yy); sarc = np.r_[0, np.cumsum(np.hypot(np.diff(xx), np.diff(yy)))]; k0 = PRE * S5; y0 = P.get("y0", 0)
    if par: ref = np.load(f"{OUT}/S7.npz"); y0 = float(ref["raiz"][-1, 1])
    s_ = np.interp(y0, yy, sarc) + H[:, 1] - H[k0, 1]; y = np.interp(s_, sarc, yy); fi = gau(-np.arctan(dpx(y)), 14); lat = H[:, 0]; cx = px(y) + np.cos(fi) * lat; cy = y + np.sin(fi) * lat; zg = gau(altura(px(y), y), 16); RF = rz(fi)
    # ------------------------------------------ rotacoes: captura + interpretacao
    DM = mq(D); g = np.random.default_rng(P["sem"] + 100); ph = g.uniform(0, 6.28, 8); wob = lambda k, f: np.sin(2 * np.pi * f * t + ph[k]) * .6 + np.sin(2 * np.pi * f * 1.73 * t + ph[k + 1]) * .4; olha = ang(curva(P["olha"], fr)); resp = np.sin(2 * np.pi * (1.45 - .35 * ss(3.5, 7.5, t) if not par else 1.05) * t + .3); cans = 1 - corre
    lean = ang(7.5 * corre + 9.0 * cans * (1 - .55 * ss(130, 178, fr) if not par else .42) + 1.2 * wob(0, .43)); up = {"spine_01": .35, "spine_02": .7, "spine_03": 1.0, "neck_01": .62, "head": .30}; yaw = {"spine_01": .05, "spine_02": .13, "spine_03": .24, "neck_01": .52, "head": 1.0}; R = np.tile(np.eye(3), (N, len(BN), 1, 1)); ombro = {"clavicle", "upperarm", "lowerarm", "hand"}
    for b in BN:
        if b not in MAP: continue
        d = DM[:, j(MAP[b])]; base = b.rsplit("_", 1)[0]; key = b if b in up else "spine_03" if base in ombro else None
        if key:
            pitch = -lean * up[key] - ang(1.6) * resp * (.35 + cans) * {"spine_01": .1, "spine_02": .5, "spine_03": 1, "neck_01": .5, "head": .15}[key] * -1; d = rz(olha * yaw[key] + ang(1.5) * wob(2, .31) * yaw[key]) @ rx(pitch) @ d
        if b == "head": d = d @ rx(ang(2.0) * wob(4, .7) + ang(-3) * np.abs(np.sin(olha)))
        if base == "clavicle": d = ry(ang(3.2) * resp * (.3 + cans) * (1 if b[-1] == "l" else -1)) @ d
        R[:, BI[b]] = RF @ d @ Q[b] @ B @ RR[BI[b]]
    def fk(R):
        X = np.zeros((N, len(BN), 3)); X[:, BI["pelvis"]] = PEL
        for i, b in enumerate(BN):
            q = PAR[i]
            if b in ("Root", "pelvis"): continue
            X[:, i] = X[:, q] + np.einsum("nij,j->ni", R[:, q], RR[q].T @ (RH[i] - RH[q]))
        return X
    frente_olha = ang(curva(P["olha"], fr + 5)); sac = np.zeros(N); tk = 0
    while tk < N: d_ = int(g.uniform(.35, 1.0) * HZ); sac[tk:tk + d_] = g.normal(0, 4.5); tk += d_
    oy = np.clip(.75 * (frente_olha - olha) + np.sign(olha) * ang(13) * np.minimum(1, np.abs(olha) / ang(40)), -ang(27), ang(27)) + ang(gau(sac, 2)) + ang(P.get("mira", 0)); op = ang(gau(np.roll(sac, 31) * .4, 2)) + ang(4) * corre
    for i, b in enumerate(BN):                               # dedos acompanham a mao
        if b in MAP or b == "Root": continue
        if b.startswith("eye_"): R[:, i] = R[:, PAR[i]] @ RR[PAR[i]].T @ rz(oy) @ rx(op) @ RR[i]; continue
        loc = RR[PAR[i]].T @ RR[i]
        if b in FING:
            ax, f, k, s = FING[b]; a = {"l": {"thumb": (18, 30, 34)}.get(f, (62, 84, 48)), "r": {"thumb": (14, 22, 24)}.get(f, (44, 58, 36))}[s][k - 1]; ab = 1 if s == "l" else (.62 + .38 * corre + .05 * wob(5, .5)); loc = loc @ (eixo(ax, ang(a) * ab) if s == "r" else eixo(ax, np.full(N, ang(a))))
        R[:, i] = R[:, PAR[i]] @ loc
        if b in POL: h_ = BI["hand_" + b[-1]]; R[:, i] = R[:, h_] @ RR[h_].T @ POL[b]
    # ------------------------------------------ quadril na altura certa
    hc = (RH[BI["thigh_l"]] + RH[BI["thigh_r"]]) / 2 - RH[BI["pelvis"]]; hc = np.einsum("nij,j->ni", R[:, BI["pelvis"]], RR[BI["pelvis"]].T @ hc); zq = H[:, 2] + .022 - .012 * cans + .004 * resp * cans; PEL = np.stack([cx, cy, zg + zq], -1) - hc; X = fk(R)
    # ------------------------------------------ pes: altura do relevo + trava no contato
    cont = {}; alvo = {}
    for s, k in (("l", 0), ("r", 1)):
        f, bl = BI[f"foot_{s}"], BI[f"ball_{s}"]; al = AL[:, k]; so = SOLA[s]; pts = X[:, f][:, None] + np.einsum("nij,kj->nki", R[:, f] @ RR[f].T, so - RH[f]); low = pts[..., 2].min(1); ball = pts[:, 1]; vel = np.linalg.norm(np.gradient(gau(ball[:, :2], 2), axis=0), axis=1) * HZ
        c = (al < .030) & (vel < 1.9 - .9 * cans); c = gau(c.astype(float), 2) > .5; lim = np.flatnonzero(np.diff(np.r_[0, c.astype(int), 0])); iv = [(a, b) for a, b in zip(lim[::2], lim[1::2]) if b - a > 7]; cont[s] = iv; des = np.zeros((N, 2)); peso = np.zeros(N)
        for a, b in iv:
            m = ball[a + 2:max(a + 3, b - 2), :2].mean(0) if b - a < 90 else ball[a + 6:a + 40, :2].mean(0); w = np.zeros(N); w[a:b] = 1; r = 9; w[max(0, a - r):a] = _s(a - max(0, a - r)); w[b:min(N, b + r)] = _s(min(N, b + r) - b)[::-1]; sel = w > 0; des[sel] += (w[sel, None] * (m - ball[sel, :2])); peso[sel] += w[sel]
        des /= np.maximum(peso, 1)[:, None]; tx = X[:, f, 0] + des[:, 0]; ty = X[:, f, 1] + des[:, 1]; sx, sy = pts[..., 0] + des[:, :1], pts[..., 1] + des[:, 1:]; zt = altura(sx, sy); folga = (pts[..., 2] - zt).min(1); dz = al - folga; alvo[s] = np.stack([tx, ty, X[:, f, 2] + gau(dz, 1.6)], -1)
    falta = np.zeros(N)                                      # abaixa o quadril se a perna nao alcanca
    for s in "lr": h, k_, f = (BI[f"{q}_{s}"] for q in ("thigh", "calf", "foot")); L = np.linalg.norm(RH[k_] - RH[h]) + np.linalg.norm(RH[f] - RH[k_]); falta = np.maximum(falta, np.linalg.norm(alvo[s] - X[:, h], axis=1) - L * .992)
    ab = gau(np.maximum(falta, 0), 6).clip(0, .09); PEL[:, 2] -= ab; X = fk(R); esc = {}
    for s in "lr":
        h, k_, f = (BI[f"{q}_{s}"] for q in ("thigh", "calf", "foot")); K2, A2 = ik(X[:, h], X[:, k_], X[:, f], alvo[s]); R[:, h] = entre(X[:, k_] - X[:, h], K2 - X[:, h]) @ R[:, h]; R[:, k_] = entre(X[:, f] - X[:, k_], A2 - K2) @ R[:, k_]; esc[s] = np.linalg.norm(A2 - alvo[s], axis=1).max()
    X = fk(R)
    # ------------------------------------------ braco esquerdo segura o lampiao
    u, l, h = (BI[f"{q}_l"] for q in ("upperarm", "lowerarm", "hand")); br = P.get("braco") or ([(0, -.10, .385, -.17)] if not P.get("para") else [(-40, -.10, .375, -.17), (96, -.10, .36, -.20), (118, -.10, .30, -.28), (138, -.42, .30, -.06), (168, -.465, .235, .03)] if not par else [(-40, -.12, .43, .135), (40, -.12, .43, .145), (92, -.11, .42, .12), (110, -.10, .40, .03)])
    off = curva(br, fr); bal = gau(PEL[:, 2] - gau(PEL[:, 2], 40), 3); off = off + np.stack([.012 * wob(1, 1.4) * corre + .004 * wob(3, 3.1), .030 * wob(5, 1.45) * corre + .10 * gau((np.einsum("nij,j->ni", np.swapaxes(RF, 1, 2) @ R[:, BI["spine_03"]] @ RR[BI["spine_03"]].T @ B, np.array([1.0, 0, 0]))[:, 1]), 4) * corre, -.55 * bal + .006 * wob(6, 2.7) + .007 * resp * cans], -1)
    Cy = RF @ rz(olha * .20); alvo_m = X[:, u] + np.einsum("nij,nj->ni", Cy, off); polo = np.einsum("nij,j->ni", Cy, np.array([-.50, -.35, -.80])); K2, A2 = ik(X[:, u], X[:, l], X[:, h], alvo_m, polo); R[:, u] = entre(X[:, l] - X[:, u], K2 - X[:, u]) @ R[:, u]; d2 = np.einsum("nij,j->ni", R[:, u], RR[u].T @ (RH[l] - RH[u])); R[:, l] = entre(X[:, h] - X[:, l], A2 - K2) @ R[:, l]
    # punho: nos dos dedos para cima, palma para dentro/baixo; dedos fecham na alca
    fa = A2 - K2; fa /= np.linalg.norm(fa, axis=1, keepdims=True); pr = -np.cross(RH[BI["index_01_l"]] - RH[h], RH[BI["pinky_01_l"]] - RH[h]); pr /= np.linalg.norm(pr); fr_ = RH[BI["middle_01_l"]] - RH[h]; fr_ /= np.linalg.norm(fr_); pr -= fr_ * pr.dot(fr_); pr /= np.linalg.norm(pr); lad0 = np.cross(fr_, pr); base0 = np.stack([fr_, pr, lad0], -1)
    dm = fa * .9 + np.einsum("nij,j->ni", Cy, np.array([.10, .30, -.12])); dm /= np.linalg.norm(dm, axis=1, keepdims=True); pa = np.einsum("nij,j->ni", Cy, np.array([.55, -.10, -.83])); pa -= dm * (pa * dm).sum(1, keepdims=True); pa /= np.linalg.norm(pa, axis=1, keepdims=True); R[:, h] = np.stack([dm, pa, np.cross(dm, pa)], -1) @ base0.T @ RR[h]
    # reparte a torcao do punho com o antebraco
    rel = np.swapaxes(R[:, l], 1, 2) @ R[:, h]; rel0 = RR[l].T @ RR[h]; tw = rel @ rel0.T; eixl = RR[l].T @ (RH[h] - RH[l]); eixl /= np.linalg.norm(eixl); a_ = np.arctan2(np.einsum("nij,ij->n", tw, _cross(eixl)), np.trace(tw, axis1=1, axis2=2) - eixl @ np.einsum("nij->nij", tw).mean(0) @ eixl); a_ = np.clip(a_ * .5, -.9, .9); R[:, l] = R[:, l] @ eixo(eixl, a_)
    for i, b in enumerate(BN):
        if b in FING and b.endswith("_l"): ax, f, k, s = FING[b]; a = {"thumb": (18, 30, 34)}.get(f, (62, 84, 48))[k - 1]; R[:, i] = R[:, PAR[i]] @ (RR[PAR[i]].T @ RR[i]) @ eixo(ax, np.array(ang(a))) if b not in POL else R[:, h] @ RR[h].T @ POL[b]
    X = fk(R)
    # ------------------------------------------ pendulo do lampiao (punho como pivo)
    m1, m2 = BI["middle_01_l"], BI["middle_02_l"]; pega = X[:, m1] * .45 + X[:, m2] * .55 + np.einsum("nij,j->ni", R[:, h], RR[h].T @ pr) * .020; pv = gau(pega, 1.5); ac = np.gradient(np.gradient(pv, axis=0), axis=0) * HZ**2; Lp = .20; q = np.array([0, 0, -1.0]); w = np.zeros(3); dirs = np.zeros((N, 3)); sub = 4
    for i in range(N):
        for _ in range(sub): geff = np.array([0, 0, -9.81]) - ac[i] * .62; f_ = geff - q * geff.dot(q); w = w + (f_ / Lp) / (HZ * sub); w = (w - q * w.dot(q)) * (1 - 2.6 / (HZ * sub)); q = q + w / (HZ * sub); q /= np.linalg.norm(q); lim = -math.cos(math.radians(52)); 
        dirs[i] = q
    zup = -dirs; fw = np.einsum("nij,j->ni", RF @ rz(gau(olha, 20) * .2 + .25 * gau(wob(7 - 1, .9), 5)), np.array([0, 1.0, 0])); xa = np.cross(fw, zup); xa /= np.linalg.norm(xa, axis=1, keepdims=True); RL = np.stack([xa, np.cross(zup, xa), zup], -1)
    # ------------------------------------------ para o Blender: rotacao local
    ker = np.array([0]); sel = np.arange(0, N, S5); Rl = np.tile(np.eye(3), (N, len(BN), 1, 1))
    for i, b in enumerate(BN):
        q_ = PAR[i]; pai = R[:, q_] if q_ >= 0 else np.tile(np.eye(3), (N, 1, 1)); rel = (RR[q_].T @ RR[i]) if q_ >= 0 else RR[i]
        if b == "Root": R[:, i] = RR[i]; continue
        Rl[:, i] = np.swapaxes(rel, -1, -2) @ np.swapaxes(pai, 1, 2) @ R[:, i]
    qb = qm(Rl[sel])
    for k in range(1, len(qb)): s_ = np.sign((qb[k] * qb[k - 1]).sum(-1, keepdims=True)); s_[s_ == 0] = 1; qb[k] *= s_
    ip = BI["pelvis"]; locp = np.einsum("ij,nj->ni", RR[ip].T, PEL[sel] - RH[ip]); passos = sorted((float(fr[a]), s, *[float(v) for v in X[min(N - 1, a + 3), BI[f"ball_{s}"]]]) for s in "lr" for a, b in cont[s])
    desl = max([np.ptp(X[a + 3:b - 3, BI[f"ball_{s}"], :2], axis=0).max() for s in "lr" for a, b in cont[s] if b - a > 8 and a > 5] or [0]); vfr = np.gradient(PEL[:, 1]) * HZ
    np.savez_compressed(f"{OUT}/{nome}.npz", ossos=BN, quadros=F, q=qb, pelvis=locp, raiz=np.stack([cx, cy, zg], -1)[sel], fi=fi[sel], cabeca=X[sel, BI["head"]], peito=X[sel, BI["spine_03"]], mao=pega[sel], lamp_R=RL[sel], passos=np.array([(a, 0 if b == "l" else 1, c, d, e) for a, b, c, d, e in passos]), olha=olha[sel], corre=corre[sel], resp=resp[sel])
    print("##", nome, "quadros", len(F), "y %.1f -> %.1f" % (cy[k0], cy[k0 + (n - 1) * S5]), "vel %.2f" % np.median(vfr[k0:k0 + n * S5]), "passos", len(passos), "deslize max %.3f m" % desl, "quadril baixou %.3f" % ab.max(), "IK sobra", {k: round(v, 3) for k, v in esc.items()}, "lampiao max %.0f graus" % np.degrees(np.arccos(np.clip(zup[k0:, 2], -1, 1))).max())
def _s(n): x = (np.arange(n) + 1) / (n + 1); return x * x * (3 - 2 * x)
def _cross(a): return np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
for s in A: plano(s)
