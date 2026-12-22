"""Captura de movimento: le os clipes CMU, poe todos no mesmo referencial (frente +Y, cima +Z, metros) e encadeia passadas."""
import numpy as np, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analisar_mocap import read_bvh, fk
from comum import RAIZ
PERNA = .930                                   # perna do Bento (m)
def qm(R):                                     # matrizes -> quaternios (w,x,y,z)
    R = np.asarray(R); m = R.reshape(-1, 3, 3); q = np.empty((len(m), 4)); t = np.stack([1 + m[:, 0, 0] + m[:, 1, 1] + m[:, 2, 2], 1 + m[:, 0, 0] - m[:, 1, 1] - m[:, 2, 2], 1 - m[:, 0, 0] + m[:, 1, 1] - m[:, 2, 2], 1 - m[:, 0, 0] - m[:, 1, 1] + m[:, 2, 2]], -1); k = t.argmax(-1); s = np.sqrt(np.maximum(t[np.arange(len(m)), k], 1e-12)) * 2
    a, b, c = m[:, 2, 1] - m[:, 1, 2], m[:, 0, 2] - m[:, 2, 0], m[:, 1, 0] - m[:, 0, 1]; d, e, f = m[:, 0, 1] + m[:, 1, 0], m[:, 0, 2] + m[:, 2, 0], m[:, 1, 2] + m[:, 2, 1]
    for i, v in enumerate((np.stack([s / 4 * s / s, a / s, b / s, c / s], -1), np.stack([a / s, s / 4, d / s, e / s], -1), np.stack([b / s, d / s, s / 4, f / s], -1), np.stack([c / s, e / s, f / s, s / 4], -1))): q[k == i] = v[k == i]
    return (q / np.linalg.norm(q, axis=-1, keepdims=True)).reshape(R.shape[:-2] + (4,))
def mq(q):
    q = q / np.linalg.norm(q, axis=-1, keepdims=True); w, x, y, z = np.moveaxis(q, -1, 0); return np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y), 2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x), 2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], -1).reshape(q.shape[:-1] + (3, 3))
def nlerp(a, b, t):
    s = np.sign((a * b).sum(-1, keepdims=True)); s[s == 0] = 1; q = a * (1 - t) + b * s * t; return q / np.linalg.norm(q, axis=-1, keepdims=True)
def rx(a): c, s, o, z = np.cos(a), np.sin(a), np.ones_like(a), np.zeros_like(a); return np.stack([o, z, z, z, c, -s, z, s, c], -1).reshape(np.shape(a) + (3, 3))
def ry(a): c, s, o, z = np.cos(a), np.sin(a), np.ones_like(a), np.zeros_like(a); return np.stack([c, z, s, z, o, z, -s, z, c], -1).reshape(np.shape(a) + (3, 3))
def rz(a): c, s, o, z = np.cos(a), np.sin(a), np.ones_like(a), np.zeros_like(a); return np.stack([c, -s, z, s, c, z, z, z, o], -1).reshape(np.shape(a) + (3, 3))
JS = ["Hips", "LowerBack", "Spine", "Spine1", "Neck", "Neck1", "Head", "LeftShoulder", "LeftArm", "LeftForeArm", "LeftHand", "RightShoulder", "RightArm", "RightForeArm", "RightHand", "LeftUpLeg", "LeftLeg", "LeftFoot", "LeftToeBase", "RightUpLeg", "RightLeg", "RightFoot", "RightToeBase"]
def clipe(nome):
    b = read_bvh(f"{RAIZ}/assets/mocap/{nome}.bvh"); G, P = fk(b); n = {k: i for i, k in enumerate(b[0])}; up = np.array([0, 1.0, 0])
    def base(f): f = f - up * f.dot(up); f /= np.linalg.norm(f); return np.stack([np.cross(f, up), f, up])
    C0 = base(P[0, n["LeftToeBase"]] - P[0, n["LeftFoot"]] + P[0, n["RightToeBase"]] - P[0, n["RightFoot"]]); C = base(P[-1, n["Hips"]] - P[1, n["Hips"]]); ix = [n[j] for j in JS]
    leg = sum(np.linalg.norm(b[2][n[j]]) for j in ("LeftLeg", "LeftFoot")); k = PERNA / leg; D = C @ G[1:, ix] @ np.swapaxes(G[0, ix], -1, -2) @ C0.T; p = (P[1:, ix] - P[1, ix[0]] * [1, 0, 1]) @ C.T * k; sole = p[:, [JS.index("LeftToeBase"), JS.index("RightToeBase")], 2].min(); p[..., 2] -= sole
    T0 = (P[0, ix] - P[0, ix[0]]) @ C0.T * k; return dict(nome=nome, D=qm(D), p=p, T0=T0)

# ------------------------------------------------------------------ encadeamento de passadas (120 Hz)
HZ = 120
def _suave(n): t = np.linspace(0, 1, n); return t * t * (3 - 2 * t)
def _picos(c):
    y = c["p"][:, JS.index("LeftFoot"), 1] - c["p"][:, 0, 1]; return [i for i in range(8, len(y) - 8) if y[i] == y[i - 8:i + 9].max() and y[i] > .15]
def corrida(dur, semente, parada=False, vel=1.09):
    """devolve D (T,J,4), centro do quadril (x lateral, y avanco, z altura), altura dos pes; amostrado a 120 Hz"""
    g = np.random.default_rng(semente); cs = [clipe(f"35_{k}") for k in range(17, 26)]; cs = [(c, _picos(c)) for c in cs]; cs = [(c, p[0], p[1]) for c, p in cs if len(p) == 2 and p[0] >= 14]; fim = clipe("16_57") if parada else None
    seq, tot, ant = [], 0, -1
    while tot < dur * HZ * vel + 200:
        k = int(g.integers(len(cs)))
        if k == ant: continue
        seq.append((cs[k][0], cs[k][1], cs[k][2])); tot += cs[k][2] - cs[k][1]; ant = k
    if parada: seq.append((fim, 0, len(fim["p"]) - 1))
    L, Rr = JS.index("LeftUpLeg"), JS.index("RightUpLeg"); W = 12; DD, HH, AL = [], [], []
    def dados(c):
        h = (c["p"][:, L] + c["p"][:, Rr]) / 2; v = np.gradient(h, axis=0); v[:, 0] -= v[:, 0].mean(); al = np.stack([np.minimum(c["p"][:, JS.index(s + "ToeBase"), 2], np.maximum(c["p"][:, JS.index(s + "Foot"), 2] - .062, 0)) for s in ("Left", "Right")], -1); return c["D"], np.c_[v[:, :2], h[:, 2]], np.maximum(al - np.percentile(al, 6, axis=0), 0)
    for n, (c, a, b) in enumerate(seq):
        D, H, A = dados(c); ult = n == len(seq) - 1; prox = seq[n + 1] if not ult else None; ini = a if n == 0 else a + W if a >= W else a + W
        DD.append(D[ini:b - W if not ult else b]); HH.append(H[ini:b - W if not ult else b]); AL.append(A[ini:b - W if not ult else b])
        if prox:
            D2, H2, A2 = dados(prox[0]); a2 = prox[1]; w = _suave(2 * W); ia = np.arange(b - W, b + W).clip(0, len(D) - 1); ib = np.arange(a2 - W, a2 + W).clip(0, len(D2) - 1)
            DD.append(nlerp(D[ia], D2[ib], w[:, None, None])); HH.append(H[ia] * (1 - w[:, None]) + H2[ib] * w[:, None]); AL.append(A[ia] * (1 - w[:, None]) + A2[ib] * w[:, None])
    D, H, A = np.concatenate(DD), np.concatenate(HH), np.concatenate(AL); n = len(D); fimr = n - (len(fim["p"]) if parada else 0); esc = np.full(n, vel)
    if parada: esc[max(0, fimr - 60):] = np.interp(np.arange(max(0, fimr - 60), n), [fimr - 60, fimr + 30], [vel, 1.0])
    t = np.r_[0, np.cumsum(1 / esc)[:-1]]; T = np.arange(0, t[-1]); f = np.interp(T, t, np.arange(n)); i = np.floor(f).astype(int).clip(0, n - 2); u = (f - i); D = nlerp(D[i], D[i + 1], u[:, None, None]); e = np.interp(T, t, esc)
    xy = np.stack([np.interp(T, t, np.r_[0, np.cumsum(H[:-1, k])]) for k in (0, 1)], -1); z = np.interp(T, t, H[:, 2]); k = 121; ker = np.hanning(k); ker /= ker.sum(); xs = np.pad(xy[:, 0], k // 2, mode="edge"); xy[:, 0] -= np.convolve(xs, ker, "valid"); A = np.stack([np.interp(T, t, A[:, k]) for k in (0, 1)], -1)
    return D, np.c_[xy, z], A, (np.interp(fimr, np.interp(T, T, f), T) if parada else None)
