"""Procura quadros com defeito no render (salto de luz, quadro repetido, preto, corrompido). uso: python conferir_quadros.py [S1 ...]"""
import sys, os, subprocess, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comum import *
W, H = 320, 134
for s in sys.argv[1:] or PLANOS:
    d = f"{RAIZ}/render/final/{s}"; fs = sorted(f for f in os.listdir(d) if f.endswith(".png") and "tmp" not in f) if os.path.isdir(d) else []; n = PLANOS[s]["n"]; seq = 0
    while seq < len(fs) and fs[seq] == f"{seq:04d}.png": seq += 1
    if seq < 3: print("##", s, "ainda sem quadros"); continue
    p = subprocess.run(["ffmpeg", "-loglevel", "error", "-framerate", "24", "-i", f"{d}/%04d.png", "-frames:v", str(seq), "-vf", f"scale={W}:{H}:flags=area", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True); a = np.frombuffer(p.stdout, np.uint8).reshape(-1, H, W, 3).astype(np.float32); lum = a.mean((1, 2, 3)); df = np.abs(np.diff(a, axis=0)).mean((1, 2, 3)); ok = len(a) == seq
    iso = [i for i in range(1, len(a) - 1) if min(df[i - 1], df[i]) > 3.2 * np.abs(a[i + 1] - a[i - 1]).mean() + .6]; rep = [i + 1 for i in range(len(df)) if df[i] < .004]; esc = [i for i in range(len(a)) if lum[i] < .6]; est = [int(i) for i in np.flatnonzero((a > 252).mean((1, 2, 3)) > .05)]
    print("## %s %d/%d quadros lidos %s | luz min %.1f med %.1f max %.1f | mov med %.2f max %.2f | isolados %s repetidos %s pretos %s estourados %s %s" % (s, seq, n, "ok" if ok else "ERRO", lum.min(), np.median(lum), lum.max(), np.median(df), df.max(), iso, rep, esc, est, p.stderr.decode()[:200]))
