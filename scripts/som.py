"""Trilha e efeitos do filme, 100% sintetizados com numpy. uso: python som.py saida.wav"""
import sys, os, wave, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comum import *
SR = 48000; AN = f"{RAIZ}/assets/personagem/anim"; ORD = ["S1", "S2", "S3", "S4", "S5", "S6", "S7", "S8", "S9"]; TIT = 4.6
INI, t = {}, 0.0
for s in ORD: INI[s] = t; t += PLANOS[s]["n"] / FPS
FIM = t; DUR = FIM + TIT; N = int(DUR * SR) + SR; g = np.random.default_rng(77); CAM = np.load(f"{AN}/_cameras.npz"); Z = {s: np.load(f"{AN}/{s}.npz") for s in ORD if s != "S8"}
def seg(d): return np.arange(int(d * SR)) / SR
def filtro(x, lo, hi, ordem=2.0, picos=()):                       # passa-banda suave no dominio da frequencia
    n = len(x); m = 1 << int(np.ceil(np.log2(n + 2048))); X = np.fft.rfft(x, m); f = np.fft.rfftfreq(m, 1 / SR) + 1e-6; H = 1 / np.sqrt(1 + (lo / f)**(2 * ordem)) / np.sqrt(1 + (f / hi)**(2 * ordem))
    for f0, q, k in picos: H = H * (1 + k / (1 + ((f - f0) * q / f0)**2))
    return np.fft.irfft(X * H, m)[:n]
def ruido(n, cor=0.0):
    m = n + (n & 1); X = np.fft.rfft(g.standard_normal(m)); f = np.fft.rfftfreq(m, 1 / SR); f[0] = f[1]; X *= (f / 1000)**(-cor / 2) * (f > 18); x = np.fft.irfft(X, m)[:n]; return x / (x.std() + 1e-9)
def lento(n, hz, sem=0, k=3): x = np.arange(n) / SR * hz; p = np.linspace(0, x[-1], max(8, int(x[-1] * 40))); return np.interp(x, p, sum(.5**i * vn(p * 2**i, sem + .37, 90 + i) for i in range(k)) / 1.75)
def env(n, a, d, p=1.0): x = np.arange(n) / SR; return np.minimum(1, x / max(a, 1e-4)) * np.exp(-np.maximum(0, x - a) / d)**p
class Pista:
    def __init__(s): s.x = np.zeros((N, 2), np.float32)
    def poe(s, y, t0, v=1.0, pan=0.0):
        i = int(t0 * SR); 
        if i < 0: y = y[-i:]; i = 0
        y = y[:max(0, N - i)]; 
        if not len(y): return
        if y.ndim == 1: a = (pan + 1) * math.pi / 4; y = np.stack([y * math.cos(a), y * math.sin(a)], -1) * 1.2
        s.x[i:i + len(y)] += (y * v).astype(np.float32)
AMB, PAS, VOZ, MUS, FXS = (Pista() for _ in range(5)); tt = np.arange(N) / SR
def rampa(*p): return np.interp(tt, [a for a, _ in p], [b for _, b in p])

# ---------------------------------------------------------------- ambiente: vento nas copas, corpo grave, grilos, coruja
for c in (0, 1):
    v = filtro(ruido(N, 1.0), 140, 900, 1.4); a = filtro(ruido(N, .3), 1400, 5200, 1.2); r = filtro(ruido(N, 2.0), 25, 110, 2); raj = .55 + .45 * lento(N, .16, 5 + c * .6); raj2 = np.clip(.35 + .8 * lento(N, .27, 9 + c * .8), 0, 1.4)
    niv = rampa((0, .0), (1.2, 1), (INI["S7"] + 5, 1.0), (INI["S8"], .75), (INI["S8"] + 4.5, .55), (INI["S9"], .8), (FIM - .02, .85), (FIM, .55), (DUR - 1.2, .5), (DUR, 0)); AMB.x[:, c] += (niv * (v / v.std() * .074 * raj + a / a.std() * .021 * raj2 + r / r.std() * .020 * raj)).astype(np.float32)
gr = np.zeros(N); 
for k, (f0, rit, sem) in enumerate(((4350, 2.1, 1), (4720, 2.6, 2), (3980, 1.7, 3))):
    pul = (np.sin(2 * np.pi * 34 * tt + k) > .1) * np.clip(np.sin(2 * np.pi * rit * tt + k * 2.1) * 3 - .6, 0, 1); gr += np.sin(2 * np.pi * f0 * tt + 2.2 * np.sin(2 * np.pi * 34 * tt)) * pul * (.6 + .4 * lento(N, .4, sem))
gr = filtro(gr, 2500, 7000) * rampa((0, 0), (1.0, 1), (5.15, 1), (5.45, .0), (DUR, 0)); AMB.poe(np.stack([gr * .9, np.roll(gr, 400) * .6], -1), 0, .016)      # os grilos se calam quando a outra luz aparece
def coruja(f0=392):
    y = np.zeros(int(2.6 * SR))
    for t0, d, a in ((0, .22, .6), (.42, .16, .5), (.66, .16, .55), (.95, .62, 1)): x = seg(d); e = np.sin(np.pi * np.minimum(1, x / d))**.7; f = f0 * (1 + .035 * np.sin(np.pi * x / d)); w = np.sin(2 * np.pi * np.cumsum(f) / SR) + .16 * np.sin(4 * np.pi * np.cumsum(f) / SR); i = int(t0 * SR); y[i:i + len(x)] += w * e * a
    return y + filtro(ruido(len(y)), 300, 700) * np.abs(y) * .05
AMB.poe(coruja(), 1.9, .050, -.65); AMB.poe(coruja(372), INI["S7"] + 5.6, .020, .7)
def rangido_madeira(d, f0, f1, asp=1.0, sem=1):                   # atrito que prende e solta
    n = int(d * SR); x = np.arange(n) / n; rate = np.interp(x, [0, .15, .5, .8, 1], [f0 * .7, f0, (f0 + f1) / 2, f1, f1 * .6]) * (1 + .22 * lento(n, 7 / d * d, sem) + .06 * g.standard_normal(n).cumsum() / np.sqrt(n)); ph = np.cumsum(rate) / SR; p = np.diff(np.floor(ph), prepend=0) > 0; imp = np.zeros(n); imp[p] = g.uniform(.4, 1.0, p.sum()); y = filtro(imp, 200, 5200, 1, ((410, 14, 9), (780, 18, 12), (1330, 20, 9), (2150, 22, 6), (3300, 20, 3))); y = y / (np.abs(y).max() + 1e-9); return y * np.sin(np.pi * x)**.35 * (.55 + .45 * np.abs(lento(n, 5, sem + 3))) * asp
for t0, p, v in ((3.4, .6, .035), (INI["S4"] + 1.4, -.7, .05), (INI["S7"] + 5.1, -.5, .05), (INI["S9"] + .8, .6, .04)): AMB.poe(rangido_madeira(1.3, 26, 44, sem=int(t0)), t0, v, p)

# ---------------------------------------------------------------- passos, pocas, couro e lampiao
def passo(peso=1.0, folhas=.5):
    n = int(.42 * SR); x = np.arange(n) / SR; k = g.uniform(.9, 1.12); th = np.sin(2 * np.pi * (62 * k * x + 34 * k * .03 * (1 - np.exp(-x / .03)))) * np.exp(-x / .048) * 1.0; b = filtro(ruido(n, .6), 160, 1100, 1.4) * env(n, .002, .032) * .55; sq = filtro(ruido(n, .4), 350, 2300, 1.5, ((620 * k, 5, 3), (1250 * k, 6, 2))) * np.interp(x, [0, .05, .085, .17, .30], [0, .05, .42, .12, 0]) * (.5 + .5 * (np.sin(2 * np.pi * 47 * k * x) > -.2)); cr = np.zeros(n); im = g.random(n) < 260 / SR * np.exp(-x / .10) * 1.6; cr[im] = g.uniform(-1, 1, im.sum()); cr = filtro(cr, 1700, 8500, 1.2) * 7 * folhas; y = th * peso * .62 + b * 1.5 + sq * 1.55 + cr * 2.1; return y / 2.2
def poca():
    n = int(.95 * SR); x = np.arange(n) / SR; y = filtro(ruido(n, .5), 500, 7000, 1.1) * np.interp(x, [0, .006, .05, .20, .55, .95], [0, 1, .62, .22, .05, 0]) * .8 + filtro(ruido(n, 1.4), 90, 420, 1.5) * env(n, .003, .07) * .7
    for _ in range(26): t0 = g.uniform(.05, .62); d = g.uniform(.012, .045); m = int(d * SR); xx = np.arange(m) / SR; f = g.uniform(700, 2600); i = int(t0 * SR); w = np.sin(2 * np.pi * (f * xx + f * .9 * xx * xx / d * .5)) * np.exp(-xx / d * 4) * g.uniform(.05, .28); y[i:i + m] += w[:max(0, n - i)]
    return y
def tilintar():
    n = int(.30 * SR); x = np.arange(n) / SR; k = g.uniform(.95, 1.06); return sum(a * np.sin(2 * np.pi * f * k * x + g.uniform(0, 6)) * np.exp(-x / d) for f, a, d in ((1870, .5, .05), (2960, .4, .035), (4410, .3, .03), (6120, .2, .02), (980, .35, .04))) * (1 - np.exp(-x / .0012))
def pano(): n = int(.22 * SR); return filtro(ruido(n, .5), 900, 5200, 1.2) * np.sin(np.pi * np.arange(n) / n)**1.6
VP = {"S1": 1.5, "S2": .80, "S3": 1.25, "S4": 1.9, "S5": 1.15, "S6": .55, "S7": 1.0, "S9": .4}
for s in Z:
    if s == "S9": continue
    cam = CAM[s]; fi = Z[s]["fi"]
    for (f, l, x, y, z) in Z[s]["passos"]:
        if f < -2 or f > PLANOS[s]["n"] + 1: continue
        k = int(np.clip(f + 3, 0, len(cam) - 1)); d = np.array([x, y, z]) - cam[k]; dist = np.linalg.norm(d); olho = np.array([0, 1.0]) if s in ("S5", "S7") else np.array([1.0, 0]) if s == "S4" else np.array([0, -1.0]); dirx = np.array([olho[1], -olho[0]]); pan = float(np.clip(d[:2] @ dirx / max(1.2, dist), -.85, .85)); v = VP[s] / (1 + dist * .32); molh = any(math.hypot((x - float(px(y)) - v0) / rx, (y - y0) / ry) < 1.0 for y0, v0, rx, ry, dp in POCAS); t0 = INI[s] + f / FPS
        y_ = passo(1.0, .55); y_ = filtro(y_, 30, 12000 / (1 + max(0, dist - 5) * .16)) if dist > 6 else y_; PAS.poe(y_, t0, v * .62, pan)
        if molh: PAS.poe(poca(), t0, v * (.62 if s != "S3" else .60), pan)
        PAS.poe(pano(), t0 + .05, v * .055, pan); PAS.poe(tilintar(), t0 + g.uniform(.02, .10), v * g.uniform(.03, .075), pan - .15)
# o outro: passos lentos atras dele, no fim
for i, f in enumerate((46, 63, 79, 94)): PAS.poe(filtro(passo(1.2, .4), 35, 2600 + i * 700), INI["S9"] + f / FPS, .16 + .07 * i, .25 - .1 * i)
# passos pesados de quem persegue (camera do S5)
f = 3.0
while f < 96: PAS.poe(filtro(passo(1.7, .75), 30, 3200), INI["S5"] + f / FPS, .55, .12 * (-1)**int(f)); f += 7.1

# ---------------------------------------------------------------- respiracao
def sopro(d, tipo, forca=1.0):
    n = int(d * SR); x = np.arange(n) / n; r = ruido(n, .5); y = filtro(r, 250, 5200, 1.2, ((560, 5, 5), (1480, 6, 3.5), (2550, 7, 2.5))) if tipo == "fora" else filtro(r, 700, 7500, 1.2, ((1250, 5, 3), (2900, 6, 3.5), (4300, 7, 2))); y /= y.std(); e = np.interp(x, [0, .10, .35, 1], [0, 1, .62, 0]) if tipo == "fora" else np.interp(x, [0, .45, .8, 1], [0, .75, 1, 0]); voz = 0
    if tipo == "fora": ph = np.cumsum(np.interp(x, [0, 1], [118, 92]) * (1 + .03 * lento(n, 9 / d * d, 3))) / SR; voz = filtro(((ph % 1) - .5), 90, 1500, 1.2, ((560, 5, 4), (1150, 6, 2))) * .9
    return (y * .30 + voz * forca * .35) * e
for s, v in (("S2", .20), ("S3", .10), ("S4", .07), ("S6", .40), ("S7", .26), ("S9", .40)):
    fr = Z[s]["quadros"]; rs = Z[s]["resp"]; k = [i for i in range(1, len(rs) - 1) if rs[i] > rs[i - 1] and rs[i] >= rs[i + 1] and -2 <= fr[i] < PLANOS[s]["n"]]; per = np.median(np.diff(k)) / FPS if len(k) > 1 else .7
    for i in k:
        t0 = INI[s] + fr[i] / FPS; vv = v * g.uniform(.8, 1.15)
        if s == "S9" and fr[i] > 44: vv *= .35 if fr[i] < 70 else .6                       # prende a respiracao quando ouve
        VOZ.poe(sopro(per * .50, "fora", .8 if s in ("S6", "S9") else .5), t0, vv, .05); VOZ.poe(sopro(per * .42, "dentro"), t0 + per * .53, vv * .62, -.05)
n_ = int(.55 * SR); VOZ.poe(sopro(.55, "dentro") * np.linspace(.6, 1.6, n_), INI["S9"] + 80 / FPS, .48)      # susto final

# ---------------------------------------------------------------- cabana: cadeira, sino, porta, chama
for i in range(6): VOZ.poe(rangido_madeira(.62, 60 + 10 * (i % 2), 38, sem=20 + i), INI["S8"] + .15 + i * .96, .19, -.45)
for t0, v in ((INI["S7"] + 3.9, .035), (INI["S7"] + 4.35, .028), (INI["S7"] + 6.2, .04), (INI["S8"] + .5, .06), (INI["S8"] + .95, .05), (INI["S8"] + 3.1, .06), (INI["S8"] + 3.35, .045)):
    x = seg(2.4); f = g.choice([1046, 1244, 1396, 1661, 1865]); FXS.poe(sum(a * np.sin(2 * np.pi * f * m * x) * np.exp(-x / d) for m, a, d in ((1, 1, .9), (2.76, .5, .45), (5.40, .25, .2))) * (1 - np.exp(-x / .001)), t0, v, g.uniform(-.5, .3))
FXS.poe(rangido_madeira(1.75, 34, 96, sem=41), INI["S8"] + 40 / FPS, .62, .22); FXS.poe(rangido_madeira(.6, 88, 50, sem=42), INI["S8"] + 82 / FPS, .28, .22)
def chama(d, sem): n = int(d * SR); y = filtro(ruido(n, .8), 180, 2600, 1.2); return y / y.std() * np.clip(lento(n, 16, sem, 2) * 1.6 + .1, 0, 1)
FXS.poe(chama(.45, 3), INI["S8"] + 95 / FPS, .10, -.3); n = int(.35 * SR); FXS.poe(filtro(ruido(n, 1.0), 90, 1500) * env(n, .008, .07), INI["S8"] + 104 / FPS, .30, -.2); FXS.poe(chama(1.9, 8), INI["S9"] + 52 / FPS, .11, .2); FXS.poe(filtro(ruido(n, 1.0), 90, 1700) * env(n, .008, .08), INI["S9"] + 92 / FPS, .42, .2)
# galho quebrando atras dele -> motivo das olhadas
def estalo(): n = int(.5 * SR); x = np.arange(n) / SR; y = filtro(ruido(n), 700, 6500, 1.2, ((1900, 5, 3),)) * np.exp(-x / .012) + .5 * filtro(ruido(n, .5), 300, 3000) * env(n, .001, .05); i = int(.035 * SR); y[i:] += .5 * y[:-i]; return y
for t0, p, v in ((INI["S1"] + 3.75, -.2, .16), (INI["S2"] + 1.25, .55, .26), (INI["S4"] + 2.0, .7, .22), (INI["S6"] + .35, .5, .26), (INI["S9"] + 1.35, .15, .20), (INI["S9"] + 1.42, .2, .12)): FXS.poe(estalo(), t0, v, p)

# ---------------------------------------------------------------- musica: massa grave, cordas em cluster, pulso, impactos
def nota(f, d, vib=.004, brilho=6, sem=0):
    n = int(d * SR); x = np.arange(n) / SR; y = 0
    for k, det in enumerate((-.006, -.002, .003, .007)): ph = np.cumsum(f * (1 + det + vib * np.sin(2 * np.pi * (4.6 + .3 * k) * x + k))) / SR; y = y + sum(np.sin(2 * np.pi * h * (ph + .13 * k)) / h**1.25 for h in range(1, brilho))
    return y / 4
def curva(pts, d): n = int(d * SR); return np.interp(np.arange(n) / SR, [p[0] for p in pts], [p[1] for p in pts])
d = FIM; mass = sum(a * nota(f, d, .002, 5) for f, a in ((36.71, 1.0), (55.0, .55), (73.42, .45), (77.78, .30))); mass = filtro(mass, 22, 420, 1.2); c_ = curva([(0, 0), (3, .30), (INI["S2"] - .1, .55), (INI["S4"], .62), (INI["S5"], .8), (INI["S6"] + 2.9, 1.0), (INI["S7"] + 2.6, .7), (INI["S7"] + 4.0, .16), (INI["S8"], .28), (INI["S8"] + 4.4, .60), (INI["S9"], .22), (INI["S9"] + 3.2, .8), (FIM - .03, 1.1), (FIM, 0)], d); m2 = np.stack([mass, np.roll(mass, int(.013 * SR))], -1); MUS.poe(m2 * c_[:, None], 0, .066)
def cluster(fs, d, pts, v, t0, brilho=9):
    y = sum(nota(f, d, .009, brilho) for f in fs) / len(fs)**.6; y = filtro(y, 160, 4200, 1.2); y = y * curva(pts, d) * (1 + .35 * lento(len(y), 9, 5)); MUS.poe(np.stack([y, np.roll(y, int(.019 * SR))], -1), t0, v * 1.75)
cluster((293.7, 311.1, 329.6), 3.6, [(0, 0), (1.8, .5), (3.55, 1), (3.6, 0)], .055, INI["S2"] - 1.9); cluster((587.3, 622.3, 659.3, 698.5), INI["S6"] + 3.0 - INI["S5"] + .9, [(0, 0), (2.5, .35), (5.5, .8), (7.75, 1.25), (7.9, 0)], .060, INI["S5"] - .9); cluster((440, 466.2), 4.4, [(0, 0), (2.5, .6), (4.3, 1), (4.4, 0)], .040, INI["S8"] + .4); cluster((830.6, 880, 932.3, 987.8, 1046.5), 2.9, [(0, 0), (1.6, .5), (2.8, 1.5), (2.87, 1.6), (2.9, 0)], .070, FIM - 2.9, 11); cluster((146.8, 155.6, 220), 3.8, [(0, 0), (1.5, .8), (2.4, .7), (3.8, 0)], .045, INI["S7"] + 3.2)
def tambor(f=48, d=.55, v=1): x = seg(d * 2.4); return (np.sin(2 * np.pi * (f * x + f * .9 * .05 * (1 - np.exp(-x / .05)))) * np.exp(-x / d * 1.6) + .25 * filtro(ruido(len(x), 1), 80, 900) * np.exp(-x / .03)) * v
t0 = INI["S2"]; bat = .333; k = 0
while t0 < INI["S7"] + 2.5: MUS.poe(tambor(52 if k % 4 else 41, .30 if k % 4 else .55), t0, (.17 if k % 4 == 0 else .085 if k % 2 == 0 else .05) * min(1, .55 + .45 * (t0 - INI["S2"]) / 12)); t0 += bat; k += 1
t0 = INI["S7"] + 3.3
while t0 < INI["S9"] + 4.3:                                        # coracao
    per = np.interp(t0, [INI["S7"] + 3, INI["S8"], INI["S8"] + 4, INI["S9"] + 4], [.50, .86, .74, .46]); MUS.poe(tambor(46, .13), t0, .17); MUS.poe(tambor(40, .16), t0 + per * .32, .12); t0 += per
def impacto(v=1): x = seg(4.0); return (np.sin(2 * np.pi * (31 * x + 38 * .09 * (1 - np.exp(-x / .09)))) * np.exp(-x / 1.05) + .32 * filtro(ruido(len(x), 1.2), 40, 1500) * np.exp(-x / .22) + .10 * filtro(ruido(len(x), 1), 200, 4000) * np.exp(-x / .8)) * v
for t0, v in ((INI["S2"], .36), (INI["S5"], .30), (INI["S7"] + 3.0, .20), (INI["S8"] + 104 / FPS, .36), (INI["S8"] + 117 / FPS, .46), (FIM, .58), (FIM + 1.05, .24)): MUS.poe(impacto(), t0, v)
def reverso(d): n = int(d * SR); x = np.arange(n) / n; y = filtro(ruido(n, .8), 200, 6000, 1.1); return y / y.std() * x**3.2
for t0, d, v in ((INI["S2"], 1.6, .10), (INI["S5"], 1.0, .09), (FIM, 1.5, .16), (FIM + 1.05, .9, .045)): MUS.poe(reverso(d), t0 - d, v)
x = seg(TIT); y = sum(a * nota(f, TIT, .003, 6) for f, a in ((73.42, 1), (110.0, .6), (146.8, .4), (155.6, .28))); MUS.poe(filtro(y, 60, 2600) * np.interp(x, [0, 1.0, 2.6, TIT], [0, 1, .8, 0]), FIM, .095)

# ---------------------------------------------------------------- reverberacao de floresta e mistura
def ir(d, t60, corte, sem):
    n = int(d * SR); x = np.arange(n) / SR; r = np.random.default_rng(sem); o = np.zeros((n, 2))
    for c in (0, 1):
        y = r.standard_normal(n) * np.exp(-6.9 * x / t60) * (1 - np.exp(-x / .02)); im = np.zeros(n); k = r.integers(int(.012 * SR), int(.22 * SR), 34); im[k] = r.uniform(-1, 1, 34) * np.exp(-k / SR / .09) * 9; global_ = filtro(y * .8 + im, 160, corte, 1.1); o[:, c] = global_ / np.sqrt((global_**2).sum())
    return o
def conv(x, h): m = 1 << int(np.ceil(np.log2(len(x) + len(h)))); return np.stack([np.fft.irfft(np.fft.rfft(x[:, c], m) * np.fft.rfft(h[:, c], m), m)[:len(x)] for c in (0, 1)], -1)
H = ir(2.6, 2.0, 3600, 3); mix = AMB.x + PAS.x * 1.15 + VOZ.x * 1.35 + FXS.x * 1.25 + MUS.x; mix = mix + conv(PAS.x * .16 + VOZ.x * .07 + FXS.x * .38 + AMB.x * .05 + MUS.x * .22, H)
mix = np.stack([mix[:, c] - filtro(mix[:, c], 10, 120, 1.0) * .30 + filtro(mix[:, c], 2200, 16000, .8) * .14 for c in (0, 1)], -1); corte = np.ones(N); i = int(FIM * SR); mudo = int(.004 * SR); mix = mix[:int(DUR * SR)]; fade = np.minimum(1, (len(mix) - np.arange(len(mix))) / (1.1 * SR)); mix *= fade[:, None]; pk = np.abs(mix).max(); mix = np.tanh(mix / np.quantile(np.abs(mix), .9995) * .92) * .93
w = wave.open(sys.argv[1], "wb"); w.setnchannels(2); w.setsampwidth(3); w.setframerate(SR); a = (np.clip(mix, -1, 1) * 8388607).astype("<i4"); w.writeframes(a.reshape(-1, 1).view(np.uint8).reshape(-1, 4)[:, :3].tobytes()); w.close()
print("## som %.1fs pico bruto %.2f rms %.3f" % (len(mix) / SR, pk, mix.std())); print("## inicios", {k: round(v, 2) for k, v in INI.items()}, "titulo", round(FIM, 2), "total", round(DUR, 2))
if len(sys.argv) > 2:                                             # relatorio: nivel de cada camada por plano (dB RMS) e picos de transiente
    db = lambda a: 20 * math.log10(max(1e-6, float(np.sqrt((a**2).mean())))); print("##", "plano".ljust(6), *(n.rjust(8) for n in ("ambient", "passos", "voz", "efeitos", "musica", "mistura")))
    fx_ = {"grave<150": filtro(mix[:, 0], 20, 150), "medio": filtro(mix[:, 0], 150, 2000), "agudo>2k": filtro(mix[:, 0], 2000, 18000)}
    for s in ORD + ["TIT"]: a = int((INI[s] if s in INI else FIM) * SR); b = a + int((PLANOS[s]["n"] / FPS if s in INI else TIT) * SR); print("## faixas", s.ljust(4), *("%s %6.1f" % (k, db(q[a:min(b, len(q))])) for k, q in fx_.items()))
    for s in ORD + ["TIT"]: a = int((INI[s] if s in INI else FIM) * SR); b = a + int((PLANOS[s]["n"] / FPS if s in INI else TIT) * SR); print("##", s.ljust(6), *("%8.1f" % db(q[a:min(b, len(q))]) for q in (AMB.x, PAS.x, VOZ.x, FXS.x, MUS.x, mix)))
