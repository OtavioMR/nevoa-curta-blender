"""Cartela final: NEVOA surgindo da neblina. uso: python titulo.py pasta_saida [quadros...]"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comum import *
from PIL import Image, ImageDraw, ImageFont, ImageFilter
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True); W, H = 1920, 804; N = int(round(4.6 * FPS)); Q = [int(a) for a in sys.argv[2:]] or range(N)
F = ImageFont.truetype("C:/Windows/Fonts/pala.ttf", 176); TX = "NÉVOA"; TR = 74
ws = [F.getlength(c) for c in TX]; tot = sum(ws) + TR * (len(TX) - 1); im = Image.new("L", (W, H), 0); d = ImageDraw.Draw(im); x = (W - tot) / 2; base = H / 2 + 58; cO = None
for c, w in zip(TX, ws):
    d.text((x, base), c, font=F, fill=255, anchor="ls")
    if c == "O": b = d.textbbox((x, base), c, font=F, anchor="ls"); cO = ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
    x += w + TR
A = np.asarray(im, np.float32) / 255; bl = lambda s: np.asarray(im.filter(ImageFilter.GaussianBlur(s)), np.float32) / 255; G1, G2 = bl(7), bl(34); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); yb, xb = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32) * 4
def nev(t, k, s, vx): a = fbm((xb + vx * t) / k, yb / (k * .62) + t * .05, s, 5, .55); return np.asarray(Image.fromarray(((a * .5 + .5) * 65535).clip(0, 65535).astype(np.uint16)).resize((W, H), Image.BICUBIC), np.float32) / 65535
r0 = np.hypot(xx - cO[0], (yy - cO[1])); vin = 1 - .75 * ss(300, 1100, np.hypot(xx - W / 2, (yy - H / 2) * 1.6)); g = np.random.default_rng(3)
for f in Q:
    t = f / FPS; n1, n2 = nev(t, 560, 11, 34), nev(t, 210, 23, -22); fog = ss(.36, .80, n1 * .7 + n2 * .3) * vin; lig = ss(.25, 2.2, t) * (1 - ss(3.7, 4.5, t)); ap = ss(.95, 2.3, t); lim = 1.08 - 1.28 * ap; m = ss(lim, lim + .22, n2 * .62 + n1 * .38); sai = 1 - ss(3.55, 4.4, t); m = m * sai * (.86 + .14 * n1); red = ss(1.9, 2.5, t) * (1 - ss(4.0, 4.5, t)) * (1 + .16 * vn(t * 7, 1.1, 5) + .10 * vn(t * 17, 2.2, 6))
    base_ = np.stack([fog * .030, fog * .052, fog * .070], -1) * lig; txt = (A * m)[..., None] * np.array([.80, .87, .92]) + (G1 * m * .10 + G2 * m * .16)[..., None] * np.array([.45, .66, .82]); gl = np.exp(-(r0 / 7.5)**2) * 1.5 + np.exp(-(r0 / 24)**2) * .55 + np.exp(-r0 / 85) * .26 * (.6 + .8 * n2); c = base_ + txt + (gl * red)[..., None] * np.array([1.0, .115, .045]); c += g.normal(0, .0035, (H, W, 1)); Image.fromarray((np.clip(c, 0, 1) * 255 + .5).astype(np.uint8)).save(f"{OUT}/{f + 1:04d}.png", compress_level=1)
print("## titulo", len(list(Q)), "quadros")
